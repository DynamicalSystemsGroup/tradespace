# Plan a study with your own data

Start with the decision. For a water supply study, the question might be “Which system
has the lowest capital cost while meeting the service limits in both weather scenarios?”
Write down the limits, the comparison set and how to break a tie before fitting anything.
If the table already contains every allowed configuration, you can answer that question
directly. Use the fit to investigate trade-offs or choose additional measurements.

## Keep a record you can join

- **Configuration.** Give each combination of design variables a stable key. Keep units,
  component identifiers and the model revision. Two different pumps with the same rated
  power can have different performance.
- **Evaluation.** Record the configuration key, scenario, replicate, seed and execution
  status. Give each attempt its own ID. Preserve failures and missing values. An execution
  failure leaves a requirement verdict unknown.
- **Measurement.** Keep values in their original units and store the individual requirement
  flags. For an annual service metric, say whether a row describes one year, an average
  across years or a tail statistic. Compare like quantities.
- **Proposal.** Store the target, predicted coordinates, ranking rule, tolerance and the
  configuration key before evaluation. Save the training row IDs, ordered attributes,
  directions, scaling and fitted chart with the proposal.

When a new measurement arrives, check the keys and configuration first. Two evaluations
of one design in different weather are separate observations. Two targets can share a
measurement when the design, model and evaluation context match.

## Establish a baseline without a fit

Suppose each row below already summarizes the required weather scenarios. For this
illustration, require loss at most 1% and cost at most 20,000. Minimize both.
A feasible row dominates another when it is at least as good on both attributes and
strictly better on one.

```python {.runnable}
import numpy as np

names = np.array(["A", "B", "C", "D"])
values = np.array(
    [[16000, 0.012], [17000, 0.009], [18000, 0.007], [19000, 0.009]]
)
ok = (values <= [20000, 0.01]).all(axis=1)
rows = values[ok]
front = [
    not np.any((rows <= y).all(axis=1) & (rows < y).any(axis=1))
    for y in rows
]
assert names[ok][front].tolist() == ["B", "C"]
cost, loss = rows[front].T
assert cost[1] - cost[0] == 1000
assert np.isclose(100 * (loss[0] - loss[1]), 0.2)
print(names[ok][front])
```

A misses the service limit. B costs less than D with identical loss. B and C remain.
Choose B under the stated cost rule. C buys a reduction of 0.2 percentage points in loss
for 1,000 more. Ask whoever owns the service requirement whether that option deserves
further study. If no design passes, report the failed constraints and leave the choice open.

## Decide what to learn next

1. **Which metrics compete?** Fit a larger measured table using
   [conditioning](../user-guide/conditioning.md) and [fitting](../user-guide/fitting.md).
   Keep identifiers and pass flags out of the fitted metrics. Check direction, units and
   positivity before taking logs. Document any shift and try another scaling.
2. **Which trade-off matters here?** Read the [tensions](../user-guide/tensions.md).
   Convert the [elasticity to original units](elasticity.md). Check how the result changes when two metrics carry almost the same information.
   Keep the service limit even if the fit gives its metric little weight.
3. **Which configuration should run next?** For a gap in the chart, use
   [prediction](../user-guide/prediction.md) and [rank a shortlist](cubesat.md#2-change-only-the-ranking-rule).
   To find the cheapest passing design, compare that strategy with a simple low-cost
   ordering. Count distinct evaluations and failed attempts under the same budget.
4. **What changed after evaluation?** Check accuracy and target attainment in the original
   chart. Test feasibility in physical units. Compare the new row with the prior feasible
   rows. An equal objective vector adds no new point, though another configuration with
   that vector might be worth retaining. Update the table before fitting again.

## Return a recommendation

Record the chosen configuration, rejected alternative, requirement margins, scenario
coverage, model revision and evidence location. For paired weather simulations, reuse
the same sampled years across alternatives and reserve fresh years for validation.
Distinguish a grid winner from a claim about designs you never evaluated.

For a system model, return a reviewable proposal alongside the original model. Include
the requirement names and units so an engineer can trace each verdict back to a measured
quantity. Keep approval of the change separate from generating it.
