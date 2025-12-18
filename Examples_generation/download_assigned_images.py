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
                'pre': row['pre_image_path'],
                'post': row['post_image_path']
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
                
                # Setup local paths
                pre_local = target_dir / images['pre'].split("/")[-1]
                post_local = target_dir / images['post'].split("/")[-1]
                
                print(f" -> [{total_count}] Downloading for {coord_id}...")
                
                if client:
                    # Download both images
                    s1 = download_file_gcs(client, images['pre'], pre_local)
                    s2 = download_file_gcs(client, images['post'], post_local)
                    if s1 and s2:
                        success_count += 1
                else:
                    # Simulation mode fallback if no client
                    print(f"    (Sim) Copy {images['pre']} -> {pre_local}")
                    print(f"    (Sim) Copy {images['post']} -> {post_local}")
                    success_count += 1
            else:
                print(f" -> [{total_count}] Warning: {coord_id} not found in master list.")

    print(f"\nDone! Successfully processed {success_count}/{total_count} assignments.")


if __name__ == "__main__":
    # Define absolute paths based on user structure
    BASE_PATH = Path(".")
    DF_CLEAN = BASE_PATH / "Annotation" / "dataset" / "df_clean.csv"
    ASSIGNMENT = BASE_PATH / "Annotation" / "Test" / "annotator_E_assignments.csv"
    OUTPUT = BASE_PATH / "Annotation"

    if ASSIGNMENT.exists() and DF_CLEAN.exists():
        process_assignments(str(ASSIGNMENT), str(DF_CLEAN), str(OUTPUT))
    else:
        print(f"Required files not found. Please check:\n- {ASSIGNMENT}\n- {DF_CLEAN}")
