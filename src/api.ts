export type Scene = { id: number; title: string; topic: string; text: string }
export type Clip = Scene & { duration: number; audio: string }
export type LessonOption = { id: string; title: string; voice_id: string }
export type CatalogVoice = {
  id: string
  label: string
  language: string
  quality: string
  installed: boolean
}
export type Voice = { id: string; label: string; model: string }
export type Lesson = LessonOption & {
  code: string
  folder: string
  text: string
  scenes: Scene[]
  source: string
  source_error: string | null
  saved: boolean
}
export type Kind = 'voice' | 'preview' | 'export'
export type Job = {
  id: string
  voice_id?: string
  kind: Kind
  state: 'queued' | 'running' | 'completed' | 'failed'
  created: number
  progress: number
  stage: string
  scenes: Clip[]
  video: string | null
  error: string | null
}
export type Tools = { checks: Record<string, boolean>; model: string; manim: string; data: string }

export const busy = (job: Job) => job.state === 'queued' || job.state === 'running'

export async function api<T>(path: string, method = 'GET', data?: unknown): Promise<T> {
  const response = await fetch('/api' + path, {
    method,
    ...(data === undefined
      ? {}
      : { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) }),
  })
  if (!response.ok) {
    const result = await response.json().catch(() => ({}))
    const detail = result.detail
    throw new Error(
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail.map((item) => item.msg).join(' ')
          : 'The local backend is unavailable.',
    )
  }
  return response.json()
}
