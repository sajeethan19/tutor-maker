"""Store lesson settings and inputs separately from generated runs."""
import ast
import json
import re
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

from . import config, lesson
from .storage import replace_text

DEFAULT = "01-counting-and-factorials"
ROOT = config.DATA / "lessons"
TEMPLATE = '''import json
import os

from manim import Scene, Text


class LessonScene(Scene):
    def construct(self):
        scene = json.loads(os.environ["TUTOR_SCENE"])
        self.add(Text(f"Scene {scene['id']}"))
        self.wait(scene["frames"] / 30)
'''


class NewLesson(BaseModel):
    title: str = Field(min_length=1, max_length=120)

    @field_validator("title")
    @classmethod
    def clean_title(cls, title: str) -> str:
        title = title.strip()
        if not title or not title.isprintable():
            raise ValueError("Enter a printable lesson title.")
        return title


class Animation(BaseModel):
    code: str = Field(max_length=75000)

    @field_validator("code")
    @classmethod
    def check_code(cls, code: str) -> str:
        try:
            module = ast.parse(code)
        except (SyntaxError, ValueError) as error:
            raise ValueError(f"Invalid Python: {error}") from error
        if not any(isinstance(node, ast.ClassDef) and node.name == "LessonScene"
                   for node in module.body):
            raise ValueError("Define a top-level Manim scene named LessonScene.")
        return code


def directory(lesson_id: str) -> Path:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,78}", lesson_id):
        raise FileNotFoundError("Lesson not found.")
    path = ROOT / lesson_id
    if lesson_id != DEFAULT and not (path / "lesson.json").is_file():
        raise FileNotFoundError("Lesson not found.")
    return path


def metadata(lesson_id: str) -> dict:
    path = directory(lesson_id) / "lesson.json"
    if lesson_id == DEFAULT and not path.exists():
        return {"id": DEFAULT, "title": lesson.TITLE, "voice_id": "default"}
    return json.loads(path.read_text(encoding="utf-8"))


def list_lessons() -> list[dict]:
    ids = [DEFAULT]
    if ROOT.is_dir():
        ids.extend(sorted(path.name for path in ROOT.iterdir()
                          if path.name != DEFAULT and (path / "lesson.json").is_file()))
    return [metadata(lesson_id) for lesson_id in ids]


def create(title: str) -> dict:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:48].rstrip("-")
    lesson_id = f"{slug or 'lesson'}-{uuid4().hex[:10]}"
    path = ROOT / lesson_id
    path.mkdir(parents=True)
    replace_text(path / "narration.txt", "")
    replace_text(path / "animation.py", TEMPLATE)
    replace_text(path / "lesson.json", json.dumps(
        {"id": lesson_id, "title": title, "voice_id": "default"}))
    return load(lesson_id)


def load(lesson_id: str) -> dict:
    path = directory(lesson_id)
    narration = path / "narration.txt"
    animation = path / "animation.py"
    if lesson_id == DEFAULT and not narration.exists():
        script = lesson.load()
    else:
        text = narration.read_text(encoding="utf-8")
        script = {"text": text, "scenes": lesson.split(text, counting=lesson_id == DEFAULT),
                  "source": str(narration), "source_error": None, "saved": bool(text)}
    return {**script, **metadata(lesson_id),
            "code": animation.read_text(encoding="utf-8") if animation.exists() else "",
            "folder": str(path)}


def save_script(lesson_id: str, script: lesson.Script) -> dict:
    path = directory(lesson_id)
    path.mkdir(parents=True, exist_ok=True)
    replace_text(path / "narration.txt", script.text)
    return load(lesson_id)


def save_animation(lesson_id: str, code: str) -> dict:
    path = directory(lesson_id)
    path.mkdir(parents=True, exist_ok=True)
    replace_text(path / "animation.py", code)
    return load(lesson_id)


def save_voice(lesson_id: str, voice_id: str) -> dict:
    with lesson.LOCK:
        current = metadata(lesson_id)
        path = directory(lesson_id)
        path.mkdir(parents=True, exist_ok=True)
        replace_text(path / "lesson.json", json.dumps({**current, "voice_id": voice_id}))
    return load(lesson_id)
