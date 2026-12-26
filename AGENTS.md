# Shorts Maker 2.0

Create original animated Instagram Reels about engineering and science for Sri Lankan viewers. Use expressive 2D cartoon characters and clear animated diagrams. Work from supplied scripts or write an original one when requested. Choose Tamil, English, mixed dialogue or separate editions per script.

## Working here

- For episode planning, cast design, localization, animation or review, use [$sri-lanka-science-shorts](.agents/skills/sri-lanka-science-shorts/SKILL.md). Read that file directly if the skill has yet to appear in the session.
- Check the [cast notes](.agents/skills/sri-lanka-science-shorts/references/cast.md) before writing or designing a scene with Ezio, Stark, Stephan, Peter or Loki. Record the creator’s decisions there so the next episode keeps continuity.
- After each completed step that changes files, check the work and make a separate local Git commit for that step. Stage only the files or changes belonging to the task. Push only on request.
- Keep each episode under `episodes/<slug>/`. Preserve the source script separately from adaptations.
- This branch has its own history. Local caches, reference folders and dependencies from other branches can remain on disk. Leave them alone. No renderer or production dependencies have been selected yet.
- Keep private recordings, credentials and voice continuation files out of Git. Share local previews for review. Publishing to Instagram needs an explicit request.

## Available production skills

Use the installed skill for the relevant stage when available. Read its current instructions before generating media.

| Task | Skill | Check |
| --- | --- | --- |
| Original character sheets, poses or backgrounds | `imagegen` | Compare the design with the cast notes. Save chosen assets in the project. |
| Dialogue, effects or instrumental music | `audiogen:generate-audio` | Check a short pronunciation sample before recording a full script. Keep speech separate from effects. |
| Review a supplied reference clip or a selected export | `video-tool:video-understanding` | Give timestamped feedback on movement, clarity, captions and sync. Use local inspection for offline-only media. |

These skills support production. For actual motion, use editable animation sources and a renderer suited to the chosen style. Distinguish plans, stills, animatics and finished exports in handoffs.
