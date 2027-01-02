"""Experimental ranking and verification for a fixed batch of chart predictions."""

from collections.abc import Hashable
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Protocol

import numpy as np


class _Chart(Protocol):
    def transform(self, X: np.ndarray) -> np.ndarray: ...


@dataclass(frozen=True, slots=True)
class Proposal:
    """One prediction in the chart used at selection time. Keys include the evaluation context."""

    key: Hashable
    prediction: tuple[float, ...]
    target: tuple[float, ...]
    score: float
    _chart: _Chart = field(repr=False, compare=False)


def _finite(values, shape):
    a = np.asarray(values, dtype=float)
    if a.shape != shape or not np.isfinite(a).all():
        raise ValueError(f"expected finite values of shape {shape}")
    return a


def _valid_key(key):
    # A tuple can compare equal to itself even when a component is NaN.
    if isinstance(key, tuple):
        return all(_valid_key(part) for part in key)
    if key is None or not isinstance(key, Hashable):
        return False
    matches = key == key
    return isinstance(matches, (bool, np.bool_)) and matches


def rank_candidates(chart, keys, predictions, target, *, policy, limit=None):
    """Rank by increasing policy score, breaking ties in input order.

    Supply a fitted chart and predictions in its [Z, log V] coordinates. Include
    the fitted conditioning step in the chart when working with raw attributes.
    The policy receives the prediction matrix and one target vector. Its score has no
    effect on verification. Use distinct hashable keys with no missing values.
    Include scenario and replicate in keys for stochastic runs.
    Use limit=1 to select the best score without constructing other proposal objects.
    A batch shares one snapshot of the fitted transform. No observations enter the policy.
    """
    keys = tuple(keys)
    if not all(_valid_key(key) for key in keys):
        raise ValueError("candidate keys must be hashable and contain no missing values")
    if not keys or len(set(keys)) != len(keys):
        raise ValueError("expected distinct, nonempty candidate keys")
    if limit is not None and (
        isinstance(limit, bool) or not isinstance(limit, (int, np.integer)) or limit < 1
    ):
        raise ValueError("limit must be a positive integer")
    target = tuple(target)
    if len(target) < 2:
        raise ValueError("expected at least one position and a level")
    t = _finite(target, (len(target),))
    if getattr(chart, "n_features_in_", len(t)) != len(t):
        raise ValueError("target dimension differs from the fitted chart")
    p = _finite(predictions, (len(keys), len(t)))
    frozen = deepcopy(chart)
    scores = _finite(policy(p.copy(), t.copy()), (len(keys),))
    order = [np.argmin(scores)] if limit == 1 else np.argsort(scores, kind="stable")[:limit]
    goal = tuple(t.tolist())
    return [Proposal(keys[i], tuple(p[i].tolist()), goal, float(scores[i]), frozen) for i in order]


def verify_proposal(proposal, key, measured, *, feasible, reference, directions, band):
    """Check a measurement against its prediction, target and prior feasible rows.

    Use the chart's input units and column order for measured and reference.
    For a pipeline that conditions raw attributes, supply those attributes to both.
    For a chart fitted directly on metrics, supply metrics to both. Directions
    refer to these inputs, +1 for maximize and -1 for minimize. A duplicate
    objective vector adds no new point.
    A prediction is confirmed only if it is within band and the design is feasible.
    Target attainment tests the requested coordinates independently. Both comparisons
    use the Euclidean position error and absolute level error, each inclusive of band.
    Pass None for both measurement and feasibility on execution failure.
    """
    if key != proposal.key:
        raise ValueError("evaluation key mismatch")
    if measured is None and feasible is None:
        return {
            "status": "failed",
            "feasible": None,
            "position_error": None,
            "level_error": None,
            "within_band": None,
            "confirmed": None,
            "target_position_error": None,
            "target_level_error": None,
            "target_reached": None,
            "extends_frontier": None,
        }
    if not isinstance(feasible, (bool, np.bool_)) or measured is None:
        raise ValueError("a measurement requires a feasibility verdict")
    if (
        not isinstance(band, (float, int, np.floating, np.integer))
        or isinstance(band, bool)
        or not np.isfinite(band)
        or band < 0
    ):
        raise ValueError("expected a finite nonnegative band")
    d = len(proposal.target)
    y = _finite(measured, (d,))
    prior = np.asarray(reference, dtype=float)
    if prior.shape == (0,):
        prior = np.empty((0, d))
    if prior.ndim != 2 or prior.shape[1] != d or not np.isfinite(prior).all():
        raise ValueError(f"reference requires finite rows with {d} columns")
    signs = _finite(directions, (d,))
    if not np.isin(signs, [-1, 1]).all():
        raise ValueError("directions must be +1 or -1")
    # A pipeline may transform in place. Dominance uses the original measurement.
    actual = _finite(proposal._chart.transform(y[None, :].copy()), (1, d))[0]

    def errors(point):
        delta = actual - point
        return float(np.linalg.norm(delta[:-1])), float(abs(delta[-1]))

    position, level = errors(proposal.prediction)
    target_position, target_level = errors(proposal.target)
    covered = np.any(np.all(prior * signs >= y * signs, axis=1))
    within_band = bool(max(position, level) <= band)
    return dict(
        status="measured",
        feasible=bool(feasible),
        position_error=position,
        level_error=level,
        within_band=within_band,
        confirmed=bool(feasible and within_band),
        target_position_error=target_position,
        target_level_error=target_level,
        target_reached=bool(max(target_position, target_level) <= band),
        extends_frontier=bool(feasible and not covered),
    )
