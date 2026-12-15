# What changes when the drive becomes less efficient?

This is an external synthetic study from the OpenSysML and Tradespace integration
workspace. The file paths and commands below assume that workspace, its existing sibling
checkouts and the environment described in its README. The Python package alone cannot
reproduce the study.

## Freeze the question

Choose the lowest capital cost on the common grid that passes nominal and dimmer weather.
The Delivery requirement caps capital at 35,000, average unmet demand at 1% and the mean
over the worst tenth of years at 2%. Passing the averages allows individual bad years.

Compare `water/water.sysml` with `phase2/water85.sysml`. Only the drive efficiency changes,
from 0.90 to 0.85. Hold the grid, weather draws, requirements and selection priority fixed.
Read the scenario settings in `water/experiment.toml`. The hourly balance comes from
SysML calculations evaluated in batches by a case-specific Python adapter.

## Repeat the comparison

From the integration workspace root, choose unused output directories. The runner
protects existing experiment records.

```bash
diff -u water/water.sysml phase2/water85.sysml
./run.sh decide.py water/water.sysml phase2/wiki90
./run.sh decide.py phase2/water85.sysml phase2/wiki85
./run.sh compare.py phase2/wiki90 phase2/wiki85 phase2/wiki.json --full-grid
```

The diff should report a difference. Check the comparison for independent replay of
annual losses, then open each run's `dimmer/review.sysml`. Follow the ledger hash and
check the holdout values against Delivery.

## Explain the recommendation

The recorded 90% study selected 12 kWp of panels, a 12 kWh usable battery, a 15 m³ tank
and pump 146 for $17,281.40. At 85%, the grid winner uses 13 kWp for $18,181.40. The
remaining choices stay fixed. The additional 1 kWp costs $900. The revised dimmer holdout
has 0.842% average loss and 1.361% worst-tenth loss.

## Challenge the recommendation

The holdout figures above compare winners in their own study settings. To isolate the
benefit of the extra panel capacity, compare both designs **at 85%** on the same 1,000
dimmer years. In the workspace, replay the saved runs with a fresh output filename.

```bash
./run.sh compare.py phase2/run90 phase2/run85 phase2/wiki-paired.json
```

Read the two entries under `dimmer85` in order. The 12 kWp design loses 1.609% on average
and 2.421% in the worst tenth. The 13 kWp design loses 0.876% and 1.422%. The larger
array passes both aggregate limits. Yet 314 of its 1,000 years exceed 1% loss. If the
requirement instead specified at least 99% delivery in 95% of years, this choice would
fail. Record which interpretation the customer needs before changing the design.

The selection comes from checking the grid and applying the cost rule. Use a Tradespace
fit to ask which alternatives trade cost against service. Keep the separate SysML proposal
for review. A passing modeled scenario gives no field calibration or procurement approval.

For the recorded comparison inspect `phase2/full-comparison.json`, both original
`phase2/run*/dimmer/review.sysml` files and `docs/phase2.md` in the integration workspace.

[Home](Home.md) · [Research questions](Research.md)
