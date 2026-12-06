import torch
import polars as pl
import numpy as np


def inverse_transform(y, y_std, y_mean):
    return torch.exp(y * y_std + y_mean)


def preprocess_data(args):
    """
    Extremely lazy helper for pre-processing all of the data for the energy project
    This ones annoying enough that this is helpful to do.
    Not best practice by any means, but oh well right?

    :param args: Output of get_args()
    :return: all the variables i need for modeling
    """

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

    return (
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
            mean,
            std
        )