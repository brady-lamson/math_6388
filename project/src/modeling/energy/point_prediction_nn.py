import torch
import torch.nn as nn
import polars as pl
from helpers.argparse import get_args
from helpers.energy_helpers import preprocess_data, inverse_transform
from helpers.modeling import MLP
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

print("TRAINING POINT-PREDICTION MODELS ---")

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

if args.write:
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

if args.verbose:
    results.glimpse()

predictions_path = f"project/data/energy/nn_point_predictions.parquet"
if not os.path.exists(predictions_path) or args.write:
    results.write_parquet(predictions_path)
    print(f"Predictions saved to {predictions_path}")