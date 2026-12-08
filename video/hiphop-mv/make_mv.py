#!/usr/bin/env python3
"""힙합유치원 뮤비 합치기.

한 폴더 안의 번호 붙은 영상들(01_..., 02_...)을 같은 폴더의 음원에 맞춰
한 편으로 이어 붙이고, 가사를 노래방 자막으로 입힌다.

    python make_mv.py "H:\\...\\2026 힙합유치원 뮤비 영상 모음 및 음원"

- 영상 순서: 파일 이름 앞의 숫자 순서
- 음원: 폴더 안의 음원 파일 (여러 개면 --song 으로 지정)
- 가사: 폴더 안의 '가사' 또는 'lyrics' 가 들어간 .txt/.lrc (없으면 자막 없이)
- 장면 전환: 각 영상 길이를 음원 길이에 맞게 비율로 나눈 뒤, 가장 가까운 마디 첫 박에 맞춤
- 결과: 폴더 안 '_합본_결과' 폴더 (원본 파일은 건드리지 않음)

필요한 것: ffmpeg, python 패키지 numpy·librosa·soundfile
가사 자동 싱크(--align whisper)는 faster-whisper 패키지가 추가로 필요하다.
"""
from __future__ import annotations

import argparse
import csv
import difflib
import math
import re
import shutil
import subprocess
import sys
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm", ".wmv", ".mts"}
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".wma"}
LYRIC_EXT = {".txt", ".lrc"}
OUT_DIR_NAME = "_합본_결과"
SCRIPT_DIR = Path(__file__).resolve().parent
FONT_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/blackhansans/BlackHanSans-Regular.ttf"
FONT_FAMILY = "Black Han Sans"
MAX_SLOW = 1.3  # 영상이 자리보다 짧을 때 최대 이만큼 느리게, 나머지는 마지막 장면 정지


# ───────────────────────── 공통 ─────────────────────────

def say(msg: str) -> None:
    print(msg, flush=True)


def run(cmd: list[str], cwd: Path | None = None) -> str:
    p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        sys.stderr.write(p.stderr[-3000:])
        raise SystemExit(f"명령 실패: {' '.join(cmd[:6])} ...")
    return p.stdout


def natural_key(name: str):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", name)]


def fmt_time(t: float) -> str:
    m, s = divmod(max(t, 0.0), 60)
    return f"{int(m)}:{s:05.2f}"


def probe(path: Path, ffprobe: str) -> dict:
    out = run([ffprobe, "-v", "error", "-select_streams", "v:0",
               "-show_entries", "stream=width,height:stream_side_data=rotation:format=duration",
               "-of", "default=nw=1", str(path)])
    info: dict = {}
    for line in out.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            info[k.strip()] = v.strip()
    w, h = int(info.get("width", 0) or 0), int(info.get("height", 0) or 0)
    try:
        rot = abs(int(float(info.get("rotation", 0) or 0)))
    except ValueError:
        rot = 0
    if rot in (90, 270):
        w, h = h, w
    return {"duration": float(info.get("duration", 0) or 0), "width": w, "height": h}


# ───────────────────────── 파일 찾기 ─────────────────────────

def find_inputs(folder: Path, song: str | None, lyrics: str | None):
    files = [p for p in folder.iterdir() if p.is_file() and not p.name.startswith(".")]
    clips = sorted([p for p in files if p.suffix.lower() in VIDEO_EXT], key=lambda p: natural_key(p.name))
    if not clips:
        raise SystemExit(f"영상 파일이 없습니다: {folder}")

    if song:
        song_path = Path(song) if Path(song).is_absolute() else folder / song
    else:
        audios = sorted([p for p in files if p.suffix.lower() in AUDIO_EXT], key=lambda p: natural_key(p.name))
        if not audios:
            raise SystemExit("음원 파일이 없습니다. --song 으로 지정해 주세요.")
        if len(audios) > 1:
            say("음원이 여러 개라 가장 큰 파일을 씁니다 (바꾸려면 --song): " + ", ".join(a.name for a in audios))
            audios.sort(key=lambda p: p.stat().st_size, reverse=True)
        song_path = audios[0]

    lyric_path = None
    if lyrics:
        lyric_path = Path(lyrics) if Path(lyrics).is_absolute() else folder / lyrics
    else:
        cands = [p for p in files if p.suffix.lower() in LYRIC_EXT
                 and ("가사" in p.stem or "lyric" in p.stem.lower())]
        if cands:
            cands.sort(key=lambda p: (p.suffix.lower() != ".lrc", natural_key(p.name)))
            lyric_path = cands[0]
    return clips, song_path, lyric_path


# ───────────────────────── 음원 분석 ─────────────────────────

@dataclass
class Grid:
    duration: float
    tempo: float
    beats: np.ndarray          # 모든 박 (초)
    bars: np.ndarray           # 마디 첫 박 (초)
    regular: bool = True
    first_sound: float = 0.0


def analyze_song(path: Path, downbeat_offset: int | None) -> Grid:
    import librosa

    y, sr = librosa.load(str(path), sr=22050, mono=True)
    dur = len(y) / sr
    hop = 512
    onset = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    tempo, beats = librosa.beat.beat_track(onset_envelope=onset, sr=sr, hop_length=hop, units="time")
    tempo = float(np.atleast_1d(tempo)[0])
    beats = np.asarray(beats, dtype=float)
    if len(beats) < 8:
        raise SystemExit("음원에서 박자를 찾지 못했습니다.")

    # 박 간격이 일정한 곡(대부분의 힙합·AI 음원)은 일정한 격자로 다듬고 곡 끝까지 늘린다
    ibi = float(np.median(np.diff(beats)))
    idx = np.round((beats - beats[0]) / ibi)
    b, a = np.polyfit(idx, beats, 1)
    resid = beats - (a + b * idx)
    regular = float(np.std(resid)) < 0.04
    if regular:
        # 박 위치를 더 촘촘한 간격(약 6ms)으로 다시 재서 격자 전체를 미세 조정
        fine_hop = 128
        fine = librosa.onset.onset_strength(y=y, sr=sr, hop_length=fine_hop, n_fft=512)
        deltas = []
        for t in a + b * idx:
            f0 = int((t - 0.07) * sr / fine_hop)
            f1 = int((t + 0.07) * sr / fine_hop)
            if f0 < 0 or f1 >= len(fine):
                continue
            seg = fine[f0:f1 + 1]
            if seg.max() > 0:
                deltas.append((f0 + int(np.argmax(seg))) * fine_hop / sr - t)
        if deltas:
            a += float(np.median(deltas))
        k0 = math.floor(-a / b)
        k1 = math.ceil((dur - a) / b)
        grid = a + b * np.arange(k0, k1 + 1)
        grid = grid[(grid >= -1e-6) & (grid <= dur + 1e-6)]
        tempo = 60.0 / b
    else:
        grid = beats

    # 마디 첫 박 찾기: 낮은음(킥·베이스) 시작 + 화음 바뀜이 가장 강한 박 위치
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop))
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
    low = S[freqs < 150].sum(axis=0)
    low_on = np.maximum(0, np.diff(low, prepend=low[:1]))
    chroma = librosa.feature.chroma_stft(S=S ** 2, sr=sr)
    chroma_nov = np.r_[0, np.linalg.norm(np.diff(chroma, axis=1), axis=0)]

    fr = np.clip(librosa.time_to_frames(grid, sr=sr, hop_length=hop), 0, len(low_on) - 1)

    def around(arr, f):
        return arr[max(0, f - 2): f + 3].max()

    lo = np.array([around(low_on, f) for f in fr])
    ch = np.array([around(chroma_nov, f) for f in fr])
    lo = lo / (lo.max() + 1e-9)
    ch = ch / (ch.max() + 1e-9)
    score = lo + ch
    if downbeat_offset is None:
        phase = int(np.argmax([score[p::4].mean() if len(score[p::4]) else 0 for p in range(4)]))
    else:
        phase = downbeat_offset % 4
    bars = grid[phase::4]

    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    loud = np.nonzero(rms > 0.1 * rms.max())[0]
    first_sound = float(librosa.frames_to_time(loud[0], sr=sr, hop_length=hop)) if len(loud) else 0.0
    return Grid(dur, tempo, grid, bars, regular, first_sound)


# ───────────────────────── 장면 배치 ─────────────────────────

@dataclass
class Slot:
    clip: Path
    start: float
    end: float
    clip_dur: float
    speed: float = 1.0      # 1보다 크면 느리게
    freeze: float = 0.0     # 마지막 장면 정지 시간
    bars: float = 0.0


def slot_cost(L: float, d: float) -> float:
    """자리 길이 L 에 원래 길이 d 영상을 넣을 때의 어색함. 자르기보다 느리게·정지를 더 싫어한다."""
    r = L / d
    if r <= 1:
        return (1 - r) ** 2
    return 4 * (r - 1) ** 2 + (10 * (r - MAX_SLOW) if r > MAX_SLOW else 0)


def fit_boundaries(lens: list[float], grid: np.ndarray, dur: float, min_gap: float) -> list[float] | None:
    """장면 경계를 격자(마디나 박) 위에서 골라, 각 영상이 원래 길이에 가장 가깝게 들어가도록 한다."""
    P = [0.0] + [float(t) for t in grid if min_gap * 0.5 < t < dur - min_gap * 0.5] + [dur]
    G, M = len(P), len(lens)
    if G - 1 < M:
        return None
    INF = float("inf")
    dp = np.full((M + 1, G), INF)
    back = np.zeros((M + 1, G), dtype=int)
    dp[0][0] = 0.0
    for i in range(1, M + 1):
        d = lens[i - 1]
        js = [G - 1] if i == M else range(1, G - 1)
        for j in js:
            best, arg = INF, -1
            for k in range(j):
                if dp[i - 1][k] == INF or P[j] - P[k] < min_gap:
                    continue
                c = dp[i - 1][k] + slot_cost(P[j] - P[k], d)
                if c < best:
                    best, arg = c, k
            dp[i][j], back[i][j] = best, arg
    if dp[M][G - 1] == INF:
        return None
    pts, j = [], G - 1
    for i in range(M, 0, -1):
        pts.append(P[j])
        j = back[i][j]
    pts.append(0.0)
    return pts[::-1]


def plan_slots(clips: list[Path], durs: list[float], g: Grid, snap: str) -> list[Slot]:
    seq = list(range(len(clips)))
    # 영상이 음원보다 많이 짧으면 처음부터 한 번 더 돌린다
    while sum(durs[i] for i in seq) * MAX_SLOW < g.duration:
        seq += list(range(len(clips)))
    lens = [durs[i] for i in seq]

    beat_len = 60.0 / g.tempo
    pts = None
    if snap == "bar":
        pts = fit_boundaries(lens, g.bars, g.duration, beat_len * 4 - 1e-3)
        if pts is None:
            say("영상 수가 마디 수보다 많아 박 단위로 맞춥니다.")
    if pts is None and snap in ("bar", "beat"):
        pts = fit_boundaries(lens, g.beats, g.duration, beat_len - 1e-3)
    if pts is None:
        scale = g.duration / sum(lens)
        pts = [0.0] + list(np.cumsum([d * scale for d in lens])[:-1]) + [g.duration]

    slots = []
    for k, i in enumerate(seq):
        s, e = pts[k], pts[k + 1]
        L, d = e - s, durs[i]
        speed, freeze = 1.0, 0.0
        if L > d:
            speed = min(L / d, MAX_SLOW)
            freeze = max(0.0, L - d * speed)
        slots.append(Slot(clips[i], s, e, d, speed, freeze, L / (beat_len * 4)))
    return slots


# ───────────────────────── 가사 ─────────────────────────

LRC_TAG = re.compile(r"\[(\d+):(\d+(?:\.\d+)?)\]")
SECTION_TAG = re.compile(r"^\s*[\[\(（【].*[\]\)）】]\s*$")


@dataclass
class Line:
    text: str
    start: float | None = None
    end: float | None = None
    char_times: list[tuple[float, float]] = field(default_factory=list)  # 글자(공백 제외)별 시작·끝


def read_lyrics(path: Path) -> list[Line]:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp949", "utf-16"):
        try:
            txt = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise SystemExit("가사 파일 글자 인코딩을 읽지 못했습니다.")
    lines = []
    for row in txt.splitlines():
        tags = LRC_TAG.findall(row)
        text = LRC_TAG.sub("", row).strip()
        if not text or text.startswith("#"):
            continue
        if not tags and SECTION_TAG.match(text):   # [Verse], [후렴] 같은 구간 표시는 건너뜀
            continue
        if tags:
            for m, s in tags:
                lines.append(Line(text, start=int(m) * 60 + float(s)))
        else:
            lines.append(Line(text))
    if any(l.start is not None for l in lines):
        lines = sorted([l for l in lines if l.start is not None], key=lambda l: l.start)
    return lines


def chars_of(text: str) -> list[str]:
    return [c for c in text if not c.isspace()]


def norm_char(c: str) -> str:
    return c.lower() if c.isalnum() else ""


def finish_line_times(lines: list[Line], g: Grid, beat_len: float) -> None:
    """시작 시간만 있는 줄에 끝 시간과 글자별 시간을 채운다."""
    for i, ln in enumerate(lines):
        if ln.char_times:
            ln.start, ln.end = ln.char_times[0][0], ln.char_times[-1][1]
            continue
        nxt = lines[i + 1].start if i + 1 < len(lines) else g.duration
        ln.end = ln.end or min(nxt - 0.05, ln.start + beat_len * 8)
        sing = max(0.3, (ln.end - ln.start) * 0.92)
        cs = chars_of(ln.text)
        step = sing / max(1, len(cs))
        ln.char_times = [(ln.start + j * step, ln.start + (j + 1) * step) for j in range(len(cs))]


def draft_times(lines: list[Line], g: Grid, start_bar: int | None, bars_per_line: float) -> None:
    """정확한 싱크 정보가 없을 때: 소리가 시작되는 마디부터 한 줄씩 마디에 놓는 초안."""
    if start_bar is None:
        start_bar = int(np.searchsorted(g.bars, g.first_sound - 0.05))
    beat_len = 60.0 / g.tempo
    bar_len = beat_len * 4
    t0 = g.bars[min(start_bar, len(g.bars) - 1)]
    for i, ln in enumerate(lines):
        ln.start = t0 + i * bars_per_line * bar_len
        ln.end = ln.start + bars_per_line * bar_len - 0.1


def align_whisper(lines: list[Line], song: Path, model_size: str) -> None:
    """faster-whisper 로 노래를 받아 적고, 가사 글자를 받아 적은 글자에 맞춰 시간표를 만든다."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise SystemExit("가사 자동 싱크에는 faster-whisper 가 필요합니다:  pip install faster-whisper")
    say(f"가사 자동 싱크: 노래 받아 적는 중 (모델 {model_size}, 몇 분 걸릴 수 있음)")
    model = WhisperModel(model_size, device="auto", compute_type="int8")
    prompt = " ".join(l.text for l in lines)[:600]
    segs, _ = model.transcribe(str(song), language="ko", word_timestamps=True,
                               initial_prompt=prompt, vad_filter=False, condition_on_previous_text=False)
    heard = []  # (글자, 시작, 끝)
    for seg in segs:
        for w in seg.words or []:
            cs = [c for c in w.word if norm_char(c)]
            if not cs:
                continue
            step = (w.end - w.start) / len(cs)
            heard += [(c, w.start + k * step, w.start + (k + 1) * step) for k, c in enumerate(cs)]
    align_chars(lines, heard)


def align_chars(lines: list[Line], heard: list[tuple[str, float, float]]) -> None:
    lyric = [(i, c) for i, ln in enumerate(lines) for c in chars_of(ln.text)]  # (줄 번호, 글자)
    keys = [k for k, (_, c) in enumerate(lyric) if norm_char(c)]  # 문장부호 빼고 맞출 글자
    a = [norm_char(lyric[k][1]) for k in keys]
    b = [norm_char(c) for c, _, _ in heard]
    times: dict[int, tuple[float, float]] = {}
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    for blk in sm.get_matching_blocks():
        for m in range(blk.size):
            _, s, e = heard[blk.b + m]
            times[keys[blk.a + m]] = (s, e)
    if len(times) < max(3, len(keys) // 10):
        raise SystemExit("받아 적은 내용과 가사가 너무 달라 자동 싱크를 못 했습니다. LRC 시간표를 써 주세요.")
    char_dur = float(np.clip(np.median([e - s for s, e in times.values()]), 0.08, 0.5))
    line_of = lambda k: lyric[k][0]  # noqa: E731

    # 못 맞춘 글자 묶음을 앞뒤 맞춘 글자 기준으로 채운다.
    # 같은 줄 글자는 이웃 글자에 붙이고, 줄 사이 쉬는 구간으로 번지지 않게 한다.
    runs, cur, prev = [], [], None
    for k in keys:
        if k in times:
            if cur:
                runs.append((prev, cur, k))
                cur = []
            prev = k
        else:
            cur.append(k)
    if cur:
        runs.append((prev, cur, None))
    for p, run, n in runs:
        d = char_dur
        if p is not None and n is not None and line_of(p) == line_of(n):
            lo, hi = times[p][1], times[n][0]
            step = max(0.01, (hi - lo) / (len(run) + 1))
            for m, k in enumerate(run):
                t = lo + step * (m + 0.5)
                times[k] = (t, t + step)
            continue
        lo = times[p][1] if p is not None else times[n][0] - d * len(run)
        hi = times[n][0] if n is not None else times[p][1] + d * len(run)
        if d * len(run) > hi - lo:
            d = max(0.01, (hi - lo) / len(run))
        head = [k for k in run if p is not None and line_of(k) == line_of(p)]
        tail = [k for k in run if n is not None and line_of(k) == line_of(n) and k not in head]
        mid = [k for k in run if k not in head and k not in tail]
        t = lo
        for k in head:
            times[k] = (t, t + d)
            t += d
        t2 = hi - d * len(tail)
        for k in tail:
            times[k] = (t2, t2 + d)
            t2 += d
        if mid:
            m_lo, m_hi = t, hi - d * len(tail)
            step = (m_hi - m_lo) / len(mid) if m_hi > m_lo else d
            for m, k in enumerate(mid):
                times[k] = (m_lo + m * step, m_lo + m * step + min(step, d))
    # 문장부호는 바로 앞 글자 끝에 붙인다
    for k in range(len(lyric)):
        if k not in times:
            prev_t = times.get(k - 1)
            if prev_t is None:
                nxt = min((j for j in times if j > k), default=None)
                t = times[nxt][0] if nxt is not None else 0.0
            else:
                t = prev_t[1]
            times[k] = (t, t + 0.01)
    for ln in lines:
        ln.char_times = []
    for k, (i, _) in enumerate(lyric):
        lines[i].char_times.append(times[k])
    for ln in lines:
        if ln.char_times:
            ln.start, ln.end = ln.char_times[0][0], ln.char_times[-1][1]


def write_lrc(lines: list[Line], path: Path) -> None:
    with path.open("w", encoding="utf-8") as f:
        for ln in lines:
            m, s = divmod(ln.start, 60)
            f.write(f"[{int(m):02d}:{s:05.2f}]{ln.text}\n")


def ass_color(rgb: str, alpha: int = 0) -> str:
    rgb = rgb.lstrip("#")
    r, g, b = rgb[0:2], rgb[2:4], rgb[4:6]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


def ass_time(t: float) -> str:
    t = max(0.0, t)
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def ass_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace("{", "(").replace("}", ")")


def write_ass(lines: list[Line], slots: list[Slot], path: Path, W: int, H: int, font: str,
              fill: str, name_tags: bool) -> None:
    fs = round(H * 0.085)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Lyric,{font},{fs},{ass_color(fill)},&H00FFFFFF,&H00000000,&H78000000,0,0,0,0,100,100,2,0,1,{max(4, fs // 12)},3,2,80,80,{round(H * 0.07)},1
Style: Tag,{font},{round(fs * 0.62)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,0,0,0,0,100,100,1,0,1,{max(3, fs // 16)},2,7,70,70,60,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    lead = 0.35
    for i, ln in enumerate(lines):
        if not ln.char_times:
            continue
        show = ln.start - lead
        if i > 0 and lines[i - 1].end is not None:
            show = max(show, lines[i - 1].end + 0.05)
        show = min(show, ln.start)
        hide = ln.end + 0.3
        if i + 1 < len(lines) and lines[i + 1].start is not None:
            hide = min(hide, max(ln.end + 0.05, lines[i + 1].start - lead))
        parts = [f"{{\\fad(120,120)\\k{max(0, round((ln.start - show) * 100))}}}"]
        cs = chars_of(ln.text)
        pos = 0
        prev_end = ln.start
        for ch in ln.text:
            if ch.isspace():
                parts.append(" ")
                continue
            s, e = ln.char_times[pos]
            gap = max(0.0, s - prev_end)
            dur = max(0.01, e - s) + gap
            parts.append(f"{{\\kf{max(1, round(dur * 100))}}}{ass_escape(ch)}")
            prev_end = e
            pos += 1
        assert pos == len(cs)
        ev.append(f"Dialogue: 1,{ass_time(show)},{ass_time(hide)},Lyric,,0,0,0,,{''.join(parts)}")
    if name_tags:
        seen = set()
        for s in slots:
            if s.clip in seen:
                continue
            seen.add(s.clip)
            name = re.sub(r"^\s*\d+[\s._\-]*", "", s.clip.stem) or s.clip.stem
            end = min(s.end, s.start + 2.5)
            ev.append(f"Dialogue: 2,{ass_time(s.start)},{ass_time(end)},Tag,,0,0,0,,"
                      f"{{\\fad(150,200)\\move(40,60,70,60,0,200)}}{ass_escape(name)}")
    path.write_text(head + "\n".join(ev) + "\n", encoding="utf-8")


# ───────────────────────── 표 만들기 ─────────────────────────

def write_tables(slots: list[Slot], lines: list[Line], out: Path, timing_note: str) -> None:
    with (out / "컷_계획표.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["순서", "영상", "시작", "끝", "길이(초)", "마디 수", "원래 길이(초)", "속도", "정지(초)"])
        for k, s in enumerate(slots, 1):
            w.writerow([k, s.clip.name, fmt_time(s.start), fmt_time(s.end), f"{s.end - s.start:.2f}",
                        f"{s.bars:.1f}", f"{s.clip_dur:.2f}",
                        "원래 속도" if s.speed == 1 else f"{1 / s.speed:.2f}배 속도(조금 느리게)", f"{s.freeze:.2f}"])

    md = ["# 가사 줄별 장면표", "", f"가사 시간: {timing_note}", ""]
    if lines:
        md += ["| # | 시간 | 가사 | 나오는 영상 |", "|---|---|---|---|"]
        for k, ln in enumerate(lines, 1):
            shown = [s.clip.name for s in slots if s.start < ln.end and s.end > ln.start]
            md.append(f"| {k} | {fmt_time(ln.start)}~{fmt_time(ln.end)} | {ln.text} | {', '.join(dict.fromkeys(shown))} |")
    else:
        md.append("(가사 파일이 없어 자막 없이 만듭니다)")
    md += ["", "## 영상 순서", "", "| # | 영상 | 화면에 나오는 시간 |", "|---|---|---|"]
    for k, s in enumerate(slots, 1):
        md.append(f"| {k} | {s.clip.name} | {fmt_time(s.start)}~{fmt_time(s.end)} ({s.end - s.start:.1f}초) |")
    (out / "장면표.md").write_text("\n".join(md) + "\n", encoding="utf-8")


# ───────────────────────── 렌더링 ─────────────────────────

def ensure_font(work: Path, font_file: str | None) -> tuple[Path, str]:
    fonts = work / "fonts"
    fonts.mkdir(exist_ok=True)
    if font_file:
        src = Path(font_file)
        shutil.copy(src, fonts / src.name)
        family = src.stem
        try:
            fam = subprocess.run(["fc-scan", "--format", "%{family[0]}", str(src)], capture_output=True, text=True)
            family = fam.stdout.strip() or family
        except OSError:
            say(f"글꼴 이름을 확인하지 못해 '{family}'로 씁니다. 자막 글꼴이 다르게 나오면 --font 대신 글꼴 이름을 확인해 주세요.")
        return fonts, family
    local = SCRIPT_DIR / "fonts" / "BlackHanSans-Regular.ttf"
    if not local.exists():
        try:
            local.parent.mkdir(exist_ok=True)
            say("자막 글꼴(검은고딕) 내려받는 중")
            urllib.request.urlretrieve(FONT_URL, local)
        except Exception:
            say("글꼴을 내려받지 못해 컴퓨터 기본 글꼴(맑은 고딕)로 씁니다.")
            return fonts, "Malgun Gothic"
    shutil.copy(local, fonts / local.name)
    return fonts, FONT_FAMILY


def render_slot(k: int, s: Slot, info: dict, work: Path, W: int, H: int, fps: int, ffmpeg: str) -> Path:
    out = work / f"seg_{k:03d}.mp4"
    nframes = round(s.end * fps) - round(s.start * fps)
    pre = f"setpts={s.speed:.5f}*PTS," if s.speed != 1 else ""
    post = f",tpad=stop_mode=clone:stop_duration={s.freeze + 1:.3f}" if s.freeze > 0 else ",tpad=stop_mode=clone:stop_duration=1"
    same_shape = info["width"] and info["height"] and abs(info["width"] / info["height"] - W / H) < 0.02
    if same_shape:
        fc = f"[0:v]{pre}scale={W}:{H},setsar=1,fps={fps}{post}[v]"
    else:  # 세로·정사각 영상은 흐린 배경 위에 얹는다
        fc = (f"[0:v]{pre}split[a][b];"
              f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.08[bg];"
              f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
              f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={fps}{post}[v]")
    run([ffmpeg, "-y", "-v", "error", "-i", str(s.clip), "-filter_complex", fc, "-map", "[v]",
         "-frames:v", str(nframes), "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
         "-pix_fmt", "yuv420p", "-r", str(fps), str(out)])
    return out


def make_preview(final: Path, slots: list[Slot], out: Path, ffmpeg: str) -> None:
    tmp = out / "_preview"
    tmp.mkdir(exist_ok=True)
    for k, s in enumerate(slots):
        t = s.start + min(1.5, (s.end - s.start) / 2)
        run([ffmpeg, "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(final), "-frames:v", "1",
             "-vf", "scale=480:270", str(tmp / f"p_{k:03d}.png")])
    cols = 4
    rows = math.ceil(len(slots) / cols)
    run([ffmpeg, "-y", "-v", "error", "-framerate", "1", "-i", str(tmp / "p_%03d.png"),
         "-vf", f"tile={cols}x{rows}:padding=6:color=white", "-frames:v", "1", str(out / "미리보기.jpg")])
    shutil.rmtree(tmp, ignore_errors=True)


# ───────────────────────── 실행 ─────────────────────────

def main() -> None:
    ap = argparse.ArgumentParser(description="번호 순서 영상들을 음원 박자에 맞춰 합치고 노래방 가사 자막을 입힌다.")
    ap.add_argument("folder", help="영상과 음원이 들어 있는 폴더")
    ap.add_argument("--song", help="음원 파일 (기본: 폴더 안 음원)")
    ap.add_argument("--lyrics", help="가사 .txt 또는 .lrc (기본: 이름에 '가사'가 들어간 파일)")
    ap.add_argument("--align", choices=["auto", "whisper", "draft"], default="auto",
                    help="가사 시간 맞추기: auto=LRC 시간 있으면 그대로, 없으면 whisper 시도 후 초안")
    ap.add_argument("--whisper-model", default="medium", help="whisper 모델 크기 (small, medium, large-v3)")
    ap.add_argument("--lyrics-start-bar", type=int, help="초안 모드: 가사가 시작되는 마디 번호 (0부터)")
    ap.add_argument("--bars-per-line", type=float, default=1.0, help="초안 모드: 가사 한 줄당 마디 수")
    ap.add_argument("--snap", choices=["bar", "beat", "none"], default="bar", help="장면 전환을 맞출 단위")
    ap.add_argument("--downbeat-offset", type=int, help="마디 첫 박이 어긋나면 0~3 으로 직접 지정")
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--fill-color", default="#FFE500", help="노래방 자막 채움 색")
    ap.add_argument("--font", help="자막 글꼴 파일 (.ttf/.otf)")
    ap.add_argument("--name-tags", action="store_true", help="각 영상 처음에 파일 이름(번호 뺀 부분)을 이름표로 표시")
    ap.add_argument("--out", help="결과 폴더 (기본: 폴더/_합본_결과)")
    ap.add_argument("--plan-only", action="store_true", help="영상은 만들지 않고 장면표·가사 시간표만 만든다")
    ap.add_argument("--ffmpeg", default="ffmpeg")
    ap.add_argument("--ffprobe", default="ffprobe")
    args = ap.parse_args()

    folder = Path(args.folder).expanduser().resolve()
    W, H = (int(v) for v in args.size.lower().split("x"))
    out = Path(args.out).resolve() if args.out else folder / OUT_DIR_NAME
    out.mkdir(parents=True, exist_ok=True)
    work = out / "_작업중"
    work.mkdir(exist_ok=True)

    clips, song, lyric_path = find_inputs(folder, args.song, args.lyrics)
    say(f"영상 {len(clips)}개: " + ", ".join(c.name for c in clips))
    say(f"음원: {song.name}" + (f" / 가사: {lyric_path.name}" if lyric_path else " / 가사 파일 없음"))

    infos = [probe(c, args.ffprobe) for c in clips]
    g = analyze_song(song, args.downbeat_offset)
    say(f"음원 {fmt_time(g.duration)}, 빠르기 {g.tempo:.1f} BPM, 마디 {len(g.bars)}개"
        + ("" if g.regular else " (박 간격이 고르지 않아 감지한 박을 그대로 씀)"))

    slots = plan_slots(clips, [i["duration"] for i in infos], g, args.snap)

    lines: list[Line] = []
    timing_note = "가사 없음"
    if lyric_path:
        lines = read_lyrics(lyric_path)
        beat_len = 60.0 / g.tempo
        has_lrc = lines and lines[0].start is not None
        mode = args.align
        if mode == "auto":
            mode = "lrc" if has_lrc else "whisper"
        if mode == "lrc":
            timing_note = "LRC 파일의 시간 그대로"
        elif mode == "whisper":
            try:
                align_whisper(lines, song, args.whisper_model)
                timing_note = "whisper 자동 싱크 (한 번 확인해 주세요)"
            except SystemExit as e:
                if args.align == "whisper":
                    raise
                say(f"{e} → 마디 기준 초안으로 만듭니다.")
                mode = "draft"
        if mode == "draft":
            draft_times(lines, g, args.lyrics_start_bar, args.bars_per_line)
            timing_note = f"마디 기준 초안 (한 줄 {args.bars_per_line:g}마디) - 실제 노래와 다를 수 있음"
        finish_line_times(lines, g, beat_len)
        write_lrc(lines, out / "가사_시간표.lrc")

    write_tables(slots, lines, out, timing_note)
    fonts, family = ensure_font(work, args.font)
    write_ass(lines, slots, work / "lyrics.ass", W, H, family, args.fill_color, args.name_tags)
    shutil.copy(work / "lyrics.ass", out / "가사_자막.ass")
    say(f"장면표: {out / '장면표.md'}")
    if args.plan_only:
        say("--plan-only: 표만 만들었습니다.")
        return

    for k, s in enumerate(slots):
        say(f"  [{k + 1}/{len(slots)}] {s.clip.name}  {fmt_time(s.start)}~{fmt_time(s.end)}")
        render_slot(k, s, infos[clips.index(s.clip)], work, W, H, args.fps, args.ffmpeg)
    (work / "list.txt").write_text("".join(f"file 'seg_{k:03d}.mp4'\n" for k in range(len(slots))), encoding="utf-8")
    run([args.ffmpeg, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", "list.txt",
         "-c", "copy", "video.mp4"], cwd=work)

    final = out / f"{folder.name}_합본.mp4"
    shutil.copy(song, work / ("song" + song.suffix.lower()))
    vf = "ass=lyrics.ass:fontsdir=fonts" if lines or args.name_tags else "null"
    say("음원 붙이고 자막 입히는 중")
    run([args.ffmpeg, "-y", "-v", "error", "-i", "video.mp4", "-i", "song" + song.suffix.lower(),
         "-map", "0:v", "-map", "1:a", "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", f"{g.duration:.3f}",
         "-movflags", "+faststart", "final.mp4"], cwd=work)
    shutil.move(str(work / "final.mp4"), final)
    make_preview(final, slots, out, args.ffmpeg)
    shutil.rmtree(work, ignore_errors=True)
    say(f"완성: {final}")


if __name__ == "__main__":
    main()
