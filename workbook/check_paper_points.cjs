// Verify the publication figures against a locally served Pages build.
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { csvParse } = require('./overview_assets/vendor/d3/d3.min.js');

async function checkFigure(page, figure) {
  const svg = figure.locator('svg');
  const points = svg.locator('[data-point-detail]');
  const csvURL = await figure.locator('a[href$=".csv"]').evaluate(a => a.href);
  const response = await page.request.get(csvURL);
  assert.equal(response.status(), 200);
  const rows = csvParse(await response.text());
  const details = await points.evaluateAll(nodes => nodes.map(n => JSON.parse(n.dataset.pointDetail)));
  assert.equal(details.length, rows.length);
  assert.equal(await svg.getAttribute('role'), 'group');
  assert.equal(await svg.getByRole('button').count(), rows.length);
  assert.equal(await points.locator('[tabindex="0"]').count(), 0, 'No nested point focus stops');
  assert.equal(await svg.locator('[data-point-detail][tabindex="0"]').count(), 1);
  await page.waitForFunction(id => [...document.querySelectorAll('#' + id + ' svg text')]
    .every(label => label.dataset.textFit === 'fit'), await figure.getAttribute('id'));

  for (const row of rows) {
    const detail = details.find(item => item[`Estimate (${row.unit})`] === row.estimate);
    assert(detail, 'Every exact estimate is available for inspection');
    assert.equal(detail[`95% CI low (${row.unit})`], row.ci_low);
    assert.equal(detail[`95% CI high (${row.unit})`], row.ci_high);
    assert.equal(detail.Records, row.n);
    if (row.clusters) assert.equal(detail['Recording clusters'], row.clusters);
    if (row.distance_cm) {
      assert.equal(detail['Nominal distance (cm)'], row.distance_cm);
      assert.equal(detail.Condition, row.condition);
      assert.equal(detail['Scheduled hold'], row.hold);
    }
    if (row.p) assert.equal(detail.p, row.p);
    if (row.p_holm) assert.equal(detail['Holm-adjusted p'], row.p_holm);
  }
  const box = page.getByRole('dialog', { name: 'Exact point values' });
  const expectDetail = async i => {
    await box.waitFor({state:'visible'});
    assert.deepEqual(await box.locator('dd').allTextContents(), Object.values(details[i]));
  };
  await points.first().focus();
  await points.first().press('Enter');
  await expectDetail(0);
  await page.keyboard.press('ArrowRight');
  await expectDetail(1);
  await page.keyboard.press('End');
  await expectDetail(rows.length - 1);
  await box.getByRole('button', {name:'Next point'}).click();
  await expectDetail(0);
  await page.keyboard.press('Escape');
  assert.equal(await box.isVisible(), false);
  assert(await points.first().evaluate(p => document.activeElement === p));
  await points.last().locator('circle, polygon').tap();
  await expectDetail(rows.length - 1);
  await page.waitForFunction(() => {
    const node = document.querySelector('.point-inspector');
    const rect = node.getBoundingClientRect();
    return node.querySelector('[data-point-fit]') && rect.left >= 0 && rect.top >= 0
      && rect.right <= innerWidth + 1 && rect.bottom <= innerHeight + 1;
  });
  await box.getByRole('button', {name:'Previous point'}).tap();
  await expectDetail(rows.length - 2);
  await box.getByRole('button', {name:'Close', exact:true}).tap();
  assert.equal(await box.isVisible(), false);
}

(async () => {
  const browser = await chromium.launch({headless:true});
  try {
    const base = process.argv[2] || 'http://127.0.0.1:8795/';
    for (const width of [320, 1280]) {
      const page = await browser.newPage({viewport:{width, height:800}, hasTouch:true});
      await page.goto(base, {waitUntil:'domcontentloaded'});
      const ready = page.locator('#full-cohort-results .paper-figure[data-interactive="ready"]');
      await ready.nth(3).waitFor();
      assert.equal(await ready.count(), 4);
      for (const figure of await ready.all()) await checkFigure(page, figure);
      await page.close();
    }
    console.log('Verified 42 full-cohort chart marks, CSV precision, Pretext, keyboard, touch and persistent details.');
  } finally { await browser.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
