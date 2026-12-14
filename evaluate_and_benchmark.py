"""
Comprehensive Evaluation and Benchmarking script.
Computes:
1. Exact MACs and Parameters using thop profiler (verifying Table 5 GMAC/image).
2. Hardware acceleration projections on Zynq-7020 (Table 5 & Figure 8).
3. Test set Classification Accuracy, Per-class Precision, Recall, F1-score, and Confusion Matrix.
Sensors 2026, 26, 1626.
"""

import os
import time
import argparse
import torch
import numpy as np
import pandas as pd
from torch.utils.data import DataLoader
from torchvision import datasets, transforms
from sklearn.metrics import classification_report, confusion_matrix
from models import build_model
from thop import profile

# Hardware constants (Zynq-7020 @ 100 MHz Post-Route Implementation)
EFFECTIVE_THROUGHPUT_GMACS = 4.45  # GMAC/s on Zynq-7020 @ 100 MHz
ON_CHIP_POWER_W = 1.797            # W (45.7 C junction temp)

def benchmark_model_workload(model_name, device):
    """Measures MACs and Parameter counts for a 1x3x224x224 input."""
    model = build_model(model_name, num_classes=6, pretrained=False).to(device)
    model.eval()
    dummy_input = torch.randn(1, 3, 224, 224).to(device)

    # Calculate MACs (Multiply-Accumulate operations)
    macs, params = profile(model, inputs=(dummy_input,), verbose=False)
    gmac = macs / 1e9

    # Benchmark Latency & FPS on current Host
    repetitions = 20
    t0 = time.time()
    with torch.no_grad():
        for _ in range(repetitions):
            _ = model(dummy_input)
    t1 = time.time()

    host_lat_ms = ((t1 - t0) / repetitions) * 1000.0
    host_fps = 1000.0 / host_lat_ms

    # FPGA Projections from Paper Table 5
    fpga_lat_ms = round((gmac / EFFECTIVE_THROUGHPUT_GMACS) * 1000.0)
    fpga_fps = round(EFFECTIVE_THROUGHPUT_GMACS / gmac, 2)

    return {
        "Model": model_name.upper(),
        "GMAC/Image": round(gmac, 3),
        "Parameters (M)": round(params / 1e6, 2),
        "FPGA Latency [ms]": fpga_lat_ms,
        "FPGA FPS": fpga_fps,
        "Host Latency [ms]": round(host_lat_ms, 1),
        "Host FPS": round(host_fps, 2)
    }

def evaluate_test_set(model_name, checkpoint_path, data_dir="data_crops"):
    """Evaluates classification accuracy, precision, recall, and confusion matrix on test partition."""
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    
    test_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    
    test_dir = os.path.join(data_dir, "test")
    test_set = datasets.ImageFolder(test_dir, transform=test_transform)
    test_loader = DataLoader(test_set, batch_size=32, shuffle=False)

    class_names = test_set.classes
    model = build_model(model_name, num_classes=len(class_names), pretrained=False)
    model.load_state_dict(torch.load(checkpoint_path, map_location=device))
    model = model.to(device)
    model.eval()

    all_preds = []
    all_labels = []

    with torch.no_grad():
        for inputs, labels in test_loader:
            inputs = inputs.to(device)
            outputs = model(inputs)
            _, preds = torch.max(outputs, 1)
            all_preds.extend(preds.cpu().numpy())
            all_labels.extend(labels.numpy())

    all_preds = np.array(all_preds)
    all_labels = np.array(all_labels)

    acc = (np.sum(all_preds == all_labels) / len(all_labels)) * 100.0
    print(f"\n=======================================================")
    print(f"TEST RESULTS FOR {model_name.upper()}: Top-1 Accuracy = {acc:.2f}%")
    print(f"=======================================================")

    report_dict = classification_report(all_labels, all_preds, target_names=class_names, output_dict=True)
    report_df = pd.DataFrame(report_dict).transpose()
    print(report_df.to_string())

    os.makedirs("output", exist_ok=True)
    report_df.to_csv(f"output/{model_name}_classification_report.csv")
    
    cm = confusion_matrix(all_labels, all_preds)
    cm_df = pd.DataFrame(cm, index=class_names, columns=class_names)
    cm_df.to_csv(f"output/{model_name}_confusion_matrix.csv")

    return acc, report_df, cm_df

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=str, default="resnet18")
    parser.add_argument("--checkpoint", type=str, default="checkpoints/resnet18_best.pth")
    args = parser.parse_args()

    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    print(f"Benchmarking workload for {args.model.upper()}...")
    workload = benchmark_model_workload(args.model, device)
    print(pd.DataFrame([workload]).to_string(index=False))

    if os.path.exists(args.checkpoint):
        evaluate_test_set(args.model, args.checkpoint)
    else:
        print(f"Checkpoint not found at: {args.checkpoint}. Run train.py first to train the model.")
