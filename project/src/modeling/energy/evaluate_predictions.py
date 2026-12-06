import polars as pl
from helpers.argparse import get_args
from helpers.energy_helpers import preprocess_data
import os
import numpy as np
from helpers.energy_helpers import (
    plot_predicted_vs_observed,
    plot_prediction_intervals,
    plot_nominal_vs_empirical_coverage,
    plot_uncertainty_vs_error
)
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



def regression_metrics(actual, predicted):
    error = actual - predicted

    return {
        "RMSE": np.sqrt(np.mean(error ** 2)),
        "MAE": np.mean(np.abs(error))
    }

def gaussian_nll(actual, mu, var):
    return np.mean(
        0.5 * (np.log(2 * np.pi * var) + ((actual - mu) ** 2) / var)
    )


print("\nEVALUATING REGRESSION MODELS ---")

prediction_sets = [
    ("Linear Regression", linreg_preds, False),
    ("Point NN", nn_point_preds, False),
    ("Probabilistic NN", nn_prob_preds, True)
]

results = []

for model_name, data, probabilistic in prediction_sets:
    for split in data["Split"].unique().to_list():

        subset = data.filter(pl.col("Split") == split)
        actual = subset["Actual"].to_numpy()

        for training in ["Full", "Dedupe"]:

            predicted = subset[training].to_numpy()

            metrics = regression_metrics(actual, predicted)

            result = {
                "Split": split,
                "Model": model_name,
                "Training": training,
                **metrics
            }

            if probabilistic:
                mu = subset[f"{training}_Mu"].to_numpy()
                var = subset[f"{training}_Var"].to_numpy()
                actual_std = subset["Actual_Std"].to_numpy()

                result["NLL"] = gaussian_nll(actual_std, mu, var)

            results.append(result)

metrics_df = pl.DataFrame(results).sort(
    ["Split", "Model", "Training"]
)

print(metrics_df)

metrics_path = "project/data/energy/metrics.csv"
if not os.path.exists(metrics_path) or args.write:
    metrics_df.write_csv(metrics_path)
    print(f"Metrics saved to {metrics_path}")


from statistics import NormalDist

print("\nEVALUATING PREDICTION INTERVALS ---")

interval_results = []

for split in nn_prob_preds["Split"].unique().to_list():

    subset = nn_prob_preds.filter(pl.col("Split") == split)
    actual = subset["Actual"].to_numpy()

    for training in ["Full", "Dedupe"]:

        mu = subset[f"{training}_Mu"].to_numpy()
        var = subset[f"{training}_Var"].to_numpy()

        for level in [0.80, 0.90, 0.95]:

            z = NormalDist().inv_cdf((1 + level) / 2)

            lower = np.exp(
                float(y_mean) + float(y_std) * (mu - z * np.sqrt(var))
            )

            upper = np.exp(
                float(y_mean) + float(y_std) * (mu + z * np.sqrt(var))
            )

            coverage = np.mean((actual >= lower) & (actual <= upper))
            width = np.mean(upper - lower)

            interval_results.append({
                "Split": split,
                "Training": training,
                "Level": level,
                "Coverage": coverage,
                "Width": width
            })

interval_df = pl.DataFrame(interval_results).sort(
    ["Split", "Training", "Level"]
)

print(interval_df)
interval_path = "project/data/energy/intervals.csv"
if not os.path.exists(interval_path) or args.write:
    interval_df.write_csv(interval_path)
    print(f"Intervals saved to {interval_path}")


print("\nPLOTTING RESULTS ---")

image_path = "project/images/energy"

prediction_data = {
    "Linear Regression": linreg_preds,
    "Point NN": nn_point_preds,
    "Probabilistic NN": nn_prob_preds
}

plot_predicted_vs_observed(prediction_data, image_path)
plot_prediction_intervals(nn_prob_preds, y_mean, y_std, image_path)
plot_nominal_vs_empirical_coverage(interval_df, image_path)
plot_uncertainty_vs_error(nn_prob_preds, image_path)
