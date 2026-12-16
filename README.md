# tradespace

For analysts with a table of evaluated designs, to learn which metrics trade. See the
[docs](https://dynamicalsystemsgroup.github.io/tradespace/docs/),
[the paper](https://dynamicalsystemsgroup.github.io/tradespace/paper/) and `examples/adcs/` for a
case study.

```bash
git clone https://github.com/DynamicalSystemsGroup/tradespace
cd tradespace && uv sync
# package only: uv sync --no-default-groups; uv run --no-default-groups
```

```python
from tradespace import (
    HyperbolicTradeSpace,
    LogAffinePreconditioner,
    make_frontier_data,
    trade_off_report,
)

A, _ = make_frontier_data(300, 3, random_state=0)
A[:, 1] = 10 / A[:, 1]  # pretend column 1: smaller is better
M = LogAffinePreconditioner(orientation=[1, -1, 1]).fit_transform(A)
ts = HyperbolicTradeSpace(temperature=20.0).fit(M)  # real table: `select_temperature`
print(trade_off_report(ts, M).exponents.round(2))
```

## Layout

- `src/tradespace/`: the Python package (fit a frontier, read its trade-offs).
- `docs/`: the user guide and API reference, built into the docs site.
- `paper/`: the paper as two notebooks and what rebuilds them; `site/` is the root page that links the docs and the paper.
- `examples/adcs/`: the cubesat attitude-control case study the paper uses: model, data, experiments, system model.
- `derivation/`: the proofs of the method's results as SymPy scripts, one per lemma.
- `tests/`: the test suite; `scripts/`: build and check tools.
- `claims_register.toml`: each claim the paper and docs make and what backs it.
- `glossary.yaml`: the terms, one name per object; `history.yaml`: the record behind the history and acknowledgements page.
- `CHANGELOG.md`: what changed, by work package.
- `work-packages/`: the build's record; not needed to use the method.
- `GOVERNANCE.md`: the release rules, the file that declares their settings (`.github/governance.toml`) and the check that runs first in CI.
- `CLAUDE.md`: conventions for contributors working with Claude Code.
- `mkdocs.yml`, `Dockerfile`, `pyproject.toml`, `uv.lock`, `.python-version`: build and environment files.
- `LICENSE`, `.github/` (CI workflows) and the dot-files `.gitattributes`, `.gitignore`, `.dockerignore`: license and repository settings.

## Experimental candidate ranking

[Ranking and verification](src/tradespace/_proposals.py) take an existing fitted chart and a
policy supplied by the analyst. The [CubeSat replay](tests/test_proposals.py) ranks the two
recorded configurations for three targets and checks the measurements against the frozen chart.
Run `uv run pytest -q tests/test_proposals.py` to reproduce it. The module is private.

For a fitted chart that maps raw measurements to coordinates, supply one prediction per
evaluation key. Here the policy minimizes distance to a target, doubling the weight on
the last coordinate (log V). Use the same attribute order for measurements, directions
and prior feasible observations.

```python
import numpy as np
from sklearn.linear_model import LinearRegression
from tradespace import HyperbolicTradeSpace, TradeSpaceRegressor
from tradespace._proposals import rank_candidates, verify_proposal


def distance(points, target):
    delta = points - target
    delta[:, -1] *= 2
    return np.linalg.norm(delta, axis=1)


# Two positive metrics, both larger-is-better. No conditioning needed here.
prior_feasible = np.array([[1, 6], [2, 3], [3, 2], [6, 1]])
reg = TradeSpaceRegressor(LinearRegression(), HyperbolicTradeSpace(temperature=20))
reg.fit([[0], [1], [2], [3]], prior_feasible)
keys, target = ["A", "B"], [0, 0]
z, level = reg.predict_coordinates([[1.5], [2.5]])
(best,) = rank_candidates(
    reg.trade_space_,
    keys,
    np.column_stack((z, level)),
    target,
    policy=distance,
    limit=1,
)
# Reveal only the selected observation in this synthetic replay.
observed_key, measured = {"A": ("A", [2.5, 2.5]), "B": ("B", [4, 1.5])}[best.key]
result = verify_proposal(
    best,
    observed_key,
    measured,
    feasible=True,
    reference=prior_feasible,
    directions=[1, 1],
    band=0.05,
)
print(best.key, result)
```

Include scenario and replicate in each key when they affect the outcome. Use +1 for
maximization and −1 for minimization. An empty reference is valid. A failed execution
takes `measured=None` and `feasible=None` and leaves all verdicts unknown.

- `within_band` checks prediction accuracy. `confirmed` also requires feasibility.
- `target_reached` checks the measured coordinates against the requested target.
- `extends_frontier` checks whether a feasible row adds a new nondominated objective
  vector relative to the supplied reference. Update the reference after accepting a row.

The snapshot keeps the original transform in memory. Keep a separate record of the fit,
policy, tolerance and training rows for later replay.
