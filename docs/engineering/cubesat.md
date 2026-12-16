# Should we accept the CubeSat proposals?

A team wants a lighter spacecraft that can settle quickly after a slew. It has predictions for
three gaps in the trade space and a separate file of simulation results. **Would you approve
any of the proposed configurations?** Make the choice in two stages. Rank candidates using
only predictions, then open the measurements and check the battery.

## Reproduce the check

Use a source checkout with the [development environment](../getting-started.md#install).
From its root, run the following command. The script reads the CSV files in
`examples/adcs/data/v2/` offline. It needs neither a new slew simulation nor a SysML server.

```bash
uv run python examples/adcs/replay_proposals.py
```

This replay covers the **shortlist**. The original proposer searched a much larger pool.
The saved predictions let us test the choices among the finalists. They cannot tell us
which discarded configuration another policy would have chosen.

## 1. Reconstruct what the analyst knew

For the Python blocks below, start `uv run python` inside `examples/adcs/` and run them in order.
Read `check_predictions_cubesat.csv`. Each row pairs a target with the configuration
chosen for it. In this file `design_id` identifies a proposal. To count configurations,
compare the wheel, tracker, panel span, battery capacity, two gains and fleet size together.

```python {.runnable}
import pandas as pd

from replay_proposals import DATA, rank, replay

predictions = pd.read_csv(DATA / "check_predictions_cubesat.csv")
predictions = predictions.set_index("design_id")
chosen = rank(predictions)
print(chosen[["battery_wh", "fleet_size", "distance"]].round(3))
```

Proposals 1004 and 1006 use the same configuration for different targets. Keep both
target links. For a deterministic evaluation with identical inputs, reuse one measurement.
For an uncertain evaluation, check the scenario, seed and replicate before reusing a row.

## 2. Change only the ranking rule

The three coordinates $Z$ describe the balance between four metrics. The level $\log V$
locates a prediction relative to the fitted surface. For target position $z_*$ at level
zero, choose the smallest distance
$d = \sqrt{\lVert Z-z_*\rVert_2^2 + (w\log V)^2}$.

The original rule sets $w=2$. Try $w=10$ to penalize distance from the surface more
strongly. The predictions stay fixed. Fleet size is a convenient label for the two rows
in this shortlist.

```python {.runnable}
alternative = rank(predictions, level_weight=10)
print(chosen.fleet_size.tolist())
print(alternative.fleet_size.tolist())
```

The middle choice changes from 27 spacecraft to 13. The other two choices stay put.
This is a sensitivity check on the selection rule. Neither fleet size nor the ranking
weight expresses the battery requirement.

## 3. Open the measurements

Return to the original selection rule. The script reconstructs the chart from
`adcs_designs_cubesat_gains.csv` using the original feasibility and positivity filters,
the four metrics in their original order and the recorded temperature. It joins
`check_designs_cubesat.csv` by ID and checks the configuration before projecting the
measurements. Refitting with the proposals included would move the comparison point.

```python {.runnable}
checks = replay()
print(checks[["in_band", "at_target", "feasible"]])
```

- **1004** scored 0.0170 on position and 0.0424 on level. The target miss was 0.6742. Discharge reached 39.35%.
- **1005** scored 0.0770 on position and 0.0611 on level. The target miss was 0.7228. Discharge reached 39.04%.
- **1006** scored 0.0170 on position and 0.0424 on level. The target miss was 0.6310. Discharge reached 39.35%.

Read each row three ways.

1. **Was the prediction accurate?** Compare the measured position with the predicted
   position and the measured level with the predicted level. Both errors must be at most
   $1/\tau$, about 0.0935 here. All three pass. The band is a diagnostic tolerance.
2. **Did it reach the target?** Repeat the check against the requested position and level
   zero. Each position miss alone exceeds the band. Even a perfect prediction can point
   well away from the requested design balance.
3. **Is it feasible?** Read the settling, momentum, power and depth-of-discharge flags.
   Both configurations exceed the model's 30% depth-of-discharge limit. The four metrics
   used for prediction were settling time, pointing error, control effort and total mass.
   Battery discharge was outside that prediction.

## 4. Record the decision

**Reject both configurations under the present requirements.** Keep the measured rows
and their failed flags. The [bridge](../bridge.md#check-and-the-three-outcomes) calls
these proposals infeasible. Its term *confirmed* also requires feasibility. Here
`in_band` records numerical agreement alone.

For the next batch, screen the battery budget before ranking if a reliable bound is
available. Otherwise record predicted feasibility separately and verify it in simulation.
Recheck mass and pointing after any battery change. Three proposals sharing two
configurations cannot establish a success rate for future searches.

[Try a larger battery in OpenSysML](battery.md) or inspect the
[case columns and units](../examples.md#what-each-column-measures).
