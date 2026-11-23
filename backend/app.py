from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field

from . import config, jobs, lesson, voices, workspace


@asynccontextmanager
async def lifespan(app):
    jobs.recover()
    yield


app = FastAPI(title="Tutor Maker", lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


@app.middleware("http")
async def check_local_origin(request: Request, call_next):
    origin = request.headers.get("origin")
    allowed = {f"http://{host}:{port}" for host in ("127.0.0.1", "localhost")
               for port in (5173, 8000)}
    if origin and request.method not in {"GET", "HEAD", "OPTIONS"} and origin not in allowed:
        return JSONResponse({"detail": "Use the local Tutor Maker dashboard."}, status_code=403)
    return await call_next(request)


@app.exception_handler(FileNotFoundError)
async def not_found(request: Request, error: FileNotFoundError):
    return JSONResponse({"detail": "Lesson or job not found."}, status_code=404)


class VoiceChoice(BaseModel):
    voice_id: str = Field(min_length=1, max_length=100)


@app.get("/api/lessons")
def list_lessons():
    return workspace.list_lessons()


@app.post("/api/lessons", status_code=201)
def create_lesson(request: workspace.NewLesson):
    return workspace.create(request.title)


@app.get("/api/voices")
def list_voices():
    return voices.available()


@app.get("/api/voices/catalog")
def voice_catalog():
    try:
        return voices.downloadable()
    except (OSError, ValueError) as error:
        raise HTTPException(502, "Could not load the Piper catalog from Hugging Face.") from error


@app.post("/api/voices/download")
def download_voice(request: VoiceChoice):
    try:
        voice_id = voices.download(request.voice_id)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    except OSError as error:
        raise HTTPException(502, "The Piper voice download failed. Try again.") from error
    return {"voice_id": voice_id, "voices": voices.available()}


@app.put("/api/lesson/voice")
def select_voice(request: VoiceChoice, lesson_id: str = workspace.DEFAULT):
    try:
        voices.resolve(request.voice_id)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return workspace.save_voice(lesson_id, request.voice_id)


@app.put("/api/lesson/animation")
def save_animation(request: workspace.Animation, lesson_id: str = workspace.DEFAULT):
    return workspace.save_animation(lesson_id, request.code)


class RenderRequest(lesson.Script):
    allow_code: bool = False
    kind: Literal["voice", "preview", "export"]
    scene_id: int | None = Field(default=None, ge=1, le=30)


@app.get("/api/lesson")
def read_lesson(lesson_id: str = workspace.DEFAULT):
    return workspace.load(lesson_id)


@app.put("/api/lesson")
def save_lesson(script: lesson.Script, lesson_id: str = workspace.DEFAULT):
    return workspace.save_script(lesson_id, script)


@app.get("/api/tools")
def tools():
    return {"checks": jobs.checks(), "model": str(config.MODEL),
            "manim": str(config.MANIM_PROJECT), "data": str(config.DATA)}


@app.get("/api/jobs")
def list_jobs(lesson_id: str = workspace.DEFAULT):
    return jobs.history(lesson_id)


@app.post("/api/jobs", status_code=202)
def create_job(request: RenderRequest, lesson_id: str = workspace.DEFAULT):
    if request.kind == "export" and request.scene_id is not None:
        raise HTTPException(422, "Export renders the full lesson.")
    try:
        return jobs.start(request.kind, request.text, request.scene_id, lesson_id, request.allow_code)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    except RuntimeError as error:
        raise HTTPException(409, str(error)) from error


def job_directory(job_id: str) -> Path:
    return jobs.directory(job_id)


@app.get("/api/jobs/{job_id}")
def read_job(job_id: str):
    job_directory(job_id)
    try:
        return jobs.status(job_id)
    except FileNotFoundError as error:
        raise HTTPException(404, "Job not found.") from error


@app.get("/api/jobs/{job_id}/logs")
def read_log(job_id: str):
    path = job_directory(job_id) / "render.log"
    read_job(job_id)
    if not path.is_file():
        return {"text": ""}
    with path.open("rb") as log:
        log.seek(max(0, path.stat().st_size - 24000))
        return {"text": log.read().decode("utf-8", errors="replace")}


@app.get("/api/jobs/{job_id}/files/{name}")
def read_media(job_id: str, name: str, download: bool = False):
    directory = job_directory(job_id)
    job = read_job(job_id)
    urls = [scene["audio"] for scene in job["scenes"]]
    if job["video"]:
        urls.append(job["video"])
    path = directory / name
    if not any(url.rsplit("/", 1)[-1] == name for url in urls) or not path.is_file():
        raise HTTPException(404, "Media is not available.")
    return FileResponse(path, filename=name, content_disposition_type="attachment" if download else "inline")
