# import pretty_midi

# def clean_midi(
#     midi_in_path,
#     midi_out_path,
#     gap_threshold=0.05,
#     vel_threshold=10
# ):
#     pm = pretty_midi.PrettyMIDI(midi_in_path)

#     for instr in pm.instruments:
#         instr.notes.sort(key=lambda n: (n.pitch, n.start))

#         merged_notes = []
#         for note in instr.notes:
#             if not merged_notes:
#                 merged_notes.append(note)
#                 continue

#             prev = merged_notes[-1]

#             same_pitch = (note.pitch == prev.pitch)

#             gap = note.start - prev.end
#             close_in_time = gap >= -0.02 and gap <= gap_threshold

#             if same_pitch and close_in_time:
#                 prev.end = max(prev.end, note.end)
#             else:
#                 merged_notes.append(note)

#         instr.notes = merged_notes

#         instr.notes = [n for n in instr.notes if n.pitch < 74]

#     pm.write(midi_out_path)
#     print(f"Saved cleaned MIDI to {midi_out_path}")

# clean_midi("./tags-midi/00031_After Today_AllParts.mid",
#                   "./tags-midi-clean/00031_After Today_AllParts_clean.mid")


import os
import pretty_midi

MIDI_DIR = "./tags-midi"
OUT_DIR = "./tags-midi-clean"

os.makedirs(OUT_DIR, exist_ok=True)

def clean_midi_in_pm(pm, gap_threshold=0.05, vel_threshold=10):
    for instr in pm.instruments:
        instr.notes.sort(key=lambda n: (n.pitch, n.start))

        merged_notes = []
        for note in instr.notes:
            if not merged_notes:
                merged_notes.append(note)
                continue

            prev = merged_notes[-1]

            same_pitch = (note.pitch == prev.pitch)

            gap = note.start - prev.end
            close_in_time = gap >= -0.02 and gap <= gap_threshold

            if same_pitch and close_in_time:
                prev.end = max(prev.end, note.end)
            else:
                merged_notes.append(note)

        instr.notes = merged_notes

        instr.notes = [n for n in instr.notes if n.pitch < 74]

for fname in sorted(os.listdir(MIDI_DIR)):
    if not fname.lower().endswith((".mid", ".midi")):
        continue

    in_path = os.path.join(MIDI_DIR, fname)
    out_path = os.path.join(OUT_DIR, fname)

    print(f"Cleaning {in_path} -> {out_path}")
    pm = pretty_midi.PrettyMIDI(in_path)
    clean_midi_in_pm(pm, gap_threshold=0.05, vel_threshold=10)
    pm.write(out_path)

print("Done cleaning all MIDIs.")