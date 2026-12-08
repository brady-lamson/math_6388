"""
THIS SCRIPT CONTAINS HELPERS FOR RUNNING THE ENERGY SCRIPTS
ALL OF THEM ARE CREATED BY CHATGPT JUST TO SAVE ON TIME
THEY'RE HIDEOUS, UNOPTIMIZED, AND AWKWARD TO READ
THEY'RE REALLY JUST FOR PLOTS THOUGH
"""


import torch
import os
import numpy as np
import polars as pl
import matplotlib.pyplot as plt
from statistics import NormalDist

def inverse_transform(y, y_std, y_mean):
    return torch.exp(y * y_std + y_mean)

def plot_predicted_vs_observed(prediction_data, image_path):
    os.makedirs(image_path, exist_ok=True)

    fig, axes = plt.subplots(2, 3, figsize=(15, 9))

    for row, split in enumerate(["Test", "Holdout"]):
        for col, (model_name, predictions) in enumerate(prediction_data.items()):
            ax = axes[row, col]

            subset = predictions.filter(pl.col("Split") == split)

            actual = subset["Actual"].to_numpy()
            full = subset["Full"].to_numpy()
            dedupe = subset["Dedupe"].to_numpy()

            ax.scatter(actual, full, alpha=0.35, s=10, label="Full")
            ax.scatter(actual, dedupe, alpha=0.35, s=10, label="Dedupe")

            limits = np.concatenate([actual, full, dedupe])
            upper = np.percentile(limits, 99)

            ax.plot([0, upper], [0, upper], "k--", label="Perfect prediction")

            ax.set_xlim(0, upper)
            ax.set_ylim(0, upper)
            ax.set_aspect("equal", adjustable="box")

            ax.set_title(f"{model_name} - {split}")
            ax.set_xlabel("Observed EUIWN")
            ax.set_ylabel("Predicted EUIWN")
            ax.legend()

    plt.tight_layout()
    plt.savefig(f"{image_path}/predicted_vs_observed.png", dpi=300)
    plt.show()


def plot_prediction_intervals(
    nn_prob_preds, y_mean, y_std, image_path, n=10, seed=102
):
    os.makedirs(image_path, exist_ok=True)

    sample = (
        nn_prob_preds
        .filter(pl.col("Split") == "Test")
        .sample(n=n, seed=seed)
        .sort("Actual")
    )

    actual = sample["Actual"].to_numpy()
    y = np.arange(n)

    levels = [0.80, 0.90, 0.95]
    offsets = [-0.2, 0, 0.2]

    colors = {
        0.80: "tab:blue",
        0.90: "tab:orange",
        0.95: "tab:green"
    }

    fig, axes = plt.subplots(1, 2, figsize=(14, 8), sharey=True)

    for ax, training, title in zip(
        axes,
        ["Full", "Dedupe"],
        ["Full Training Data", "Deduplicated Training Data"]
    ):
        mu = sample[f"{training}_Mu"].to_numpy()
        var = sample[f"{training}_Var"].to_numpy()
        sd = np.sqrt(var)

        for level, offset in zip(levels, offsets):
            z = NormalDist().inv_cdf((1 + level) / 2)

            lower = np.exp(y_mean + y_std * (mu - z * sd))
            upper = np.exp(y_mean + y_std * (mu + z * sd))

            ax.hlines(
                y + offset,
                lower,
                upper,
                linewidth=2,
                color=colors[level],
                label=f"{int(level * 100)}% interval"
            )

        ax.scatter(actual, y, color="black", s=20, label="Observed")

        ax.set_title(title)
        ax.set_xlabel("EUIWN (kBtu/sf)")
        ax.set_yticks(y)
        ax.grid(axis="x", alpha=0.3)
        ax.legend()

    axes[0].set_ylabel("Test observation")

    plt.tight_layout()
    plt.savefig(f"{image_path}/prediction_intervals.png", dpi=300)
    plt.show()


def plot_nominal_vs_empirical_coverage(interval_df, image_path):
    os.makedirs(image_path, exist_ok=True)

    fig, axes = plt.subplots(1, 2, figsize=(10, 5), sharex=True, sharey=True)

    for ax, split in zip(axes, ["Test", "Holdout"]):
        for training in ["Full", "Dedupe"]:

            subset = (
                interval_df
                .filter(
                    (pl.col("Split") == split) &
                    (pl.col("Training") == training)
                )
                .sort("Level")
            )

            nominal = subset["Level"].to_numpy()
            empirical = subset["Coverage"].to_numpy()

            ax.plot(
                nominal,
                empirical,
                marker="o",
                label=training
            )

        ax.plot([0, 1], [0, 1], "k--", label="Ideal")

        ax.set_title(split)
        ax.set_xlabel("Nominal Coverage")
        ax.set_xlim(0.75, 1.0)
        ax.set_ylim(0.75, 1.0)
        ax.grid(alpha=0.3)
        ax.legend()

    axes[0].set_ylabel("Empirical Coverage")

    plt.tight_layout()
    plt.savefig(f"{image_path}/nominal_vs_empirical_coverage.png", dpi=300)
    plt.show()


def plot_uncertainty_vs_error(nn_prob_preds, image_path):
    os.makedirs(image_path, exist_ok=True)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharex=True, sharey=True)

    for ax, split in zip(axes, ["Test", "Holdout"]):

        subset = nn_prob_preds.filter(pl.col("Split") == split)

        for training in ["Full", "Dedupe"]:

            mu = subset[f"{training}_Mu"].to_numpy()
            var = subset[f"{training}_Var"].to_numpy()
            actual = subset["Actual_Std"].to_numpy()

            predicted_sd = np.sqrt(var)
            errors = actual - mu

            order = np.argsort(predicted_sd)
            predicted_sd = predicted_sd[order]
            errors = errors[order]

            sd_bins = np.array_split(predicted_sd, 10)
            error_bins = np.array_split(errors, 10)

            mean_sd = [np.mean(b) for b in sd_bins]
            bin_rmse = [np.sqrt(np.mean(b ** 2)) for b in error_bins]

            ax.plot(
                mean_sd,
                bin_rmse,
                marker="o",
                label=training
            )

        upper = ax.get_xlim()[1]
        ax.plot([0, upper], [0, upper], "k--", label="Ideal")

        ax.set_title(split)
        ax.set_xlabel("Mean Predicted Standard Deviation")
        ax.grid(alpha=0.3)
        ax.legend()

    axes[0].set_ylabel("Observed RMSE")

    plt.tight_layout()
    plt.savefig(f"{image_path}/uncertainty_vs_error.png", dpi=300)
    plt.show()
