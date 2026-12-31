"""Keep the CubeSat reader's choices, numerical table and decision reproducible."""

from pathlib import Path
from shutil import copyfile

import numpy as np
import pandas as pd
import pytest
from replay_proposals import CONFIG_NAMES, DATA, FLAGS, rank, replay


def test_shortlist():
    p = pd.read_csv(DATA / "check_predictions_cubesat.csv").set_index("design_id")
    assert p.index.tolist() == [1004, 1005, 1006]
    assert len(p.drop_duplicates(list(CONFIG_NAMES))) == 2
    assert rank(p).fleet_size.tolist() == [13, 27, 13]
    assert rank(p, level_weight=10).fleet_size.tolist() == [13, 13, 13]
    np.testing.assert_allclose(p.band, 0.0935, atol=0.00005)


def test_decision_table():
    report = replay()
    assert report.in_band.all() and not report.at_target.any() and not report.feasible.any()
    checks = (
        pd.read_csv(DATA / "check_designs_cubesat.csv").set_index("design_id").loc[report.index]
    )
    assert checks[FLAGS[:-1]].all().all()
    assert not checks.dod_ok.any() and (checks.dod_eclipse > 0.3).all()
    guide = (Path(__file__).parents[1] / "docs/engineering/cubesat.md").read_text(encoding="utf-8")
    for i, row in report.iterrows():
        assert (
            f"**{i}** scored {row.position_error:.4f} on position and {row.level_error:.4f} "
            f"on level. The target miss was {row.target_error:.4f}. "
            f"Discharge reached {row.dod_eclipse:.2%}."
        ) in guide


@pytest.mark.parametrize("field, difference", [("fleet_size", 1), ("battery_wh", 0.0001)])
def test_joins_by_id_and_checks_configuration(tmp_path, field, difference):
    for source in DATA.glob("*.csv"):
        copyfile(source, tmp_path / source.name)
    path = tmp_path / "check_designs_cubesat.csv"
    checks = pd.read_csv(path).iloc[::-1]
    checks.to_csv(path, index=False)
    pd.testing.assert_frame_equal(replay(tmp_path), replay())
    checks.loc[checks.design_id == 1004, field] += difference
    checks.to_csv(path, index=False)
    with pytest.raises(AssertionError, match=field):
        replay(tmp_path)


def test_missing_flag_prevents_a_verdict(tmp_path):
    for source in DATA.glob("*.csv"):
        copyfile(source, tmp_path / source.name)
    path = tmp_path / "check_designs_cubesat.csv"
    rows = pd.read_csv(path)
    rows["dod_ok"] = rows.dod_ok.astype("boolean")
    rows.loc[rows.design_id == 1004, "dod_ok"] = pd.NA
    rows.to_csv(path, index=False)
    with pytest.raises(ValueError, match="feasibility flag"):
        replay(tmp_path)
