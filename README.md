# MATH 6388 - Statistical & Machine Learning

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