#import "@preview/diatypst:0.10.1": *
#show figure.caption: set text(style: "italic")
#set outline(depth: 1)
#let cu_gold = "#CFB87C" // From official brand styling
// https://cdn.brandfolder.io/KTQPL4IM/at/tr63rjmxjtm5cg98b94p9p9/CUDenver_BrandBook_2023_85x14-Digital-Pages-Links_MA_Final.pdf#page=62



#show: slides.with(
    title: "Statistical and Machine Learning", 
    subtitle: "Final Project Presentation",
    date: "Fall 2026",
    authors: ("Brady Lamson"),
    // logo: read("cu_logo.png", encoding: none),
    title-color: rgb(cu_gold),
    footer-title: "MATH 6388",
    footer-subtitle: "Final Project Presentation",
    // count: "dot-section",
    count: "dot-section", // alternatives: 'dot', 'dot-section'
    layout: "medium",
    theme: "full",
    toc: false
    // ratio: 4/3
)

= Regression

== Topic and Background

#align(horizon)[
  #set text(size: 14pt)

/ Seattle's Building Energy Benchmarking Program:
  - Required reporting of building energy consumption.
  - Building characteristics and electricity usage metrics 
/ Goal: 
  - Predict building energy-use intensity using building characteristics.
  - Response: Weather-normalized EUI (kBtu/sq. ft.).
  - Allows comparison across buildings of different sizes.
  - Fit 3 different kinds of neural networks and compare performance
]


== Modeling Dataset
#include "../report/tables/g_energy_columns.typ"

== Experimental Design / Preprocessing

#align(horizon)[
  #set text(size: 13pt)

/ Preprocessing:
  1. Narrow down to handful of columns
  2. Log transform response
  3. Standardize response

/ Splits:
  - *Training set:* All rows from before 2025
  - *Training set (dedupe):* One row per building, subset of full training set
  - *Test set:* 2025 rows
  - *Holdout set:* Set of 2025 rows with buildings held out from all other sets
]

== Results - Metrics
#align(horizon)[
  #set text(size: 13pt)
#include "../report/tables/energy_test_results.typ"
]
== Results - Predictions

#figure(
  image("../images/energy/predicted_vs_observed.png"),
  caption: "Predictions vs Observed for all six models"
) <pred_vs_observed>

== Focused investigation - Metrics
#align(horizon)[
  #set text(size: 13pt)
#include "../report/tables/energy_holdout_results.typ"
]

== Focused Investigation - Tests
#align(horizon)[
  #set text(size: 13pt)
#include "../report/tables/energy_ttests.typ"
]

== Conclusion:

#align(horizon)[
  #set text(size: 12pt)

  / Predictive Performance:
    - Poor across all models
    - Likely due to limited information gained from chosen covariates
  / Focused Experiment:
    - Little measurable difference between models
    - Dedupe drastically reduces rowcount
  / Limitations:
    - More analysis needed to understand YoY building row drift
    - Limited feature selection
]

= Classification

== Topic and Background

#align(horizon)[
  #set text(size: 13pt)

/ Audobon Society Field Guide Mushroom Dataset (1981):
  - Contains mushroom characteristics and their edibility
/ Goal: 
  - Predict if a mushroom is poisonous.
  - Tackle this like a fraud detection problem.
  - Compare logistic regression and neural network on binary classification task.
]

== Dataset characteristics

#align(horizon)[
  #set text(size: 10pt)
  / General Facts:
    - About 8000 rows
    - 23 columns total, including response
    - Most columns are categorical in nature
    - Response is very balanced, nearly 50/50
  / Problems:
    - Data is encoded as single character text, a mapping must be created to actual values
    - Almost all categorical columns are extremely unbalanced, requiring tailored pre-processing
    - Only one column with missing values, `stalk_root`
    - One column is simply a constant, `veil_type`
]

== Raw Dataset

#align(horizon)[
#figure(
  image("../images/mushroom/mushroom_raw_data.png", width: 100%),
  caption: "Snapshot of the raw mushroom dataset."
) <mushroom_raw_data>
]
== Modeling Dataset

#align(horizon)[
  #set text(size: 10pt)
  #include "../report/tables/g_mushroom_columns.typ"
]

== Experimental Design / Preprocessing

#align(horizon)[
  #set text(size: 13pt)
  / Preprocessing Steps:
    1. Built and applied feature map to build dataset
    2. Examine initial relationships with response
    3. Narrow down to 7 variables
    4. Change some categories to booleans, combine infrequent categories together
  / Splits:
    - Simple train, test, calibration split
    - 50/25/25 split
    - Stratification performed on `spore_print_color`, the only categorical column retained
]

== Results - Metrics

#align(horizon)[
  #set text(size: 13pt)
#figure(
  include "../report/tables/mushroom_results.typ",
  caption: "Classification results summary. Classification threshold = 0.7"
) <mushroom_results>
]
== Results - Confusion Matrix

#align(horizon)[
  #set text(size: 16pt)
  #figure(
    include "../report/tables/mushroom_confusion.typ",
    caption: "Confusion matrix results."
  ) <confusion_matrix>
]

== Conclusion

#align(horizon)[
  #set text(size: 10pt)
/ *Logistic regression performed best overall.*:
  - Comparable accuracy to the calibrated neural network (~76%).
  - Best NLL (0.313) and ECE (0.154).
  - Simpler and more interpretable than the neural network.

/ *Temperature scaling improved neural network probabilities.*:
  - Accuracy and precision also increased

/ *Identifying poisonous mushrooms remained difficult.*:
  - A substantial number of poisonous mushrooms were classified as edible.

/ *Results were sensitive to experimental choices.*:
  - Performance changed substantially with training-set size and random seed.
  - Additional predictors and more careful validation would be useful next steps.
]