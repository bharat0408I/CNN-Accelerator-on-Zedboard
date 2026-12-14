"""
Dataset distribution and split generator based on Table 1 of the paper:
'FPGA-Based CNN Acceleration on Zynq-7020 for Embedded Ship Recognition in Unmanned Surface Vehicles'
Sensors 2026, 26, 1626.
"""

import pandas as pd
import numpy as np

# Table 1: Class distribution of ship instances derived from the SeaShips dataset
DATASET_CLASSES = [
    {"Class": "Ore carrier", "Number of Crops": 2200, "Share [%]": 23.9},
    {"Class": "Bulk cargo carrier", "Number of Crops": 1953, "Share [%]": 21.2},
    {"Class": "Container ship", "Number of Crops": 1505, "Share [%]": 16.3},
    {"Class": "General cargo ship", "Number of Crops": 901, "Share [%]": 9.8},
    {"Class": "Fishing boat", "Number of Crops": 2190, "Share [%]": 23.7},
    {"Class": "Passenger ship", "Number of Crops": 474, "Share [%]": 5.1},
]

def get_class_distribution_table():
    df = pd.DataFrame(DATASET_CLASSES)
    total_crops = df["Number of Crops"].sum()
    total_share = round(df["Share [%]"].sum(), 1)
    
    # Stratified split proportions (70% Train, 15% Validation, 15% Test)
    df["Train (70%)"] = (df["Number of Crops"] * 0.70).round().astype(int)
    df["Val (15%)"] = (df["Number of Crops"] * 0.15).round().astype(int)
    # Adjust test to ensure sum equals total
    df["Test (15%)"] = df["Number of Crops"] - df["Train (70%)"] - df["Val (15%)"]
    
    total_row = pd.DataFrame([{
        "Class": "Total",
        "Number of Crops": total_crops,
        "Share [%]": total_share,
        "Train (70%)": df["Train (70%)"].sum(),
        "Val (15%)": df["Val (15%)"].sum(),
        "Test (15%)": df["Test (15%)"].sum()
    }])
    
    full_table = pd.concat([df, total_row], ignore_index=True)
    return full_table

if __name__ == "__main__":
    table1 = get_class_distribution_table()
    print("=" * 80)
    print("TABLE 1: Class distribution of ship instances derived from the SeaShips dataset")
    print("=" * 80)
    print(table1.to_string(index=False))

