"""
Downloads SeaShips(7000).zip directly from HuggingFace
(https://huggingface.co/datasets/datnguyentien204/Seaship7000)
and extracts images and annotations into the data directory.
"""

import os
import urllib.request
import zipfile
from tqdm import tqdm

DATASET_URL = "https://huggingface.co/datasets/datnguyentien204/Seaship7000/resolve/main/SeaShips(7000).zip"
ZIP_DESTINATION = "SeaShips(7000).zip"
EXTRACT_DIR = "seaships_raw"

class DownloadProgressBar(tqdm):
    def update_to(self, b=1, bsize=1, tsize=None):
        if tsize is not None:
            self.total = tsize
        self.update(b * bsize - self.n)

def download_seaships_zip():
    if os.path.exists(ZIP_DESTINATION):
        print(f"Zip file already exists at {ZIP_DESTINATION}. Skipping download.")
    else:
        print(f"Downloading SeaShips (7000) dataset from HuggingFace...")
        print(f"URL: {DATASET_URL}")
        with DownloadProgressBar(unit='B', unit_scale=True, miniters=1, desc="Downloading SeaShips(7000).zip") as t:
            urllib.request.urlretrieve(DATASET_URL, filename=ZIP_DESTINATION, reporthook=t.update_to)
        print("Download complete!")

def extract_seaships_zip():
    print(f"Extracting {ZIP_DESTINATION} to {EXTRACT_DIR}...")
    os.makedirs(EXTRACT_DIR, exist_ok=True)
    with zipfile.ZipFile(ZIP_DESTINATION, 'r') as zip_ref:
        zip_ref.extractall(EXTRACT_DIR)
    print("Extraction complete!")

if __name__ == "__main__":
    download_seaships_zip()
    extract_seaships_zip()

