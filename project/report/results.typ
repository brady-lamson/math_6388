= Results

== Regression Results

#include "tables/energy_test_results.typ"

@energy_results shows the three metrics examined for this part of the project across the six models fit. Starting with RMSE, the probabilistic neural network comes out on top, regardless of the training set used. MAE is a different story, however, where the point-prediction neural network has the best score. Both of these metrics are calculated on the original `EUIWN` scale. Negative log likelihood is calculated on the standardized log `EUIWN` scale.  Of note, the metrics differ very little based on the training set used. This is surprising given that the deduplicated model is only using around $10%$ of the training set for model fitting. This indicates that, at the aggregated level, that the larger training set isn't extremely beneficial and that both models end up in roughly the same place. 

@pred_vs_observed in the appendix shows the predictions versus the true values across all 6 models across both the test and holdout sets. It shows an unfortunate reality that the point predictions are quite poor. The predictions are mostly flat, failing to rise or fall alongside the observed response. The probabilistic neural network is the best on this, but is still not great. @empirical_coverage in the appendix shows the empirical coverage plots. They appear to show decent calibration at a glance, with the empirical coverage falling close to the nominal coverage across both models in both the test and holdout set. The uncertainty versus error plots in @uncertainty_vs_error show good results in the test set, with values falling close to the reference line, but the holdout set shows a problematic trend. Along the middle of the plot the RMSE falls well above the mean predicted standard deviation. Ideally we should be seeing larger standard deviations for larger errors, this means the model is able to correctly identify when it is uncertain about a prediction. This curve means that both models are underestimating their uncertainty on the holdout set. 

@interval_coverage in the appendix shows the prediction intervals for 10 randomly selected buildings from the test set. Examining this visually, we can identify a few things. First, the widths of the intervals vary a lot across observations. Second, the observations with higher observed EUIWN values are harder to capture, with the $80%$ intervals failing to capture the true value for the top three rows. Third, all of the intervals tend to keep the same magnitude for their lower bounds. The upper bounds are where these intervals differ. This makes sense considering how this dataset is primarily represented by low EUIWN observations. 

Across the two training sets, they appear mostly the same at first glance. However, the deduplicated training set has wider intervals when the axes are examined more closely. This indicates higher uncertainty at the observation level for the deduplicated model, which is unsurprising given its smaller sample size for training. 


== Classification Results

#figure(
  include "tables/mushroom_results.typ",
  caption: "Classification results summary. Classification threshold = 0.7"
) <mushroom_results>

#figure(
  include "tables/mushroom_confusion.typ",
  caption: "Confusion matrix results."
) <confusion_matrix>

The results from the classification model are shown in @mushroom_results and @confusion_matrix. At a glance, performance of the logistic regression and post-calibration neural network are similar. The classification metrics are nearly identical for the two. All three models however face the same problem, a terrible false-negative rate. Recall is the metric to focus on here. It tells us how many of the truly poisonous mushrooms we categorized as such and all three models only captured around $50%$ of them. Both the logistic regression and calibrated neural network have near perfect precision scores however. What this indicates is that the models are very careful about classifying a mushroom as poisonous. This behavior is consistent even at lower classification thresholds such as $0.5$, surprisingly enough. 

The calibration process in this case was a big performance improvement, bringing the model more in line with the performance of the logistic regression. The learned temperature was $5.8$, which seems very high. This results in a drop in the negative log likelihood, moving from $1.28$ to $0.47$. The ECE barely changes, however, only going from $0.28$ to $0.26$. The logistic regression has the best scores for these two metrics. 

@mushroom_reliability, the reliability plots for the two neural networks, show evidence of both over-confidence and under-confidence. Before calibration the model was almost entirely low confidence. The post calibration plot shows some extreme cases over over-confidence. For the underlying strategy for ECE and reliability plots, empty bins were skipped entirely. The probabilities were split into 15 uniformly wide, evenly spaced bins. The mean probability for those bins was calculated. 

It's important to note that these results are extremely sensitive to the splits. A simple change in the seed or increase in the training size can sometimes result in perfect scores as an example. No investigation was performed into why this is the case, though these alternate results can be found in @mushroom_results_train70, @confusion_matrix_train70, and @mushroom_reliability_train70. They're included in the appendix as I do think they're interesting. 