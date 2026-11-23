"""Discover installed Piper model pairs within the configured voice library."""
from functools import lru_cache
from hashlib import md5
import json
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from threading import Lock
from urllib.request import urlopen
import re

from . import config

ROOT = config.path_var("TUTOR_VOICES", config.MODEL.parent.parent)


CACHE = config.DATA / "voices"
HUB = "https://huggingface.co/rhasspy/piper-voices/resolve/main/"
DOWNLOAD_LOCK = Lock()


def installed() -> dict[str, tuple[Path, Path]]:
    models = {}
    if config.MODEL.is_file() and config.MODEL_CONFIG.is_file():
        models["default"] = (config.MODEL, config.MODEL_CONFIG)
    for root in (ROOT, CACHE):
        for model in sorted(root.glob("*.onnx")) + sorted(root.glob("*/*.onnx")):
            settings = model.with_suffix(".onnx.json")
            if (model == config.MODEL or not settings.is_file() or
                    not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", model.stem)):
                continue
            models.setdefault(model.stem, (model, settings))
    return models


def available() -> list[dict]:
    return [{"id": key, "label": pair[0].stem, "model": str(pair[0])}
            for key, pair in installed().items()]


def resolve(voice_id: str) -> tuple[Path, Path]:
    pair = installed().get(voice_id)
    if pair is None:
        raise ValueError("Choose an installed Piper voice in Voice Studio.")
    return pair


@lru_cache(maxsize=1)
def catalog() -> dict:
    with urlopen(HUB + "voices.json", timeout=20) as response:
        return json.loads(response.read(4_000_000))


def downloadable() -> list[dict]:
    installed_ids = set(installed())
    installed_labels = {item["label"] for item in available()}
    return sorted(
        ({"id": item["key"], "label": item["key"], "language": item["language"]["name_english"],
          "quality": item["quality"], "installed": item["key"] in installed_ids | installed_labels}
         for item in catalog().values()),
        key=lambda item: (item["language"], item["label"]),
    )


def download(voice_id: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", voice_id):
        raise ValueError("Unknown Piper voice.")
    with DOWNLOAD_LOCK:
        for item in available():
            if item["label"] == voice_id:
                return item["id"]
        entry = catalog().get(voice_id)
        if not entry:
            raise ValueError("Unknown Piper voice.")
        CACHE.mkdir(parents=True, exist_ok=True)
        destination = CACHE / voice_id
        destination.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=config.DATA) as staging:
            for filename in (f"{voice_id}.onnx", f"{voice_id}.onnx.json"):
                matches = [(path, meta) for path, meta in entry["files"].items()
                           if PurePosixPath(path).name == filename]
                if len(matches) != 1:
                    raise ValueError("The voice catalog is missing an expected model file.")
                path, meta = matches[0]
                if not re.fullmatch(r"[A-Za-z0-9_./-]+", path) or path.startswith("/") or ".." in path.split("/"):
                    raise ValueError("The voice catalog contains an invalid file path.")
                remaining = meta["size_bytes"]
                if not 0 < remaining <= 500_000_000:
                    raise ValueError("The voice file exceeds the download limit.")
                checksum = md5(usedforsecurity=False)
                with urlopen(HUB + path, timeout=30) as response, (Path(staging) / filename).open("wb") as output:
                    while chunk := response.read(min(remaining + 1, 1024 * 1024)):
                        remaining -= len(chunk)
                        if remaining < 0:
                            raise ValueError("The downloaded voice file is larger than expected.")
                        checksum.update(chunk)
                        output.write(chunk)
                if remaining or checksum.hexdigest() != meta["md5_digest"]:
                    raise ValueError("The downloaded voice file did not match the catalog.")
            for filename in (f"{voice_id}.onnx", f"{voice_id}.onnx.json"):
                (Path(staging) / filename).replace(destination / filename)
    return voice_id
