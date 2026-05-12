# ATSPM Traffic Digital Twin

## 1) Data folder

This project expects a top-level `data/` directory.

- Create (or copy) `data/` at the repository root.
- Place county subfolders and files inside it.

Example:

```
ATSPM_Traffic_Digital_Twin/
  data/
    Seminole/
      atspm-2024-10-17.csv
      MAPPINGS_DET_INFO_OCT_2022.csv
```

## 2) Create the Conda environment (from `environment.yml`)

From the repository root:

```bash
conda env create -f environment.yml
conda activate traffic-digital-twin
```

If the environment already exists:

```bash
conda env update -f environment.yml --prune
conda activate traffic-digital-twin
```

## 3) Run the app

From the repository root (with `traffic-digital-twin` activated):

```bash
python app_digital_twin.py
```

If `app_digital_twin.py` starts a local server, open the printed URL in your browser.
