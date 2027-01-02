# Follow one CubeSat measurement

Start at proposal 1004 in the v2 case. The paths below are relative to the Tradespace checkout.

```text
model + scenario + configuration
             |
        case evaluator
             |
    measurements + flags -----> requirement decisions
             |
     feasible training rows
             |
    conditioning + chart fit
             |
    predictions + target -----> selection rule
                                      |
                          evaluate a configuration
                                      |
                     check against original prediction
```

## Where to look

1. **Inputs and requirements.** In `examples/adcs/model_v2/cubesat.sysml`, find
   `maxDepthOfDischarge`. Follow it to the constraint and then look up `dod_ok` in
   `examples/adcs/case-model.md`. This is the flag to inspect when the battery fails.
2. **Measurement.** In `examples/adcs/experiments/cubesat_oracle.py`, follow the call
   into `adcs_sim.py`. The external integrator measures the slew. The model accounts for
   the resulting quantities. To change the dynamics, begin here.
3. **Execution.** In the same experiments directory, `definitions.py` names the primary,
   prediction and check runs. `runner.py` calls the sampler and oracle. `ledger.py` links
   the evidence. Check the input hashes before trusting a regenerated table.
4. **Learning.** Inspect `check_designs.py` for the training filter, metric order and pool.
   The package under `src/tradespace/` handles conditioning, fitting, gaps and prediction.
   A reader with measured rows can start at this step.
5. **Verification.** In `examples/adcs/data/v2/`, join `check_predictions_cubesat.csv`
   to `check_designs_cubesat.csv` by proposal ID and compare all seven configuration
   fields. IDs in the primary table have a separate scope. Read 1006 alongside 1004
   to see why counting targets can overstate the number of unique designs.

## Try a change before writing an adapter

From the source checkout with the case dependencies, run
`uv run python examples/adcs/battery_check.py`. Follow design 2004 across the two slew
angles. It passes the four feasibility flags while exceeding the separate control
effort threshold. Find the threshold in the model and compare it with the case's
`requirement_mask` input. Keep this distinction when you choose which checks to include
in a new case.

## Add another case

Begin with one hand-calculated row and a deliberately failing row. Name the design
variables, outcomes, units and flags. Check one evaluation against a batch containing
the same row. Shuffle the result order and confirm that each observation still maps to
the right input. Reject duplicate evaluation keys. Save the model revision and seeds.

Reuse the experiment runner if it fits the case. Keep the numerical solver and the
decision rule in the case. When comparing selections, freeze the prediction table before
changing the policy. Look at [solar water](Solar-water.md) for an example with shared weather.

[Home](Home.md)
