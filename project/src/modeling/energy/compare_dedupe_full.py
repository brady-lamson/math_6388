from scipy.stats import ttest_rel
import polars as pl
from helpers.argparse import get_args
from helpers.energy_helpers import preprocess_data
import numpy as np
args = get_args()

print("\nLOAD IN DATA AND PREDICTIONS ---")
shared_path = "project/data/energy"
linreg_preds = pl.read_parquet(f"{shared_path}/linreg_predictions.parquet")
nn_point_preds = pl.read_parquet(f"{shared_path}/nn_point_predictions.parquet")
nn_prob_preds = pl.read_parquet(f"{shared_path}/nn_probabilistic_predictions.parquet")

# Don't need most of this, but do need the mean and std
(
    df,
    splits,
    X_train_full,
    X_train_dedupe,
    X_test,
    X_holdout,
    y_train_full,
    y_train_dedupe,
    y_test,
    y_holdout,
    y_mean,
    y_std
) = preprocess_data(args)

print("\nPAIRED HYPOTHESIS TESTS ---")


for name, preds in [
    ("Linear Regression", linreg_preds),
    ("Point NN", nn_point_preds),
    ("Probabilistic NN", nn_prob_preds)
]:
    holdout = preds.filter(pl.col("Split") == "Holdout")

    # Compare predictions
    pred_test = ttest_rel(
        holdout["Full"].to_numpy(),
        holdout["Dedupe"].to_numpy()
    )

    # Compare absolute errors
    full_error = np.abs(holdout["Actual"] - holdout["Full"])
    dedupe_error = np.abs(holdout["Actual"] - holdout["Dedupe"])

    error_test = ttest_rel(
        full_error.to_numpy(),
        dedupe_error.to_numpy()
    )

    alpha = 0.05
    tests = 6
    updated_alpha = alpha / tests
    print(f"\nAlpha: {alpha}")
    print(f"Multiple Test Corrected alpha: {round(updated_alpha, 5)}")
    print(f"\n{name}")
    print(f"Prediction differences: t={pred_test.statistic:.4f}, p={pred_test.pvalue:.5f}, reject:{pred_test.pvalue < updated_alpha}")
    print(f"Absolute error differences: t={error_test.statistic:.4f}, p={error_test.pvalue:.5f}, reject:{error_test.pvalue < updated_alpha}")