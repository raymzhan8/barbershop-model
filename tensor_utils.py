# tensor_utils.py
import numpy as np
import pretty_midi

FRAME_HZ = 100.0  # 10 ms per frame
NUM_VOICES = 4
NUM_CHANNELS = 3  # onset, sustain, pitch_dev
PITCH_BEND_RANGE_SEMITONES = 2.0  # Basic Pitch's default

def estimate_note_cents_from_pitch_bend(note, pitch_bends):
    """
    Estimate average cents deviation for a note, using all pitch-bend
    events within [note.start, note.end].

    pretty_midi.PitchBend.pitch is in [-8192, 8191].
    We assume a pitch-bend range of +/- 2 semitones (Basic Pitch default).
    """
    # collect bends inside the note
    vals = []
    for pb in pitch_bends:
        if pb.time < note.start:
            continue
        if pb.time > note.end:
            break
        vals.append(pb.pitch)

    if not vals:
        return 0.0

    vals = np.asarray(vals, dtype=np.float32)
    # convert to semitone offset
    semitone_offset = (vals / 8192.0) * PITCH_BEND_RANGE_SEMITONES
    cents = float(np.mean(semitone_offset) * 100.0)
    return cents


def midi_to_tensor(pm: pretty_midi.PrettyMIDI) -> np.ndarray:
    """
    Convert a PrettyMIDI with up to 4 instruments (Bass/Bari/Lead/Tenor)
    into a tensor [4, 3, T] with onset, sustain, and pitch_deviation_cents.
    """
    # 1) find max time across all instruments
    max_time = 0.0
    for inst in pm.instruments:
        for n in inst.notes:
            max_time = max(max_time, n.end)
    if max_time <= 0:
        raise ValueError("MIDI has no notes.")

    T = int(np.ceil(max_time * FRAME_HZ))
    tensor = np.zeros((NUM_VOICES, NUM_CHANNELS, T), dtype=np.float32)

    # 2) fill voice channels
    for v in range(NUM_VOICES):
        if v >= len(pm.instruments):
            break  # remaining voices stay all zeros

        inst = pm.instruments[v]
        pitch_bends = sorted(inst.pitch_bends, key=lambda pb: pb.time)

        for note in inst.notes:
            start_idx = int(np.floor(note.start * FRAME_HZ))
            end_idx = max(start_idx, int(np.ceil(note.end * FRAME_HZ)))
            if start_idx >= T:
                continue
            end_idx = min(end_idx, T)

            # onset channel
            tensor[v, 0, start_idx] = 1.0
            # sustain channel
            tensor[v, 1, start_idx:end_idx] = 1.0

            # pitch deviation (same value over the note duration)
            cents = estimate_note_cents_from_pitch_bend(note, pitch_bends)
            tensor[v, 2, start_idx:end_idx] = cents

    return tensor  # [4, 3, T]
