# Research questions and comparison plans

## Does learning save evaluations?

Give every method the same initial rows and the same budget of new configurations. Compare
random sampling, cheapest predicted feasible first, a fixed weighting and a learned score.
Give each method access to exact costs when costs are known. Freeze the input order, seeds
and holdout outcomes. Keep failed attempts in the budget.

Track two outcomes separately. Count distinct feasible Pareto points discovered on a
known grid. Then measure the excess cost of the best passing design over the grid winner.
Record runs finding no passing design separately. On an open design space, replace claims
of exact recall with improvement over a declared reference set.

Use paired differences across starts and report uncertainty. If the interval includes
zero, leave the advantage unresolved. Repeat on a different system before extracting a
shared selection API.

## What happened on the water grid?

The external [solar water study](Solar-water.md) has a useful retrospective check.
In the integration workspace, `./run.sh research/check_replay.py` checks the stored
batches in `research/foundations.json` and rewrites `research/paired-search.json`. Each of 24 starts used the same 64 initial observations
across policies. Four more batches of eight consumed 32 evaluations.

On the 85% dimmer grid, with exact capital cost known to both policies, the learned rule
found 10.88 new Pareto designs per start. A fixed rule giving half the weight to cost
and a quarter to each loss metric found 10.33. The paired difference before rounding
was 0.54. Its approximate 95% bootstrap interval ran from −0.50 to 1.46 designs.

Keep the fixed rule as a baseline. The interval includes zero and covers variation across
starts on one grid. Different weather or a different engineering system could change the
answer. A cost-first rule found the cheapest feasible design on 22 of the 24 starts,
illustrating why a discovery objective and a purchasing objective need separate checks.

## Can we predict feasibility near the battery limit?

Collect designs on both sides of the depth-of-discharge threshold. Reserve an unseen set
of battery capacities. Compare a physical screening bound, predicted flags and ranking
without screening. Report rejected feasible designs as well as accepted failures. A screen
that blocks every design saves simulation time and learns nothing.

## What can other documentation projects teach us?

- The [scikit-learn example gallery](https://scikit-learn.org/stable/auto_examples/index.html)
  makes examples browsable by topic. For Tradespace, index recipes by engineering question
  and give each a runnable entry point.
- [pymoo's convergence analysis](https://pymoo.org/getting_started/part_4.html) follows the
  optimization run with a separate analysis. Give each search recipe a second step where
  readers inspect outcomes and compare evaluation budgets.

## Evidence to attach to a new case

State the question, controllable variables, uncertainties, requirement definitions and
decision rule. Include one successful row, one failed check, the run command, input hashes
and an independent calculation. Label anything still hypothetical. A useful next case
would test a centrifugal pump with a manufacturer curve supplied by the investigator.

[Home](Home.md) · [Architecture](Architecture.md)
