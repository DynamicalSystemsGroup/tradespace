# Three questions for a design review

## Does it pass?

Check each requirement on the measured quantities, in the units used by the system model.
A satellite can settle quickly and point accurately while discharging its battery too deeply.
If a simulation stopped early, report what was measured and leave the remaining checks open.

## Does a measured alternative beat it?

Suppose A costs 100 and loses 2% of demand. B costs 110 and loses 1%. If both pass,
neither dominates the other. C at 110 and 2% loses to A on cost and to B on service.
Repeat the comparison whenever a new feasible design arrives.

A Pareto set depends on the measured rows, objective directions and constraints. It does
not tell the budget owner whether the last percentage point of service is worth 10.

## What does the fitted surface add?

It gives a reference for comparing the balance and level of the metrics. Consider one
term proportional to $m_1^{0.6}m_2^{0.4}$ with both metrics oriented so larger is better.
Holding its value fixed means $0.6\,d\log m_1 + 0.4\,d\log m_2=0$. A small 1% increase
in the first metric therefore accompanies about a 1.5% decrease in the second along that
curve. This describes the fitted relation in metric coordinates. To talk about kilograms
or hours, account for the transformations used to create the metrics.

For a worked check, open `docs/engineering/elasticity.md` in the source checkout.
It uses the wheat data, converts the fitted exponents back to yield units and checks
the score of every transformed observation.

Ask how stable the result is to scaling, correlated columns and the sampled design range.
Keep engineering preferences explicit. An exponent cannot tell a mission owner how much
pointing accuracy to sacrifice for mass.

See [conditioning](https://dynamicalsystemsgroup.github.io/tradespace/docs/user-guide/conditioning/)
and [limitations](https://dynamicalsystemsgroup.github.io/tradespace/docs/user-guide/limitations/).

[Home](Home.md) · [Follow a measurement through the code](Architecture.md)
