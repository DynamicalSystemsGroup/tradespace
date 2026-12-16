"""Cross-check the engineering guides against simulations and measured rows."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from battery_check import MODEL, compare
from case import CUBESAT
from replay_proposals import DATA, FLAGS

from tradespace import HyperbolicTradeSpace, LogAffinePreconditioner, trade_off_report

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.slow
def test_battery_decision():
    original = MODEL.read_text(encoding="utf-8")
    rows = compare().set_index(["slew_deg", "design_id"])
    assert MODEL.read_text(encoding="utf-8") == original
    old = rows.xs(1004, level="design_id")
    new = rows.xs(2004, level="design_id")
    assert old.index.tolist() == new.index.tolist() == [30, 45]
    stored = pd.read_csv(DATA / "check_designs_cubesat.csv").set_index("design_id")
    assert old.loc[30, "dod_eclipse"] == pytest.approx(stored.loc[1004, "dod_eclipse"], rel=1e-3)
    assert old[FLAGS[:-1]].all().all() and not old.dod_ok.any()
    assert new[FLAGS].all().all() and new.feasible.all()
    assert (new.battery_wh == 32).all()
    np.testing.assert_allclose(new.total_mass_kg - old.total_mass_kg, 0.072, atol=0.001)
    np.testing.assert_allclose(new.dod_eclipse, 0.2701, atol=0.00005)
    np.testing.assert_allclose(new.settling_time_s, [43, 63], atol=0.5)
    limit, _ = CUBESAT.requirements["control_effort"]
    assert f"controlEffortLimit : AngularMomentumValue = {limit}" in original
    assert (rows.control_effort > limit).all() and not rows.effort_ok.any()
    np.testing.assert_allclose(new.control_effort, [0.084, 0.126], atol=0.0005)


def test_yield_interpretation():
    raw = pd.read_csv(ROOT / "examples/wheat/derived/grain_straw.csv")[["grain", "straw"]]
    pre = LogAffinePreconditioner(orientation=1, scaler="standard")
    metrics = pre.fit_transform(raw.to_numpy())
    hard = HyperbolicTradeSpace(temperature=100).fit(metrics)
    assert (abs(hard.score_samples(metrics)) < 0.01).sum() == 5
    with pytest.raises(ValueError, match="min_near_frontier"):
        trade_off_report(hard, metrics)
    fit = HyperbolicTradeSpace(temperature=20).fit(metrics)
    report = trade_off_report(fit, metrics)
    assert report.elasticities[1, 0] == pytest.approx(-0.78, abs=0.005)
    # Derive the physical slope from the raw log standard deviations.
    a, b = fit.exponents_[0] / np.log(raw.to_numpy()).std(axis=0)
    assert 100 * (1.01 ** (-a / b) - 1) == pytest.approx(-0.968, abs=0.0005)
