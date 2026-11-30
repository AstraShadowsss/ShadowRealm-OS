#!/usr/bin/env python3
"""Build the original Shadow Messenger chimes using only the standard library.

Copyright (c) 2026 AstraShadows. Licensed under the project's MIT license.
"""
from pathlib import Path
import math
import struct
import wave

RATE = 48000
EVENTS = {
    "message": [(0, 660, .16, .24), (.10, 880, .20, .20)],
    "mention": [(0, 784, .18, .23), (.12, 988, .18, .22), (.24, 1175, .27, .20)],
    "sign-on": [(0, 523.25, .25, .19), (.14, 659.25, .25, .19), (.28, 783.99, .36, .19)],
    "sign-off": [(0, 659.25, .23, .18), (.15, 523.25, .24, .18), (.30, 392, .32, .17)],
}


def render(notes):
    duration = max(start + length for start, _, length, _ in notes) + .05
    samples = [0.0] * math.ceil(duration * RATE)
    for start, frequency, length, gain in notes:
        for i in range(int(length * RATE)):
            t = i / RATE
            attack = min(1.0, t / .012)
            release = min(1.0, (length - t) / .06)
            envelope = attack * release * math.exp(-3.2 * t / length)
            phase = 2 * math.pi * frequency * t
            tone = math.sin(phase) + .16 * math.sin(2 * phase) + .04 * math.sin(3 * phase)
            samples[round(start * RATE) + i] += gain * envelope * tone
    assert max(abs(sample) for sample in samples) < .70
    return b"".join(struct.pack("<h", round(sample * 32767)) for sample in samples)


if __name__ == "__main__":
    assets = Path(__file__).parent / "native/assets"
    for event, notes in EVENTS.items():
        with wave.open(str(assets / f"{event}.wav"), "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(RATE)
            output.writeframes(render(notes))
        print(event)
