# Would a larger battery fix the CubeSat?

[Proposal 1004](cubesat.md) drew too much of its battery in eclipse. Try a 32 Wh pack.
Then ask whether the answer holds for a larger slew. Keep the wheel, tracker, controller,
panel span and fleet size fixed. Use the same design IDs across scenarios so that
`(slew_deg, design_id)` identifies each result.

## Run four simulations

Use a source checkout with the default development groups, including `case`.
From the repository root, run

```bash
uv run python examples/adcs/battery_check.py
```

The script uses the OpenSysML client and the CubeSat slew integrator. To check the
installation against the recorded designs first, run

```bash
uv run pytest -q tests/test_v2_data.py -k check_designs_regenerate
```

If the client cannot start, use the [offline replay](cubesat.md) for the original designs.
It cannot evaluate a new battery.

## Trace each change

1. Open `examples/adcs/battery_check.py`. In `evaluate_pair`, find the original
   proposal in the saved predictions. Configuration 2004 changes its battery capacity
   from about 21.96 Wh to 32 Wh. It has no stored prediction.
2. Open `examples/adcs/model_v2/cubesat.sysml` and find `slewAngle`. In `compare`,
   follow the edit from 30 to 45 degrees in a copy of the model text. Both scenarios use
   the same evaluator. The source file and experiment ledger stay untouched.
3. In `examples/adcs/experiments/cubesat_oracle.py`, follow `_one`. The integrator
   measures the slew. OpenSysML evaluates the accounting and the four feasibility flags.
   Check `slew_deg` in the returned rows to verify that the edit reached the simulation.

## Separate the two decisions

**Did the battery problem go away?** At 30 degrees, depth of discharge falls from
39.35% to 27.01%. The limit is 30%. Total mass rises by about 72 g per spacecraft.
At 45 degrees the larger pack still uses about 27.01% and the settling time increases
from about 43 to 63 seconds. Both 32 Wh rows pass settling, momentum, power and
depth of discharge.

**Can we recommend the revised configuration?** Check `effort_ok` independently.
The example uses `case.requirement_mask` with the case's control effort limit of
0.05922 N·m·s. Compare that value with `budgets.controlEffortLimit` in SysML.
The larger pack gives about 0.084 at 30 degrees and 0.126 at 45 degrees.
Both exceed the limit. This comparison uses the case's stored threshold. Editing
that threshold in SysML would require updating the comparison as well.

Record the larger battery as a candidate for further study. With the effort limit
in force, decline both designs. Next, vary the controller gains while holding battery
capacity fixed. Check effort and settling time together before evaluating the remaining
requirements. The two battery sizes give no evidence that 32 Wh is the smallest
acceptable capacity.

## Check your interpretation

If a candidate passes only at 30 degrees, ask which maneuvers the mission requires.
If both are mandatory, require both rows to pass. Preserve the scenario-specific margins
so the team can see which maneuver rules the design out.
