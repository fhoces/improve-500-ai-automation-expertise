"""Random-effects meta-analysis, REML estimate of the between-country variance (Viechtbauer 2005),
pooled estimate = precision-weighted mean with weights 1/(se^2 + tau^2), and I2 (Higgins and Thompson,
with the usual typical within-study variance). Written here with numpy and scipy."""
import numpy as np
from scipy import optimize, stats


def reml_tau2(y, v):
    y, v = np.asarray(y, float), np.asarray(v, float)

    def negll(tau2):
        w = 1.0 / (v + tau2)
        mu = np.sum(w * y) / np.sum(w)
        return 0.5 * (np.sum(np.log(v + tau2)) + np.log(np.sum(w)) + np.sum(w * (y - mu) ** 2))

    hi = max(10 * np.var(y), 1e-8)
    r = optimize.minimize_scalar(negll, bounds=(0.0, hi), method="bounded", options={"xatol": 1e-12})
    return max(r.x, 0.0) if negll(0.0) > r.fun else 0.0


def pool(y, se, level=0.95):
    y, se = np.asarray(y, float), np.asarray(se, float)
    v = se ** 2
    tau2 = reml_tau2(y, v)
    w = 1.0 / (v + tau2)
    mu = np.sum(w * y) / np.sum(w)
    se_mu = np.sqrt(1.0 / np.sum(w))
    z = stats.norm.ppf(0.5 + level / 2)
    wf = 1.0 / v
    k = len(y)
    q = np.sum(wf * (y - np.sum(wf * y) / np.sum(wf)) ** 2)
    s2 = (k - 1) * np.sum(wf) / (np.sum(wf) ** 2 - np.sum(wf ** 2))
    i2 = tau2 / (tau2 + s2)
    return {"estimate": mu, "se": se_mu, "lower": mu - z * se_mu, "upper": mu + z * se_mu,
            "tau2": tau2, "I2": i2, "Q": q, "k": k}
