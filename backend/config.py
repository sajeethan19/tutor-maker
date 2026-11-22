from pathlib import Path
import os
import shutil

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
PIPER_HOME = Path.home() / "piper-voice"
MANIM_HOME = Path.home() / "manimations"
SCRIPTS = "Scripts" if os.name == "nt" else "bin"
EXE = ".exe" if os.name == "nt" else ""


def local_tool(project: Path, name: str) -> str:
    candidate = project / ".venv" / SCRIPTS / (name + EXE)
    return str(candidate) if candidate.is_file() else name


def path_var(name: str, default: Path) -> Path:
    value = Path(os.getenv(name, str(default))).expanduser()
    return (ROOT / value).resolve()


NARRATION = path_var("TUTOR_NARRATION", PIPER_HOME / "narrations/combination_permutation/lesson1.txt")
MODEL = path_var("TUTOR_MODEL", PIPER_HOME / "en_US-lessac-medium/en_US-lessac-medium.onnx")
MODEL_CONFIG = path_var("TUTOR_MODEL_CONFIG", Path(str(MODEL) + ".json"))
MANIM_PROJECT = path_var("TUTOR_MANIM_PROJECT", MANIM_HOME)
DATA = path_var("TUTOR_DATA", ROOT / ".tutor-maker")
PIPER = os.getenv("TUTOR_PIPER", local_tool(PIPER_HOME, "piper"))
FFMPEG = os.getenv("TUTOR_FFMPEG", "ffmpeg")

MANIM = os.getenv("TUTOR_MANIM", local_tool(MANIM_PROJECT, "manim"))
UV = os.getenv("TUTOR_UV", "uv")


def executable(value: str) -> str | None:
    match = shutil.which(value)
    if match and Path(match).suffix.lower() not in {".bat", ".cmd", ".ps1"}:
        return str(Path(match).resolve())
    return None


def manim_command() -> list[str]:
    direct = executable(MANIM)
    if direct:
        return [direct]
    uv = executable(UV)
    if uv and (MANIM_PROJECT / "pyproject.toml").is_file():
        return [uv, "run", "--project", str(MANIM_PROJECT), "--locked", "--no-sync", "manim"]
    return []


def ffmpeg_command() -> str | None:
    direct = executable(FFMPEG)
    if direct or "TUTOR_FFMPEG" in os.environ:
        return direct
    try:
        from imageio_ffmpeg import get_ffmpeg_exe
        return executable(get_ffmpeg_exe())
    except (ImportError, RuntimeError):
        return None