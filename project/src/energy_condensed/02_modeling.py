"""
THIS SCRIPT REPRESENTS THE CONSOLIDATED VERSION OF 5 SEPARATE SCRIPTS
I APOLOGIZE FOR ITS SIZE

SCRIPT 1: LINEAR REGRESSION
SCRIPT 2: POINT-PREDICTION NN
SCRIPT 3: PROBABILISTIC NN
SCRIPT 4: PREDICTION EVALUATION
SCRIPT 5: FOCUSED INVESTIGATION TESTING
"""



import os

import numpy as np
import polars as pl
import torch
import torch.nn as nn
from scipy.stats import ttest_rel

from helpers.argparse import get_args
from helpers.energy_helpers import (
    inverse_transform,
    plot_nominal_vs_empirical_coverage,
    plot_prediction_intervals,
    plot_predicted_vs_observed,
    plot_uncertainty_vs_error,
)
from helpers.modeling import MLP, ProbMLP

args = get_args()
write = args.write or input("Write data? (y/n): ").lower() == "y"
verbose = args.verbose or input("Verbose output? (y/n): ").lower() == "y"

print("\nSCRIPT 1 --- LINEAR REGRESSION ---")
print("INGESTING AND PREPARING DATA ---")

path = "project/data/energy"
response = "EuiWN"
dtype = pl.Float32
df = pl.read_parquet(f"{path}/g_energy.parquet")
splits = np.load(f"{path}/splits.npz")

# Transform datasets for modeling ---
X = (
    df
    .drop([response, "ID", "index", "BuildingName", "Years", "NumYears"])
    .with_columns((pl.col("Year") - 2015).alias("Year")) # Change year to a year index
)
y = (
    df
    .select(response)
    .with_columns(pl.col(response).log().alias(response))
)

if args.verbose:
    df.glimpse()
    y.glimpse()

cat_column = "BuildingType"
# Two sets of train, 1 test, 1 holdout ---
X_train_full = X[splits["train_full"]]
X_train_dedupe = X[splits["train_deduplicated"]]
X_test = X[splits["test"]]
X_holdout = X[splits["holdout"]]

print("\nSTANDARDIZING NUMERIC COLUMNS AND HANDLING TORCH CONVERSION ---")
numeric_columns = ["BuildingAge", "TotalBuildingFloorSpace"]

means = X_train_full.select(numeric_columns).mean()
stds = X_train_full.select(numeric_columns).std()
if args.verbose:
    print("MEANS: ", means)
    print("STDS: ", stds)

def standardize_df(df, means, stds, numeric_columns):
    return df.with_columns(
        [
            ((pl.col(c) - means[c][0]) / stds[c][0]).alias(c)
            for c in numeric_columns
        ]
    )

X_train_full = (
    standardize_df(X_train_full, means, stds, numeric_columns)
    .to_dummies(columns=cat_column, drop_first=True)
    .to_torch(return_type="tensor", dtype=dtype)
)
X_train_dedupe = (
    standardize_df(X_train_dedupe, means, stds, numeric_columns)
    .to_dummies(columns=cat_column, drop_first=True)
    .to_torch(return_type="tensor", dtype=dtype)
)
X_test = (
    standardize_df(X_test, means, stds, numeric_columns)
    .to_dummies(columns=cat_column, drop_first=True)
    .to_torch(return_type="tensor", dtype=dtype)
)
X_holdout = (
    standardize_df(X_holdout, means, stds, numeric_columns)
    .to_dummies(columns=cat_column, drop_first=True)
    .to_torch(return_type="tensor", dtype=dtype)
)

y_train_full = y[splits["train_full"]].to_torch(return_type="tensor", dtype=dtype)
mean = torch.mean(y_train_full)
std = torch.std(y_train_full)
if args.verbose:
    print("RESPONSE MEAN: ", mean)
    print("RESPONSE STD: ", std)
y_train_full = (y_train_full - mean) / std
y_train_dedupe = y[splits["train_deduplicated"]].to_torch(return_type="tensor", dtype=dtype)
y_train_dedupe = (y_train_dedupe - mean) / std
y_test = y[splits["test"]].to_torch(return_type="tensor", dtype=dtype)
y_test = (y_test - mean) / std
y_holdout = y[splits["holdout"]].to_torch(return_type="tensor", dtype=dtype)
y_holdout = (y_holdout - mean) / std

y_mean = mean
y_std = std

print("\nPREPARING THE MODEL ---")
torch.manual_seed(300)

SHARED_PATH = "project/models/energy"
MODEL_A_PATH = f"{SHARED_PATH}/linreg_full.pt"
MODEL_B_PATH = f"{SHARED_PATH}/linreg_dedupe.pt"

learning_rate = 0.02
loss_fn = nn.MSELoss()
n_epochs = 3000

# Baseline ---
baseline_pred = torch.full_like(
    y_train_full,
    y_train_full.mean()
)
baseline_loss = loss_fn(baseline_pred, y_train_full)
print("Baseline MSE:", baseline_loss.item())

# Model A: Full training data ---
model_full = nn.Linear(X_train_full.shape[1], 1)
optimizer = torch.optim.SGD(model_full.parameters(), lr=learning_rate)

if os.path.exists(MODEL_A_PATH) and not write:
    print(f"Loading model from {MODEL_A_PATH}...")
    model_full.load_state_dict(torch.load(MODEL_A_PATH, weights_only=True))
else:
    print("Training full model...")
    for epoch in range(n_epochs):
        y_pred = model_full(X_train_full)
        loss = loss_fn(y_pred, y_train_full)

        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

    torch.save(model_full.state_dict(), MODEL_A_PATH)

# Model B: Deduplicated training data ---
model_dedupe = nn.Linear(X_train_dedupe.shape[1], 1)
optimizer = torch.optim.SGD(model_dedupe.parameters(), lr=learning_rate)

if os.path.exists(MODEL_B_PATH) and not write:
    print(f"Loading model from {MODEL_B_PATH}...")
    model_dedupe.load_state_dict(torch.load(MODEL_B_PATH, weights_only=True))
else:
    print("Training deduplicated model...")
    for epoch in range(n_epochs):
        y_pred = model_dedupe(X_train_dedupe)
        loss = loss_fn(y_pred, y_train_dedupe)

        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

    torch.save(model_dedupe.state_dict(), MODEL_B_PATH)

print("\nEVALUATING LINEAR REGRESSION PREDICTIONS ---")

model_full.eval()
model_dedupe.eval()

with torch.no_grad():
    pred_full_test = model_full(X_test)
    pred_full_holdout = model_full(X_holdout)

    pred_dedupe_test = model_dedupe(X_test)
    pred_dedupe_holdout = model_dedupe(X_holdout)

print("\nRescaling standardized predictions ---")
pred_full_test = inverse_transform(pred_full_test, y_mean=y_mean, y_std=y_std)
pred_full_holdout = inverse_transform(pred_full_holdout, y_mean=y_mean, y_std=y_std)
pred_dedupe_test = inverse_transform(pred_dedupe_test, y_mean=y_mean, y_std=y_std)
pred_dedupe_holdout = inverse_transform(pred_dedupe_holdout, y_mean=y_mean, y_std=y_std)

y_test_original = inverse_transform(y_test, y_mean=y_mean, y_std=y_std)
y_holdout_original = inverse_transform(y_holdout, y_mean=y_mean, y_std=y_std)

# Save predictions ---
results = pl.concat([
    pl.DataFrame({
        "ID": df[splits["test"]]["ID"],
        "Year": df[splits["test"]]["Year"],
        "Split": ["Test"] * len(splits["test"]),
        "Actual": y_test_original.flatten().numpy(),
        "Full": pred_full_test.flatten().numpy(),
        "Dedupe": pred_dedupe_test.flatten().numpy()
    }),
    pl.DataFrame({
        "ID": df[splits["holdout"]]["ID"],
        "Year": df[splits["holdout"]]["Year"],
        "Split": ["Holdout"] * len(splits["holdout"]),
        "Actual": y_holdout_original.flatten().numpy(),
        "Full": pred_full_holdout.flatten().numpy(),
        "Dedupe": pred_dedupe_holdout.flatten().numpy()
    })
])

if verbose:
    results.glimpse()

predictions_path = f"project/data/energy/linreg_predictions.parquet"
if not os.path.exists(predictions_path) or write:
    results.write_parquet(predictions_path)
    print(f"Predictions saved to {predictions_path}")
    
    
    


# ------- SCRIPT 1 ENDS --------



print("\nSCRIPT 2 --- POINT PREDICTION ---")
print("TRAINING MODELS ---")

torch.manual_seed(300)

# Initialize models
model_full = MLP(X_train_full.shape[1], [64, 32])
model_dedupe = MLP(X_train_dedupe.shape[1], [64, 32])

# Define loss function
criterion = nn.MSELoss()

# Set model paths
SHARED_PATH = "project/models/energy"
os.makedirs(SHARED_PATH, exist_ok=True)

full_path = os.path.join(SHARED_PATH, "mlp_full.pt")
dedupe_path = os.path.join(SHARED_PATH, "mlp_dedupe.pt")

if write:
    # Train full model
    optimizer = torch.optim.SGD(model_full.parameters(), lr=0.02)

    for epoch in range(3000):
        model_full.train()
        optimizer.zero_grad()

        predictions = model_full(X_train_full)
        loss = criterion(predictions, y_train_full)

        loss.backward()
        optimizer.step()

        # Print progress
        if (epoch + 1) % 500 == 0:
            print(f"Epoch {epoch + 1:3d} | Loss: {loss.item():.4f}")

    # Train deduplicated model
    optimizer = torch.optim.SGD(model_dedupe.parameters(), lr=0.02)

    for epoch in range(3000):
        model_dedupe.train()
        optimizer.zero_grad()

        predictions = model_dedupe(X_train_dedupe)
        loss = criterion(predictions, y_train_dedupe)

        loss.backward()
        optimizer.step()

        if (epoch + 1) % 500 == 0:
            print(f"Epoch {epoch + 1:3d} | Loss: {loss.item():.4f}")

    # Save models
    torch.save(model_full.state_dict(), full_path)
    torch.save(model_dedupe.state_dict(), dedupe_path)

else:
    # Load saved models
    print("LOADING PRE-TRAINED POINT PREDICTION MODELS")
    model_full.load_state_dict(torch.load(full_path, weights_only=True))
    model_dedupe.load_state_dict(torch.load(dedupe_path, weights_only=True))

print("\nEVALUATING POINT PREDICTIONS ---")

model_full.eval()
model_dedupe.eval()

with torch.no_grad():
    pred_full_test = model_full(X_test)
    pred_full_holdout = model_full(X_holdout)

    pred_dedupe_test = model_dedupe(X_test)
    pred_dedupe_holdout = model_dedupe(X_holdout)

print("\nRescaling standardized predictions ---")
pred_full_test = inverse_transform(pred_full_test, y_mean=y_mean, y_std=y_std)
pred_full_holdout = inverse_transform(pred_full_holdout, y_mean=y_mean, y_std=y_std)
pred_dedupe_test = inverse_transform(pred_dedupe_test, y_mean=y_mean, y_std=y_std)
pred_dedupe_holdout = inverse_transform(pred_dedupe_holdout, y_mean=y_mean, y_std=y_std)

y_test_original = inverse_transform(y_test, y_mean=y_mean, y_std=y_std)
y_holdout_original = inverse_transform(y_holdout, y_mean=y_mean, y_std=y_std)

# Save predictions ---
results = pl.concat([
    pl.DataFrame({
        "ID": df[splits["test"]]["ID"],
        "Year": df[splits["test"]]["Year"],
        "Split": ["Test"] * len(splits["test"]),
        "Actual": y_test_original.flatten().numpy(),
        "Full": pred_full_test.flatten().numpy(),
        "Dedupe": pred_dedupe_test.flatten().numpy()
    }),
    pl.DataFrame({
        "ID": df[splits["holdout"]]["ID"],
        "Year": df[splits["holdout"]]["Year"],
        "Split": ["Holdout"] * len(splits["holdout"]),
        "Actual": y_holdout_original.flatten().numpy(),
        "Full": pred_full_holdout.flatten().numpy(),
        "Dedupe": pred_dedupe_holdout.flatten().numpy()
    })
])

if verbose:
    results.glimpse()

predictions_path = f"project/data/energy/nn_point_predictions.parquet"
if not os.path.exists(predictions_path) or write:
    results.write_parquet(predictions_path)
    print(f"Predictions saved to {predictions_path}")
    


# ------- SCRIPT 2 ENDS --------




print("\nSCRIPT 3 --- PROBABILISTIC MODELING ---")
print("TRAINING MODELS ---")

torch.manual_seed(300)

# Initialize models
model_full = ProbMLP(X_train_full.shape[1], [64, 32])
model_dedupe = ProbMLP(X_train_dedupe.shape[1], [64, 32])

# Define loss function
criterion = nn.GaussianNLLLoss()

# Set model paths
SHARED_PATH = "project/models/energy"
os.makedirs(SHARED_PATH, exist_ok=True)

full_path = os.path.join(SHARED_PATH, "probmlp_full.pt")
dedupe_path = os.path.join(SHARED_PATH, "probmlp_dedupe.pt")
learning_rate = 0.02
epochs = 3000
print_steps = 10

if write:
    # Train full model
    print("\nTraining the full model ---")
    optimizer = torch.optim.SGD(model_full.parameters(), lr=learning_rate)

    for epoch in range(epochs):
        model_full.train()
        optimizer.zero_grad()

        mean, var = model_full(X_train_full)
        loss = criterion(mean, y_train_full, var)

        loss.backward()
        optimizer.step()

        if (epoch + 1) % (epochs / print_steps) == 0:
            print(f"Epoch {epoch + 1:3d} | Loss: {loss.item():.4f}")

    print("\nTraining the deduplicated model ---")
    optimizer = torch.optim.SGD(model_dedupe.parameters(), lr=learning_rate)

    for epoch in range(epochs):
        model_dedupe.train()
        optimizer.zero_grad()

        mean, var = model_dedupe(X_train_dedupe)
        loss = criterion(mean, y_train_dedupe, var)

        loss.backward()
        optimizer.step()

        if (epoch + 1) % (epochs / print_steps) == 0:
            print(f"Epoch {epoch + 1:3d} | Loss: {loss.item():.4f}")

    # Save models
    torch.save(model_full.state_dict(), full_path)
    torch.save(model_dedupe.state_dict(), dedupe_path)

else:
    # Load saved models
    model_full.load_state_dict(torch.load(full_path, weights_only=True))
    model_dedupe.load_state_dict(torch.load(dedupe_path, weights_only=True))


print("\nEVALUATING PROBABILISTIC PREDICTIONS ---")

model_full.eval()
model_dedupe.eval()

with torch.no_grad():
    # Full model
    mu_full_test, var_full_test = model_full(X_test)
    mu_full_holdout, var_full_holdout = model_full(X_holdout)

    # Deduplicated model
    mu_dedupe_test, var_dedupe_test = model_dedupe(X_test)
    mu_dedupe_holdout, var_dedupe_holdout = model_dedupe(X_holdout)

# Convert conditional means to original-scale arithmetic means
pred_full_test = torch.exp(
    y_mean + y_std * mu_full_test + 0.5 * (y_std ** 2) * var_full_test
)
pred_full_holdout = torch.exp(
    y_mean + y_std * mu_full_holdout + 0.5 * (y_std ** 2) * var_full_holdout
)

pred_dedupe_test = torch.exp(
    y_mean + y_std * mu_dedupe_test + 0.5 * (y_std ** 2) * var_dedupe_test
)
pred_dedupe_holdout = torch.exp(
    y_mean + y_std * mu_dedupe_holdout + 0.5 * (y_std ** 2) * var_dedupe_holdout
)

# Rescale observed responses
y_test_original = inverse_transform(y_test, y_mean=y_mean, y_std=y_std)
y_holdout_original = inverse_transform(y_holdout, y_mean=y_mean, y_std=y_std)

# Save predictions and distribution parameters
results = pl.concat([
    pl.DataFrame({
        "ID": df[splits["test"]]["ID"],
        "Year": df[splits["test"]]["Year"],
        "Split": ["Test"] * len(splits["test"]),
        "Actual": y_test_original.flatten().numpy(),
        "Actual_Std": y_test.flatten().numpy(),
        "Full": pred_full_test.flatten().numpy(),
        "Full_Mu": mu_full_test.flatten().numpy(),
        "Full_Var": var_full_test.flatten().numpy(),
        "Dedupe": pred_dedupe_test.flatten().numpy(),
        "Dedupe_Mu": mu_dedupe_test.flatten().numpy(),
        "Dedupe_Var": var_dedupe_test.flatten().numpy()
    }),
    pl.DataFrame({
        "ID": df[splits["holdout"]]["ID"],
        "Year": df[splits["holdout"]]["Year"],
        "Split": ["Holdout"] * len(splits["holdout"]),
        "Actual": y_holdout_original.flatten().numpy(),
        "Actual_Std": y_holdout.flatten().numpy(),
        "Full": pred_full_holdout.flatten().numpy(),
        "Full_Mu": mu_full_holdout.flatten().numpy(),
        "Full_Var": var_full_holdout.flatten().numpy(),
        "Dedupe": pred_dedupe_holdout.flatten().numpy(),
        "Dedupe_Mu": mu_dedupe_holdout.flatten().numpy(),
        "Dedupe_Var": var_dedupe_holdout.flatten().numpy()
    })
])

if verbose:
    results.glimpse()

predictions_path = "project/data/energy/nn_probabilistic_predictions.parquet"
if not os.path.exists(predictions_path) or write:
    results.write_parquet(predictions_path)
    print(f"Predictions saved to {predictions_path}")



# ------- SCRIPT 3 ENDS --------




print("\nSCRIPT 4 --- EVALUATE PREDICTIONS ---")
print("\nLOAD IN DATA AND PREDICTIONS ---")
shared_path = "project/data/energy"
linreg_preds = pl.read_parquet(f"{shared_path}/linreg_predictions.parquet")
nn_point_preds = pl.read_parquet(f"{shared_path}/nn_point_predictions.parquet")
nn_prob_preds = pl.read_parquet(f"{shared_path}/nn_probabilistic_predictions.parquet")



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
if not os.path.exists(metrics_path) or write:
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
if not os.path.exists(interval_path) or write:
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



# ------- SCRIPT 4 ENDS --------



print("\nSCRIPT 5 --- FOCUSED INVESTIGATION ---")
print("\nLOAD IN DATA AND PREDICTIONS ---")
shared_path = "project/data/energy"
linreg_preds = pl.read_parquet(f"{shared_path}/linreg_predictions.parquet")
nn_point_preds = pl.read_parquet(f"{shared_path}/nn_point_predictions.parquet")
nn_prob_preds = pl.read_parquet(f"{shared_path}/nn_probabilistic_predictions.parquet")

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