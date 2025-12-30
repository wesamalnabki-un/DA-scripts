import os
import csv
import re
from pathlib import Path
from dotenv import load_dotenv
from google.cloud import storage

# Load environment variables from .env file
# This expects .env to be in the same directory as the script or parent directory
load_dotenv(".env")

def get_gcs_client():
    """Initialize GCS client using credentials from environment."""
    try:
        # Client automatically uses GOOGLE_APPLICATION_CREDENTIALS from .env/environment
        client = storage.Client()
        return client
    except Exception as e:
        print(f"Error initializing GCS client: {e}")
        return None

def download_file_gcs(client, gcs_path, local_path):
    """
    Downloads a file from GCS using the Python client.
    gcs_path format: gs://bucket-name/path/to/blob
    """
    if not client:
        return False
        
    try:
        # Parse gs:// path
        match = re.match(r"gs://([^/]+)/(.+)", gcs_path)
        if not match:
            print(f"  [Error] Invalid GCS path: {gcs_path}")
            return False
            
        bucket_name = match.group(1)
        blob_name = match.group(2)
        
        bucket = client.bucket(bucket_name)
        blob = bucket.blob(blob_name)
        
        # Download the file
        blob.download_to_filename(str(local_path))
        return True
    except Exception as e:
        print(f"  [Error] Failed to download {gcs_path}: {e}")
        return False

def process_assignments(assignment_csv_path, df_clean_path, output_dir_base):
    """
    Main function to process assignment CSV and download corresponding images.
    """
    assignment_path = Path(assignment_csv_path)
    df_clean_path = Path(df_clean_path)
    
    # 1. Prepare target directory
    folder_name = assignment_path.stem
    target_dir = Path(output_dir_base) / folder_name
    os.makedirs(target_dir, exist_ok=True)
    print(f"Target folder: {target_dir}")

    # 2. Initialize GCS Client
    client = get_gcs_client()
    if not client:
        print("Warning: GCS client could not be initialized. Download will be skipped.")
    else:
        print("GCS client initialized successfully.")

    # 3. Load df_clean.csv into memory for fast lookup
    lookup = {}
    print(f"Index mapping from {df_clean_path.name}...")
    with open(df_clean_path, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Construct key matching the assignment format (normalize whitespace)
            key = f"{row['longitude']}_{row['latitude']}".strip()
            lookup[key] = {
                'pre': row.get('pre_image_path'),
                'post': row.get('post_image_path'),
                'source': row.get('image_source_path')
            }
    print(f"Indexed {len(lookup)} coordinate entries.")

    # 4. Process assignments
    print(f"Reading assignments from {assignment_path.name}...")
    success_count = 0
    total_count = 0
    
    with open(assignment_path, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            total_count += 1
            coord_id = row['coord_id'].strip()
            
            if coord_id in lookup:
                images = lookup[coord_id]
                print(f" -> [{total_count}] Processing {coord_id}...")
                
                # List of images to download: (label, gcs_path, target_subfolder)
                to_download = [
                    ('pre', images['pre'], 'pre'),
                    ('post', images['post'], 'post'),
                    ('source', images['source'], 'merged')
                ]
                
                all_images_ok = True
                for label, gcs_path, subfolder in to_download:
                    if not gcs_path:
                        continue
                        
                    # Prepare sub-directory
                    sub_dir = target_dir / subfolder
                    os.makedirs(sub_dir, exist_ok=True)

                    # Setup local path
                    file_name = gcs_path.split("/")[-1]
                    local_path = sub_dir / file_name
                    
                    # Check if already exists
                    if local_path.exists():
                        # print(f"    - {label} image already exists in {subfolder}: {file_name}. Skipping.")
                        continue
                        
                    if client:
                        print(f"    - Downloading {label} to {subfolder}/...")
                        success = download_file_gcs(client, gcs_path, local_path)
                        if not success:
                            all_images_ok = False
                    else:
                        # Simulation mode fallback if no client
                        print(f"    (Sim) Copy {gcs_path} -> {local_path}")
                
                if all_images_ok:
                    success_count += 1
            else:
                print(f" -> [{total_count}] Warning: {coord_id} not found in master list.")

    print(f"\nDone! Successfully processed {success_count}/{total_count} assignments.")


if __name__ == "__main__":
    # Define absolute paths based on user structure
    BASE_PATH = Path(".")
    DF_CLEAN = BASE_PATH / "Annotation" / "dataset" / "df_clean.csv"
    ASSIGNMENT = BASE_PATH / "Annotation" / "Train" / "train_reannotator_E_assignments_v3.csv"
    OUTPUT = BASE_PATH / "Annotation"

    if ASSIGNMENT.exists() and DF_CLEAN.exists():
        process_assignments(str(ASSIGNMENT), str(DF_CLEAN), str(OUTPUT))
    else:
        print(f"Required files not found. Please check:\n- {ASSIGNMENT}\n- {DF_CLEAN}")
