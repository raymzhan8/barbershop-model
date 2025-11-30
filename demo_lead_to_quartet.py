# demo_lead_to_quartet.py
import os
import argparse
import numpy as np
import pretty_midi
from basic_pitch.inference import predict

from barbershop_representation import voices_to_tensor, tensor_to_midi
from baseline_model import generate_harmonies_from_lead

def lead_audio_to_lead_tensor(audio_path):
    """
    Use Basic Pitch on a solo lead, then wrap as [C, T].
    For now we cheat: we build a single-voice tensor with a
    pseudo-note covering the whole duration, just to show the pipe.
    """
    model_output, midi_data, note_events = predict(audio_path)
    pm = midi_data  # pretty_midi.PrettyMIDI object

    # very rough: merge all notes into one 'voice'
    notes = []
    for inst in pm.instruments:
        for n in inst.notes:
            notes.append((n.pitch, n.start, n.end))
    if not notes:
        raise ValueError("No notes detected in lead audio.")

    notes.sort(key=lambda x: x[1])
    start = min(s for _, s, _ in notes)
    end = max(e for _, _, e in notes)

    # Write them as one "voice 0"
    voice_notes = [notes] + [[] for _ in range(3)]  # 4 voices total
    tensor_full = voices_to_tensor(voice_notes)  # [4, 3, T]
    lead_tensor = tensor_full[0]  # [3, T]

    return lead_tensor

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("audio", help="Path to lead vocal WAV/MP3")
    parser.add_argument("--out_midi", default="demo_quartet.mid")
    args = parser.parse_args()

    lead_tensor = lead_audio_to_lead_tensor(args.audio)  # [3, T]

    quartet_tensor = generate_harmonies_from_lead(lead_tensor)  # [4, 3, T]

    pm = tensor_to_midi(quartet_tensor)  # pretty_midi.PrettyMIDI
    pm.write(args.out_midi)
    print(f"Saved quartet MIDI to {args.out_midi}")
    print("Open this in MuseScore/DAW and play in the YC interview.")

if __name__ == "__main__":
    main()
