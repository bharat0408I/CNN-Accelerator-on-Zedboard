"""
PyTorch-to-Q15.16 Fixed-Point Weight Exporter and Layer Manifest Generator.

Exports all Conv2d (with optional BatchNorm folding) and Linear layers from
AlexNet, VGG-16, or ResNet-18 checkpoints into C-contiguous signed 32-bit
Q15.16 binary blobs (.bin) plus a JSON layer descriptor manifest for bare-metal
C (`full_network_runner.c`) and PYNQ (`cnn_overlay_driver.py`) deployment.
"""

import argparse
import json
import os
import sys
import numpy as np
import torch
import torch.nn as nn

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_ML_DIR = os.path.join(_REPO_ROOT, "ml")
if _ML_DIR not in sys.path:
    sys.path.insert(0, _ML_DIR)

from models import get_alexnet, get_resnet18, get_vgg16  # noqa: E402
from golden_model import float_to_q1516, serialize_weights  # noqa: E402


def _build_backbone(name, pretrained=False):
    builders = {
        "alexnet": get_alexnet,
        "resnet18": get_resnet18,
        "vgg16": get_vgg16,
    }
    if name not in builders:
        raise ValueError(f"Unsupported model '{name}'. Choose from {list(builders)}.")
    return builders[name](num_classes=6, pretrained=pretrained)


def _fold_conv_bn(conv, bn=None):
    """Folds BatchNorm2d statistics into Conv2d weights and bias for integer inference."""
    w = conv.weight.detach().cpu().numpy().astype(np.float64)
    b = (
        conv.bias.detach().cpu().numpy().astype(np.float64)
        if conv.bias is not None
        else np.zeros(conv.out_channels, dtype=np.float64)
    )
    if bn is None:
        return w, b

    gamma = bn.weight.detach().cpu().numpy().astype(np.float64)
    beta = bn.bias.detach().cpu().numpy().astype(np.float64)
    mean = bn.running_mean.detach().cpu().numpy().astype(np.float64)
    var = bn.running_var.detach().cpu().numpy().astype(np.float64)
    inv_std = gamma / np.sqrt(var + bn.eps)

    w_folded = w * inv_std.reshape(-1, 1, 1, 1)
    b_folded = beta + (b - mean) * inv_std
    return w_folded, b_folded


def _extract_ordered_layers(model):
    """Collects sequential/residual Conv2d+BN and Linear layers in forward order."""
    layers = []
    modules = list(model.named_modules())
    idx = 0
    while idx < len(modules):
        name, mod = modules[idx]
        if isinstance(mod, nn.Conv2d):
            bn = None
            if idx + 1 < len(modules) and isinstance(modules[idx + 1][1], nn.BatchNorm2d):
                bn = modules[idx + 1][1]
                idx += 1
            w, b = _fold_conv_bn(mod, bn)
            layers.append({
                "name": name,
                "type": "conv2d",
                "in_channels": int(mod.in_channels),
                "out_channels": int(mod.out_channels),
                "kernel_size": list(mod.kernel_size),
                "stride": list(mod.stride),
                "padding": list(mod.padding),
                "weights": serialize_weights(float_to_q1516(w)),
                "bias": float_to_q1516(b),
            })
        elif isinstance(mod, nn.Linear):
            w = mod.weight.detach().cpu().numpy().astype(np.float64)
            b = (
                mod.bias.detach().cpu().numpy().astype(np.float64)
                if mod.bias is not None
                else np.zeros(mod.out_features, dtype=np.float64)
            )
            layers.append({
                "name": name,
                "type": "linear",
                "in_features": int(mod.in_features),
                "out_features": int(mod.out_features),
                "weights": float_to_q1516(w).ravel(order="C"),
                "bias": float_to_q1516(b),
            })
        idx += 1
    return layers


def export_model(model_name, checkpoint_path, out_dir, use_dummy=False):
    os.makedirs(out_dir, exist_ok=True)
    model = _build_backbone(model_name, pretrained=False)

    if not use_dummy:
        if not os.path.exists(checkpoint_path):
            raise FileNotFoundError(f"Checkpoint not found: {checkpoint_path}")
        if os.path.getsize(checkpoint_path) < 1024:
            raise RuntimeError(
                f"{checkpoint_path} looks like a Git LFS pointer. "
                "Run 'git lfs pull' or pass --dummy for synthetic shape export."
            )
        state = torch.load(checkpoint_path, map_location="cpu")
        if isinstance(state, dict) and "model_state_dict" in state:
            state = state["model_state_dict"]
        model.load_state_dict(state, strict=False)

    model.eval()
    extracted = _extract_ordered_layers(model)

    bin_path = os.path.join(out_dir, f"weights_{model_name}_q1516.bin")
    manifest_path = os.path.join(out_dir, f"layers_{model_name}.json")

    manifest_layers = []
    offset_bytes = 0
    total_params = 0

    with open(bin_path, "wb") as bf:
        for layer in extracted:
            w_arr = layer.pop("weights").astype("<i4")
            b_arr = layer.pop("bias").astype("<i4")

            w_bytes = w_arr.tobytes()
            bf.write(w_bytes)
            layer["weights_offset_bytes"] = offset_bytes
            layer["weights_count"] = int(w_arr.size)
            offset_bytes += len(w_bytes)

            b_bytes = b_arr.tobytes()
            bf.write(b_bytes)
            layer["bias_offset_bytes"] = offset_bytes
            layer["bias_count"] = int(b_arr.size)
            offset_bytes += len(b_bytes)

            total_params += int(w_arr.size + b_arr.size)
            manifest_layers.append(layer)

    manifest = {
        "model": model_name,
        "precision": "Q15.16_int32_little_endian",
        "num_layers": len(manifest_layers),
        "total_parameters": total_params,
        "binary_file": os.path.basename(bin_path),
        "binary_size_bytes": offset_bytes,
        "layers": manifest_layers,
    }
    with open(manifest_path, "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, indent=2)

    print(f"[EXPORT] Model: {model_name} | Layers: {len(manifest_layers)} | Params: {total_params:,}")
    print(f"[EXPORT] Wrote binary : {bin_path} ({offset_bytes / (1024*1024):.2f} MB)")
    print(f"[EXPORT] Wrote manifest: {manifest_path}")
    return manifest_path, bin_path


def main():
    parser = argparse.ArgumentParser(description="Export PyTorch SeaShips model to Q15.16 binary pack.")
    parser.add_argument("--model", choices=["alexnet", "resnet18", "vgg16"], default="alexnet")
    parser.add_argument("--checkpoint", default=None)
    parser.add_argument("--out-dir", default=os.path.join(_REPO_ROOT, "sw", "quantization", "exported"))
    parser.add_argument("--dummy", action="store_true", help="Export uninitialized weights for pipeline testing.")
    args = parser.parse_args()

    ckpt = args.checkpoint or os.path.join(_REPO_ROOT, "checkpoints", f"{args.model}_best.pth")
    export_model(args.model, ckpt, args.out_dir, use_dummy=args.dummy)


if __name__ == "__main__":
    main()
