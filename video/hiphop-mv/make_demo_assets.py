#!/usr/bin/env python3
"""make_mv.py 시험용 재료 만들기: 예시 힙합 비트(92 BPM, 16마디), 번호 붙은 예시 영상 6개, 예시 가사(LRC).

    python make_demo_assets.py 시험폴더 --font 글꼴.ttf
"""
import argparse
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 44100
BPM = 92
BEAT = 60 / BPM
BAR = BEAT * 4
N_BARS = 16
LYRICS = [
    "요! 우리는 힙합유치원",
    "작은 손에 마이크 꽉 쥐고",
    "봄 여름 가을 겨울 지나",
    "키도 마음도 쑥쑥 자랐지",
    "친구야 고마워 손 잡아 줘서",
    "선생님 사랑해요 진짜로",
    "이제는 초등학교 가지만",
    "우리의 꿈은 여기서 시작해",
    "졸업 졸업 축하해",
    "우리 모두 빛나는 스타",
    "손을 들어 하늘 높이",
    "힙합유치원 영원히",
]
LYRIC_START_BAR = 2


def env(n, attack, decay):
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    return a * np.exp(-t / decay)


def add(buf, start, sig):
    i = int(start * SR)
    j = min(len(buf), i + len(sig))
    if i < len(buf):
        buf[i:j] += sig[: j - i]


def kick():
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    f = 45 + 90 * np.exp(-t / 0.04)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.16) * 0.95


def snare(rng):
    n = int(0.25 * SR)
    noise = rng.standard_normal(n)
    noise = noise - np.r_[0, noise[:-1]] * 0.6
    t = np.arange(n) / SR
    return (noise * 0.35 * env(n, 0.001, 0.07) + np.sin(2 * np.pi * 190 * t) * 0.4 * env(n, 0.001, 0.05))


def hat(rng, open_=False):
    n = int((0.18 if open_ else 0.05) * SR)
    noise = rng.standard_normal(n)
    hp = noise - np.r_[0, noise[:-1]]
    return hp * 0.12 * env(n, 0.0005, 0.06 if open_ else 0.015)


def tone(freq, dur, vol, attack=0.01, decay=0.4, harm=(1, 0.5, 0.25)):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * freq * (k + 1) * t) for k, a in enumerate(harm))
    return s * env(n, attack, decay) * vol


def make_song(path: Path):
    rng = np.random.default_rng(7)
    total = N_BARS * BAR + 1.5
    buf = np.zeros(int(total * SR))
    chords = [(220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (261.6, 329.6, 392.0), (196.0, 246.9, 293.7)]
    roots = [110.0, 87.3, 130.8, 98.0]
    K, S = kick(), snare(rng)
    for bar in range(N_BARS):
        t0 = bar * BAR
        c = bar % 4
        full = 2 <= bar < 14
        chorus = 10 <= bar < 14
        for f in chords[c]:  # 화음 패드
            add(buf, t0, tone(f, BAR, 0.05, attack=0.25, decay=2.5, harm=(1, 0.3)))
        add(buf, t0, tone(chords[c][2] * 2, 0.3, 0.06, decay=0.2))  # 마디 시작 종소리
        for step in range(16):
            ts = t0 + step * BEAT / 4
            if step % 2 == 0:
                add(buf, ts, hat(rng, open_=(step == 14)))
            if not full:
                continue
            if step in (0, 8, 10) or (step == 14 and bar % 2 == 1):
                add(buf, ts, K)
                add(buf, ts, tone(roots[c] / 2, BEAT * 0.9, 0.35, decay=0.35, harm=(1, 0.2)))
            if step in (4, 12):
                add(buf, ts, S)
            if chorus and step % 2 == 0:  # 후렴 멜로디
                f = chords[c][(step // 2) % 3] * 2
                add(buf, ts, tone(f, BEAT / 2, 0.07, decay=0.12))
    buf /= np.max(np.abs(buf)) / 0.9
    wav = path.with_suffix(".wav")
    sf.write(wav, buf, SR)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-c:a", "libmp3lame", "-b:a", "192k", str(path)], check=True)
    wav.unlink()


CLIPS = [  # 이름, 길이(초), 크기, 색1, 색2
    ("01_인트로_다같이", 7.2, "1920x1080", "0x3a0ca3", "0xf72585"),
    ("02_어린이A", 6.0, "1920x1080", "0x06d6a0", "0x118ab2"),
    ("03_어린이B", 8.5, "1080x1920", "0xffd166", "0xef476f"),
    ("04_어린이C", 6.0, "1440x1080", "0x8338ec", "0x3a86ff"),
    ("05_어린이D", 7.0, "1920x1080", "0xfb5607", "0xffbe0b"),
    ("06_엔딩_단체", 9.0, "1920x1080", "0x2b2d42", "0xef233c"),
]


def make_clips(folder: Path, font: str):
    for name, dur, size, c0, c1 in CLIPS:
        w, h = (int(v) for v in size.split("x"))
        fs = int(min(w, h) * 0.16)
        label = name.split("_", 1)[1].replace("_", " ")
        vf = (f"drawbox=x='(iw-200)*(0.5+0.45*sin(2*PI*t/3))':y=ih*0.62:w=200:h=200:color=white@0.85:t=fill,"
              f"drawtext=fontfile='{font}':text='{label}':fontsize={fs}:fontcolor=white:borderw=6:bordercolor=black@0.6:"
              f"x=(w-text_w)/2:y=h*0.25,"
              f"drawtext=fontfile='{font}':text='예시 영상 {name[:2]}번 / {dur:g}초':fontsize={fs // 3}:fontcolor=white:"
              f"x=(w-text_w)/2:y=h*0.25+{fs * 1.2:.0f},"
              f"drawtext=fontfile='{font}':text='%{{eif\\:t\\:d}}.%{{eif\\:mod(t*10\\,10)\\:d}}초':fontsize={fs // 4}:fontcolor=white@0.8:x=30:y=h-th-30")
        src = f"gradients=s={w}x{h}:c0={c0}:c1={c1}:speed=0.03:d={dur}:r=30"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", src, "-vf", vf,
                        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                        str(folder / f"{name}.mp4")], check=True)


def write_lyrics(folder: Path):
    rows = []
    for k, text in enumerate(LYRICS):
        t = (LYRIC_START_BAR + k) * BAR + BEAT * 0.5  # 마디 첫 박 반 박 뒤부터 부른다고 가정
        m, s = divmod(t, 60)
        rows.append(f"[{int(m):02d}:{s:05.2f}]{text}")
    (folder / "가사.lrc").write_text("\n".join(rows) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--font", required=True)
    a = ap.parse_args()
    folder = Path(a.folder)
    folder.mkdir(parents=True, exist_ok=True)
    make_song(folder / "00_예시음원_92bpm.mp3")
    make_clips(folder, a.font)
    write_lyrics(folder)
    print("예시 재료:", folder)


if __name__ == "__main__":
    main()
