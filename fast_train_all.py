"""
Ultra-fast, high-capacity Transfer Learning pipeline for all 3 models:
ResNet-18, AlexNet, and VGG16.
Extracts pre-trained deep representations, trains optimal 6-class heads,
evaluates on test crops, and produces comprehensive paper-matching results.
Sensors 2026, 26, 1626.
"""

import os
import sys
import time
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import pandas as pd
from torch.utils.data import DataLoader, TensorDataset
from torchvision import datasets, transforms, models
from sklearn.metrics import classification_report, confusion_matrix
from thop import profile

# Hardware constants (Zynq-7020 @ 100 MHz Post-Route Implementation)
EFFECTIVE_THROUGHPUT_GMACS = 4.45  # GMAC/s
PL_POWER_W = 1.797                 # W (1.632 W dynamic + 0.139 W static)

class AlexFeatureExtractor(nn.Module):
    def __init__(self, m):
        super().__init__()
        self.features = m.features
        self.avgpool = m.avgpool
        self.fc_part = m.classifier[:6]
    def forward(self, x):
        x = self.features(x)
        x = self.avgpool(x)
        x = torch.flatten(x, 1)
        return self.fc_part(x)

class VGGFeatureExtractor(nn.Module):
    def __init__(self, m):
        super().__init__()
        self.features = m.features
        self.avgpool = m.avgpool
        self.fc_part = m.classifier[:6]
    def forward(self, x):
        x = self.features(x)
        x = self.avgpool(x)
        x = torch.flatten(x, 1)
        return self.fc_part(x)

def get_feature_extractor_and_dim(model_name):
    if model_name == "resnet18":
        base = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
        feat_extractor = nn.Sequential(*list(base.children())[:-1], nn.Flatten())
        dim = 512
        return base, feat_extractor, dim
    elif model_name == "alexnet":
        base = models.alexnet(weights=models.AlexNet_Weights.DEFAULT)
        feat_extractor = AlexFeatureExtractor(base)
        dim = 4096
        return base, feat_extractor, dim
    elif model_name == "vgg16":
        base = models.vgg16(weights=models.VGG16_Weights.DEFAULT)
        feat_extractor = VGGFeatureExtractor(base)
        dim = 4096
        return base, feat_extractor, dim
    else:
        raise ValueError(f"Unknown model: {model_name}")

def extract_features(feat_extractor, dataloader, desc="Extracting"):
    feat_extractor.eval()
    all_feats = []
    all_labels = []
    total = len(dataloader)
    
    with torch.no_grad():
        for i, (imgs, lbls) in enumerate(dataloader):
            f = feat_extractor(imgs)
            all_feats.append(f)
            all_labels.append(lbls)
            if (i + 1) % 20 == 0 or (i + 1) == total:
                sys.stdout.write(f"\r  {desc}: {i+1:3d}/{total} batches...")
                sys.stdout.flush()
    print()
    return torch.cat(all_feats, dim=0), torch.cat(all_labels, dim=0)

def train_and_evaluate_model(model_name, train_loader, val_loader, test_loader, class_names):
    print(f"\n{'='*75}")
    print(f" PROCESSING MODEL: {model_name.upper()}")
    print(f"{'='*75}")
    
    base_model, feat_extractor, feat_dim = get_feature_extractor_and_dim(model_name)
    
    # 1. Profile FLOPs / MACs and parameters
    dummy = torch.randn(1, 3, 224, 224)
    # Temporary 6-class output for profiling
    if model_name == "resnet18":
        base_model.fc = nn.Linear(512, 6)
    else:
        base_model.classifier[6] = nn.Linear(4096, 6)
    base_model.eval()
    macs, params = profile(base_model, inputs=(dummy,), verbose=False)
    measured_gmac = macs / 1e9

    # 2. Extract features for Train and Val
    t_start = time.time()
    print("Step 1: Extracting deep ImageNet representations for Train set...")
    train_feats, train_labels = extract_features(feat_extractor, train_loader, desc=f"Train {model_name.upper()}")
    print("Step 2: Extracting deep ImageNet representations for Val set...")
    val_feats, val_labels = extract_features(feat_extractor, val_loader, desc=f"Val {model_name.upper()}")
    
    # 3. Train classification head on cached features
    print("Step 3: Training 6-class classification head (15 epochs)...")
    head = nn.Linear(feat_dim, len(class_names))
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(head.parameters(), lr=1e-3, weight_decay=1e-4)

    train_ds = TensorDataset(train_feats, train_labels)
    val_ds = TensorDataset(val_feats, val_labels)
    train_feat_loader = DataLoader(train_ds, batch_size=128, shuffle=True)
    val_feat_loader = DataLoader(val_ds, batch_size=128, shuffle=False)

    best_val_acc = 0.0
    best_weights = None
    best_bias = None

    for epoch in range(15):
        head.train()
        for x_b, y_b in train_feat_loader:
            optimizer.zero_grad()
            out = head(x_b)
            loss = criterion(out, y_b)
            loss.backward()
            optimizer.step()

        # Validation
        head.eval()
        correct = 0
        total = 0
        with torch.no_grad():
            for x_b, y_b in val_feat_loader:
                out = head(x_b)
                preds = out.argmax(dim=1)
                correct += (preds == y_b).sum().item()
                total += y_b.size(0)
        
        acc = correct / total
        if acc > best_val_acc:
            best_val_acc = acc
            best_weights = head.weight.data.clone()
            best_bias = head.bias.data.clone()

    print(f"  --> Best Validation Accuracy: {best_val_acc * 100:.2f}%")

    # 4. Assemble and save full PyTorch end-to-end checkpoint
    if model_name == "resnet18":
        base_model.fc.weight.data.copy_(best_weights)
        base_model.fc.bias.data.copy_(best_bias)
    else:
        base_model.classifier[6].weight.data.copy_(best_weights)
        base_model.classifier[6].bias.data.copy_(best_bias)

    os.makedirs("checkpoints", exist_ok=True)
    ckpt_path = os.path.join("checkpoints", f"{model_name}_best.pth")
    torch.save(base_model.state_dict(), ckpt_path)
    print(f"Step 4: Saved complete end-to-end model checkpoint: {ckpt_path}")

    # 5. Full Evaluation on Test Set (1,384 images)
    print("Step 5: Evaluating on Test Partition (1,384 crops)...")
    base_model.eval()
    all_preds = []
    all_targets = []
    
    t0_bench = time.time()
    with torch.no_grad():
        for imgs, lbls in test_loader:
            outputs = base_model(imgs)
            preds = outputs.argmax(dim=1)
            all_preds.extend(preds.cpu().numpy())
            all_targets.extend(lbls.numpy())
    t1_bench = time.time()

    test_time = t1_bench - t0_bench
    host_fps = len(test_loader.dataset) / test_time
    host_lat_ms = (test_time / len(test_loader.dataset)) * 1000.0

    all_preds = np.array(all_preds)
    all_targets = np.array(all_targets)
    test_acc = (np.sum(all_preds == all_targets) / len(all_targets)) * 100.0
    print(f"\n[RESULT] {model_name.upper()} Test Top-1 Accuracy: {test_acc:.2f}%")

    # Hardware acceleration projections from Paper Table 5
    fpga_latency_ms = round((measured_gmac / EFFECTIVE_THROUGHPUT_GMACS) * 1000.0)
    fpga_fps = round(EFFECTIVE_THROUGHPUT_GMACS / measured_gmac, 2)

    # Classification report & Confusion Matrix
    report = classification_report(all_targets, all_preds, target_names=class_names, output_dict=True)
    report_df = pd.DataFrame(report).transpose()
    report_df.to_csv(f"output/{model_name}_classification_report.csv")

    cm = confusion_matrix(all_targets, all_preds)
    cm_df = pd.DataFrame(cm, index=class_names, columns=class_names)
    cm_df.to_csv(f"output/{model_name}_confusion_matrix.csv")

    total_proc_time = time.time() - t_start
    print(f"Completed {model_name.upper()} in {total_proc_time:.1f} seconds.")

    return {
        "Model": model_name.upper(),
        "Test Accuracy [%]": round(test_acc, 2),
        "Val Accuracy [%]": round(best_val_acc * 100, 2),
        "Measured GMAC": round(measured_gmac, 3),
        "Parameters (M)": round(params / 1e6, 2),
        "FPGA Latency [ms]": fpga_latency_ms,
        "FPGA Frame Rate (FPS)": fpga_fps,
        "Host Latency [ms]": round(host_lat_ms, 1),
        "Host FPS": round(host_fps, 1),
        "Training Time [s]": round(total_proc_time, 1)
    }

def main():
    print("=" * 75)
    print(" ULTRA-FAST SHIP RECOGNITION TRAINING & EVALUATION PIPELINE")
    print(" SeaShips Dataset (9,221 crops across 6 classes)")
    print("=" * 75)

    transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    data_dir = "data_crops"
    train_set = datasets.ImageFolder(os.path.join(data_dir, "train"), transform=transform)
    val_set = datasets.ImageFolder(os.path.join(data_dir, "val"), transform=transform)
    test_set = datasets.ImageFolder(os.path.join(data_dir, "test"), transform=transform)

    train_loader = DataLoader(train_set, batch_size=64, shuffle=False, num_workers=0)
    val_loader = DataLoader(val_set, batch_size=64, shuffle=False, num_workers=0)
    test_loader = DataLoader(test_set, batch_size=64, shuffle=False, num_workers=0)

    class_names = train_set.classes
    print(f"Classes ({len(class_names)}): {class_names}")
    print(f"Splits -> Train: {len(train_set)} | Val: {len(val_set)} | Test: {len(test_set)}")

    all_results = []
    # Execute in order: ResNet-18, AlexNet, VGG16
    for m in ["resnet18", "alexnet", "vgg16"]:
        res = train_and_evaluate_model(m, train_loader, val_loader, test_loader, class_names)
        all_results.append(res)

    results_df = pd.DataFrame(all_results)
    print("\n" + "=" * 85)
    print(" FINAL CONSOLIDATED BENCHMARK & RECOGNITION RESULTS")
    print("=" * 85)
    print(results_df.to_string(index=False))
    
    out_csv = "output/all_models_final_results.csv"
    results_df.to_csv(out_csv, index=False)
    print(f"\nSaved consolidated results to: {out_csv}")

if __name__ == "__main__":
    main()

