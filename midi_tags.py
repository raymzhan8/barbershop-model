import os
from basic_pitch.inference import predict_and_save
from basic_pitch import ICASSP_2022_MODEL_PATH

TAGS_DIR = "./tags"
MIDI_DIR = "./tags-midi"
os.makedirs(MIDI_DIR, exist_ok=True)

for fname in sorted(os.listdir(TAGS_DIR)):
    if not fname.lower().endswith(".mp3"):
        continue

    audio_path = os.path.join(TAGS_DIR, fname)
    base_name = os.path.splitext(fname)[0]

    midi_out_path = os.path.join(MIDI_DIR, f"{base_name}.mid")

    if os.path.exists(midi_out_path):
        print(f"Skipping {fname}, MIDI already exists at {midi_out_path}")
        continue

    print(f"-> Transcribing {audio_path} with Basic Pitch...")

    try:
        # basic-pitch will automatically name outputs based on the audio filename
        predict_and_save(
            input_audio_path_list=[audio_path],
            output_directory=MIDI_DIR,
            save_midi=True,
            sonify_midi=False,
            save_model_outputs=True,   # <-- keeps pitch contour etc.
            save_notes=True,          # <-- keeps per-note CSV (has freq)
            model_path=ICASSP_2022_MODEL_PATH,
        )
    except Exception as e:
        print(f"  ! Basic Pitch error for file {fname}: {e}")
        continue

    # The MIDI is saved as <base_name>.mid by predict_and_save
    # so you already have what you need + extra pitch info.
    print(f"  -> Saved outputs for {fname} into {MIDI_DIR}")
