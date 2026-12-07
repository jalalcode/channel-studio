"""Music and sound effects under the narration.

- Music: a track from assets/music (your own royalty-free files) chosen per video, or, if the
  folder is empty, a soft generated loop. It fades in and out and ducks under the voice
  (sidechain compression), so the narration always stays on top.
- Effects: a short "whoosh" at every shot change.

Everything is made with ffmpeg (no extra Python packages).
"""
import array
import hashlib
import subprocess
import wave
from pathlib import Path

from app.core.config import get_settings

RATE = 44100
MUSIC_EXT = (".mp3", ".wav", ".m4a", ".ogg", ".flac")
LOOP_SECONDS = 16  # the generated loop: 4 chords x 4 s

# Am - F - C - G, slow pad + bass + plucked arpeggio + soft kick and hat.
# st()/ld() keep values between the parts of the expression (ffmpeg expression registers).
_LOOP = (
    "st(0,mod(floor(t/4),4));"
    "st(1,if(eq(ld(0),0),220,if(eq(ld(0),1),174.61,if(eq(ld(0),2),196*1.3348,196))));"
    "st(2,if(eq(ld(0),0),1.1892,1.2599));"
    "st(3,min(1,mod(t,4)/0.8)*min(1,(4-mod(t,4))/0.8));"
    "st(4,mod(floor(t/0.5),4));"
    "st(5,if(eq(ld(4),0),2,if(eq(ld(4),1),2*ld(2),if(eq(ld(4),2),2*1.4983,4))));"
    "(sin(2*PI*ld(1)*t)+0.8*sin(2*PI*ld(1)*ld(2)*t)+0.7*sin(2*PI*ld(1)*1.4983*t)+0.25*sin(2*PI*ld(1)*2*t))"
    "*0.10*ld(3)*(1+0.15*sin(2*PI*0.25*t))"
    "+0.22*sin(2*PI*ld(1)/2*t)*ld(3)"
    "+0.13*exp(-mod(t,0.5)*7)*sin(2*PI*ld(1)*ld(5)*t)"
    "+0.38*exp(-mod(t,1)*14)*sin(2*PI*(45+90*exp(-mod(t,1)*30))*mod(t,1))"
    "+0.035*exp(-mod(t+0.5,1)*40)*(random(7)*2-1)"
)


# Dm - Bb - Gm - A: slow swelling strings-like pad, low drone and a deep drum every 2 s (no kick, no hats).
_DRAMA = (
    "st(0,mod(floor(t/4),4));"
    "st(1,if(eq(ld(0),0),146.83,if(eq(ld(0),1),116.54,if(eq(ld(0),2),98,110))));"
    "st(2,if(eq(ld(0),3),1.2599,1.1892));"
    "st(3,min(1,mod(t,4)/1.6)*min(1,(4-mod(t,4))/0.9));"
    "(sin(2*PI*ld(1)*t)+0.7*sin(2*PI*ld(1)*ld(2)*t)+0.6*sin(2*PI*ld(1)*1.4983*t)+0.35*sin(2*PI*ld(1)*2*t+sin(2*PI*5*t)*0.3))"
    "*0.11*ld(3)"
    "+0.16*sin(2*PI*73.42*t)*(0.8+0.2*sin(2*PI*0.125*t))"
    "+0.45*exp(-mod(t,2)*6)*sin(2*PI*(52+30*exp(-mod(t,2)*20))*mod(t,2))"
)


def _run(args: list[str]) -> None:
    proc = subprocess.run(args, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg: {proc.stderr[-800:]}")


def _cache_dir() -> Path:
    d = get_settings().media_dir / "sound"
    d.mkdir(parents=True, exist_ok=True)
    return d


def generated_loop(mood: str = "") -> Path:
    drama = mood == "drama"
    out = _cache_dir() / ("drama_v1.wav" if drama else "loop_v1.wav")
    if not out.exists():
        _run([get_settings().ffmpeg_bin, "-y", "-loglevel", "error", "-f", "lavfi",
              "-i", f"aevalsrc=exprs='{_DRAMA if drama else _LOOP}':s={RATE}:d={LOOP_SECONDS}",
              "-af", "lowpass=f=4500,aecho=0.8:0.5:90|180:0.22|0.12,alimiter=limit=0.9",
              "-ac", "1", str(out)])
    return out


def whoosh() -> Path:
    out = _cache_dir() / "whoosh_v1.wav"
    if not out.exists():
        _run([get_settings().ffmpeg_bin, "-y", "-loglevel", "error", "-f", "lavfi",
              "-i", "anoisesrc=d=0.5:c=pink:a=0.9:r=44100",
              "-af", "highpass=f=350,lowpass=f=2800,afade=t=in:d=0.32:curve=exp,afade=t=out:st=0.32:d=0.18,volume=0.9",
              "-ac", "1", str(out)])
    return out


def pick_music(seed: str, mood: str = "") -> Path | None:
    """A track from assets/music (or assets/music/<mood> for a mood; same video -> same track),
    else a generated loop, else None. Upbeat tracks in assets/music are never used for a drama."""
    s = get_settings()
    if s.music == "off":
        return None
    for folder in [s.music_dir / mood if mood else s.music_dir]:
        tracks = sorted(p for p in folder.glob("*") if p.suffix.lower() in MUSIC_EXT) if folder.exists() else []
        if tracks:
            return tracks[int(hashlib.sha1(seed.encode()).hexdigest(), 16) % len(tracks)]
    return generated_loop(mood)


def sfx_track(times: list[float], duration: float, out: Path) -> None:
    """A mono track with a whoosh peaking at each time (the shot changes)."""
    with wave.open(str(whoosh()), "rb") as w:
        sample = array.array("h", w.readframes(w.getnframes()))
    peak = int(0.32 * RATE)  # the whoosh is loudest here
    track = array.array("h", bytes(2 * int(duration * RATE)))
    n = len(track)
    for t in times:
        start = int(t * RATE) - peak
        for k, v in enumerate(sample):
            j = start + k
            if 0 <= j < n:
                track[j] = max(-32768, min(32767, track[j] + v))
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(track.tobytes())


def mix(narration: Path, duration: float, shot_starts: list[float], seed: str, out: Path,
        mood: str = "", volume: float | None = None) -> list[str]:
    """narration + ducked music + whooshes -> out (wav). Returns what was added, e.g. ["music", "sfx"].
    mood "drama": music from assets/music/drama (or a darker generated loop); pass no shot_starts for no whooshes."""
    s = get_settings()
    music = pick_music(seed, mood)
    use_sfx = s.sfx and len(shot_starts) > 0
    if music is None and not use_sfx:
        _run([s.ffmpeg_bin, "-y", "-loglevel", "error", "-i", str(narration), "-c:a", "pcm_s16le", str(out)])
        return []

    args = [s.ffmpeg_bin, "-y", "-loglevel", "error", "-i", str(narration)]
    fmt = f"aresample={RATE},aformat=channel_layouts=mono"
    parts = [f"[0:a]{fmt},asplit=2[voice][key]"]
    mixed = ["[voice]"]
    added = []
    idx = 1
    if music is not None:
        args += ["-stream_loop", "-1", "-i", str(music)]
        fade_out = max(0.0, duration - 1.6)
        parts.append(
            f"[{idx}:a]{fmt},atrim=0:{duration:.3f},asetpts=PTS-STARTPTS,volume={s.music_volume if volume is None else volume},"
            f"afade=t=in:d=0.8,afade=t=out:st={fade_out:.3f}:d=1.6[bed]")
        parts.append("[bed][key]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=450:makeup=1[music]")
        mixed.append("[music]")
        added.append("music")
        idx += 1
    else:
        parts[0] = f"[0:a]{fmt}[voice]"
    if use_sfx:
        sfx = out.with_name(out.stem + ".sfx.wav")
        sfx_track(shot_starts, duration, sfx)
        args += ["-i", str(sfx)]
        parts.append(f"[{idx}:a]volume={s.sfx_volume}[fx]")
        mixed.append("[fx]")
        added.append("sfx")
    graph = ";".join(parts) + f";{''.join(mixed)}amix=inputs={len(mixed)}:duration=first:normalize=0,alimiter=limit=0.95[out]"
    try:
        _run(args + ["-filter_complex", graph, "-map", "[out]", "-c:a", "pcm_s16le", str(out)])
    finally:
        if use_sfx:
            out.with_name(out.stem + ".sfx.wav").unlink(missing_ok=True)
    return added
