# DA Scripts - Image Annotation Downloader

This repository contains scripts to automate the downloading of pre and post-disaster satellite images from Google Cloud Storage (GCS) based on coordinate assignments.

## Features

- **Coordinate Mapping**: Matches `longitude_latitude` pairs from assignment CSVs to lookup image paths in a master dataset (`df_clean.csv`).
- **Automated Organization**: Creates a folder for each assignment file and downloads the relevant images into it.
- **GCS Integration**: Uses the official `google-cloud-storage` Python library and service account credentials for secure access.

## Setup

### 1. Prerequisites
- Python 3.8+
- [Google Cloud SDK](https://cloud.google.com/sdk/docs/install) (Optional, but recommended for testing)

### 2. Environment Configuration
Create a `.env` file in the root directory with the following variables:

```env
GCP_BUCKET=your-bucket-name
GCP_LOCATION=europe-west4
GCP_SERVICE_ACCOUNT=your-service-account@project.iam.gserviceaccount.com
GOOGLE_APPLICATION_CREDENTIALS=gcp-credentials/your-key-file.json
```

### 3. Installation
It is recommended to use a virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

1. Place your master dataset in `Annotation/dataset/df_clean.csv`.
2. Place your assignment CSV (e.g., `annotator_E_assignments.csv`) in the appropriate subdirectory within `Annotation/`.
3. Update the `ASSIGNMENT` path in `download_assigned_images.py` if necessary.
4. Run the script:

```powershell
python download_assigned_images.py
```

## Directory Structure
- `Annotation/`
    - `dataset/`: Contains the master `df_clean.csv`.
    - `Test/` / `Train/`: Source folders for assignment CSVs.
    - `[Assignment_Name]/`: Output folders containing downloaded `.png` files.
- `gcp-credentials/`: Place your GCP JSON key file here (git-ignored).
- `download_assigned_images.py`: Main execution script.

## Security
The `.env` file and `gcp-credentials/` directory are excluded from version control via `.gitignore` to prevent leaking sensitive information.
