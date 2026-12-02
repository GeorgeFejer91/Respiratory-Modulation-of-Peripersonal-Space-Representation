import unittest

import numpy as np
from scipy import stats

from common import EFFECT_WEIGHTS, contrast_bounds, paired_summary
from mixed import adjusted_cells, gaussian_log_likelihood
from responses import linked_cluster_rows


class ReplicationChecks(unittest.TestCase):
    def test_interaction_and_missing_latency_bounds(self):
        weight = EFFECT_WEIGHTS["Condition × Phase"]
        self.assertEqual(np.array([1., 3., 4., 10.]) @ weight, 4.)
        low = np.array([[.1, .2, .3, .4]])
        high = low + .05
        lower, upper = contrast_bounds(low, high, weight)
        corners = np.array(np.meshgrid(*zip(low[0], high[0]))).reshape(4, -1).T
        np.testing.assert_allclose([lower[0], upper[0]], [(corners @ weight).min(), (corners @ weight).max()])

    def test_paired_contrast_matches_scipy(self):
        x = np.arange(1., 9.)
        actual = paired_summary(x, np.random.default_rng(42))
        ref = stats.ttest_1samp(x, 0.)
        self.assertEqual(actual["n"], 8)
        np.testing.assert_allclose([actual["p"], actual["ci_low"], actual["ci_high"]],
                                   [ref.pvalue, *ref.confidence_interval()])

    def test_equal_record_mean_with_linked_cluster_uncertainty(self):
        import pandas as pd
        values = pd.DataFrame(np.tile(np.array([1., 5., 8., 10.])[:,None],(1,4)),index=list("ABCD"))
        clusters = pd.Series(["linked","linked","C","D"], index=values.index)
        grand = linked_cluster_rows(values, clusters, np.random.default_rng(42))[0]
        mean = (1.+5.+8.+10.)/4.
        se = np.sqrt((1.+5.-2*mean)**2+(8.-mean)**2+(10.-mean)**2)*np.sqrt(3/2)/4
        self.assertEqual(grand["n"],4)
        self.assertEqual(grand["clusters"],3)
        np.testing.assert_allclose([grand["mean"],grand["ci_low"]], [mean,mean-stats.t.ppf(.975,2)*se])

    def test_nonlinear_marginal_likelihood_matches_full_covariance(self):
        rng = np.random.default_rng(19)
        y = rng.normal(size=(2, 4, 5))
        q = rng.normal(size=(1, 4, 5))
        variances = rng.uniform(.1, 1., size=(2, 4, 5))
        shared = rng.uniform(.1, 1., size=(2, 4))
        time = rng.normal(size=(2, 4, 5))
        time_var = np.array([.03, .10])
        actual = gaussian_log_likelihood(y, q, variances, shared, time, time_var, .4, .7, .3, .5)
        for person in range(2):
            covariance = np.diag(variances[person].ravel())
            for cell in range(4):
                sl = slice(cell * 5, (cell + 1) * 5)
                covariance[sl, sl] += shared[person, cell] + .3**2 + .5**2 * np.outer(q[0, cell], q[0, cell])
            covariance += time_var[person] * np.outer(time[person].ravel(), time[person].ravel())
            expected = stats.multivariate_normal.logpdf(y[person].ravel(), (.4 + .7*q[0]).ravel(), covariance)
            np.testing.assert_allclose(actual[person, 0], expected, atol=1e-10)

    def test_adjusted_cells_recovers_common_time_and_uses_no_held_bin(self):
        import pandas as pd
        rows = []
        for cell in range(4):
            for family in ("AT", "Baseline"):
                for probe in range(5):
                    for j, noise in enumerate((1., -2., 1.)):
                        time = .05 * probe + .09 * j
                        rt = 5. + cell / 10 + 3. * time + noise
                        rt += (probe * .2) if family == "AT" else 0.
                        rows.append(dict(person="A", cell=cell, family=family, probe=probe, time=time, rt=rt))
        frame = pd.DataFrame(rows)
        result = adjusted_cells(frame, held=0)
        self.assertAlmostEqual(result["time_slopes"][0], 3.)
        altered = frame.copy()
        altered.loc[(altered.family == "AT") & (altered.probe == 0), "rt"] += 1000
        after = adjusted_cells(altered, held=0)
        for name in ("time_slopes", "variance", "shared", "time_variance"):
            np.testing.assert_allclose(result[name], after[name])


if __name__ == "__main__":
    unittest.main()
