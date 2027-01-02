"""Table-only checks for the experimental proposal functions."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from experiments.check_designs import ATTRIBUTE_NAMES, CONFIG_NAMES, METRICS
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import MinMaxScaler

from tradespace import HyperbolicTradeSpace, LogAffinePreconditioner
from tradespace._proposals import rank_candidates, verify_proposal


class Chart:
    offset = 0

    def transform(self, x):
        return x + self.offset


def distance(p, t):
    return np.linalg.norm(p - t, axis=1)


def test_policy_and_frozen_prediction():
    chart = Chart()
    p = np.array([[2.0, 1], [1, 1], [1, 1]])
    args = chart, ["a", "b", "c"], p, [2, 1]
    rows = rank_candidates(*args, policy=distance)
    assert [r.key for r in rows] == ["a", "b", "c"]
    assert [r.key for r in rank_candidates(*args, policy=lambda x, t: x[:, 0])] == ["b", "c", "a"]
    chart.offset = 50
    p[:] = 0
    kwargs = dict(reference=[[1, 1]], directions=[1, -1], band=0)
    result = verify_proposal(rows[1], "b", [2, 1], feasible=True, **kwargs)
    assert result["target_reached"] and not result["confirmed"] and result["extends_frontier"]
    for feasible in [True, False]:
        result = verify_proposal(rows[1], "b", [1, 1], feasible=feasible, **kwargs)
        assert result["within_band"] and not result["target_reached"]
        assert result["confirmed"] is feasible
        assert not result["extends_frontier"]
    failed = verify_proposal(rows[0], "a", None, feasible=None, **kwargs)
    assert failed["feasible"] is None and failed["confirmed"] is None
    with pytest.raises(ValueError, match="key mismatch"):
        verify_proposal(rows[0], "b", [1, 1], feasible=True, **kwargs)


def test_invalid_table():
    with pytest.raises(ValueError, match="distinct"):
        rank_candidates(Chart(), [1, 1], [[1, 1], [2, 1]], [0, 0], policy=distance)
    for score in [[np.nan], [1, 2]]:
        with pytest.raises(ValueError, match="finite"):
            rank_candidates(Chart(), [1], [[1, 1]], [0, 0], policy=lambda x, t, s=score: s)


@pytest.mark.parametrize("key", [float("nan"), ("A", np.nan), None, pd.NA])
def test_ranking_rejects_missing_evaluation_keys(key):
    with pytest.raises(ValueError, match="key"):
        rank_candidates(Chart(), [key], [[1, 1]], [0, 0], policy=distance)


def test_cubesat_v2():
    data = Path(__file__).resolve().parents[1] / "examples/adcs/data/v2"
    primary = pd.read_csv(data / "adcs_designs_cubesat_gains.csv")
    flags = ["settled", "momentum_ok", "power_ok", "dod_ok"]
    ok = primary[flags].all(axis=1) & (primary[list(ATTRIBUTE_NAMES)] > 0).all(axis=1)
    reference = primary.loc[ok, list(METRICS)].to_numpy()
    predictions = pd.read_csv(data / "check_predictions_cubesat.csv").set_index("design_id")
    assert (predictions.n_train == len(reference)).all()
    (tau,) = predictions.tau.unique()
    chart = make_pipeline(
        LogAffinePreconditioner(orientation=-1, scaler="standard"),
        HyperbolicTradeSpace(temperature=tau),
    ).fit(reference)
    cols = ["pred_z1", "pred_z2", "pred_z3", "pred_log_v"]
    unique = predictions.drop_duplicates(list(CONFIG_NAMES))
    keys = list(unique[list(CONFIG_NAMES)].itertuples(index=False, name=None))
    assert len(keys) == 2
    proposals = {}
    for i, row in predictions.iterrows():
        target = [row.target_z1, row.target_z2, row.target_z3, 0]
        proposals[i] = rank_candidates(
            chart,
            keys,
            unique[cols].values,
            target,
            policy=lambda p, t: np.linalg.norm((p - t) * [1, 1, 1, 2], axis=1),
            limit=1,
        )[0]
        assert proposals[i].score == pytest.approx(row.distance_to_target)
        assert proposals[i].key == tuple(row[list(CONFIG_NAMES)])
    checks = pd.read_csv(data / "check_designs_cubesat.csv").set_index("design_id")
    for i, proposal in proposals.items():
        row = checks.loc[i]
        result = verify_proposal(
            proposal,
            tuple(row[list(CONFIG_NAMES)]),
            row[list(METRICS)],
            feasible=row[flags].all(),
            reference=reference,
            directions=[-1] * 4,
            band=predictions.loc[i, "band"],
        )
        assert not row.dod_ok and not result["feasible"] and not result["extends_frontier"]
        assert result["within_band"] and not result["confirmed"]
        assert not result["target_reached"]
        assert result["target_position_error"] > predictions.loc[i, "band"]


def test_limit_preserves_ties_and_protects_inputs():
    keys = [("a", 3), ("b", 3), ("c", 3)]
    points = np.array([[3.0, 3.0], [1.0, 1.0], [1.0, 1.0]])
    target = np.array([0.0, 0.0])

    def scratch(p, t):
        scores = distance(p, t)
        p[:] = t[:] = 100
        return scores

    for limit in (1, 2, 10):
        batch = rank_candidates(Chart(), keys, points, target, policy=scratch, limit=limit)
        assert [r.key for r in batch] == [keys[1], keys[2], keys[0]][:limit]
        assert batch[0].prediction == (1.0, 1.0) and batch[0].target == (0.0, 0.0)
    assert points.max() == 3 and target.max() == 0
    for limit in [0, -1, False, 1.5]:
        with pytest.raises(ValueError, match="limit"):
            rank_candidates(Chart(), keys, points, target, policy=distance, limit=limit)


@pytest.mark.parametrize("copy", [True, False])
def test_frontier_uses_original_measurements_after_scaling(copy):
    chart = make_pipeline(
        MinMaxScaler(feature_range=(1, 6), copy=copy),
        HyperbolicTradeSpace(temperature=20),
    ).fit([[10, 60], [20, 30], [30, 20], [60, 10]])
    prediction = chart.transform([[20, 30]])
    (proposal,) = rank_candidates(chart, ["A"], prediction, prediction[0], policy=distance)
    for prior, extends in [([10, 20], True), ([20, 30], False), ([30, 30], False)]:
        measured = np.array([20.0, 30.0])
        reference = np.array([prior], dtype=float)
        result = verify_proposal(
            proposal,
            "A",
            measured,
            feasible=True,
            reference=reference,
            directions=[1, 1],
            band=1e-9,
        )
        assert result["confirmed"] and result["target_reached"]
        assert result["extends_frontier"] is extends
        np.testing.assert_array_equal(measured, [20, 30])
        np.testing.assert_array_equal(reference, [prior])


def test_first_point_dominance_and_inclusive_band():
    key = ("design", "weather", 42)
    (proposal,) = rank_candidates(Chart(), [key], [[1, 1, 1]], [4, 5, 7], policy=distance)
    args = dict(feasible=True, directions=[1, -1, 1], band=5)

    def check(prior):
        return verify_proposal(proposal, key, [4, 5, 6], reference=prior, **args)

    first = check([])
    assert first["position_error"] == first["level_error"] == 5
    assert first["confirmed"] and first["target_reached"] and first["extends_frontier"]
    infeasible = verify_proposal(
        proposal, key, [4, 5, 6], feasible=False, reference=[], directions=[1, -1, 1], band=5
    )
    assert infeasible["within_band"] and infeasible["target_reached"]
    assert not infeasible["confirmed"] and not infeasible["extends_frontier"]
    assert not check([[4, 4, 6]])["extends_frontier"]
    assert not check([[4, 5, 6]])["extends_frontier"]
    assert check([[4, 4, 5], [3, 5, 7]])["extends_frontier"]
    failed = verify_proposal(
        proposal, key, None, feasible=None, directions=[1, -1, 1], band=5, reference=[]
    )
    assert set(failed) == set(first)
    assert failed["status"] == "failed"
    assert all(v is None for k, v in failed.items() if k != "status")
    with pytest.raises(ValueError, match="key mismatch"):
        verify_proposal(proposal, (*key[:2], 43), [4, 5, 6], reference=[], **args)


@pytest.mark.parametrize(
    "change",
    [
        {"measured": [1, np.nan]},
        {"measured": None},
        {"feasible": None},
        {"feasible": "False"},
        {"band": -1},
        {"band": np.inf},
        {"band": [1]},
        {"directions": [1, 0]},
        {"reference": [[1, np.inf]]},
        {"reference": [[1]]},
    ],
)
def test_bad_evidence(change):
    (proposal,) = rank_candidates(Chart(), ["a"], [[1, 1]], [0, 0], policy=distance)
    args = dict(measured=[1, 1], feasible=True, directions=[-1, 1], band=0.1, reference=[])
    with pytest.raises(ValueError):
        verify_proposal(proposal, "a", **(args | change))


def test_best_of_large_pool_matches_direct_search():
    rng = np.random.default_rng(731)
    points = rng.normal(size=(100_000, 4))
    target = np.array([0.5, -1.0, 0.7, 0.0])
    (winner,) = rank_candidates(
        Chart(), range(len(points)), points, target, policy=distance, limit=1
    )
    squared = ((points - target) ** 2).sum(axis=1)
    assert winner.key == np.argmin(squared)
    assert winner.score == pytest.approx(np.sqrt(squared.min()))


def test_rejects_wrong_chart_dimension():
    chart = Chart()
    chart.n_features_in_ = 3
    with pytest.raises(ValueError, match="dimension"):
        rank_candidates(chart, ["a"], [[1, 2]], [0, 0], policy=distance)


def test_readme_replay():
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    example = readme.split("## Experimental candidate ranking\n", 1)[1].split("```python\n", 1)[1]
    namespace = {}
    exec(compile(example.split("```", 1)[0], "README.md", "exec"), namespace)
    assert namespace["best"].key == "A"
    result = namespace["result"]
    assert result["confirmed"] and result["target_reached"] and result["extends_frontier"]
