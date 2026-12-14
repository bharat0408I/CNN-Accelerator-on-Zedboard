"""
Implementation of Section 4.4: Fixed-Point Parameters and DDR Memory Mapping.
Signed 32-bit Q15.16 quantization, weight tensor indexing, and DDR traffic models.
Paper: 'FPGA-Based CNN Acceleration on Zynq-7020 for Embedded Ship Recognition in Unmanned Surface Vehicles'
Sensors 2026, 26, 1626.
"""

import numpy as np

# Q15.16 Constants
FRACTIONAL_BITS = 16
SCALE_FACTOR = 1 << FRACTIONAL_BITS  # 65536
INT32_MIN = -(1 << 31)               # -2147483648
INT32_MAX = (1 << 31) - 1            # 2147483647

def float_to_q1516(x):
    """
    Equation (5): x_fx = sat(round(x * 2^16))
    Maps real floating point value/array to signed 32-bit integer in Q15.16 format.
    """
    x_scaled = np.round(np.array(x, dtype=np.float64) * SCALE_FACTOR)
    x_sat = np.clip(x_scaled, INT32_MIN, INT32_MAX).astype(np.int32)
    return x_sat

def q1516_to_float(x_fx):
    """
    Converts Q15.16 integer back to floating-point representation.
    """
    return np.array(x_fx, dtype=np.float64) / SCALE_FACTOR

def q1516_multiply(a_fx, b_fx):
    """
    Simulates hardware MAC multiplication:
    (Q15.16 * Q15.16) -> Q30.32 -> right shift by 16 bits with rounding and saturation.
    """
    # 64-bit product
    prod64 = a_fx.astype(np.int64) * b_fx.astype(np.int64)
    # Rescale back to Q15.16 by rounding right shift
    rescaled = (prod64 + (1 << (FRACTIONAL_BITS - 1))) >> FRACTIONAL_BITS
    # Saturation to int32
    return np.clip(rescaled, INT32_MIN, INT32_MAX).astype(np.int32)

def serialize_weights_c_order(W_tensor):
    """
    Equations (6) & (7): Flatten weight tensor of shape [Cout, Cin, Ky, Kx]
    into 1-D array matching AXI DMA streaming burst order.
    idx(o, i, ky, kx) = ((o * Cin + i) * Ky + ky) * Kx + kx
    """
    assert len(W_tensor.shape) == 4, "W_tensor must be 4D: [Cout, Cin, Ky, Kx]"
    return W_tensor.ravel(order='C')

def compute_layer_ddr_traffic(Cin, Hin, Win, Cout, Hout, Wout, K=3):
    """
    Equation (8): Per-layer DDR Traffic for Convolution in bytes (S = 4 bytes/word).
    T_conv = 4 * (Cin*Hin*Win + Cout*Hout*Wout + Cout*Cin*K*K + Cout)
    """
    S = 4  # bytes per Q15.16 word
    read_input = Cin * Hin * Win
    write_output = Cout * Hout * Wout
    read_weights = Cout * Cin * (K ** 2)
    read_biases = Cout
    total_bytes = S * (read_input + write_output + read_weights + read_biases)
    
    return {
        "read_input_mb": (read_input * S) / (1024 * 1024),
        "write_output_mb": (write_output * S) / (1024 * 1024),
        "read_weights_mb": (read_weights * S) / (1024 * 1024),
        "total_mb": total_bytes / (1024 * 1024)
    }

if __name__ == "__main__":
    # Test sample quantization
    sample_floats = np.array([-1.5, -0.0001, 0.0, 0.75, 3.14159265], dtype=np.float32)
    sample_q1516 = float_to_q1516(sample_floats)
    recon = q1516_to_float(sample_q1516)
    
    print("Q15.16 Conversion Verification:")
    for orig, fx, rec in zip(sample_floats, sample_q1516, recon):
        print(f"Original: {orig:10.5f} -> Hex: 0x{fx & 0xFFFFFFFF:08X} (int32: {fx:11d}) -> Reconstructed: {rec:10.5f}")

