import json
import re
from threading import Lock

from pydantic import BaseModel, Field, field_validator

from .config import DATA, NARRATION
from .storage import replace_text

TITLE = "Fundamental Counting Principle and Factorials"
TOPICS = {
    "choices": "The outfit problem",
    "multiply": "The multiplication principle",
    "factorials": "Introducing factorials",
    "custom": "Lesson notes",
}
FACTORIALS = (
    "What if the number of choices decreases after each step? To arrange four different books, "
    "you have four choices for the first position, then three, then two, then one. "
    "Four times three times two times one equals twenty-four. We write this as four factorial. "
    "In general, n factorial is the product of the positive integers from one through n. "
    "Zero factorial is defined to equal one."
)
LOCK = Lock()
DRAFT = DATA / "lesson.json"


class Script(BaseModel):
    text: str = Field(min_length=1, max_length=12000)

    @field_validator("text")
    @classmethod
    def validate_text(cls, text: str) -> str:
        text = text.strip().replace("\r\n", "\n")
        if not text or "\x00" in text:
            raise ValueError("Enter narration text without null characters.")
        if len(split(text)) > 30:
            raise ValueError("Use at most 30 scenes.")
        return text


def split(text: str, *, counting: bool = True) -> list[dict]:
    paragraphs = re.split(r"\n\s*\n", text.strip())
    scenes = []
    for paragraph in paragraphs:
        if not paragraph.strip():
            continue
        sentences = re.split(r"(?<=[.!?])\s+", paragraph)
        chunk = ""
        for sentence in sentences:
            if chunk and len(chunk) + len(sentence) > 420:
                scenes.append(chunk)
                chunk = ""
            chunk = f"{chunk} {sentence}".strip()
        if chunk:
            scenes.append(chunk)
    result = []
    for index, content in enumerate(scenes, 1):
        if not counting:
            result.append({"id": index, "title": f"Scene {index}", "topic": "custom", "text": content})
            continue
        lower = content.lower()
        topic = "custom"
        if "factorial" in lower:
            topic = "factorials"
        elif "multiply" in lower or "multiplication principle" in lower:
            topic = "multiply"
        elif "shirt" in lower or "counting principle" in lower:
            topic = "choices"
        result.append({"id": index, "title": TOPICS[topic], "topic": topic, "text": content})
    return result


def load() -> dict:
    source_error = None
    try:
        source = NARRATION.read_text(encoding="utf-8-sig").strip()
        if not source:
            raise ValueError("The narration file is empty.")
    except (OSError, UnicodeError, ValueError) as error:
        source = ""
        source_error = str(error)
    if DRAFT.is_file():
        text = Script.model_validate_json(DRAFT.read_text(encoding="utf-8")).text
    elif source:
        # The supplied recording script stops after the multiplication principle.
        source = re.sub(r"\s+(?=For every shirt)", "\n\n", source, count=1)
        text = source if "factorial" in source.lower() else f"{source}\n\n{FACTORIALS}"
        text = Script(text=text).text
    else:
        text = ""
    return {"title": TITLE, "text": text, "scenes": split(text), "source": str(NARRATION),
            "source_error": source_error, "saved": DRAFT.is_file()}


def save(script: Script) -> dict:
    with LOCK:
        DATA.mkdir(parents=True, exist_ok=True)
        replace_text(DRAFT, script.model_dump_json())
        return load()
