import numpy as np

def generate_harmonies_from_lead(lead_tensor):
    """
    lead_tensor: [C, T] (onset, sustain, pitch_dev) for a *single* voice.
    For demo, we just copy the rhythm and pretend different voices.
    """
    C, T = lead_tensor.shape
    V = 4

    out = np.zeros((V, C, T), dtype=np.float32)

    # treat voice 2 as the original lead
    out[2] = lead_tensor

    # simple: copy sustain/onset, tweak pitch_dev channel slightly
    for v in range(V):
        if v == 2:
            continue
        out[v, 0] = lead_tensor[0]                 # onset
        out[v, 1] = lead_tensor[1]                 # sustain
        out[v, 2] = lead_tensor[2] + (v - 2) * 5.0 # +/- 5 cents for demo

    return out  # [V, C, T]
