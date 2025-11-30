import numpy as np
import pretty_midi

# --- config ---
FRAME_HZ = 100.0          # 10 ms per frame
NUM_VOICES = 4            # (Bass, Bari, Lead, Tenor)
CHANNELS = 3              # onset, sustain, pitch_deviation
MIDI_REF_PITCH = 69       # A4
MIDI_REF_FREQ = 440.0

def midi_to_notes(pm: pretty_midi.PrettyMIDI):
    """Return all notes as (pitch, start, end) from all instruments."""
    notes = []
    for inst in pm.instruments:
        for n in inst.notes:
            notes.append((n.pitch, n.start, n.end))
    notes.sort(key=lambda x: x[1])
    return notes

def split_into_voices(notes, num_voices=NUM_VOICES):
    """
    Heuristic voice-splitting:
    at each overlapping region, sort by pitch low→high and assign
    to Bass/Bari/Lead/Tenor.
    """
    # Simple: group notes by (start, end) quantized to frames
    # You can refine later.
    events = []
    for pitch, s, e in notes:
        events.append((s, "on", pitch))
        events.append((e, "off", pitch))
    events.sort()

    active = []
    voice_notes = [[] for _ in range(num_voices)]

    for t, ev, pitch in events:
        if ev == "on":
            active.append((pitch, t))
            active.sort(key=lambda x: x[0])  # sort by pitch
        else:
            # find matching active
            match_idx = None
            for i, (p, st) in enumerate(active):
                if p == pitch:
                    match_idx = i
                    start_time = st
                    break
            if match_idx is None:
                continue
            active.pop(match_idx)

            # assign voice by rank in pitch at onset
            # rank ~ where this pitch would be in sorted list
            # here we approximate: bass=0, bari=1, lead=2, tenor=3
            # clamp to available voices
            # (you can refine with more context later)
            sorted_pitches = sorted([p for p, _ in active] + [pitch])
            rank = sorted_pitches.index(pitch)
            voice_id = max(0, min(num_voices - 1, rank))
            voice_notes[voice_id].append((pitch, start_time, t))

    return voice_notes  # list[voice_id] -> list of (pitch, start, end)

def pitch_to_cents(pitch):
    """Deviation from nearest 12-TET in cents (using MIDI pitch)."""
    midi_num = pitch
    # equal-tempered frequency
    f_equal = MIDI_REF_FREQ * (2.0 ** ((midi_num - MIDI_REF_PITCH) / 12.0))
    # here we don't have continuous frequency, so deviation is 0 by default
    # later you can swap in Basic Pitch per-frame frequencies if you want
    return 0.0

def voices_to_tensor(voice_notes, frame_hz=FRAME_HZ):
    """
    voice_notes: list[V] of [(pitch, start, end)]
    returns tensor [V, C, T] with channels onset/sustain/pitch_dev.
    """
    max_time = 0.0
    for vn in voice_notes:
        for _, _, e in vn:
            max_time = max(max_time, e)
    T = int(np.ceil(max_time * frame_hz))

    tensor = np.zeros((NUM_VOICES, CHANNELS, T), dtype=np.float32)

    for v, vn in enumerate(voice_notes):
        for pitch, s, e in vn:
            start_idx = int(np.floor(s * frame_hz))
            end_idx = max(start_idx, int(np.ceil(e * frame_hz)))

            if start_idx < T:
                tensor[v, 0, start_idx] = 1.0  # onset
            tensor[v, 1, start_idx:end_idx] = 1.0  # sustain

            cents = pitch_to_cents(pitch)
            tensor[v, 2, start_idx:end_idx] = cents

    return tensor  # [V, C, T]

def tensor_to_midi(tensor, frame_hz=FRAME_HZ):
    """
    Rough inverse: treat any sustained region as a note, use a fixed base pitch
    per voice plus pitch_deviation ignored (demo only).
    """
    pm = pretty_midi.PrettyMIDI()
    base_pitches = [40, 47, 52, 59]  # Bass, Bari, Lead, Tenor (roughly)

    V, C, T = tensor.shape

    for v in range(V):
        inst = pretty_midi.Instrument(program=0, name=f"Voice{v}")
        sustain = tensor[v, 1]  # [T]
        in_note = False
        start_idx = 0
        for t in range(T):
            if sustain[t] > 0.5 and not in_note:
                in_note = True
                start_idx = t
            elif sustain[t] <= 0.5 and in_note:
                in_note = False
                end_idx = t
                s = start_idx / frame_hz
                e = end_idx / frame_hz
                pitch = base_pitches[v]
                inst.notes.append(
                    pretty_midi.Note(velocity=80, pitch=pitch, start=s, end=e)
                )
        if in_note:
            s = start_idx / frame_hz
            e = T / frame_hz
            pitch = base_pitches[v]
            inst.notes.append(
                pretty_midi.Note(velocity=80, pitch=pitch, start=s, end=e)
            )

        pm.instruments.append(inst)

    return pm
