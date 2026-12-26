"""배경음악 세 곡(타이틀, 낮, 저녁)을 만들어 Assets/Audio/Music에 WAV로 쓴다.

파이썬 표준 라이브러리만 쓰며, 같은 악보에서는 언제나 같은 파일이 나온다.
곡을 고치려면 아래 악보(SONGS)를 바꾸고 다시 실행한다: python docs/compose_music.py [곡 이름...]
"""
import array
import math
import os
import random
import sys
import wave

RATE = 22050
OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Assets", "Audio", "Music")
NOTE_STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

# 화음을 이루는 음 (근음에서 반음 몇 개 위인지)
CHORD_SHAPES = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11)}

# 가락은 "음:박" 을 띄어 쓴다. r은 쉼표다. 화음은 마디마다 하나이며 / 로 나누면 마디를 반씩 쓴다.
DAY_A = """E5:1 G5:1 A5:.5 G5:.5 E5:1  C5:1 E5:1 D5:.5 C5:.5 A4:1  A4:.5 C5:.5 F5:1 E5:1 C5:1  D5:2.5 B4:.5 C5:.5 D5:.5
           E5:1 G5:1 A5:.5 G5:.5 E5:1  C6:1 B5:.5 A5:.5 G5:1 E5:1  F5:.5 E5:.5 D5:1 E5:.5 D5:.5 B4:1  C5:3 r:1"""
DAY_B = """A5:1.5 G5:.5 F5:1 A5:1  G5:1.5 F5:.5 E5:1 G5:1  F5:1 E5:.5 D5:.5 A4:1 D5:1  G4:1 B4:1 D5:1 r:1
           A5:1.5 G5:.5 F5:1 C6:1  G5:1.5 E5:.5 C5:1 E5:1  F5:1 D5:1 B4:.5 C5:.5 D5:1  C5:2 G4:1 r:1"""
DAY_A_CHORDS = "C Am F G C Am Dm/G C"
DAY_B_CHORDS = "F C Dm G F C Dm/G C"

TITLE_A = "B4:2 D5:1  A4:2 D5:1  G4:1 B4:1 E5:1  D5:2 C5:1  B4:2 G5:1  E5:1 D5:1 C5:1  A4:3  D5:1 C5:1 A4:1"
TITLE_A_END = "B4:2 D5:1  A4:2 D5:1  G4:1 B4:1 E5:1  D5:2 C5:1  B4:1 D5:1 G5:1  F#5:1 E5:1 F#5:1  G5:3  r:3"
TITLE_B = "E5:2 G5:1  F#5:2 A5:1  D5:2 F#5:1  E5:3  C5:1 D5:1 E5:1  D5:2 B4:1  C5:1 B4:1 A4:1  D5:3"
TITLE_A_CHORDS = "G D Em C G Am D D"
TITLE_A_END_CHORDS = "G D Em C G D G G"
TITLE_B_CHORDS = "C D Bm Em C G Am D"

EVENING = """C5:2 A4:1 C5:1  E5:3 r:1  D5:1.5 C5:.5 A4:2  G4:3 r:1  F4:1 A4:1 D5:2  C5:3 r:1  D5:1 C5:1 A4:1 F4:1  G4:3 r:1
             D5:2 F5:1 D5:1  E5:2 C5:2  C5:1.5 A4:.5 E4:2  F4:2 A4:2  Bb4:1 A4:1 G4:1 D5:1  C5:2 E4:2  F4:4  r:4"""
EVENING_CHORDS = "Fmaj7 Am7 Bbmaj7 C Dm7 Am7 Bbmaj7 C Bbmaj7 C Am7 Dm7 Gm7 C7 Fmaj7 Fmaj7"

SONGS = {
    "title": dict(bpm=92, beats=3, style="waltz", lead="bell",
                  melody=" ".join((TITLE_A, TITLE_A_END, TITLE_B, TITLE_A_END)),
                  chords=" ".join((TITLE_A_CHORDS, TITLE_A_END_CHORDS, TITLE_B_CHORDS, TITLE_A_END_CHORDS))),
    "day": dict(bpm=108, beats=4, style="stroll", lead="pluck",
                melody=" ".join((DAY_A, DAY_A, DAY_B, DAY_A)),
                chords=" ".join((DAY_A_CHORDS, DAY_A_CHORDS, DAY_B_CHORDS, DAY_A_CHORDS))),
    "evening": dict(bpm=66, beats=4, style="calm", lead="bell", melody=EVENING, chords=EVENING_CHORDS),
}


def pitch(name):
    """음 이름(F#5, Bb4)을 MIDI 번호로 바꾼다."""
    step = NOTE_STEPS[name[0]] + name.count("#") - name[1:].count("b")
    return step + 12 * (int(name[-1]) + 1)


def frequency(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def render_note(instrument, midi, seconds):
    """음 하나의 파형. 소리를 끊지 않도록 악기마다 여운을 붙인다."""
    freq = frequency(midi)
    step = 2 * math.pi * freq / RATE
    sin, exp = math.sin, math.exp

    if instrument in ("bell", "pluck"):
        # 배음마다 사라지는 빠르기를 달리해 오르골(bell)과 칼림바(pluck) 같은 소리를 낸다.
        partials = ((1, 1.0, 2.2), (2, .28, 3.6), (4, .16, 7.0)) if instrument == "bell" else \
                   ((1, 1.0, 4.2), (2, .35, 7.0), (3, .18, 11.0))
        count = int(RATE * (1.9 if instrument == "bell" else 1.1))
        wave_data = [0.0] * count
        for multiple, level, decay in partials:
            if freq * multiple > RATE * .45:
                continue
            omega, rate = step * multiple, -decay / RATE
            wave_data = [v + level * exp(rate * i) * sin(omega * i) for i, v in enumerate(wave_data)]
        attack, release = 60, 900
    elif instrument == "bass":
        count = int(RATE * (seconds + .12))
        rate = -1.6 / RATE
        wave_data = [exp(rate * i) * (sin(step * i) + .3 * sin(2 * step * i)) for i in range(count)]
        attack, release = 120, 1800
    else:
        # 두 소리를 조금 어긋나게 겹쳐 부드럽게 일렁이는 화음을 깐다.
        count = int(RATE * (seconds + .5))
        other = step * 1.004
        wave_data = [sin(step * i) + sin(other * i) + .2 * sin(2 * step * i) for i in range(count)]
        attack, release = int(RATE * .35), int(RATE * .5)

    for i in range(min(attack, count)):
        wave_data[i] *= i / attack
    for i in range(min(release, count)):
        wave_data[count - 1 - i] *= i / release
    return wave_data


class Track:
    """한 바퀴 길이의 소리판. 끝을 넘어간 여운은 처음으로 돌아와 이어지므로 반복해도 끊기지 않는다."""

    def __init__(self, beats, bpm):
        self.seconds_per_beat = 60 / bpm
        self.samples = [0.0] * round(beats * self.seconds_per_beat * RATE)
        self.cache = {}

    def play(self, instrument, midi, beat, length, level):
        key = (instrument, midi, length)
        if key not in self.cache:
            self.cache[key] = render_note(instrument, midi, length * self.seconds_per_beat)
        self.add(self.cache[key], beat, level)

    def add(self, data, beat, level):
        size = len(self.samples)
        start = round(beat * self.seconds_per_beat * RATE) % size
        first = min(len(data), size - start)
        for source, target, count in ((0, start, first), (first, 0, len(data) - first)):
            part = self.samples[target:target + count]
            self.samples[target:target + count] = [a + level * b for a, b in zip(part, data[source:source + count])]

    def add_echo(self, seconds, level):
        """작은 방에서 울리는 느낌. 한 바퀴를 돌려 섞어 이음매가 없다."""
        shift = round(seconds * RATE)
        delayed = self.samples[-shift:] + self.samples[:-shift]
        self.samples = [a + level * b for a, b in zip(self.samples, delayed)]

    def write(self, path):
        # 세 곡의 크기를 맞춘다. 평균 크기를 기준으로 하되 가장 큰 순간이 찢어지지 않게 한다.
        rms = math.sqrt(sum(v * v for v in self.samples) / len(self.samples))
        peak = max(max(self.samples), -min(self.samples))
        gain = min(.1 / rms, .7 / peak)
        data = array.array("h", (round(v * gain * 32767) for v in self.samples))
        if sys.byteorder == "big":
            data.byteswap()
        with wave.open(path, "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(RATE)
            output.writeframes(data.tobytes())
        return len(data) / RATE, rms * gain, peak * gain


def read_melody(text):
    beat = 0.0
    for token in text.split():
        name, length = token.split(":")
        if name != "r":
            yield pitch(name), beat, float(length)
        beat += float(length)


def read_chords(text, beats_per_bar):
    """(시작 박, 길이, 근음, 구성음) 을 차례로 낸다."""
    for bar, names in enumerate(text.split()):
        parts = names.split("/")
        length = beats_per_bar / len(parts)
        for index, name in enumerate(parts):
            root = name[:2] if name[1:2] in ("#", "b") else name[:1]
            yield bar * beats_per_bar + index * length, length, pitch(root + "3"), CHORD_SHAPES[name[len(root):]]


def play_accompaniment(track, style, beat, length, root, shape):
    notes = [root + step for step in shape]
    bass = root - 12 if root - 12 >= 40 else root
    if style == "waltz":
        track.play("bass", bass, beat, 1, .5)
        for offset in (1, 2):
            for note in notes[:3]:
                track.play("pluck", note + 12 if note < 52 else note, beat + offset, 1, .13)
        track.play("pad", notes[1], beat, length, .05)
        track.play("pad", notes[2], beat, length, .05)
    elif style == "stroll":
        for offset in range(0, int(length), 2):
            track.play("bass", bass if offset == 0 else bass + 7, beat + offset, 1.5, .5)
        # 여덟 번으로 나눈 화음이 발걸음처럼 이어진다.
        pattern = (0, 2, 1, 2, 0, 2, 1, 2)
        for i in range(int(length * 2)):
            track.play("pluck", notes[pattern[i]] + (12 if pattern[i] == 0 else 0), beat + i / 2, .5, .2 if i % 2 else .15)
    else:
        track.play("bass", bass, beat, length * .9, .32)
        for note in notes:
            track.play("pad", note, beat, length, .085)
        for i, note in enumerate((notes[0], notes[2], notes[1] + 12)):
            track.play("pluck", note + 12, beat + 1 + i * .5, .5, .09)


def add_shaker(track, beats, level):
    """엇박마다 아주 작게 사각거리는 소리. 씨앗을 고정해 다시 만들어도 같다."""
    noise = random.Random(7)
    count = int(RATE * .05)
    grain = [noise.uniform(-1, 1) * (1 - i / count) ** 3 for i in range(count)]
    grain = [b - a for a, b in zip([0.0] + grain, grain)]
    for beat in range(beats):
        track.add(grain, beat + .5, level)


def compose(name):
    song = SONGS[name]
    chords = list(read_chords(song["chords"], song["beats"]))
    beats = len(song["chords"].split()) * song["beats"]
    melody = list(read_melody(song["melody"]))
    assert sum(float(token.split(":")[1]) for token in song["melody"].split()) == beats, f"{name}: 가락과 화음의 길이가 다르다"
    track = Track(beats, song["bpm"])

    for midi, beat, length in melody:
        track.play(song["lead"], midi, beat, length, .62)
        # 낮 곡의 뒤쪽 절반은 한 옥타브 위의 오르골을 살짝 겹쳐 처음과 다르게 들리게 한다.
        if song["style"] == "stroll" and beat >= beats / 2:
            track.play("bell", midi + 12, beat, length, .13)

    for beat, length, root, shape in chords:
        play_accompaniment(track, song["style"], beat, length, root, shape)

    if song["style"] == "stroll":
        add_shaker(track, beats, .05)

    track.add_echo(.23, .22)
    track.add_echo(.41, .13)
    seconds, rms, peak = track.write(os.path.join(OUTPUT, name + ".wav"))
    print(f"{name}: {seconds:.1f}초, 평균 {20 * math.log10(rms):.1f} dB, 최대 {20 * math.log10(peak):.1f} dB")


if __name__ == "__main__":
    os.makedirs(OUTPUT, exist_ok=True)
    for song_name in sys.argv[1:] or SONGS:
        compose(song_name)
