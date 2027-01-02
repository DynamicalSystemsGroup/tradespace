"""Replay the v2 CubeSat shortlist offline with the original chart and measurements."""

from pathlib import Path

import numpy as np
import pandas as pd
from experiments.check_designs import ATTRIBUTE_NAMES, CONFIG_NAMES, METRICS
from sklearn.pipeline import make_pipeline

from tradespace import HyperbolicTradeSpace, LogAffinePreconditioner

DATA = Path(__file__).resolve().parent / "data/v2"
FLAGS = ["settled", "momentum_ok", "power_ok", "dod_ok"]
PREDICTED = ["pred_z1", "pred_z2", "pred_z3", "pred_log_v"]
TARGET = ["target_z1", "target_z2", "target_z3"]


def rank(predictions, level_weight=2.0):
    """Return one row per target, including the chosen configuration and distance."""
    pool = predictions.drop_duplicates(list(CONFIG_NAMES))
    points = pool[PREDICTED].to_numpy()
    targets = np.column_stack((predictions[TARGET], np.zeros(len(predictions))))
    delta = targets[:, None, :] - points[None, :, :]
    delta[:, :, -1] *= level_weight
    distances = np.linalg.norm(delta, axis=2)
    best = distances.argmin(axis=1)
    result = pool.iloc[best][[*CONFIG_NAMES, *PREDICTED]].copy()
    result.index = predictions.index
    result["distance"] = distances.min(axis=1)
    return result


def _feasible(rows):
    if not rows[FLAGS].isin([True, False]).all().all():
        raise ValueError("missing or invalid feasibility flag")
    return rows[FLAGS].all(axis=1)


def replay(data=DATA):
    """Compare the stored choices with the shortlist and check their recorded outcomes."""
    predictions = pd.read_csv(data / "check_predictions_cubesat.csv").set_index("design_id")
    if not predictions.index.is_unique:
        raise ValueError("duplicate prediction ID")
    chosen = rank(predictions)
    config = chosen[list(CONFIG_NAMES)]
    pd.testing.assert_frame_equal(config, predictions[list(CONFIG_NAMES)], check_exact=True)
    pd.testing.assert_frame_equal(chosen[PREDICTED], predictions[PREDICTED])
    np.testing.assert_allclose(chosen.distance, predictions.distance_to_target)

    primary = pd.read_csv(data / "adcs_designs_cubesat_gains.csv")
    keep = _feasible(primary) & (primary[list(ATTRIBUTE_NAMES)] > 0).all(axis=1)
    training = primary.loc[keep, list(METRICS)]
    np.testing.assert_array_equal(predictions.n_train.to_numpy(), len(training))
    (tau,) = predictions.tau.unique()
    np.testing.assert_allclose(predictions.band, 1 / tau)
    chart = make_pipeline(
        LogAffinePreconditioner(orientation=-1, scaler="standard"),
        HyperbolicTradeSpace(temperature=tau),
    ).fit(training.to_numpy())

    checks = pd.read_csv(data / "check_designs_cubesat.csv").set_index("design_id")
    if not checks.index.is_unique:
        raise ValueError("duplicate measurement ID")
    measured = checks.loc[chosen.index]
    pd.testing.assert_frame_equal(config, measured[list(CONFIG_NAMES)], check_exact=True)
    actual = chart.transform(measured[list(METRICS)].to_numpy())
    error = actual - chosen[PREDICTED].to_numpy()
    out = chosen[["distance"]].copy()
    out["position_error"] = np.linalg.norm(error[:, :-1], axis=1)
    out["level_error"] = abs(error[:, -1])
    out["target_error"] = np.linalg.norm(actual[:, :-1] - predictions[TARGET].to_numpy(), axis=1)
    out["in_band"] = (out.position_error <= predictions.band) & (
        out.level_error <= predictions.band
    )
    out["at_target"] = (out.target_error <= predictions.band) & (
        abs(actual[:, -1]) <= predictions.band
    )
    out["dod_eclipse"] = measured.dod_eclipse
    out["feasible"] = _feasible(measured)
    return out


if __name__ == "__main__":
    print(replay().round(4).to_string())
