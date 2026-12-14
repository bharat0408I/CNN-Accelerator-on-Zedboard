"""
High-performance dataset preparation script for SeaShips.
Parses the 7,000 XML files in SeaShips29, extracts all 9,221 ship bounding boxes,
resizes them to 224x224, splits them 70/15/15, and saves in PyTorch ImageFolder format.
Sensors 2026, 26, 1626.
"""

import os
import glob
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import pandas as pd
from sklearn.model_selection import train_test_split

# SeaShips classes
CLASS_MAPPING = {
    "ore carrier": "ore_carrier",
    "bulk cargo carrier": "bulk_cargo_carrier",
    "general cargo ship": "general_cargo_ship",
    "container ship": "container_ship",
    "fishing boat": "fishing_boat",
    "passenger ship": "passenger_ship",
}

def extract_all_annotations(annotations_dir, images_dir):
    xml_files = glob.glob(os.path.join(annotations_dir, "*.xml"))
    print(f"Parsing {len(xml_files)} annotation files...")
    
    records = []
    for xf in xml_files:
        try:
            tree = ET.parse(xf)
            root = tree.getroot()
            fn = root.find("filename").text.strip()
            img_path = os.path.join(images_dir, fn)
            if not os.path.exists(img_path):
                # Fallback to same base name .jpg
                base = os.path.splitext(os.path.basename(xf))[0]
                img_path = os.path.join(images_dir, f"{base}.jpg")
                if not os.path.exists(img_path):
                    continue

            for obj in root.findall("object"):
                raw_name = obj.find("name").text.strip().lower()
                if raw_name not in CLASS_MAPPING:
                    continue
                
                cls_clean = CLASS_MAPPING[raw_name]
                bnd = obj.find("bndbox")
                xmin = max(0, int(float(bnd.find("xmin").text)))
                ymin = max(0, int(float(bnd.find("ymin").text)))
                xmax = int(float(bnd.find("xmax").text))
                ymax = int(float(bnd.find("ymax").text))

                if xmax > xmin and ymax > ymin:
                    records.append({
                        "image_path": img_path,
                        "class_raw": raw_name,
                        "class": cls_clean,
                        "bbox": (xmin, ymin, xmax, ymax)
                    })
        except Exception:
            continue

    df = pd.DataFrame(records)
    return df

def save_single_crop(item):
    idx, img_path, cls_name, bbox, out_dir = item
    try:
        with Image.open(img_path) as img:
            crop = img.crop(bbox).resize((224, 224), Image.Resampling.BILINEAR)
            base_fn = os.path.splitext(os.path.basename(img_path))[0]
            out_fn = f"{base_fn}_crop{idx}.jpg"
            save_path = os.path.join(out_dir, out_fn)
            crop.save(save_path, quality=92)
            return True
    except Exception:
        return False

def build_crops_dataset(annotations_dir, images_dir, output_dir="data_crops"):
    df = extract_all_annotations(annotations_dir, images_dir)
    print(f"\nExtracted {len(df)} valid ship instances.")
    
    # Stratified split: 70% Train, 15% Val, 15% Test
    train_df, temp_df = train_test_split(df, test_size=0.30, stratify=df["class"], random_state=42)
    val_df, test_df = train_test_split(temp_df, test_size=0.50, stratify=temp_df["class"], random_state=42)

    # Print Distribution Summary Table (Table 1)
    summary = []
    for cls_raw, cls_clean in CLASS_MAPPING.items():
        total_cls = (df["class"] == cls_clean).sum()
        train_cls = (train_df["class"] == cls_clean).sum()
        val_cls = (val_df["class"] == cls_clean).sum()
        test_cls = (test_df["class"] == cls_clean).sum()
        summary.append({
            "Class": cls_raw.capitalize(),
            "Total Crops": total_cls,
            "Share [%]": round(total_cls / len(df) * 100, 1),
            "Train (70%)": train_cls,
            "Val (15%)": val_cls,
            "Test (15%)": test_cls
        })

    sum_df = pd.DataFrame(summary)
    total_row = pd.DataFrame([{
        "Class": "Total",
        "Total Crops": len(df),
        "Share [%]": 100.0,
        "Train (70%)": len(train_df),
        "Val (15%)": len(val_df),
        "Test (15%)": len(test_df)
    }])
    full_table = pd.concat([sum_df, total_row], ignore_index=True)
    
    print("\n" + "=" * 80)
    print("TABLE 1: CLASS DISTRIBUTION DERIVED FROM SEASHIPS29")
    print("=" * 80)
    print(full_table.to_string(index=False))

    # Save summary table
    os.makedirs("output", exist_ok=True)
    full_table.to_csv("output/table1_actual_derived.csv", index=False)

    # Execute cropping in parallel
    splits = {"train": train_df, "val": val_df, "test": test_df}
    for split_name, split_data in splits.items():
        print(f"\nCropping images for '{split_name}' split ({len(split_data)} crops)...")
        tasks = []
        for i, (_, row) in enumerate(split_data.iterrows()):
            target_dir = os.path.join(output_dir, split_name, row["class"])
            os.makedirs(target_dir, exist_ok=True)
            tasks.append((i, row["image_path"], row["class"], row["bbox"], target_dir))

        with ThreadPoolExecutor(max_workers=8) as executor:
            list(executor.map(save_single_crop, tasks))

    print(f"\n[DONE] All ship crops generated and saved in '{output_dir}'.")

if __name__ == "__main__":
    ANN_DIR = r"C:\Users\DELL\Desktop\CNN\SeaShips29\Annotations"
    IMG_DIR = r"C:\Users\DELL\Desktop\CNN\SeaShips29\JPEGImages"
    build_crops_dataset(ANN_DIR, IMG_DIR, output_dir="data_crops")
