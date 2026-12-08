# MATH 6388 - Statistical & Machine Learning

[Repository Link](https://github.com/brady-lamson/math_6388)

## Overview

This repository contains coursework and the final project for MATH 6388 (Statistical & Machine Learning), Fall 2026.

The final project examines two prediction problems:

- **Regression:** Predicting building energy-use intensity using Seattle's Building Energy Benchmarking dataset. Compares linear regression, point-prediction neural networks, and probabilistic neural networks.
- **Classification:** Predicting mushroom toxicity using the UCI Mushroom dataset. Compares logistic regression and neural network classifiers, including temperature scaling for probability calibration.

Models are implemented in PyTorch, with supporting data processing, evaluation, and visualization in Python.

## Repository Navigation

- `src/` - Python source code and shared helpers.
  - `helpers/` - Reusable modeling, evaluation, and plotting functions.
- `project/` - Main directory of the project
- `project/data/` - Project datasets, processed data, and train/test splits.
- `project/models/` - Saved model weights.
- `pyproject.toml` - Project configuration and dependencies.
- `poetry.lock` - Locked dependency versions.

## Setup

This project uses [Poetry](https://python-poetry.org/) for dependency management and requires Python 3.13.

Clone the repository and navigate to its root directory:

```bash
git clone https://github.com/brady-lamson/math_6388.git
cd math_6388
```

Install dependencies:

```bash
poetry install
```

Activate the virtual environment:

```bash
poetry env activate
```

Run commands directly through Poetry:

```bash
poetry run python <script.py>
```

## Running the Project Scripts

### 1. Setup

From the repository root, install dependencies:

```bash
poetry install
```

### 2. Source Data

Both raw datasets are included in the repository, so no separate downloads are necessary.

- **Energy:** `project/data/energy/b_seattle_energy_benchmark.csv` ([Original source](https://catalog.data.gov/dataset/building-energy-benchmarking-data-2015-present))
- **Mushroom:** `project/data/mushroom/b_agaricus-lepiota.data` ([Original source](https://archive.ics.uci.edu/dataset/73/mushroom))

If downloads are required, please put the raw data in `projects/data` in the format specified in this README. File names may need to be renamed to align with the project structure. 

### 3. Run Scripts

Run the scripts from the repository root, in the following order:

```bash
# Energy regression
poetry run python project/src/01_energy_data_processing.py -w
poetry run python project/src/02_energy_modeling.py -w

# Mushroom classification
poetry run python project/src/03_mushroom_data_processing.py -w
poetry run python project/src/04_mushroom_modeling.py -w
```

The `-w` flag enables writing processed data, predictions, and model weights. It also triggers model training rather than loading existing weights.

All generated files are saved under `project/data/` and `project/models/`.