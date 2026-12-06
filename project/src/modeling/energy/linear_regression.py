# NOTE: USE NB2 IN LECTURE NOTEBOOKS FOR REFERENCE

import torch
import torch.nn as nn
import polars as pl
from helpers.argparse import get_args
from helpers.energy_helpers import preprocess_data, inverse_transform
import os

args = get_args()

print("INGESTING AND PREPARING DATA ---")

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

if os.path.exists(MODEL_A_PATH) and not args.write:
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

if os.path.exists(MODEL_B_PATH) and not args.write:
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

if args.verbose:
    results.glimpse()

predictions_path = f"project/data/energy/linreg_predictions.parquet"
if not os.path.exists(predictions_path) or args.write:
    results.write_parquet(predictions_path)
    print(f"Predictions saved to {predictions_path}")