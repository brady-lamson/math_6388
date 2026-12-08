"""
RAW DATA SOURCE: https://catalog.data.gov/dataset/building-energy-benchmarking-data-2015-present
THIS SCRIPT REPRESENTS THE CONSOLIDATED VERSION OF MULTIPLE SCRIPTS

SCRIPT 1: BRONZE DATA PROCESSING - SILVER DATA CREATION
SCRIPT 2: SILVER DATA PROCESSING - GOLD DATA CREATION
SCRIPT 3: CREATE SPLITS

These scripts use slightly different methods for processing the data. A mix of polars and duckdb
Which tool I used was entirely based on how convenient each was at the time.
duckdb was used in script 3 as handling all the set requirements made more sense to me in SQL.
"""

import polars as pl
from helpers.argparse import get_args
import duckdb
import numpy as np
from sklearn.model_selection import train_test_split

args = get_args()
write = args.write or input("Write data? (y/n): ").lower() == "y"
verbose = args.verbose or input("Verbose output? (y/n): ").lower() == "y"

print("\nSCRIPT 1 --- PROCESSING BRONZE DATA - CREATING SILVER DATA ---")
data_directory = "project/data/energy"
data_path = f"{data_directory}/b_seattle_energy_benchmark.csv"
print(f"READING DATA FROM {data_path}")
df = pl.read_csv(data_path, infer_schema_length=10000)

print("\nPROCESSING DATA - ORIGINAL DATA ---")
dimensions = df.shape
print(f"Rows: {dimensions[0]}\nColumns: {dimensions[1]}")
if verbose:
    print(df.head())

print("\nINITIAL COLUMNS ---")
print(df.columns)

columns = [
    "OSEBuildingID",
    "DataYear",
    "BuildingName",
    "BuildingType",
    "Neighborhood",
    "YearBuilt",
    "NumberofFloors",
    "NumberofBuildings",
    "PropertyGFABuildings",
    "EPAPropertyType",
    "SiteEUI(kBtu/sf)",
    "SiteEUIWN(kBtu/sf)"
]
df = (
    df
    .filter(
        (pl.col("Demolished") == "false") &
        (pl.col("SiteEUI(kBtu/sf)").is_not_null()) &
        (pl.col("SiteEUIWN(kBtu/sf)").is_not_null())
    )
    .select(columns)
    .rename({
        "SiteEUI(kBtu/sf)": "EUI",
        "SiteEUIWN(kBtu/sf)": "EUI_WN",
        "OSEBuildingID": "ID",
        "DataYear": "Year"
    })
    .with_columns(
        # Process numeric columns read in as strings due to commas
        (pl.col("PropertyGFABuildings").str.replace_all(pattern=",", value="").cast(pl.Int64).alias("PropertyGFABuildings")),
        (pl.col("EUI").str.replace_all(pattern=",", value="").cast(pl.Float32).alias("EUI")),
        (pl.col("EUI_WN").str.replace_all(pattern=",", value="").cast(pl.Float32).alias("EUI_WN")),
        # Some year columns for purely diagnostic purposes
        (pl.col("Year") == 2025).alias("Year2025"),
        pl.concat_list(
            pl.col("Year").sort().implode().over("ID")
        ).alias("Years"),
    )
    .with_columns((pl.col("Years").list.len()).alias("NumYears"))
)
num_columns_added = 3 # hard coded, for reporting later

print("\nCOLUMNS NARROWED DOWN ---")
print(df.columns)

grain = ["ID", "Year"]
print(f"\nChecking for duplicates at expected grain: <{grain}>")
dupes = (
    df
    .group_by(grain)
    .len()
    .sort("len", descending=True)
    .filter(pl.col("len") > 1)
)

if dupes.shape[0] > 0:
    print("[FAIL] Duplicates found ---")
    print(dupes)
else:
    print("[PASSED] No duplicates found")

print("\nPROCESSED DATA ---")
dimensions_new = df.shape
print(f"Rows: {dimensions_new[0]}\nColumns: {dimensions_new[1]}\nNew Columns: {num_columns_added}")
print(f"{round(dimensions_new[0]/dimensions[0] * 100, 5)}% of original {dimensions[0]} rows maintained.")
print(f"{round((dimensions_new[1] - num_columns_added)/dimensions[1] * 100, 5)}% of original {dimensions[1]} columns maintained.")

if verbose:
    df.glimpse()

print("\nDATA WRITE STEP ---")
if write:
    print("\nWriting silver tables")
    path = f"{data_directory}/s_energy.parquet"
    df.write_parquet(path)
    print(f"TABLE WRITTEN TO {path}")
else:
    print("Write is False, skipping write step")


# ------- SCRIPT 1 ENDS --------


print("\nSCRIPT 2 --- PROCESSING SILVER DATA - CREATING GOLD DATA ---")
filename = "energy.parquet"
data_path = f"{data_directory}/s_{filename}"
print(f"READING DATA FROM {data_path}")

df = pl.read_parquet(data_path)

if verbose:
    print("\nSILVER DATA STRUCTURE ---")
    df.glimpse()

unique_ids = df.select("ID").unique()
print(f"Number of unique IDs: {len(unique_ids)}")

print("\nDATA PROCESSING ---")
# Do some mutations for modeling, remove junk data, and prepare for splitting
df = duckdb.sql(
    """
    SELECT
        ID
        , BuildingName
        , EUI_WN AS EuiWN
        , Year
        , Years
        , NumYears
        , Year - YearBuilt AS BuildingAge
        , PropertyGFABuildings AS TotalBuildingFloorSpace
        , CASE WHEN NumberofFloors > 1 THEN 1 ELSE 0 END AS HasMultipleFloors
        , CASE WHEN NumberofBuildings > 1 THEN 1 ELSE 0 END AS HasMultipleBuildings
        , CASE
            WHEN BuildingType LIKE 'Multifamily%' THEN 'MultiFamily'
            ELSE BuildingType
        END AS BuildingType
    FROM df
    -- Below filters remove some suspected junk rows
    WHERE NumberofFloors > 0
    AND NumberofBuildings > 0
    AND PropertyGFABuildings < 10000000 -- Remove a single problematic outlier
    AND EUI_WN < 300 -- Removes extreme values ruining predictions
    """
).pl().with_row_index()

if verbose:
    df.glimpse()

if write:
    path = f"{data_directory}/g_{filename}"
    print(f"\nWRITING DATASETS TO {path} ---")
    df.write_parquet(path)



# ------- SCRIPT 2 ENDS --------



print("\nSCRIPT 3 --- PROCESSING GOLD DATA - CREATING DATA SPLITS ---")
data_path = f"{data_directory}/g_{filename}"
print(f"READING DATA FROM {data_path}")
df = pl.read_parquet(data_path)

print("\nPREPARING IDS FOR SPLITS ---")
eligible_ids = duckdb.sql(
    """
    SELECT
        ID
        , BuildingType
    FROM df
    WHERE Year == 2025
    AND NumYears > 1
    """
).pl()

ids_2025_only = duckdb.sql(
    """
    SELECT ID
    FROM df
    WHERE Year == 2025
    AND NumYears == 1
    """
).pl()

modeling_ids, holdout_ids = train_test_split(eligible_ids.select("ID"), test_size=0.2, random_state=100, stratify=eligible_ids.select("BuildingType"))

holdout_ids = pl.concat([holdout_ids, ids_2025_only])

print("\nPROCESSING SPLITS ---")
# Can't do a semi join on modeling ids as it doesnt contain all IDs we can use for training
# Such as those w/ no 2025 data
# So we just have to ensure we aren't using any IDs from the holdout set
train_full = duckdb.sql(
    """
    SELECT
        df.*
        EXCLUDE(df.Years, df.NumYears)
    FROM df
    ANTI JOIN holdout_ids USING(ID)
    WHERE Year < 2025
    """
).pl()

train_deduplicated = duckdb.sql(
    """
    WITH randomized_index AS (
        SELECT
            *
            , RANDOM() AS rand
        FROM train_full
    )
    SELECT
        *
        EXCLUDE(rand)
    FROM randomized_index
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY ID
        ORDER BY rand
    ) = 1
    """
).pl()

test = duckdb.sql(
    """
    SELECT
        df.*
        EXCLUDE(df.Years, df.NumYears)
    FROM df
    SEMI JOIN modeling_ids USING(ID)
    WHERE Year = 2025
    """
).pl()

holdout = duckdb.sql(
    """
    SELECT
        df.*
        EXCLUDE(df.Years, df.NumYears)
    FROM df
    SEMI JOIN holdout_ids USING(ID)
    WHERE Year = 2025
    """
).pl()

print("\nSPLITS PROCESSED ---")
if verbose:
    print("\nSHOWING ALL DATASETS ---")
    print("Full training set")
    train_full.glimpse()
    print("Deduplicated training set")
    train_deduplicated.glimpse()
    print("Testing set")
    test.glimpse()
    print("Holdout set")
    holdout.glimpse()

for name, data in {
    "train_full": train_full,
    "train_deduplicated": train_deduplicated,
    "test": test,
    "holdout": holdout
}.items():
    print(f"{name}: {data.shape}")

splits = {
    "train_full": train_full["index"],
    "train_deduplicated": train_deduplicated["index"],
    "test": test["index"],
    "holdout": holdout["index"]
}

print("\nRUNNING VALIDATION TESTS ---")
# Generated by chatgpt
# Deduplicated train set should contain one row per id
assert train_deduplicated["ID"].n_unique() == train_deduplicated.height

# Train full should contain no ids from holdout
assert train_full.join(
    holdout, on="ID", how="inner"
).is_empty()

# Test should contain no ids from holdout
assert test.join(
    holdout, on="ID", how="inner"
).is_empty()

# Test and holdout should only have 2025 entries
assert test["Year"].unique().to_list() == [2025]
assert holdout["Year"].unique().to_list() == [2025]

# Check row index behavior, generated by me
assert set(splits["train_full"]).isdisjoint(splits["holdout"]) # No rows from holdout in train full
assert set(splits["train_full"]).isdisjoint(splits["test"])
assert set(splits["test"]).isdisjoint(splits["holdout"])
assert set(splits["train_deduplicated"]).issubset(splits["train_full"])

if write:
    path = f"{data_directory}/splits.npz"
    print(f"\nWRITING SPLITS TO <{path}>")
    np.savez(path, **splits)
else:
    print("Skipping write step")