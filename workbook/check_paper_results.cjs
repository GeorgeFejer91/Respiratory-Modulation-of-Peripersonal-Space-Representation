// Run against the served publication build with Playwright available in NODE_PATH.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');
const { csvParse } = require('./overview_assets/vendor/d3/d3.min.js');

const base = new URL(process.argv[2] || 'http://127.0.0.1:8766/');
const sourceFiles = {
  'paper-trajectory': ['trajectories', 20],
  'paper-contrasts': ['contrasts', 6],
  'paper-quantiles': ['quantiles', 10],
  'paper-boundary': ['boundary', 6],
};

async function checkUnobscured(chart) {
  const blocker = await chart.evaluate(element => {
    element.scrollIntoView({ block: 'center', behavior: 'instant' });
    const box = element.getBoundingClientRect();
    const hit = document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2);
    return element.contains(hit) ? '' : hit?.outerHTML.slice(0, 100) || 'outside viewport';
  });
  assert.equal(blocker, '', 'The chart is visible at its center when scrolled into view');
}

async function checkCharts(page) {
  const results = page.locator('#results > #full-cohort-results');
  assert.equal(await results.count(), 1, 'Full-cohort results in the main article');
  for (const id of Object.keys(sourceFiles)) {
    const figure = results.locator(`figure#${id}`);
    const graphic = figure.locator('svg');
    assert.equal(await graphic.count(), 1, `${id} has a static chart`);
    assert.equal(await graphic.isVisible(), true, id);
    await checkUnobscured(graphic);
    const namedGraphic = figure.getByRole('img', { name: /\S/ }).or(figure.getByRole('group', { name: /\S/ }));
    assert.equal(await graphic.and(namedGraphic).count(), 1, `${id} has an accessible name`);
    assert.match(await figure.locator('figcaption').innerText(), /\S/, `${id} caption`);
    const clipped = await graphic.evaluate(svg => {
      const bounds = svg.getBoundingClientRect();
      return [...svg.querySelectorAll('text')].filter(label => {
        const box = label.getBoundingClientRect();
        return box.width && (box.left < bounds.left - 1 || box.right > bounds.right + 1
          || box.top < bounds.top - 1 || box.bottom > bounds.bottom + 1);
      }).map(label => label.textContent);
    });
    assert.deepEqual(clipped, [], `${id} clipped chart labels`);
    for (const suffix of ['svg', 'csv']) {
      const link = figure.locator(`a[href$=".${suffix}"]`);
      assert.equal(await link.count(), 1, `${id} ${suffix} download link`);
      assert.equal(await link.isVisible(), true, `${id} ${suffix} visible`);
      assert.match(await link.getAttribute('href'), /(?:^|\/)paper-results\//);
    }
  }
  const overflow = await results.evaluate(el =>
    [...el.querySelectorAll('figure, svg, figcaption, table, a, p')].filter(node => {
      if (!node.getClientRects().length) return false;
      const bounds = node.getBoundingClientRect();
      return bounds.left < -1 || bounds.right > document.documentElement.clientWidth + 1;
    }).map(node => node.id || node.textContent.slice(0, 60)));
  assert.deepEqual(overflow, [], 'Results fit the viewport');
  assert.equal(await results.locator('#spatial-frame-figure .spatial-bar').count(), 3);
  await checkUnobscured(results.locator('#spatial-frame-figure .spatial-directions'));
}

async function checkDownloads(page) {
  for (const [id, [stem, count]] of Object.entries(sourceFiles)) {
    const figure = page.locator(`figure#${id}`);
    for (const suffix of ['svg', 'csv']) {
      const link = figure.locator(`a[href$=".${suffix}"]`);
      const url = new URL(await link.getAttribute('href'), base);
      assert.equal(url.origin, base.origin);
      const filename = `full_cohort_${stem}.${suffix}`;
      assert.equal(path.posix.basename(url.pathname), filename);
      const response = await page.request.get(url.href);
      assert.equal(response.status(), 200, url.pathname);
      const bytes = await response.body();
      const [download] = await Promise.all([page.waitForEvent('download'), link.click()]);
      assert.deepEqual(await fs.readFile(await download.path()), bytes, `${id} downloaded ${suffix}`);
      const shipped = bytes.toString('utf8').replaceAll('\r\n', '\n');
      const source = await fs.readFile(path.join(__dirname, 'paper_results', filename), 'utf8');
      assert.equal(shipped, source.replaceAll('\r\n', '\n'), `${filename} matches the checked source`);
      if (suffix === 'svg') {
        const parity = await figure.locator('svg').evaluate((inline, file) => {
          const parsed = new DOMParser().parseFromString(file, 'image/svg+xml');
          const marks = svg => [...svg.querySelectorAll('path,line,rect,circle,polyline,polygon,ellipse,text,use')]
            .map(mark => [mark.localName, mark.textContent.trim(), ...['d', 'points', 'cx', 'cy', 'r',
              'x', 'y', 'x1', 'x2', 'y1', 'y2', 'height', 'width', 'transform'].map(key => mark.getAttribute(key))]);
          const displayed = marks(inline);
          return displayed.length > 0 && JSON.stringify(displayed) === JSON.stringify(marks(parsed));
        }, bytes.toString('utf8'));
        assert(parity, `${id} downloadable SVG and visible figure have identical data marks and labels`);
      } else {
        const rows = csvParse(shipped);
        assert.equal(rows.length, count, `${id} complete export`);
        assert(rows.every(row => +row.n === 42 && (row.unit === 'ms' ? +row.clusters === 41 : row.unit === 'nats per AT bin')));
        const displayed = await figure.locator('svg g[data-estimate]').evaluateAll(groups => groups.map(group => {
          const point = group.querySelector('circle, polygon');
          if (!group.querySelector('title')?.textContent.trim() || !point
              || group.querySelectorAll('line').length !== 3) throw Error('Missing datum, interval or label');
          const values = [group.dataset.estimate, group.dataset.ciLow, group.dataset.ciHigh].map(Number);
          const [estimate, low, high] = values;
          const interval = group.querySelector('line');
          const vertical = interval.x1.baseVal.value === interval.x2.baseVal.value;
          const start = vertical ? interval.y1.baseVal.value : interval.x1.baseVal.value;
          const end = vertical ? interval.y2.baseVal.value : interval.x2.baseVal.value;
          const bounds = point.getBBox();
          const center = vertical ? bounds.y + bounds.height / 2 : bounds.x + bounds.width / 2;
          const target = start + (estimate - low) / (high - low) * (end - start);
          if (!(low < estimate && estimate < high && (vertical ? end < start : end > start)
                && Math.abs(center - target) < 0.02)) throw Error('Point is misplaced on its interval');
          return values;
        }));
        const values = rows.map(row => [row.estimate, row.ci_low, row.ci_high].map(Number));
        assert.deepEqual(displayed.sort(), values.sort(), `${id} every displayed estimate and interval matches the CSV`);
      }
    }
  }
}

async function main() {
  const browser = await chromium.launch({ headless: true });
  try {
    for (const [width, height, scripts] of [[1280, 900, true], [320, 568, true], [320, 568, false]]) {
      const context = await browser.newContext({ viewport: { width, height }, javaScriptEnabled: scripts });
      try {
        const page = await context.newPage();
        await page.goto(base.href, { waitUntil: 'domcontentloaded' });
        await page.evaluate(() => document.fonts.ready);
        await checkCharts(page);
        if (width === 1280) await checkDownloads(page);
      } finally {
        await context.close();
      }
    }
    console.log('Verified full-cohort chart rendering, accessible labels, viewport fit and downloads.');
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
