"""Exercise the running local API and inspect real media with FFmpeg."""
import json
import math
import re
import subprocess
import time
import wave
from io import BytesIO
from urllib.request import Request, urlopen

from .config import ffmpeg_command
from .jobs import directory

BASE = "http://127.0.0.1:8000"


def request(path, body=None):
    kwargs = {} if body is None else {
        "data": json.dumps(body).encode(),
        "headers": {"Content-Type": "application/json"},
    }
    return urlopen(Request(BASE + path, **kwargs), timeout=30)


def api(path, body=None):
    with request("/api" + path, body) as response:
        return json.load(response)


def render(kind, text, scene_id=None):
    job = api("/jobs", {"kind": kind, "text": text, "scene_id": scene_id})
    end = time.monotonic() + 900
    previous = ""
    while time.monotonic() < end:
        job = api("/jobs/" + job["id"])
        if job["stage"] != previous:
            print(f"{kind}: {job['stage']}", flush=True)
            previous = job["stage"]
        if job["state"] == "failed":
            raise RuntimeError(api(f"/jobs/{job['id']}/logs")["text"])
        if job["state"] == "completed":
            return job
        time.sleep(1)
    raise TimeoutError(f"Render job {job['id']} did not finish.")


def verify_video(job, dimensions):
    with request(job["video"]) as response:
        assert response.headers["Content-Type"].startswith("video/mp4")
        assert response.read(32)
    path = directory(job["id"]) / job["video"].rsplit("/", 1)[-1]
    result = subprocess.run(
        [ffmpeg_command(), "-hide_banner", "-nostdin", "-i", str(path), "-map", "0:v",
         "-map", "0:a", "-progress", "pipe:1", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=True,
    )
    assert re.search(rf"Video: h264.*{dimensions}.*30 fps", result.stderr), result.stderr
    assert "Audio: aac" in result.stderr, result.stderr
    frames = [int(frame) for frame in re.findall(r"^frame=(\d+)", result.stdout, re.M)]
    expected = sum(math.ceil(scene["duration"] * 30) for scene in job["scenes"])
    assert frames and frames[-1] == expected, (frames, expected)
    print(f"Verified {dimensions}, 30 fps, AAC, {expected} frames: {path}", flush=True)


def main():
    lesson = api("/lesson")
    assert lesson["scenes"], lesson["source_error"]
    voice = render("voice", lesson["text"], 1)
    assert len(voice["scenes"]) == 1
    clip = voice["scenes"][0]
    with request(clip["audio"]) as response:
        with wave.open(BytesIO(response.read())) as wav:
            assert wav.getnframes() > 0
            assert clip["duration"] == wav.getnframes() / wav.getframerate()
    verify_video(render("preview", lesson["text"], 1), "540x960")
    export = render("export", lesson["text"])
    assert len(export["scenes"]) == len(lesson["scenes"])
    verify_video(export, "1080x1920")


if __name__ == "__main__":
    main()
