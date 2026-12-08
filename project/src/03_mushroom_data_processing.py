"""
RAW DATA SOURCE: https://archive.ics.uci.edu/dataset/73/mushroom
THIS SCRIPT REPRESENTS THE CONSOLIDATED VERSION OF MULTIPLE SCRIPTS

SCRIPT 1: BRONZE DATA PROCESSING - SILVER DATA CREATION
SCRIPT 2: SILVER DATA PROCESSING - GOLD DATA CREATION
SCRIPT 3: CREATE SPLITS
"""


import polars as pl
import json
import numpy as np
from helpers.argparse import get_args
from helpers.modeling import three_way_indices

args = get_args()
write = args.write or input("Write data? (y/n): ").lower() == "y"
verbose = args.verbose or input("Verbose output? (y/n): ").lower() == "y"

print("\nSCRIPT 1 --- PROCESSING BRONZE DATA - CREATING SILVER DATA ---")
data_directory = "project/data/mushroom"
filename = "b_agaricus-lepiota"
df = pl.read_csv(f"{data_directory}/{filename}.data")

with open(f"{data_directory}/value_map.json", "r") as f:
    mapping = json.load(f)

print("\nPROCESSING DATA - ORIGINAL DATA ---")
dimensions = df.shape
print(f"Rows: {dimensions[0]}\nColumns: {dimensions[1]}")
if verbose:
    print(df.head())

print("\nINITIAL COLUMNS ---")
print(df.columns)

print("\nPROCESSED COLUMNS ---")
df.columns = list(mapping.keys())
print(df.columns)

# Uses the json map to re-assign single character values to the actual words they represent
print("\nMAPPING SINGLE LETTER CELL VALUES TO REAL VALUES ---")
df = (
    df.with_columns(
        pl.col(column).replace(mapping[column]).alias(column)
        for column in mapping
    )
)

print("\nPROCESSED DATA ---")
dimensions_new = df.shape
print(f"Rows: {dimensions_new[0]}\nColumns: {dimensions_new[1]}")
print(f"{round(dimensions_new[0]/dimensions[0] * 100, 5)}% of original {dimensions[0]} rows maintained.")
print(f"{round((dimensions_new[1])/dimensions[1] * 100, 5)}% of original {dimensions[1]} columns maintained.")

if verbose:
    print("\nPROCESSED DATA SNIPPET ---")
    print(df.glimpse())

print("\nDATA WRITE STEP ---")
if write:
    print("\nWriting silver tables")
    path = f"{data_directory}/s_mushroom.parquet"
    df.write_parquet(path)
    print(f"TABLE WRITTEN TO {path}")
else:
    print("Write is False, skipping write step")


# ------- SCRIPT 1 ENDS --------


print("\nSCRIPT 2 --- PROCESSING SILVER DATA - CREATING GOLD DATA ---")
filename = "mushroom.parquet"
df = pl.read_parquet(f"{data_directory}/s_{filename}")

if verbose:
    print("\nSILVER DATA STRUCTURE ---")
    df.glimpse()

df = (
    df
    .with_columns(
        # Boolean conversions ---
        (pl.col("poisonous") == "poisonous").alias("poisonous"),
        (pl.col("bruises") == "bruises").alias("bruises"),
        (pl.col("gill_attachment") == "attached").alias("gill_attached"),
        (pl.col("gill_spacing") == "crowded").alias("gill_spacing_crowded"),
        (pl.col("gill_size") == "narrow").alias("gill_size_narrow"),
        (pl.col("stalk_shape") == "tapering").alias("stalk_shape_tapered"),
        (pl.col("odor") != "none").alias("has_odor"),
        (pl.col("gill_color") == "buff").alias("gill_color_buff"),
        (
            pl.when(pl.col("spore_print_color").is_in(["brown", "black", "white", "chocolate"]))
            .then(pl.col("spore_print_color"))
            .otherwise(pl.lit("other"))
        ).alias("spore_print_color")
    )
    .drop(
        [
            "stalk_root",       # missing data
            "veil_type",        # column is all one value
            "gill_attachment",  # Used for gill attached
            "gill_spacing",     # Used for gill spacing crowded
            "gill_size",        # Used for gill size narrow
            "stalk_shape",      # Used for stalk shape tapered
            "gill_color",       # used for gill color buff
            "veil_color",       # No meaningful relationship with response
            "ring_number",      # Maybe revisit, but just doesn't appear meaningful enough
            "gill_attached",    # Way too sparse for attached gills, basically 50/50 for bulk of rows
            "habitat",          # Too many categories, none that really jump out
            "population",       # Potentially usable, but need to narrow down.
            "cap_color",        # Too many categories, uninformative on its own
            "odor",             # Used for has_odor
            "ring_type",        # Potentially usable, need to narrow down,
            "cap_surface",      # Meh
            "cap_shape",        # Meh,
            # Dropping the below for additional cleanup
            "stalk_surface_above_ring",
            "stalk_surface_below_ring",
            "stalk_color_above_ring",
            "stalk_color_below_ring",
        ]
    )
)

print("\nCONVERTING BOOLEANS TO INTEGERS ---")
df = (
    df
    .with_columns(
        pl.selectors.by_dtype(pl.Boolean).cast(pl.Int64)
    )
)

if verbose:
    print("\nGOLD DATA STRUCTURE ---")
    df.glimpse()

print("\nDATA WRITE STEP ---")
if write:
    print("WRITE IS TRUE - Writing gold table")
    path = f"{data_directory}/g_{filename}"
    df.write_parquet(path)
    print(f"TABLE WRITTEN TO {path}")
else:
    print("Write is False, skipping write step")


# ------- SCRIPT 2 ENDS --------


print("\nSCRIPT 3 --- PROCESSING GOLD DATA - CREATING DATA SPLITS ---")

# Helper for comparing split values
def compare_split_column_values(train, test, column_name):
    print("RUNNING compare_split_column_values")
    train_set = set(train[column_name])
    test_set = set(test[column_name])
    result = train_set == test_set
    if not result:
        print(f"FAILED - train_set <{train_set}> != test_set <{test_set}>")
    else:
        print("PASSED")

    return result

df = pl.read_parquet(f"{data_directory}/g_mushroom.parquet")

X = df.drop("poisonous")
y = df["poisonous"]

if verbose:
    print("Printing data snippet ---")
    print("\nPrinting X")
    print(X.glimpse())
    print("\nPrinting y")
    print(y)


print("\nCreating splits ---")
splits = three_way_indices(y, stratify_column=df["spore_print_color"], train_size=0.5, seed=100)
print(splits)
if verbose:
    print("\nEnsuring spore print color was stratified correctly")
    print(compare_split_column_values(df[splits["train"]], df[splits["test"]], "spore_print_color"))
    print(compare_split_column_values(df[splits["test"]], df[splits["cal"]], "spore_print_color"))

if write:
    np.savez("project/data/mushroom/splits.npz", **splits)
else:
    print("\nWRITE IS FALSE, skipping save step ---")
