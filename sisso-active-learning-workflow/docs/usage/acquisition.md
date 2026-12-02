# Acquisition strategies

The acquisition strategy decides which candidate material is evaluated next. Except for
the random selection, the strategies use the prediction of the SISSO model for each
candidate, \(\mu\), and the uncertainty of this prediction, \(\sigma\).

## Predictions and uncertainties

A single SISSO model does not provide an uncertainty. Therefore, an *ensemble* of models
is trained in every iteration by bootstrapping: ten datasets of the size of the calculated
materials are drawn from them with replacement, and a SISSO model is trained on each.
For every candidate, \(\mu\) is the mean and \(\sigma\) is the standard deviation of the
ten predictions.

Candidates with a too large \(\sigma\) are not considered: such a spread of
the predictions shows that the models are extrapolating, and the score of the candidate is
meaningless. The limit is five standard deviations of the target property of the calculated
materials, so it follows the units and the scale of the property; a plugin can set
another limit. If the predictions for all the candidates are above the limit, the
iteration fails with a message, and the **Random** strategy can be used instead.

## Strategies

Whether the target property is to be maximized or minimized is defined by the plugin.
The formulas below are written for the maximization, with \(y^*\) the best value among
the calculated materials, \(\epsilon\) the exploration parameter, \(\Phi\) and
\(\varphi\) the cumulative distribution function and the probability density of the
standard normal distribution, and

\[ z = \frac{\mu - y^* - \epsilon}{\sigma}. \]

The candidate with the highest score is selected.

| Strategy | Score | Description |
|----------|-------|-------------|
| **Random** | – | A random candidate. No model is needed, so an iteration is fast. It is the baseline the other strategies are compared with. |
| **PI**, probability of improvement | \(\Phi(z)\) | The probability that the candidate is better than the best material so far. It favours the candidates that are likely to be a little better (exploitation). |
| **EI**, expected improvement | \((\mu - y^* - \epsilon)\,\Phi(z) + \sigma\,\varphi(z)\) | The expected value of the improvement. It takes into account both how likely and how large the improvement is, balancing exploitation and exploration. |
| **UCB**, upper confidence bound | \(\mu + \epsilon\,\sigma\) | An optimistic estimate of the property. The larger \(\epsilon\) is, the more the uncertain candidates are preferred (exploration). |

## Exploration parameter

The exploration parameter \(\epsilon\) can be set between 0 and 50. When the strategy is
changed, it is set to a default value:

| Strategy | Default \(\epsilon\) | Effect of a larger value                                |
|----------|----------------------|---------------------------------------------------------|
| Random   | –                    | not used                                                |
| PI       | 0.01 (fixed)         | –                                                       |
| EI       | 0.01                 | a larger improvement is required, more exploration      |
| UCB      | 0.5                  | the uncertainty has more weight, more exploration       |

!!! note

    For **PI** the value 0.01 is always used, whatever is entered in the field.

## Strategies not offered in the application

Two more strategies are implemented in the code, but are not offered in the page:

* **LCB**, lower confidence bound, \(\mu - \epsilon\,\sigma\) – a pessimistic estimate;
* **MLI**, maximum likelihood of improvement – the probability that the property is in
  a target window \([x_1, x_2]\) defined by the plugin,
  \(\Phi\left(\frac{x_2 - \mu}{\sigma}\right) - \Phi\left(\frac{x_1 - \mu}{\sigma}\right)\).
  It is useful if a value in a range, and not an extremum, is searched for.
