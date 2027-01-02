# What does a 1% change cost?

Use the [Broadbalk wheat data](../examples/wheat.md) to read a trade-off in the units
of the original observations. Suppose a point moves along a fitted curve toward 1%
more grain. How much straw would keep it on that curve? This is a question about
geometry. Changing a farming practice is a different experiment.

## Fit the same observations at three temperatures

Run the blocks in order from the repository root with the development environment.
Each row records grain and straw yields from one plot in one year. Larger is better
for both columns. Keep the conditioning fixed across fits.

```python {.runnable}
import numpy as np
import pandas as pd

from tradespace import (
    HyperbolicTradeSpace,
    LogAffinePreconditioner,
    trade_off_report,
)

data = pd.read_csv("examples/wheat/derived/grain_straw.csv")
raw = data[["grain", "straw"]].to_numpy()
pre = LogAffinePreconditioner(orientation=1, scaler="standard")
metrics = pre.fit_transform(raw)
fits = {}
for tau in (3, 20, 100):
    fit = HyperbolicTradeSpace(temperature=tau).fit(metrics)
    fits[tau] = fit
    level = fit.score_samples(metrics)
    near = np.abs(level) < 1 / tau
    print(tau, (level > 0).sum(), near.sum())
```

The two counts answer different questions. A positive level puts a point above
the fitted surface. A small absolute level places it near the surface on either
side. The exponent estimates and the width of the band can both change.

At temperature 100 just five rows lie in the default band. The default
[trade-off report](../user-guide/tensions.md) needs ten for the association
calculation. Inspect the count before interpreting a correlation. To compare
associations across fits, try a common band and record how many rows each uses.

## Convert the elasticity back to yields

```python {.runnable}
fit = fits[20]
report = trade_off_report(fit, metrics)
print(report.elasticities[1, 0])
weights = fit.exponents_[0]
grain, straw = weights / pre.log_scale_
factor = 1.01 ** (-grain / straw)
print(round(100 * (factor - 1), 3))
```

The first number, about −0.78, is an elasticity in the **conditioned metrics**.
The second is the finite percentage change in **straw yield**, about −0.968%.
Why do they differ?

Each log yield was centered and divided by its own scale. In a difference of
log yields, the centering constants cancel. The scales remain. If $a$ and $b$
are the two exponents divided by their scales, a move at fixed level satisfies
$a\log(1.01)+b\log(f)=0$. Solving for the straw multiplier gives $f=1.01^{-a/b}$.
This calculation assumes one term, positive exponents, positive orientations and
zero shifts. For a zero straw exponent, moving straw cannot compensate for grain.

## Test the answer directly

```python {.runnable}
moved = raw * [1.01, factor]
before = fit.score_samples(metrics)
after = fit.score_samples(pre.transform(moved))
np.testing.assert_allclose(before, after, atol=1e-10)
```

Try a 5% increase by changing both occurrences of 1.01. Then use the unscaled
exponents for the multiplier and watch the equal-level check fail. The original
data never change. The check tells you whether the proposed move follows the fitted
curve. It says nothing about which fertilizer or cultivar could produce it.
