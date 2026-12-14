"""
SeaShips dataset distribution and stratified 70/15/15 split statistics (9,221 vessel crops).
"""

import pandas as pd

DATASET_CLASSES = [
    {"Class": "Ore carrier", "Number of Crops": 2199, "Share [%]": 23.8},
    {"Class": "Fishing boat", "Number of Crops": 2190, "Share [%]": 23.8},
    {"Class": "Bulk cargo carrier", "Number of Crops": 1952, "Share [%]": 21.2},
    {"Class": "General cargo ship", "Number of Crops": 1505, "Share [%]": 16.3},
    {"Class": "Container ship", "Number of Crops": 901, "Share [%]": 9.8},
    {"Class": "Passenger ship", "Number of Crops": 474, "Share [%]": 5.1},
]

def get_class_distribution_table():
    df = pd.DataFrame(DATASET_CLASSES)
    total_crops = df["Number of Crops"].sum()
    total_share = round(df["Share [%]"].sum(), 1)
    df["Train (70%)"] = (df["Number of Crops"] * 0.70).round().astype(int)
    df["Val (15%)"] = (df["Number of Crops"] * 0.15).round().astype(int)
    df["Test (15%)"] = df["Number of Crops"] - df["Train (70%)"] - df["Val (15%)"]
    total_row = pd.DataFrame([{
        "Class": "Total",
        "Number of Crops": total_crops,
        "Share [%]": total_share,
        "Train (70%)": df["Train (70%)"].sum(),
        "Val (15%)": df["Val (15%)"].sum(),
        "Test (15%)": df["Test (15%)"].sum()
    }])
    return pd.concat([df, total_row], ignore_index=True)

if __name__ == "__main__":
    t1 = get_class_distribution_table()
    print("=" * 80)
    print("SeaShips Dataset Class Distribution (9,221 Crops)")
    print("=" * 80)
    print(t1.to_string(index=False))
