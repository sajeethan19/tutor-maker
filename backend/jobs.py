from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from uuid import uuid4
import json
import logging
import math
import os
import re
import subprocess
import time
import wave

from . import config, voices, workspace
from .lesson import split
from .storage import replace_text

ROOT = config.DATA / "jobs"
LOCK = Lock()
POOL = ThreadPoolExecutor(max_workers=1)
ACTIVE = None


def job_roots(lesson_id: str):
    yield workspace.directory(lesson_id) / "renders"
    if lesson_id == workspace.DEFAULT:
        yield ROOT


def directory(job_id: str) -> Path:
    if not re.fullmatch(r"[a-f0-9]{32}", job_id):
        raise FileNotFoundError(job_id)
    for item in workspace.list_lessons():
        for root in job_roots(item["id"]):
            path = root / job_id
            if (path / "job.json").is_file():
                return path
    raise FileNotFoundError(job_id)


def status(job_id: str) -> dict:
    with LOCK:
        return json.loads((directory(job_id) / "job.json").read_text(encoding="utf-8"))


def update(job: dict, path: Path, **fields) -> None:
    with LOCK:
        job.update(fields)
        replace_text(path / "job.json", json.dumps(job))


def recover() -> None:
    for item in workspace.list_lessons():
        for job in history(item["id"]):
            if job["state"] in {"queued", "running"}:
                update(job, directory(job["id"]), state="failed",
                       error="The backend stopped before this job completed.")


def history(lesson_id: str = workspace.DEFAULT) -> list[dict]:
    entries = []
    with LOCK:
        for root in job_roots(lesson_id):
            if root.is_dir():
                for path in root.glob("*/job.json"):
                    try:
                        entries.append(json.loads(path.read_text(encoding="utf-8")))
                    except (OSError, ValueError):
                        logging.warning("Could not read render metadata at %s", path)
    return sorted(entries, key=lambda job: job["created"], reverse=True)


def checks() -> dict:
    return {
        "Piper": bool(config.executable(config.PIPER)),
        "Voice model": config.MODEL.is_file() and config.MODEL_CONFIG.is_file(),
        "Manim": bool(config.manim_command()),
        "FFmpeg": bool(config.ffmpeg_command()),
    }


def start(kind: str, text: str, scene_id: int | None,
          lesson_id: str = workspace.DEFAULT, allow_code: bool = False) -> dict:
    global ACTIVE
    workspace_data = workspace.load(lesson_id)
    code = workspace_data["code"]
    if kind != "voice" and code and not allow_code:
        raise ValueError("Confirm that you trust the lesson's Python before rendering.")
    model = voices.resolve(workspace_data["voice_id"])
    scenes = split(text, counting=lesson_id == workspace.DEFAULT)
    if scene_id is not None:
        scenes = [scene for scene in scenes if scene["id"] == scene_id]
    if not scenes:
        raise ValueError("Choose a scene with narration before rendering.")
    required = {**checks(), "Voice model": True}
    if kind == "voice":
        required = {name: required[name] for name in ("Piper", "Voice model")}
    missing = [name for name, ready in required.items() if not ready]
    if missing:
        raise ValueError("Configure missing tools in .env: " + ", ".join(missing))
    with LOCK:
        if ACTIVE is not None:
            raise RuntimeError("A render is already in progress.")
        job_id = uuid4().hex
        path = workspace.directory(lesson_id) / "renders" / job_id
        path.mkdir(parents=True)
        ACTIVE = job_id
    job = {"id": job_id, "kind": kind, "created": time.time(), "state": "queued",
           "lesson_id": lesson_id, "voice_id": workspace_data["voice_id"],
           "progress": 0, "stage": "Queued", "scenes": [], "video": None, "error": None}
    try:
        update(job, path)
        POOL.submit(render, job, path, scenes, model, code)
    except Exception:
        with LOCK:
            ACTIVE = None
        raise
    return dict(job)


def run(args: list[str], log: Path, *, stdin: bytes | None = None,
        cwd: Path | None = None, env: dict | None = None) -> None:
    with log.open("ab", buffering=0) as output:
        output.write(("\n> " + subprocess.list2cmdline(args) + "\n").encode("utf-8"))
        try:
            result = subprocess.run(
                args, input=stdin if stdin is not None else b"", stdout=output,
                stderr=subprocess.STDOUT, cwd=cwd, env=env, timeout=1800, shell=False,
            )
        except subprocess.TimeoutExpired as error:
            raise RuntimeError(f"{Path(args[0]).name} timed out. See the render log.") from error
        if result.returncode:
            raise RuntimeError(f"{Path(args[0]).name} exited with code {result.returncode}. See the render log.")


def join_audio(clips: list[Path], frames: list[int], destination: Path) -> None:
    with wave.open(str(destination), "wb") as combined:
        format_ = None
        for path, frame_count in zip(clips, frames, strict=True):
            with wave.open(str(path), "rb") as clip:
                current = (clip.getnchannels(), clip.getsampwidth(), clip.getframerate())
                if format_ is None:
                    format_ = current
                    combined.setparams(clip.getparams())
                if current != format_:
                    raise ValueError("Piper produced incompatible WAV clip formats.")
                count = clip.getnframes()
                combined.writeframes(clip.readframes(count))
                silence = b"\x80" if clip.getsampwidth() == 1 else b"\x00" * clip.getsampwidth()
                padding = round(frame_count * clip.getframerate() / 30) - count
                combined.writeframes(silence * max(0, padding) * clip.getnchannels())


def render(job: dict, directory: Path, scenes: list[dict],
           model: tuple[Path, Path], code: str) -> None:
    global ACTIVE
    log = directory / "render.log"
    prefix = f"/api/jobs/{job['id']}/files/"
    try:
        piper = config.executable(config.PIPER)
        ffmpeg = config.ffmpeg_command()
        update(job, directory, state="running", stage="Generating narration", progress=2)
        clips, frames, results = [], [], []
        for index, scene in enumerate(scenes, 1):
            clip = directory / f"scene-{scene['id']:02}.wav"
            run([piper, "--model", str(model[0]), "--config", str(model[1]),
                 "-f", str(clip)], log, stdin=(scene["text"] + "\n").encode("utf-8"))
            with wave.open(str(clip), "rb") as audio:
                duration = audio.getnframes() / audio.getframerate()
            if duration <= 0:
                raise ValueError("Piper produced an empty audio clip.")
            clips.append(clip)
            frames.append(math.ceil(duration * 30))
            results.append({**scene, "duration": duration, "audio": prefix + clip.name})
            update(job, directory, scenes=results.copy(),
                   progress=round(index / len(scenes) * (95 if job["kind"] == "voice" else 38)))
        if job["kind"] == "voice":
            update(job, directory, state="completed", progress=100, stage="Narration ready")
            return

        videos = []
        width, height = (540, 960) if job["kind"] == "preview" else (1080, 1920)
        manim = config.manim_command()
        animation = config.ROOT / "backend" / "animation.py"
        if code:
            animation = directory / "lesson_animation.py"
            animation.write_text(code, encoding="utf-8")
        for index, (scene, frame_count) in enumerate(zip(scenes, frames, strict=True), 1):
            stem = f"animation-{index:02}"
            media = directory / stem
            payload = {**scene, "frames": frame_count}
            update(job, directory, stage=f"Animating scene {scene['id']}: {scene['title']}")
            run([*manim, "render", "--renderer", "cairo", "--disable_caching",
                 "--media_dir", str(media), "--resolution", f"{width},{height}", "--fps", "30",
                 "--output_file", stem, str(animation), "LessonScene"],
                log, env={**os.environ, "TUTOR_SCENE": json.dumps(payload)},
                cwd=config.MANIM_PROJECT if config.MANIM_PROJECT.is_dir() else config.ROOT)
            matches = [file for file in media.rglob(f"{stem}.mp4")
                       if "partial_movie_files" not in file.parts]
            if len(matches) != 1:
                raise RuntimeError("Manim did not produce the expected scene video.")
            segment = directory / f"{stem}.mp4"
            run([ffmpeg, "-hide_banner", "-y", "-i", str(matches[0]), "-an", "-vf",
                 "tpad=stop_mode=clone:stop=-1", "-frames:v", str(frame_count),
                 "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
                 "-r", "30", str(segment)], log)
            videos.append(segment)
            update(job, directory, progress=38 + round(index / len(scenes) * 52))

        update(job, directory, stage="Combining video and narration", progress=92)
        playlist = directory / "video.txt"
        playlist.write_text("".join(f"file '{video.name}'\n" for video in videos), encoding="ascii")
        audio = directory / "narration.wav"
        join_audio(clips, frames, audio)
        output = directory / ("preview.mp4" if job["kind"] == "preview" else "lesson.mp4")
        run([ffmpeg, "-hide_banner", "-y", "-f", "concat", "-safe", "1", "-i", str(playlist),
             "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
             "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(output)], log)
        if not output.is_file() or not output.stat().st_size:
            raise RuntimeError("FFmpeg did not produce a video.")
        update(job, directory, progress=100, stage="Video ready", state="completed", video=prefix + output.name)
    except Exception as error:
        logging.exception("Render job %s failed", job["id"])
        update(job, directory, state="failed", stage="Render failed", error=str(error))
    finally:
        with LOCK:
            ACTIVE = None
