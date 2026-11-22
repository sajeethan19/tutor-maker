from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
import re

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import Field

from . import config, jobs, lesson


@asynccontextmanager
async def lifespan(app):
    jobs.recover()
    yield


app = FastAPI(title="Tutor Maker", lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


class RenderRequest(lesson.Script):
    kind: Literal["voice", "preview", "export"]
    scene_id: int | None = Field(default=None, ge=1, le=30)


@app.get("/api/lesson")
def read_lesson():
    return lesson.load()


@app.put("/api/lesson")
def save_lesson(script: lesson.Script):
    return lesson.save(script)


@app.get("/api/tools")
def tools():
    return {"checks": jobs.checks(), "model": str(config.MODEL),
            "manim": str(config.MANIM_PROJECT), "data": str(config.DATA)}


@app.get("/api/jobs")
def list_jobs():
    return jobs.history()


@app.post("/api/jobs", status_code=202)
def create_job(request: RenderRequest):
    if request.kind == "export" and request.scene_id is not None:
        raise HTTPException(422, "Export renders the full lesson.")
    try:
        return jobs.start(request.kind, request.text, request.scene_id)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    except RuntimeError as error:
        raise HTTPException(409, str(error)) from error


def job_directory(job_id: str) -> Path:
    if not re.fullmatch(r"[a-f0-9]{32}", job_id):
        raise HTTPException(404, "Job not found.")
    return jobs.ROOT / job_id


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
