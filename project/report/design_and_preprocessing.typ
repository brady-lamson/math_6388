= Experimental Design & Preprocessing <experimental_design>

== Regression

@energy_data shows the structure of the dataset used for modeling. To get here, a subset of the columns from the raw data were arbitrarily chosen that seemed interesting for this topic. Once they were selected, columns were cast to their appropriate type and cleaned. Relationships with these various columns were examined against the log-transformed response. Overall the set chosen is extremely small and could have easily been improved on. The two `HasMultiple` columns are transformed versions of `NumberOf` columns that rarely ever exceeded one, but had extremely right skewed distributions. It seemed appropriate to simplify those down to a boolean column. `BuildingAge` was derived from the `YearBuilt` column, and `BuildingType` type combined the different `Multifamily` categories into one. The `Year` column is used to determine the cutoff for testing. The final year, 2025, is saved for the test and holdout sets and the other years are for training. 

#include "tables/g_energy_columns.typ"

The more interesting part of this project is the creation of the splits used for this project. Due to the chosen investigation, all of the splits had to follow a very strict logic. The goal of the focused investigation is to investigate how duplicate buildings affect the model's performance. The average building shows up 10 times in this dataset, so that means a model given the full training dataset would be using information from the same buildings over and over again. To test this, two versions of the training dataset were required. One that has all of the rows, and another that only contains a single row per building. Two versions of the testing set was also required. One that simply contains the 2025 rows, and another separate holdout set of 2025 rows containing buildings present in neither training set. A typical `train_test_split()` from `sklearn` isn't going to be sufficient here. 

First, two sets of IDs are collected to begin the creation of the test and holdout splits. IDs eligible for either split are IDs that have a 2025 row and appear more than once in the dataset overall. The other set are IDs that only appear in 2025 which can safely be provided to the holdout set. From there, `train_test_split()` was ran on the eligible IDs and $80%$ were given to the test set, with the remaining $20%$ given to the holdout set. 

For the full training set, all rows before 2025 were selected and an anti join was ran against the holdout set ids. This is to prevent any leakage against that set. The second training set simply takes a random row per building from the full training dataset. To accomplish this, a random number is generated per row. These random numbers are ranked at the building ID level, and the lowest number is chosen. This gives the deduplicated training set. The shapes of the the four datasets are shown below.

#block(
  fill: luma(240),
  stroke: 1pt + black,
  inset: 10pt,
  radius: 4pt,
  width: 100%,
)[
  ```py
  # (row, columns)
  train_full: (26148, 10)
  train_deduplicated: (3006, 10)
  test: (2651, 10)
  holdout: (704, 10)
  ```
]


== Classification

This dataset requires extensive processing from the start. It has no column names, and all values are truncated to a single letter as shown in @mushroom_raw_data. This dataset comes with a data dictionary, shown in @data_dictionary, but applying it to the dataset had to be done manually. Creation of the mapping json file was done using ChatGPT to save on time. 

To determine the candidate variables for the project, plots showing their relationship with the response were created and manually examined. Any promising variables were transformed into booleans if possible. This often required flattening down categorical variables into their most informative level. The variable `spore_print_color`, for example, was modified to only have the levels brown, black, white, chocolate and other. 

The final dataset retained seven variables, six boolean and one categorical. This was done to ease stratification issues and reduce the number of dummy variables required for modeling. These variables are `bruises`, `spore_print_color`, `gill_spacing_crowded`, `gill_size_narrow`, `stalk_shape_tapered`, `has_odor`, and `gill_color_buff`. Three stratified splits of the data were created. One for training $(50%)$, one for testing $(25%)$ and one for calibration $(25%)$. Stratification was done on the `spore_print_color` column. Split indices were saved as a numpy `npz` file. 