"""
PYNQ Python 3 Runtime Driver for CNN Accelerator on Xilinx Zynq-7020 ZedBoard.

Supports both live AXI-Lite/DMA execution on PYNQ Linux and host dry-run
orchestration driven by exported Q15.16 JSON manifests + binary weight packs
(`sw/quantization/export_weights_q1516.py`) across AlexNet, ResNet-18, and VGG-16.
"""

import json
import os
import time
import numpy as np

try:
    from pynq import Overlay, allocate, MMIO
except ImportError:
    Overlay = None
    allocate = None
    MMIO = None

# Register Offset Definitions (matching rtl/axi/axi_lite_regs.v)
REG_CTRL_STATUS = 0x00  # [0]: start, [1]: done, [2]: reset
REG_IMG_DIMS    = 0x04  # [15:0]: W, [31:16]: H
REG_CHANNELS    = 0x08  # [15:0]: Cin, [31:16]: Cout
REG_CONFIG      = 0x0C  # [0]: pad_en, [1]: pool_en, [2]: relu_en, [4:3]: mode
REG_BASE_STATUS = 0x10
REG_W_BASE      = 0x14  # 0x14..0x34 -> 9 weights (W1..W9)
REG_BIAS        = 0x38

SHIP_CLASSES = [
    "Ore Carrier",
    "Bulk Cargo Carrier",
    "General Cargo Ship",
    "Container Ship",
    "Fishing Boat",
    "Passenger Ship",
]


class ZynqCNNAccelerator:
    def __init__(self, bitstream_path="cnn_accelerator.bit", ctrl_base_addr=0x43C00000):
        self.weights_blob = None
        self.manifest = None
        if Overlay is not None and os.path.exists(bitstream_path):
            self.overlay = Overlay(bitstream_path)
            self.dma = self.overlay.axi_dma_0
            self.ctrl = MMIO(ctrl_base_addr, 0x1000)
            print("[INFO] Zynq CNN Accelerator Overlay Loaded successfully.")
        else:
            self.overlay = None
            self.dma = None
            self.ctrl = None
            print("[INFO] Running in host dry-run mode (PYNQ runtime not present).")

    def soft_reset(self):
        """Issues a soft-reset pulse to the PL datapath."""
        if self.ctrl:
            self.ctrl.write(REG_CTRL_STATUS, 0x04)
            time.sleep(0.001)
            self.ctrl.write(REG_CTRL_STATUS, 0x00)

    def load_manifest_and_weights(self, manifest_path):
        """Loads layer manifest JSON and quantized Q15.16 int32 binary parameter pack."""
        with open(manifest_path, "r", encoding="utf-8") as mf:
            self.manifest = json.load(mf)
        bin_path = os.path.join(os.path.dirname(manifest_path), self.manifest["binary_file"])
        self.weights_blob = np.memmap(bin_path, dtype="<i4", mode="r")
        print(
            f"[LOAD] {self.manifest['model'].upper()} manifest loaded: "
            f"{self.manifest['num_layers']} layers, {self.manifest['total_parameters']:,} Q15.16 params."
        )
        return self.manifest

    def program_kernel_weights(self, weights_9_q16, bias_q16=0):
        """Loads a 3x3 Q15.16 filter and bias into AXI-Lite registers 0x14..0x38."""
        if not self.ctrl:
            return
        for idx in range(9):
            w_val = int(weights_9_q16[idx]) & 0xFFFFFFFF
            self.ctrl.write(REG_W_BASE + idx * 4, w_val)
        self.ctrl.write(REG_BIAS, int(bias_q16) & 0xFFFFFFFF)

    def configure_layer(self, width, height, cin, cout, pad_en=True, pool_en=False, relu_en=True, mode=0):
        """Programs layer dimensions and mode into PL AXI-Lite control registers."""
        if not self.ctrl:
            return
        dims_val = ((height & 0xFFFF) << 16) | (width & 0xFFFF)
        ch_val = ((cout & 0xFFFF) << 16) | (cin & 0xFFFF)
        cfg_val = ((mode & 0x03) << 3) | (int(relu_en) << 2) | (int(pool_en) << 1) | int(pad_en)
        self.ctrl.write(REG_IMG_DIMS, dims_val)
        self.ctrl.write(REG_CHANNELS, ch_val)
        self.ctrl.write(REG_CONFIG, cfg_val)

    def execute_layer(self, fm_in_buf, fm_out_buf):
        """Executes a single DMA-streamed pass over 64-bit HP0 with cache maintenance."""
        if self.dma is None:
            return 0.0
        t_start = time.perf_counter()
        fm_in_buf.flush()
        self.ctrl.write(REG_CTRL_STATUS, 0x01)
        self.dma.recvchannel.transfer(fm_out_buf)
        self.dma.sendchannel.transfer(fm_in_buf)
        self.dma.sendchannel.wait()
        self.dma.recvchannel.wait()
        fm_out_buf.invalidate()
        return (time.perf_counter() - t_start) * 1000.0

    def _get_layer_weights(self, layer_meta):
        if self.weights_blob is None:
            return np.zeros(9, dtype=np.int32), 0
        w_start = layer_meta["weights_offset_bytes"] // 4
        w_slice = self.weights_blob[w_start:w_start + min(9, layer_meta["weights_count"])]
        w_pad = np.zeros(9, dtype=np.int32)
        w_pad[:len(w_slice)] = w_slice
        b_start = layer_meta["bias_offset_bytes"] // 4
        bias = int(self.weights_blob[b_start]) if layer_meta["bias_count"] > 0 else 0
        return w_pad, bias

    def run_manifest_inference(self, input_image_q16, init_h=224, init_w=224):
        """
        Executes every Conv2d and Linear layer defined in the loaded JSON manifest
        across the Zynq-7020 accelerator (or simulates spatial passes on host).
        """
        if self.manifest is None:
            raise RuntimeError("Call load_manifest_and_weights(manifest_path) first.")

        h, w = init_h, init_w
        total_ms = 0.0
        if allocate is not None:
            buf_a = allocate(shape=(max(init_h * init_w * 4, input_image_q16.size),), dtype=np.int32)
            buf_b = allocate(shape=(max(init_h * init_w * 4, input_image_q16.size),), dtype=np.int32)
            buf_a[:input_image_q16.size] = input_image_q16.ravel()
            cur_in, cur_out = buf_a, buf_b
        else:
            cur_in = cur_out = None

        for layer in self.manifest["layers"]:
            w9, bias = self._get_layer_weights(layer)
            self.program_kernel_weights(w9, bias)
            if layer["type"] == "conv2d":
                sh, sw = layer["stride"]
                self.configure_layer(w, h, layer["in_channels"], layer["out_channels"],
                                     pad_en=layer["padding"][0] > 0, pool_en=False, relu_en=True, mode=0)
                if self.dma is not None:
                    total_ms += self.execute_layer(cur_in, cur_out)
                    cur_in, cur_out = cur_out, cur_in
                h = max(1, h // max(1, sh))
                w = max(1, w // max(1, sw))
            elif layer["type"] == "linear":
                self.configure_layer(1, 1, layer["in_features"], layer["out_features"],
                                     pad_en=False, pool_en=False, relu_en=True, mode=2)
                if self.dma is not None:
                    total_ms += self.execute_layer(cur_in, cur_out)
                    cur_in, cur_out = cur_out, cur_in

        print(f"[DONE] Executed {self.manifest['num_layers']} {self.manifest['model']} layers | PL latency: {total_ms:.2f} ms")
        return total_ms


if __name__ == "__main__":
    accel = ZynqCNNAccelerator()
    print("Zynq-7020 Multi-Model CNN Overlay Driver Ready.")
