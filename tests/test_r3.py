import numpy as np
import pandas as pd
import pytest

from r3 import data, learners, metrics


def frame():
    return pd.DataFrame({"treatment": ["cash", "cash", "card", "card"],
                         "cash_sign_30d": [1, 0, 1, 0], "card_sign_30d": [0, 0, 0, 1]})


def test_same_outcome_in_both_arms():
    df = frame()
    y, t = data.outcome_and_treatment(df, "cash")
    assert y.tolist() == [1, 0, 1, 0] and t.tolist() == [1, 1, 0, 0]
    # Cash loan được ký như nhau ở hai nhóm => uplift phải bằng 0.
    assert metrics.ate(y, t)[0] == 0
    y, t = data.outcome_and_treatment(df, "card")
    assert y.tolist() == [0, 0, 0, 1] and t.tolist() == [0, 0, 1, 1]


def test_missing_outcome_rejected():
    df = frame().assign(cash_sign_30d=np.nan)
    with pytest.raises(ValueError):
        data.outcome_and_treatment(df, "cash")


def test_qini_by_hand():
    y, t = [1, 0, 0, 1], [1, 0, 1, 0]
    frac, gain = metrics.qini_curve(y, t, [4, 3, 2, 1])
    assert gain.tolist() == [0, 0.5, 0.5, 0.5, 0]
    assert metrics.qini_coefficient(y, t, [4, 3, 2, 1]) == pytest.approx(0.375)


def test_qini_endpoint_ties_and_sign():
    rng = np.random.default_rng(0)
    n = 40000
    x, t = rng.random(n), rng.integers(0, 2, n)
    y = (rng.random(n) < 0.1 + 0.2 * x * t).astype(float)
    assert metrics.qini_curve(y, t, x)[1][-1] == pytest.approx(metrics.ate(y, t)[0])
    assert metrics.qini_coefficient(y, t, np.ones(n)) == pytest.approx(0)
    assert metrics.qini_coefficient(y, t, x) > 0.01 > -0.01 > metrics.qini_coefficient(y, t, -x)


def test_bootstrap_centres_on_estimate():
    rng = np.random.default_rng(1)
    x, t = rng.random(5000), rng.integers(0, 2, 5000)
    y = (rng.random(5000) < 0.1 + 0.3 * x * t).astype(float)
    b = metrics.bootstrap_qini(y, t, {"m": x}, n_boot=100)["m"]
    assert abs(b.mean() - metrics.qini_coefficient(y, t, x)) < b.std()


def test_aipw_removes_confounding():
    rng = np.random.default_rng(2)
    z = rng.integers(0, 2, 200000)
    e = np.where(z == 1, 0.7, 0.3)
    t = (rng.random(z.size) < e).astype(int)
    mu0 = 0.05 + 0.1 * z
    y = (rng.random(z.size) < mu0 + 0.02 * t).astype(float)
    assert metrics.ate(y, t)[0] > 0.04
    assert learners.aipw(y, t, mu0, mu0 + 0.02, e).mean() == pytest.approx(0.02, abs=0.005)


def test_adjusted_qini_matches_curve_area():
    rng = np.random.default_rng(3)
    phi, score = rng.normal(size=3000), rng.integers(0, 50, 3000)
    order = np.argsort(-score, kind="stable")
    ends = metrics._tie_ends(score[order])
    frac = np.r_[0, (ends + 1) / 3000]
    gain = np.r_[0, np.cumsum(phi[order])[ends] / 3000]
    assert metrics.qini_adjusted(phi, score)[0] == pytest.approx(metrics._area(frac, gain))
