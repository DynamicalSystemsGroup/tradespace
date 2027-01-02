"""Re-evaluate proposal 1004 and a larger battery under two SysML slew scenarios."""

from pathlib import Path

import pandas as pd
from case import requirement_mask
from experiments.check_designs import Checks
from experiments.cubesat_oracle import CubesatOracle
from experiments.definitions import EXPERIMENTS

MODEL = Path(__file__).parent / "model_v2/cubesat.sysml"


def evaluate_pair(model_text):
    """Hold the scenario fixed while changing one design variable."""
    experiment = EXPERIMENTS["v2-check-designs"]
    rows = Checks(experiment).draw(experiment.count, experiment.seed)
    original = rows.loc[rows.design_id == 1004]
    larger = original.assign(design_id=2004, name="battery_32", role="candidate", battery_wh=32.0)
    oracle = CubesatOracle(model_text, "nominalSlew", "aggressive", workers=1)
    measured = oracle.evaluate(pd.concat([original, larger], ignore_index=True))
    measured["feasible"] = measured[list(oracle.flag_names)].all(axis=1)
    measured["effort_ok"] = requirement_mask(measured, only="control_effort")
    return measured


def compare():
    """Run the original model and a temporary variant without writing to the ledger."""
    text = MODEL.read_text(encoding="utf-8")
    angle = "slewAngle : PlaneAngleValue = 30.0"
    if text.count(angle) != 1:
        raise ValueError("expected one nominal 30 degree slew")
    edited = text.replace(angle, "slewAngle : PlaneAngleValue = 45.0")
    return pd.concat([evaluate_pair(text), evaluate_pair(edited)], ignore_index=True)


if __name__ == "__main__":
    columns = [
        "slew_deg",
        "design_id",
        "battery_wh",
        "dod_eclipse",
        "total_mass_kg",
        "settling_time_s",
        "control_effort",
        "feasible",
        "effort_ok",
    ]
    print(compare()[columns].round(5).to_string(index=False))
