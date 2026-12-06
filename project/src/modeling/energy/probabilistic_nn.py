import torch
import torch.nn as nn
import polars as pl
from helpers.argparse import get_args
from helpers.energy_helpers import preprocess_data, inverse_transform
from helpers.modeling import ProbMLP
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

print("TRAINING PROBABILISTIC MODELS ---")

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

if args.write:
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

if args.verbose:
    results.glimpse()

predictions_path = "project/data/energy/nn_probabilistic_predictions.parquet"
if not os.path.exists(predictions_path) or args.write:
    results.write_parquet(predictions_path)
    print(f"Predictions saved to {predictions_path}")
