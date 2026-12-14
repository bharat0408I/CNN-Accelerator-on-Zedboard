"""
Optimized Training & Fine-Tuning script for SeaShips.
Supports ResNet-18, AlexNet, and VGG16 with transfer learning.
Sensors 2026, 26, 1626.
"""

import os
import sys
import time
import argparse
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import datasets, transforms
from models import build_model

def get_dataloaders(data_dir="data_crops", batch_size=32):
    train_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.RandomHorizontalFlip(),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    val_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])

    train_set = datasets.ImageFolder(os.path.join(data_dir, "train"), transform=train_transform)
    val_set = datasets.ImageFolder(os.path.join(data_dir, "val"), transform=val_transform)

    train_loader = DataLoader(train_set, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_set, batch_size=batch_size, shuffle=False, num_workers=0)

    return train_loader, val_loader, train_set.classes

def train_model(model_name="resnet18", data_dir="data_crops", epochs=5, batch_size=32, lr=1e-4, freeze_features=False):
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    print(f"\nTraining {model_name.upper()} on device: {device}")
    
    train_loader, val_loader, class_names = get_dataloaders(data_dir=data_dir, batch_size=batch_size)
    num_classes = len(class_names)
    print(f"Dataset classes ({num_classes}): {class_names}")

    model = build_model(model_name, num_classes=num_classes, pretrained=True)
    
    if freeze_features:
        print("Freezing backbone feature extractor for fast transfer learning...")
        for name, param in model.named_parameters():
            if "fc" not in name and "classifier" not in name:
                param.requires_grad = False

    model = model.to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(filter(lambda p: p.requires_grad, model.parameters()), lr=lr, weight_decay=1e-4)

    os.makedirs("checkpoints", exist_ok=True)
    os.makedirs("output", exist_ok=True)
    best_acc = 0.0
    history = []

    print(f"Beginning training ({epochs} epochs, {len(train_loader)} batches/epoch)...")
    start_total = time.time()

    for epoch in range(epochs):
        t0 = time.time()
        model.train()
        running_loss = 0.0
        correct = 0
        total = 0

        for b_idx, (inputs, labels) in enumerate(train_loader):
            inputs, labels = inputs.to(device), labels.to(device)
            optimizer.zero_grad()

            outputs = model(inputs)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()

            running_loss += loss.item() * inputs.size(0)
            _, preds = torch.max(outputs, 1)
            correct += torch.sum(preds == labels.data).item()
            total += labels.size(0)

            if (b_idx + 1) % 50 == 0 or (b_idx + 1) == len(train_loader):
                cur_acc = (correct / total) * 100
                sys.stdout.write(f"\r  Epoch {epoch+1:02d}/{epochs:02d} | Batch {b_idx+1:3d}/{len(train_loader)} | Loss: {running_loss/total:.4f} | Acc: {cur_acc:.1f}%")
                sys.stdout.flush()

        train_loss = running_loss / total
        train_acc = correct / total

        # Validation
        model.eval()
        val_loss = 0.0
        val_correct = 0
        val_total = 0

        with torch.no_grad():
            for inputs, labels in val_loader:
                inputs, labels = inputs.to(device), labels.to(device)
                outputs = model(inputs)
                loss = criterion(outputs, labels)

                val_loss += loss.item() * inputs.size(0)
                _, preds = torch.max(outputs, 1)
                val_correct += torch.sum(preds == labels.data).item()
                val_total += labels.size(0)

        val_loss = val_loss / val_total
        val_acc = val_correct / val_total
        epoch_time = time.time() - t0

        print(f"\n  Summary: Train Loss: {train_loss:.4f}, Train Acc: {train_acc*100:.2f}% | Val Loss: {val_loss:.4f}, Val Acc: {val_acc*100:.2f}% ({epoch_time:.1f}s)")

        history.append({
            "epoch": epoch + 1,
            "train_loss": round(train_loss, 4),
            "train_acc": round(train_acc * 100, 2),
            "val_loss": round(val_loss, 4),
            "val_acc": round(val_acc * 100, 2),
            "time_sec": round(epoch_time, 1)
        })

        if val_acc > best_acc:
            best_acc = val_acc
            save_path = os.path.join("checkpoints", f"{model_name}_best.pth")
            torch.save(model.state_dict(), save_path)
            print(f"  --> [Saved best checkpoint: {save_path} (Val Acc: {best_acc*100:.2f}%)]")

    total_time = time.time() - start_total
    print(f"\nFinished training {model_name.upper()} in {total_time/60:.2f} mins. Best Val Acc: {best_acc*100:.2f}%")

    # Save training history
    hist_df = pd.DataFrame(history)
    hist_df.to_csv(f"output/{model_name}_training_history.csv", index=False)
    return best_acc

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=str, default="resnet18", choices=["resnet18", "alexnet", "vgg16"])
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch_size", type=int, default=64)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--freeze_features", action="store_true")
    args = parser.parse_args()

    train_model(args.model, epochs=args.epochs, batch_size=args.batch_size, lr=args.lr, freeze_features=args.freeze_features)
