# build_tensors.py
import os
import numpy as np
import pretty_midi

from tensor_utils import midi_to_tensor

MIDI_DIR = "./tags-midi-clean-4voice"  # from your updated edit_midi.py
OUT_DIR = "./tags-tensors"             # new folder for tensors

os.makedirs(OUT_DIR, exist_ok=True)

def build_all_tensors():
    for fname in sorted(os.listdir(MIDI_DIR)):
        if not fname.lower().endswith((".mid", ".midi")):
            continue

        in_path = os.path.join(MIDI_DIR, fname)
        base = os.path.splitext(fname)[0]
        out_path = os.path.join(OUT_DIR, f"{base}.npy")

        if os.path.exists(out_path):
            print(f"Skipping {fname}, tensor already exists.")
            continue

        print(f"Converting {in_path} -> {out_path}")
        try:
            pm = pretty_midi.PrettyMIDI(in_path)
        except Exception as e:
            print(f"  ! Failed to load MIDI {fname}: {e}")
            continue

        try:
            tensor = midi_to_tensor(pm)  # [4, 3, T]
        except Exception as e:
            print(f"  ! Failed to convert {fname} to tensor: {e}")
            continue

        np.save(out_path, tensor)
        print(f"  -> Saved tensor with shape {tensor.shape} to {out_path}")

    print("Done building tensors.")

if __name__ == "__main__":
    build_all_tensors()
