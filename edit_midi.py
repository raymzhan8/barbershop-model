import os
import pretty_midi

# Input = raw Basic Pitch MIDIs
MIDI_IN_DIR = "./tags-midi"
# Output = cleaned + 4-voice split MIDIs
MIDI_OUT_DIR = "./tags-midi-clean-4voice"

os.makedirs(MIDI_OUT_DIR, exist_ok=True)


def clean_midi_in_pm(pm, gap_threshold=0.05):
    """
    Merge rearticulations of same pitch that are very close in time,
    and drop very high 'ghost' notes (overtones).
    """
    for instr in pm.instruments:
        # sort by pitch then start time for stable merging
        instr.notes.sort(key=lambda n: (n.pitch, n.start))

        merged_notes = []
        for note in instr.notes:
            if not merged_notes:
                merged_notes.append(note)
                continue

            prev = merged_notes[-1]
            same_pitch = (note.pitch == prev.pitch)

            gap = note.start - prev.end
            close_in_time = -0.02 <= gap <= gap_threshold

            if same_pitch and close_in_time:
                # extend previous note instead of keeping separate
                prev.end = max(prev.end, note.end)
            else:
                merged_notes.append(note)

        # overwrite with merged notes
        instr.notes = merged_notes

        # simple high-pitch filter to remove obvious overtones
        instr.notes = [n for n in instr.notes if n.pitch < 74]

    # NOTE: we never touch instr.pitch_bends here,
    # so pitch bend messages from Basic Pitch stay intact.


def split_into_four_voices(pm, onset_eps=0.03):
    """
    Take a PrettyMIDI object with (typically) one polyphonic instrument
    and split its notes into 4 monophonic voice tracks
    (Bass, Bari, Lead, Tenor) based on pitch ordering at each onset.

    This is a heuristic, but good enough for a first demo.
    """
    # 1) Flatten all notes from all instruments into a single list
    all_notes = []
    for instr in pm.instruments:
        all_notes.extend(instr.notes)

    if not all_notes:
        return pm  # nothing to do

    all_notes.sort(key=lambda n: n.start)

    # 2) Cluster notes by onset time within a small epsilon
    clusters = []
    current_cluster = [all_notes[0]]
    current_start = all_notes[0].start

    for note in all_notes[1:]:
        if abs(note.start - current_start) <= onset_eps:
            current_cluster.append(note)
        else:
            clusters.append(current_cluster)
            current_cluster = [note]
            current_start = note.start
    clusters.append(current_cluster)

    # 3) Create four new instruments: Bass, Bari, Lead, Tenor
    voice_names = ["Bass", "Bari", "Lead", "Tenor"]
    voices = [
        pretty_midi.Instrument(program=0, name=name)
        for name in voice_names
    ]

    # 4) Assign notes in each cluster from low→high into voices
    for cluster in clusters:
        cluster_sorted = sorted(cluster, key=lambda n: n.pitch)
        for idx, note in enumerate(cluster_sorted):
            voice_idx = min(idx, 3)  # if more than 4 notes, fold into Tenor
            voices[voice_idx].notes.append(note)

    # 5) Build a new PrettyMIDI with only the 4 voice instruments
    new_pm = pretty_midi.PrettyMIDI(initial_tempo=pm.estimate_tempo())
    for v in voices:
        if v.notes:  # only add non-empty voices
            new_pm.instruments.append(v)

    # We’re deliberately **not** moving pitch_bends here, because:
    #  - they live at the MIDI channel level
    #  - we’ll use Basic Pitch's note_events/model_outputs for
    #    continuous pitch during training instead.
    return new_pm


def process_all_midis():
    for fname in sorted(os.listdir(MIDI_IN_DIR)):
        if not fname.lower().endswith((".mid", ".midi")):
            continue

        in_path = os.path.join(MIDI_IN_DIR, fname)
        out_path = os.path.join(MIDI_OUT_DIR, fname)

        print(f"Cleaning + splitting {in_path} -> {out_path}")

        try:
            pm = pretty_midi.PrettyMIDI(in_path)
        except Exception as e:
            print(f"  ! Error loading {in_path}: {e}")
            continue

        # Step 1: clean in-place
        clean_midi_in_pm(pm, gap_threshold=0.05)

        # Step 2: split into 4 heuristic voices
        pm_split = split_into_four_voices(pm, onset_eps=0.03)

        try:
            pm_split.write(out_path)
        except Exception as e:
            print(f"  ! Error writing {out_path}: {e}")
            continue

    print("Done cleaning and splitting all MIDIs.")


if __name__ == "__main__":
    process_all_midis()
