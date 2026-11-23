# Tutor Maker development

## Project layout

| Path                                             | Responsibility                                               |
| ------------------------------------------------ | ------------------------------------------------------------ |
| `src/main.tsx`                                   | React entry point and global stylesheet import               |
| `src/App.tsx`                                    | Workspace navigation, studio views, and render state         |
| `src/VoiceCatalog.tsx`                           | Voice catalog, filtering, and download controls              |
| `src/api.ts`                                     | Typed API contracts and HTTP requests                        |
| `src/style.css`                                  | Dashboard styles and responsive layout                       |
| `backend/app.py`                                 | FastAPI routes, request validation, and media responses      |
| `backend/config.py`                              | Local paths, executable resolution, and environment settings |
| `backend/lesson.py` and `backend/storage.py`     | Scene parsing, draft storage, and atomic writes              |
| `backend/workspace.py` and `backend/voices.py`   | Lesson inputs and settings, installed voices, and downloads  |
| `backend/jobs.py` and `backend/animation.py`     | Render orchestration and Manim visuals                       |
| `backend/smoke.py`                               | Real-media integration check                                 |
| `Start Tutor Maker.cmd` and `scripts/run_app.py` | Windows entry point and server lifecycle                     |
| `.tutor-maker/`                                  | Generated media, job logs, and saved drafts                  |

Keep browser logic in `src/` and local process execution and filesystem access in `backend/`. Keep API contracts in `src/api.ts` aligned with backend responses. Place new studio modules alongside related frontend code when they gain a distinct responsibility.

## Code style and checks

Use descriptive names and direct control flow. Use camelCase for TypeScript functions and variables, PascalCase for React components and types, and snake_case for Python functions and variables. Keep comments for rationale and non-obvious constraints.

Prettier formats frontend TypeScript, JSX and CSS, root web configuration and HTML, and the project documentation. The project configuration uses two-space indentation, single quotes in TypeScript, no optional semicolons, and a 100-character print width. Follow normal Python indentation and naming conventions in the backend and launcher.

```powershell
npm.cmd run format
npm.cmd run format:check
npm.cmd run build
```

After a launcher change, start it from a terminal with `& ".\Start Tutor Maker.cmd" --no-browser`. Check the dashboard and the proxied `/api/tools` endpoint at port 5173. Press Ctrl+C and verify both ports are released. For render pipeline changes, use the [real-media smoke test](../README.md#verification).

The local reference playbook's code and structure guidance informed these conventions. This guide records the Tutor Maker-specific choices.
