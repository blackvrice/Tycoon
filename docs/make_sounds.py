"""농장 효과음 일곱 개를 만들어 Assets/Audio/SFX에 쓴다. 사용법: python docs/make_sounds.py

외부 음원 없이 파형을 계산해 만들므로 표기나 사용 제한이 없다.
난수의 씨앗을 고정해 다시 실행해도 같은 파일이 나온다.
"""
import array
import math
import os
import random
import sys
import wave

RATE = 22050
OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Assets", "Audio", "SFX")

# 가장 큰 순간의 크기. 효과음마다의 음량은 AudioLibrary에서 정한다.
PEAK = 0.2


def tone(start, end, seconds, decay, overtone=0.0):
    """start에서 end로 미끄러지며 잦아드는 부드러운 음."""
    samples, phase = [], 0.0
    count = round(seconds * RATE)
    for i in range(count):
        t = i / RATE
        phase += 2 * math.pi * (start + (end - start) * i / count) / RATE
        attack = min(1.0, t / 0.004)
        samples.append(attack * math.exp(-t * decay) * (math.sin(phase) + overtone * math.sin(2 * phase)))
    return samples


def noise(seconds, decay, smooth, seed):
    """smooth가 0에 가까울수록 먹먹한 흙 소리, 1에 가까울수록 거친 물소리가 된다."""
    source, level, samples = random.Random(seed), 0.0, []
    for i in range(round(seconds * RATE)):
        t = i / RATE
        level += smooth * (source.uniform(-1, 1) - level)
        samples.append(min(1.0, t / 0.003) * math.exp(-t * decay) * level)
    return samples


def mix(*parts):
    """(소리, 시작 시각, 크기)를 겹친다."""
    size = max(len(data) + round(start * RATE) for data, start, _ in parts)
    samples = [0.0] * size
    for data, start, level in parts:
        offset = round(start * RATE)
        for i, value in enumerate(data):
            samples[offset + i] += level * value
    return samples


SOUNDS = {
    # 괭이와 도끼: 낮게 울리는 한 번과 흙이 부서지는 소리
    "Farm/farm_hoe_01": mix((tone(150, 70, .2, 22), 0, 1), (noise(.16, 30, .25, 1), .01, 1.6)),
    # 물뿌리개: 흩어지는 물줄기 위에 물방울 셋
    "Farm/farm_water_01": mix((noise(.45, 7, .5, 2), 0, .8), (tone(700, 1100, .07, 40), .05, .5),
                 (tone(900, 1350, .07, 40), .17, .45), (tone(600, 1000, .07, 40), .29, .4)),
    # 심기: 짧게 톡 올라가는 소리
    "Farm/farm_seed_01": mix((tone(420, 640, .11, 26, .2), 0, 1)),
    # 거두기: 두 음이 이어지는 맑은 종소리
    "Farm/harvest_pull_01": mix((tone(784, 784, .3, 11, .25), 0, .8), (tone(1175, 1175, .45, 9, .25), .08, 1)),
    # 할 수 없음: 낮은 음이 두 번 내려간다
    "UI/ui_error_01": mix((tone(260, 235, .13, 14, .35), 0, 1), (tone(205, 175, .2, 12, .35), .13, 1)),
    # 발소리 둘: 번갈아 들리도록 높이를 조금 다르게 한다
    "Move/footstep_01": mix((noise(.09, 45, .18, 3), 0, 1.6), (tone(130, 85, .08, 45), 0, .7)),
    "Move/footstep_02": mix((noise(.09, 45, .22, 4), 0, 1.6), (tone(150, 95, .08, 45), 0, .7)),
}


def write(name, samples):
    # 끝이 뚝 끊기지 않게 마지막 10밀리초를 줄인다.
    fade = round(.01 * RATE)
    for i in range(fade):
        samples[-1 - i] *= i / fade
    gain = PEAK / max(max(samples), -min(samples))
    data = array.array("h", (round(v * gain * 32767) for v in samples))
    if sys.byteorder == "big":
        data.byteswap()
    path = os.path.join(OUTPUT, name + ".wav")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(RATE)
        output.writeframes(data.tobytes())
    print(f"{name}: {len(data) / RATE:.2f}초, 평균 {math.sqrt(sum((v * gain) ** 2 for v in samples) / len(samples)):.3f}")


if __name__ == "__main__":
    for sound_name, sound in SOUNDS.items():
        write(sound_name, sound)
