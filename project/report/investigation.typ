= Focused Investigation

To reiterate, the focused investigation is about whether to include every instance of every building for model training. Is that information redundant? Does that information cause overfitting? Does it change the models behavior at all? To examine this I kept it fairly simple. We have the same set of aggregated metrics for the holdout set, and two paired t-tests performed across every model against the holdout set. 

First, @energy_holdout_results in the appendix shows the aggregated metrics. Overall, the same story as in the results section. The metrics barely differ across the full and deduplicated training sets. There is actually less difference visible here than in the test set. @energy_ttests in the appendix shows the 6 paired t-tests performed. The first test is a paired t-test comparing the predictions themselves. It asks whether the difference between the predictions is meaningfully different from zero. This is not about the quality of the predictions, merely whether there is a difference between them.

The hypotheses for this first test can be represented as

$
  // Prediction differences
  H_0: mu_(d_"pred") = 0 \
  H_A: mu_(d_"pred") != 0
$

where $d_"pred" = hat(y)_"Full" - hat(y)_"Dedupe"$.

The second test is also a paired t-test, but it compares the absolute errors of the two models. It can be represented as

$
  // Absolute error differences
  H_0: mu_(d_"error") = 0 \
  H_A: mu_(d_"error") != 0
$

where $d_"error" = abs(y - hat(y)_"Full") - abs(y - hat(y)_"Dedupe")$.

The significance level for these tests is $alpha = 0.05$, with a Bonferroni-correction for the six tests performed. This gives an updated significance level of $alpha = 0.00833$. The results of these tests indicate that, though there is evidence of a difference in the predictions, there is not an evidence of any change in the absolute errors. All of the various plots we've examined back this up as well. The two training sets end up at roughly the same place. 