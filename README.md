# Tutor Maker

Tutor Maker is a local video-production workspace that includes **Fundamental Counting Principle and Factorials** and supports creating additional lessons. React, TypeScript and Vite provide the dashboard. FastAPI runs Piper, Manim Community and FFmpeg on the same machine.

## Windows setup

Use Python 3.11 or later for the API and Node.js 22 or later for the frontend. Piper and Manim each run from their own environments, so their Python versions can differ from the API's. The Piper environment needs a working `piper` CLI and the voice's ONNX model and JSON configuration. The Manim environment needs Manim Community with the Cairo renderer. The included scenes use text and shapes, so they do not require LaTeX.

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

## Start the app

Double-click **Start Tutor Maker.cmd** after the one-time setup. It starts FastAPI and Vite, waits for the dashboard and API proxy to respond, and opens your default browser. Keep the console open while using the app. Press Ctrl+C to stop both servers. Let active renders finish before stopping.

If startup fails, read the console message. Ports 8000 and 5173 must be free. If the launcher reports missing dependencies, repeat the Windows setup commands.

For manual startup, run the first command in one terminal and the second command in another:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
npm.cmd run dev
```

Open [Tutor Maker](http://127.0.0.1:5173). The API docs are at [FastAPI Swagger UI](http://127.0.0.1:8000/docs). Run one API process for this local workspace. A production frontend bundle can be built with `npm.cmd run build` and served locally with `npm.cmd exec vite preview` while the API is running.

## Local paths

The defaults use the current user's home directory. On the target machine they resolve to:

- Narration at `C:/Users/sajee/piper-voice/narrations/combination_permutation/lesson1.txt`
- Voice at `C:/Users/sajee/piper-voice/en_US-lessac-medium/en_US-lessac-medium.onnx` with its adjacent `.onnx.json`
- Piper in `C:/Users/sajee/piper-voice/.venv/Scripts/piper.exe`
- Manim in `C:/Users/sajee/manimations/.venv/Scripts/manim.exe`

Use **Local setup** to see detected dependencies and paths. Edit `.env` and restart the API to change them. Relative file and directory settings resolve against this repository. Executable settings accept an absolute executable path or a command on PATH. If Manim's executable is unavailable, the API can use a prepared uv project via `uv run --locked --no-sync`. Run `uv sync` in that external project first if its environment needs setup. FFmpeg uses the configured binary, FFmpeg on PATH, or the local binary packaged with `imageio-ffmpeg`. It needs libx264 and AAC support.

## Workflow

1. **Lessons** lists saved lessons. Enter a title and select **New lesson**, or switch lessons with **Active lesson**.
2. **Script Editor** saves narration locally. Separate scenes with a blank line. Long paragraphs can split at sentence boundaries.
3. **Animation Code** accepts Manim Python with a top-level `LessonScene` class. Paste your code and select **Save code**. Each narration scene is rendered separately. The `TUTOR_SCENE` environment variable contains JSON with `id`, `title`, `text`, `topic`, and `frames`. Use `frames / 30` to plan motion and pauses. Keep animation cues inside that interval. Tutor Maker trims longer renders or holds the last frame of shorter renders. Render only Python you trust because it runs with your local account permissions.
4. **Voice Studio** saves a Piper voice selection per lesson. Choose an installed model or use **Browse Hugging Face voices**, download one, then select it. Generate individual WAV clips to hear the result.
5. **Animation Studio** renders a 540 x 960 MP4 for one scene or the full lesson.
6. **Export Studio** renders the full lesson at 1080 x 1920, 30 fps, with H.264 video and AAC audio.

New lessons live in `.tutor-maker/lessons/<lesson-id>/` by default. Each folder contains `lesson.json`, `narration.txt`, `animation.py`, and its own `renders/` directory once a render starts. The original lesson loads its existing draft or source narration when no workspace copy has been saved. Its previous renders stay accessible in its job history.

Piper downloads are shared across lessons in `.tutor-maker/voices/`. Use `TUTOR_VOICES` to point to an additional directory of installed ONNX and JSON pairs. A pair can be in that directory or one level below it. Installed voices and rendering work offline; browsing and downloading use Hugging Face.

Every preview or export synthesizes audio for its own script snapshot. The renderer rounds each clip duration up to a whole video frame, renders the Manim cues within that interval, normalizes each segment to the exact frame count, and pads each clip to its scene boundary before muxing. Logs and stage progress are available under **Render activity**. The API keeps the draft, job metadata, WAVs, Manim intermediates, logs and finished MP4s in `.tutor-maker/` by default. A failed or interrupted job can be rerun. Each run has its own directory.

## API

The lesson and render collection endpoints accept a `lesson_id` query parameter. Omitting it selects the original counting lesson.

| Method | Endpoint                      | Purpose                                                                                                         |
| ------ | ----------------------------- | --------------------------------------------------------------------------------------------------------------- |
| GET    | `/api/lesson`                 | Load the script, source status and scene sequence                                                               |
| PUT    | `/api/lesson`                 | Save a draft with `{"text":"..."}`                                                                              |
| GET    | `/api/tools`                  | Inspect configured paths and tool availability                                                                  |
| GET    | `/api/jobs`                   | List local render jobs                                                                                          |
| POST   | `/api/jobs`                   | Queue a job with `kind` (`voice`, `preview`, or `export`), `text` and optional `scene_id` for voice and preview |
| GET    | `/api/jobs/{id}`              | Read status, progress and generated media URLs                                                                  |
| GET    | `/api/jobs/{id}/logs`         | Read the latest render output                                                                                   |
| GET    | `/api/jobs/{id}/files/{name}` | Play an authorized job artifact, or download with `?download=true`                                              |

Additional endpoints are `GET /api/lessons`, `POST /api/lessons` with `title`,
`PUT /api/lesson/animation` with `code`, `PUT /api/lesson/voice` with `voice_id`,
and `GET /api/voices`, `GET /api/voices/catalog`, and `POST /api/voices/download` with `voice_id`.
A preview or export that runs custom Python requires `allow_code: true` in its job request.

See the [development guide](docs/DEVELOPMENT.md) for the folder structure, code style, and formatting commands.

## Verification

Run `npm.cmd run build` to type-check and build. With the backend running and local dependencies configured, run the real render smoke test:

```powershell
.\.venv\Scripts\python.exe -m backend.smoke
```

This checks the loaded lesson, renders a scene WAV and preview, then renders the full export. It verifies media responses, portrait dimensions, frame rate, audio codec and video frame count. It writes ordinary jobs and artifacts to the configured output directory.
