import os
import numpy as np
import pretty_midi
from barbershop_representation import midi_to_notes, split_into_voices, voices_to_tensor

MIDI_DIR = "./tags-midi-clean"
OUT_DIR = "./tags-tensors"

os.makedirs(OUT_DIR, exist_ok=True)

for fname in sorted(os.listdir(MIDI_DIR)):
    if not fname.lower().endswith((".mid", ".midi")):
        continue

    in_path = os.path.join(MIDI_DIR, fname)
    base = os.path.splitext(fname)[0]
    out_path = os.path.join(OUT_DIR, f"{base}.npy")

    if os.path.exists(out_path):
        print(f"Skipping {fname}, tensor already exists.")
        continue

    print(f"Processing {in_path} -> {out_path}")
    try:
        pm = pretty_midi.PrettyMIDI(in_path)
    except Exception as e:
        print(f"  ! Failed to load MIDI {fname}: {e}")
        continue

    notes = midi_to_notes(pm)
    voice_notes = split_into_voices(notes)
    tensor = voices_to_tensor(voice_notes)  # [4, 3, T]

    np.save(out_path, tensor)

print("Done building dataset.")
