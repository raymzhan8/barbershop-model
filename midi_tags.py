import os
from basic_pitch.inference import predict

TAGS_DIR = "./tags"
MIDI_DIR = "./tags-midi"

os.makedirs(MIDI_DIR, exist_ok=True)

for fname in sorted(os.listdir(TAGS_DIR)):
    if not fname.lower().endswith(".mp3"):
        continue

    audio_path = os.path.join(TAGS_DIR, fname)
    base_name = os.path.splitext(fname)[0]

    midi_out_path = os.path.join(MIDI_DIR, f"{base_name}.mid")

    # Optional: skip if we already made this MIDI
    if os.path.exists(midi_out_path):
        print(f"Skipping {fname}, MIDI already exists at {midi_out_path}")
        continue

    # -------------------------
    # Run Basic Pitch
    # -------------------------
    try:
        print(f"-> Transcribing {audio_path} with Basic Pitch...")
        model_output, midi_data, note_events = predict(audio_path)
    except Exception as e:
        print(f"  ! Basic Pitch error for file {fname}: {e}")
        continue

    # -------------------------
    # Save MIDI
    # -------------------------
    try:
        midi_data.write(midi_out_path)
        print(f"  -> Saved MIDI to {midi_out_path}")
    except Exception as e:
        print(f"  ! Failed to write MIDI for file {fname}: {e}")
        continue