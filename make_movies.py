#!/usr/bin/env python3
"""Worms 3D (PS2, USA) movies for the PlayStation Vita port.

    python make_movies.py "Worms 3D.iso"

Reads the movies from your own disc image and writes a folder "movies" with one MP4 (H.264 + AAC) each.
Copy that folder to ux0:data/worms3d/ on the memory card. Needs Python 3.8+ and FFmpeg (https://ffmpeg.org)."""
import argparse, os, shutil, struct, subprocess, sys, tempfile, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def disc_files(f):
    """ISO9660: {path: (sector, size)}"""
    def read(lba, n):
        f.seek(lba * 2048); return f.read(n)
    pvd = read(16, 2048)
    if pvd[1:6] != b"CD001": raise ValueError("this is not a disc image (ISO)")
    out, todo = {}, [(*struct.unpack_from("<I4xI", pvd, 158), "")]
    while todo:
        lba, size, path = todo.pop(); d, i = read(lba, size), 0
        while i < size:
            if not d[i]: i = (i | 2047) + 1; continue
            name = d[i + 33:i + 33 + d[i + 32]]
            if name not in (b"\0", b"\1"):
                e = struct.unpack_from("<I4xI", d, i + 2); p = path + "/" + name.decode("ascii").split(";")[0]
                if d[i + 25] & 2: todo.append((*e, p))
                else: out[p.upper()] = e
            i += d[i]
    return out


def audio(pss, wav):
    """The sound of a PSS: private stream 1, each packet with 4 bytes of its own; a SShd header, then 16-bit samples in blocks per channel"""
    data, i, n = bytearray(), 0, len(pss)
    while i + 6 <= n:
        if pss[i:i + 3] != b"\0\0\1": i += 1; continue
        kind = pss[i + 3]
        if kind == 0xB9: break
        if kind == 0xBA: i += 14 + (pss[i + 13] & 7); continue
        size = pss[i + 4] << 8 | pss[i + 5]
        if kind == 0xBD: data += pss[i + 9 + pss[i + 8] + 4:i + 6 + size]
        i += 6 + size
    if not data: return False
    if data[:4] != b"SShd": raise ValueError("unknown sound header")
    head, fmt, rate, ch, block = struct.unpack_from("<5I", data, 4)
    size, = struct.unpack_from("<I", data, 8 + head + 4)
    if fmt != 1 or ch != 2 or not block: raise ValueError(f"unknown sound format {fmt}, {ch} channels")
    body = data[16 + head:16 + head + size]; body = body[:len(body) // (2 * block) * 2 * block]
    s = memoryview(body).cast("H"); k, out = block // 2, bytearray(len(body)); o = memoryview(out).cast("H")
    for b in range(0, len(s), 2 * k):
        o[b:b + 2 * k:2] = s[b:b + k]; o[b + 1:b + 2 * k:2] = s[b + k:b + 2 * k]
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(rate); w.writeframes(out)
    return True


def convert(iso, name, where, out, ffmpeg, tmp):
    with open(iso, "rb") as f: f.seek(where[0] * 2048); data = f.read(where[1])
    stem = Path(name).stem; pss, wav, part = tmp / f"{stem}.pss", tmp / f"{stem}.wav", tmp / f"{stem}.mp4"
    pss.write_bytes(data); sound = audio(data, wav)
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", str(pss)] + (["-i", str(wav)] if sound else [])
    cmd += ["-map", "0:v:0"] + (["-map", "1:a:0", "-c:a", "aac", "-b:a", "160k", "-ar", "48000"] if sound else [])
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-profile:v", "main", "-level:v", "3.1", "-pix_fmt", "yuv420p",
            "-r", "30", "-g", "60", "-threads", "2", "-movflags", "+faststart", str(part)]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    pss.unlink(); wav.unlink(missing_ok=True)
    if r.returncode or not part.exists(): raise RuntimeError((r.stderr or "FFmpeg failed").strip()[-600:])
    shutil.move(str(part), str(out / f"{stem}.mp4"))
    return stem


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("iso", type=Path, help="your Worms 3D disc image")
    p.add_argument("output", type=Path, nargs="?", default=Path("movies"), help="folder to write (default: movies)")
    p.add_argument("--ffmpeg", default="ffmpeg", help="where FFmpeg is, if it is not in the PATH")
    p.add_argument("--only", help="only the movies with this in the name")
    a = p.parse_args()
    ff = shutil.which(a.ffmpeg)
    if not ff: p.error("FFmpeg not found. Install it, or pass --ffmpeg \"path/to/ffmpeg\".")
    if "libx264" not in subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True, errors="replace").stdout:
        p.error("this FFmpeg has no H.264 encoder (libx264).")
    try:
        with open(a.iso, "rb") as f: files = disc_files(f)
    except (OSError, ValueError) as e: p.error(str(e))
    if "/SLUS_208.94" not in files: p.error("this is not the Worms 3D disc for PlayStation 2, USA version (SLUS-20894).")
    movies = sorted((n, w) for n, w in files.items() if n.endswith(".PSS") and (not a.only or a.only.upper() in n))
    a.output.mkdir(parents=True, exist_ok=True); failed = 0
    with tempfile.TemporaryDirectory(prefix="worms3d-") as t, ThreadPoolExecutor(max(1, min(4, (os.cpu_count() or 2) // 2))) as pool:
        jobs = [(n, pool.submit(convert, a.iso, n, w, a.output, ff, Path(t))) for n, w in movies]
        for i, (n, j) in enumerate(jobs, 1):
            try: print(f"{i:2}/{len(jobs)} {j.result()}", flush=True)
            except Exception as e: failed += 1; print(f"{i:2}/{len(jobs)} {n}: FAILED: {e}", flush=True)
    if failed: sys.exit(f"{failed} movies could not be converted.")
    print(f"Done. Copy the folder {a.output} to ux0:data/worms3d/ (so that ux0:data/worms3d/movies/T17LOGO.mp4 exists).")


if __name__ == "__main__": main()
