# APTOS 2019 Blindness Detection Dataset

## Dataset Overview

This project uses the **APTOS 2019 Blindness Detection** dataset for developing and evaluating a CNN-based diabetic retinopathy screening model.

- **Source:** [Kaggle – APTOS 2019 Blindness Detection](https://www.kaggle.com/competitions/aptos2019-blindness-detection/data)
- **Task:** Diabetic Retinopathy Severity Classification
- **Input:** Retinal fundus images
- **Output:** Five severity classes (0–4)

## Class Labels

| Label | Severity |
|---|---|
| 0 | No DR |
| 1 | Mild |
| 2 | Moderate |
| 3 | Severe |
| 4 | Proliferative DR |

## Expected Directory Structure

```text
dataset/
├── train.csv
├── train_images/
└── README.md
```

## Dataset Access

1. Sign in to Kaggle.
2. Open the APTOS 2019 competition page.
3. Accept the competition rules.
4. Download the training CSV and training images.
5. Extract the images into the `train_images` folder.

## Usage

The training dataset will be used for:
- Dataset exploration and class distribution analysis.
- Retinal image preprocessing.
- MobileNetV2 model training.
- Model evaluation and performance comparison.

## Important Notes

- The original dataset will not be uploaded to this GitHub repository.
- Dataset usage must comply with Kaggle's competition rules.
- Model predictions are intended for screening support and not as a substitute for professional medical diagnosis.

**Current Status:** Dataset download and preparation pending.
