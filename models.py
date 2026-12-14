"""
Model definitions for VGG16, AlexNet, and ResNet-18
Adapted for 6-class SeaShips classification (Sensors 2026, 26, 1626).
"""

import torch
import torch.nn as nn
from torchvision import models

def get_vgg16(num_classes=6, pretrained=True):
    """
    VGG16 model with ImageNet pre-trained weights.
    Replaces 1000-class classifier with 6-class output.
    Theoretical workload: 15.47 GMAC per 224x224 image.
    """
    weights = models.VGG16_Weights.DEFAULT if pretrained else None
    model = models.vgg16(weights=weights)
    
    # Replace final linear layer
    in_features = model.classifier[6].in_features
    model.classifier[6] = nn.Linear(in_features, num_classes)
    return model

def get_alexnet(num_classes=6, pretrained=True):
    """
    AlexNet model with ImageNet pre-trained weights.
    Replaces 1000-class classifier with 6-class output.
    Theoretical workload: 0.724 GMAC per 224x224 image.
    """
    weights = models.AlexNet_Weights.DEFAULT if pretrained else None
    model = models.alexnet(weights=weights)
    
    # Replace final linear layer
    in_features = model.classifier[6].in_features
    model.classifier[6] = nn.Linear(in_features, num_classes)
    return model

def get_resnet18(num_classes=6, pretrained=True):
    """
    ResNet-18 model with ImageNet pre-trained weights.
    Replaces 1000-class fc with 6-class output.
    Theoretical workload: 0.90 GMAC per 224x224 image.
    """
    weights = models.ResNet18_Weights.DEFAULT if pretrained else None
    model = models.resnet18(weights=weights)
    
    # Replace final fully connected layer
    in_features = model.fc.in_features
    model.fc = nn.Linear(in_features, num_classes)
    return model

def build_model(model_name, num_classes=6, pretrained=True):
    name = model_name.lower().replace("-", "")
    if "vgg" in name:
        return get_vgg16(num_classes=num_classes, pretrained=pretrained)
    elif "alex" in name:
        return get_alexnet(num_classes=num_classes, pretrained=pretrained)
    elif "resnet" in name:
        return get_resnet18(num_classes=num_classes, pretrained=pretrained)
    else:
        raise ValueError(f"Unsupported model name: {model_name}. Supported: 'vgg16', 'alexnet', 'resnet18'")

if __name__ == "__main__":
    print("Testing model builders...")
    dummy = torch.randn(2, 3, 224, 224)
    for m_name in ["vgg16", "alexnet", "resnet18"]:
        m = build_model(m_name, num_classes=6, pretrained=False)
        out = m(dummy)
        print(f"Model: {m_name.upper():10s} Output shape: {out.shape}")

