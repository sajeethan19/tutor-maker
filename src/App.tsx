import { useEffect, useState } from 'react'
import {
  AudioLines,
  BookOpen,
  Check,
  ChevronRight,
  CircleHelp,
  Clapperboard,
  Download,
  FileText,
  Film,
  FolderOpen,
  HardDrive,
  ListVideo,
  MonitorPlay,
  Play,
  Plus,
  Save,
  Settings,
  Terminal,
  Video,
  X,
} from 'lucide-react'
import {
  api,
  busy,
  type Job,
  type Kind,
  type Lesson,
  type LessonOption,
  type Tools,
  type Voice,
} from './api'

import VoiceCatalog from './VoiceCatalog'

const title = 'Fundamental Counting Principle and Factorials'
const sections = [
  {
    label: 'Lessons',
    icon: BookOpen,
    description: 'Manage your lesson and its production workflow.',
  },
  {
    label: 'Script Editor',
    icon: FileText,
    description: 'Edit narration and organize it into scenes.',
  },
  {
    label: 'Voice Studio',
    icon: AudioLines,
    description: 'Generate and listen to individual narration clips.',
  },
  {
    label: 'Animation Studio',
    icon: Clapperboard,
    description: 'Render Manim previews timed to the narration.',
  },
  {
    label: 'Export Studio',
    icon: Download,
    description: 'Render the complete lesson as a portrait video.',
  },
  { label: 'Animation Code', icon: Terminal, description: 'Edit the Manim scene for this lesson.' },
] as const

const names: Record<Kind, string> = {
  voice: 'Narration',
  preview: 'Animation preview',
  export: 'Final export',
}
const format = (seconds: number) => seconds.toFixed(1) + ' s'
const message = (error: unknown) => (error instanceof Error ? error.message : String(error))

export default function App() {
  const [section, setSection] = useState(0)
  const [lesson, setLesson] = useState<Lesson>()
  const [draft, setDraft] = useState('')
  const [code, setCode] = useState('')
  const [lessons, setLessons] = useState<LessonOption[]>([])
  const [voices, setVoices] = useState<Voice[]>([])
  const [newTitle, setNewTitle] = useState('')
  const query = (id = lesson?.id) => (id ? '?' + new URLSearchParams({ lesson_id: id }) : '')
  const codeDirty = code !== (lesson?.code ?? '')
  const [tools, setTools] = useState<Tools>()
  const [jobs, setJobs] = useState<Job[]>([])
  const [selected, setSelected] = useState(1)
  const [scope, setScope] = useState('all')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [logJob, setLogJob] = useState<string>()
  const [logs, setLogs] = useState('')
  const [settings, setSettings] = useState(false)

  function openLesson(script: Lesson, history: Job[]) {
    setLesson(script)
    setDraft(script.text)
    setCode(script.code)
    setJobs(history)
    setSelected(1)
    setScope('all')
    setLogJob(undefined)
  }

  async function refresh() {
    const [script, checks, history, items, models] = await Promise.all([
      api<Lesson>('/lesson'),
      api<Tools>('/tools'),
      api<Job[]>('/jobs'),
      api<LessonOption[]>('/lessons'),
      api<Voice[]>('/voices'),
    ])
    openLesson(script, history)
    setTools(checks)
    setLessons(items)
    setVoices(models)
  }

  async function changeLesson(id?: string) {
    if ((dirty || codeDirty) && !window.confirm('Discard unsaved lesson edits?')) return
    setPending(true)
    setError('')
    setNotice('')
    try {
      if (id) {
        const [script, history] = await Promise.all([
          api<Lesson>('/lesson' + query(id)),
          api<Job[]>('/jobs' + query(id)),
        ])
        openLesson(script, history)
      } else {
        const script = await api<Lesson>('/lessons', 'POST', { title: newTitle.trim() })
        openLesson(script, [])
        setLessons((items) => [...items, script])
        setNewTitle('')
        setSection(1)
      }
    } catch (error) {
      setError(message(error))
    } finally {
      setPending(false)
    }
  }

  async function saveSetting(setting: 'voice' | 'animation', data: object) {
    setPending(true)
    setError('')
    try {
      const updated = await api<Lesson>('/lesson/' + setting + query(), 'PUT', data)
      setLesson(updated)
      if (setting === 'animation') setCode(updated.code)
      setNotice(setting === 'voice' ? 'Voice selected.' : 'Manim code saved.')
    } catch (error) {
      setError(message(error))
    } finally {
      setPending(false)
    }
  }

  useEffect(() => {
    refresh().catch((error) => setError(message(error)))
  }, [])

  const active = jobs.find(busy)
  useEffect(() => {
    if (!active) return
    const poll = () =>
      api<Job>('/jobs/' + active.id)
        .then((next) =>
          setJobs((items) => items.map((item) => (item.id === next.id ? next : item))),
        )
        .catch((error) => setError(message(error)))
    const timer = window.setInterval(poll, 850)
    return () => window.clearInterval(timer)
  }, [active?.id])

  useEffect(() => {
    if (!logJob) return
    let cancelled = false
    const poll = () =>
      api<{ text: string }>(`/jobs/${logJob}/logs`)
        .then((result) => {
          if (!cancelled) setLogs(result.text)
        })
        .catch((error) => {
          if (!cancelled) setLogs(message(error))
        })
    poll()
    const timer = window.setInterval(poll, 1200)
    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [logJob])

  const dirty = draft !== (lesson?.text ?? '')
  const scenes = lesson?.scenes ?? []
  const scene = scenes.find((item) => item.id === selected) ?? scenes[0]
  const relevant = jobs.find(
    (job) => job.kind === (section === 2 ? 'voice' : section === 3 ? 'preview' : 'export'),
  )
  const video =
    section === 3 || section === 4
      ? jobs.find((job) => job.kind === (section === 3 ? 'preview' : 'export') && job.video)
      : jobs.find((job) => job.video)
  const videoIsOlder =
    video?.scenes.some((clip) => scenes.find((item) => item.id === clip.id)?.text !== clip.text) ||
    (video?.kind === 'export' && video.scenes.length !== scenes.length) ||
    (video && (video.voice_id ?? 'default') !== lesson?.voice_id)
  const ready = tools && Object.values(tools.checks).every(Boolean)
  const clipFor = (id: number) =>
    jobs
      .filter((job) => (job.voice_id ?? 'default') === lesson?.voice_id)
      .flatMap((job) => job.scenes)
      .find((clip) => clip.id === id && scenes.find((item) => item.id === id)?.text === clip.text)

  function go(index: number) {
    setSection(index)
    setNotice('')
  }

  async function save() {
    setPending(true)
    setError('')
    try {
      const updated = await api<Lesson>('/lesson' + query(), 'PUT', { text: draft })
      setLesson(updated)
      setDraft(updated.text)
      setScope('all')
      setNotice('Script saved and scenes refreshed.')
    } catch (error) {
      setError(message(error))
    } finally {
      setPending(false)
    }
  }

  async function render(kind: Kind) {
    const allowCode = kind !== 'voice' && !!lesson?.code
    if (
      allowCode &&
      !window.confirm(
        'Run this lesson Python code with your local account permissions? Continue only if you trust it.',
      )
    )
      return
    setPending(true)
    setError('')
    try {
      const next = await api<Job>('/jobs' + query(), 'POST', {
        allow_code: allowCode,
        kind,
        text: draft,
        ...(kind !== 'export' && scope !== 'all' ? { scene_id: Number(scope) } : {}),
      })
      setJobs((items) => [next, ...items])
      setNotice('')
    } catch (error) {
      setError(message(error))
    } finally {
      setPending(false)
    }
  }

  function showLogs(id: string) {
    setLogs('')
    setLogJob(id)
  }

  const disabled = !!active || pending || dirty || !draft.trim() || (section !== 2 && codeDirty)
  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-icon">
            <Film size={21} />
          </span>
          <div>
            Tutor Maker<small>VIDEO STUDIO</small>
          </div>
        </div>
        <div className="nav-caption">WORKSPACE</div>
        <nav aria-label="Workspace">
          {[0, 1, 5, 2, 3, 4].map((index) => {
            const { label, icon: Icon } = sections[index]
            return (
              <button
                key={label}
                className={section === index ? 'nav active' : 'nav'}
                aria-current={section === index ? 'page' : undefined}
                onClick={() => go(index)}
              >
                <Icon size={19} />
                {label}
                {section === index && <ChevronRight className="nav-chevron" size={15} />}
              </button>
            )
          })}
        </nav>
        <div className="sidebar-bottom">
          <button className="nav" onClick={() => setSettings(true)}>
            <Settings size={18} /> Local setup
          </button>
          <div className="local">
            <HardDrive size={17} />
            <div>
              Local workspace<small>On-device rendering</small>
            </div>
          </div>
        </div>
      </aside>

      <div className="workspace">
        <header className="topbar">
          <div className="breadcrumb">
            <span>Workspace</span>
            <ChevronRight size={15} />
            <strong>{sections[section].label}</strong>
          </div>
          <button className="engine" onClick={() => setSettings(true)}>
            <i className={ready ? 'ready' : ''} />
            {ready ? 'Engine ready' : tools ? 'Check local setup' : 'Local engine'}
          </button>
        </header>
        <main>
          <div className="page-title">
            <div>
              <h1>{sections[section].label}</h1>
              <p>{sections[section].description}</p>
            </div>
            {section === 0 && (
              <button className="primary" onClick={() => go(1)}>
                <FileText size={17} /> Open script editor
              </button>
            )}
            {section === 1 && (
              <button
                className="primary"
                disabled={pending || !dirty || !draft.trim()}
                onClick={save}
              >
                <Save size={17} /> Save script
              </button>
            )}
          </div>
          <div className="lesson-switcher">
            <label>
              Active lesson
              <select
                disabled={pending || !lesson}
                value={lesson?.id ?? ''}
                onChange={(event) => changeLesson(event.target.value)}
              >
                {lessons.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.title}
                  </option>
                ))}
              </select>
            </label>
            {section === 0 && (
              <form
                onSubmit={(event) => {
                  event.preventDefault()
                  void changeLesson()
                }}
              >
                <label htmlFor="new-lesson-title">New lesson title</label>
                <div>
                  <input
                    id="new-lesson-title"
                    maxLength={120}
                    value={newTitle}
                    onChange={(event) => setNewTitle(event.target.value)}
                    placeholder="Enter a lesson title"
                  />
                  <button className="primary" disabled={pending || !lesson || !newTitle.trim()}>
                    New lesson
                  </button>
                </div>
              </form>
            )}
          </div>
          {error && (
            <div className="banner error" role="alert">
              {error}
              <button className="icon" aria-label="Dismiss error" onClick={() => setError('')}>
                <X size={17} />
              </button>
            </div>
          )}
          {notice && (
            <div className="banner success" role="status">
              <Check size={17} />
              {notice}
            </div>
          )}
          {lesson?.source_error && !lesson.saved && (
            <div className="banner warning">
              <CircleHelp size={17} />
              <span>
                Narration source unavailable. Check <b>Local setup</b> or paste narration in Script
                Editor.
              </span>
            </div>
          )}
          <div className="dashboard">
            <div className="main-column">
              {section === 0 && (
                <>
                  <article className="lesson-card">
                    <div className="lesson-content">
                      <div className="lesson-kicker">
                        <BookOpen size={14} />{' '}
                        {lesson?.id === '01-counting-and-factorials' ? 'LESSON 01' : 'LESSON'}
                      </div>
                      <h2>{lesson?.title ?? title}</h2>
                      <p>
                        {lesson?.id === '01-counting-and-factorials'
                          ? 'Permutations and combinations / A-Level mathematics'
                          : 'Custom lesson'}
                      </p>
                      <div className="lesson-meta">
                        <span>
                          <ListVideo size={15} />
                          {scenes.length} {scenes.length === 1 ? 'scene' : 'scenes'}
                        </span>
                        <span>
                          <Video size={15} />
                          Portrait 9:16
                        </span>
                      </div>
                    </div>
                    <div className="math-art" aria-hidden="true">
                      <div className="math-grid" />
                      <span className="math-plus">+</span>
                      <span className="math-times">×</span>
                      <span className="math-main">n!</span>
                      <span className="math-equals">=</span>
                      <span className="math-four">4!</span>
                    </div>
                  </article>
                  <section className="panel scene-panel">
                    <div className="panel-title">
                      <div>
                        <h2>Lesson scenes</h2>
                        <p>Narration and animation sequence</p>
                      </div>
                      <button className="secondary" onClick={() => go(1)}>
                        <Plus size={16} /> Edit scenes
                      </button>
                    </div>
                    {scenes.length === 0 && (
                      <p className="empty">Scenes appear after narration is loaded or saved.</p>
                    )}
                    {scenes.map((item) => {
                      const clip = clipFor(item.id)
                      return (
                        <button
                          className={'scene-row ' + (scene?.id === item.id ? 'selected' : '')}
                          key={item.id}
                          onClick={() => setSelected(item.id)}
                        >
                          <span className="scene-number">{String(item.id).padStart(2, '0')}</span>
                          <span className="scene-label">
                            <strong>{item.title}</strong>
                            <small>{item.text}</small>
                          </span>
                          <span className="duration">
                            {clip ? format(clip.duration) : 'No audio'}
                          </span>
                          <ChevronRight size={16} />
                        </button>
                      )
                    })}
                  </section>
                </>
              )}
              {section === 1 && (
                <section className="panel editor">
                  <div className="panel-title">
                    <div>
                      <h2>Narration script</h2>
                      <p>
                        Separate scenes with a blank line. Long paragraphs split at sentence
                        boundaries.
                      </p>
                    </div>
                    <span className="tag">{dirty ? 'Unsaved' : 'Current'}</span>
                  </div>
                  <textarea
                    disabled={pending || !lesson}
                    aria-label="Narration script"
                    value={draft}
                    onChange={(event) => setDraft(event.target.value)}
                    maxLength={12000}
                    placeholder="Enter the lesson narration…"
                  />
                  <div className="editor-footer">
                    <span>{draft.length.toLocaleString()} / 12,000 characters</span>
                    <span title={lesson?.source}>{scenes.length} scenes in current script</span>
                  </div>
                </section>
              )}
              {section === 5 && (
                <section className="panel editor">
                  <div className="panel-title">
                    <div>
                      <h2>Manim Python</h2>
                      <p>
                        Define LessonScene. Read TUTOR_SCENE for the scene ID, narration and frame
                        count.
                      </p>
                    </div>
                    <button
                      className="primary"
                      disabled={pending || !codeDirty || !code.trim()}
                      onClick={() => saveSetting('animation', { code })}
                    >
                      Save code
                    </button>
                  </div>
                  <textarea
                    className="code-editor"
                    disabled={pending || !lesson}
                    aria-label="Manim Python"
                    spellCheck={false}
                    maxLength={75000}
                    value={code}
                    onChange={(event) => setCode(event.target.value)}
                    placeholder="Paste a Manim LessonScene class"
                  />
                </section>
              )}
              {section >= 2 && section <= 4 && (
                <>
                  <section className="panel studio">
                    <div className="panel-title">
                      <div>
                        <h2>
                          {section === 2
                            ? 'Piper narration'
                            : section === 3
                              ? 'Manim preview'
                              : 'Video export'}
                        </h2>
                        <p>
                          {section === 2
                            ? 'Piper narration clips'
                            : section === 3
                              ? '540 × 960 · 30 fps · MP4'
                              : '1080 × 1920 · 30 fps · H.264 / AAC MP4'}
                        </p>
                      </div>
                    </div>
                    {section === 2 && (
                      <label className="scope">
                        Voice model
                        <select
                          disabled={pending || !lesson}
                          value={lesson?.voice_id ?? ''}
                          onChange={(event) =>
                            saveSetting('voice', { voice_id: event.target.value })
                          }
                        >
                          {!voices.some((voice) => voice.id === lesson?.voice_id) && (
                            <option value={lesson?.voice_id ?? ''}>
                              Choose an installed voice
                            </option>
                          )}
                          {voices.map((voice) => (
                            <option key={voice.id} value={voice.id}>
                              {voice.label}
                            </option>
                          ))}
                        </select>
                      </label>
                    )}
                    {section === 2 && <VoiceCatalog onInstall={setVoices} />}
                    {section !== 4 && (
                      <label className="scope">
                        Scenes
                        <select value={scope} onChange={(event) => setScope(event.target.value)}>
                          <option value="all">All scenes</option>
                          {scenes.map((item) => (
                            <option key={item.id} value={item.id}>
                              {item.id}. {item.title}
                            </option>
                          ))}
                        </select>
                      </label>
                    )}
                    {dirty && <p className="muted">Save your script changes before rendering.</p>}
                    {section !== 2 && codeDirty && (
                      <p className="muted">Save your Manim code before rendering.</p>
                    )}
                    <div className="actions">
                      <button
                        className="primary"
                        disabled={disabled}
                        onClick={() =>
                          render(section === 2 ? 'voice' : section === 3 ? 'preview' : 'export')
                        }
                      >
                        <Play size={17} />
                        {section === 2
                          ? 'Generate WAV clips'
                          : section === 3
                            ? 'Render preview'
                            : 'Export MP4'}
                      </button>
                      {video?.video && (
                        <a className="secondary" href={video.video + '?download=true'}>
                          <Download size={17} /> Download MP4
                        </a>
                      )}
                    </div>
                  </section>
                  {section === 2 && (
                    <section className="panel scene-panel">
                      <div className="panel-title">
                        <div>
                          <h2>Scene audio</h2>
                          <p>Measured from the generated WAV clips</p>
                        </div>
                      </div>
                      {scenes.length === 0 && (
                        <p className="empty">Save a narration script to generate clips.</p>
                      )}
                      {scenes.map((item) => {
                        const clip = clipFor(item.id)
                        return (
                          <div className="audio-row" key={item.id}>
                            <div>
                              <strong>
                                {item.id}. {item.title}
                              </strong>
                              <small>{clip ? format(clip.duration) : 'Awaiting narration'}</small>
                            </div>
                            {clip && <audio controls preload="none" src={clip.audio} />}
                          </div>
                        )
                      })}
                    </section>
                  )}
                </>
              )}
              {(active || relevant || (jobs.length > 0 && section === 0)) && (
                <section className="panel jobs">
                  <div className="panel-title">
                    <div>
                      <h2>Render activity</h2>
                      <p>Progress and command output</p>
                    </div>
                  </div>
                  {(section === 0
                    ? jobs.slice(0, 6)
                    : [...new Set([active, relevant].filter((job): job is Job => !!job))]
                  ).map((job) => (
                    <div className="job" key={job.id}>
                      <div>
                        <strong>{names[job.kind]}</strong>
                        <small>{job.error ?? job.stage}</small>
                      </div>
                      <span className={'tag ' + job.state}>{job.state}</span>
                      <button
                        className="icon"
                        title="View render log"
                        aria-label="View render log"
                        onClick={() => showLogs(job.id)}
                      >
                        <Terminal size={18} />
                      </button>
                      {busy(job) && (
                        <progress value={job.progress} max={100} aria-label="Render progress">
                          {job.progress}%
                        </progress>
                      )}
                    </div>
                  ))}
                </section>
              )}
            </div>
            <aside className="panel preview">
              <div className="panel-title">
                <div className="preview-heading">
                  <MonitorPlay size={18} />
                  <h2>Preview</h2>
                </div>
                <span className="tag">9:16</span>
              </div>
              <div className="preview-stage">
                {video?.video ? (
                  <video
                    controls
                    playsInline
                    preload="metadata"
                    src={video.video}
                    key={video.video}
                  />
                ) : (
                  <div className="portrait">
                    <div className="portrait-icon">
                      <Clapperboard size={31} strokeWidth={1.4} />
                    </div>
                    <strong>No video yet</strong>
                    <small>Render a preview to watch it here.</small>
                  </div>
                )}
              </div>
              {video && (
                <div className="video-caption">
                  {names[video.kind]} ·{' '}
                  {video.scenes.length === 1
                    ? video.scenes[0].title
                    : video.scenes.length + ' scenes'}
                  {videoIsOlder && <span>Earlier script or voice</span>}
                </div>
              )}
              {section < 3 && (
                <div className="preview-detail">
                  <p>{scene ? 'SELECTED SCENE' : 'LESSON PREVIEW'}</p>
                  <strong>{scene?.title ?? 'Portrait video'}</strong>
                  {scene && <small>{scene.text}</small>}
                  <button
                    className="secondary wide"
                    onClick={() => {
                      if (section === 0 && scene) setScope(String(scene.id))
                      go(3)
                    }}
                  >
                    <Play size={16} /> Animation Studio
                  </button>
                </div>
              )}
              {(section === 3 || section === 4) && (
                <div className="preview-detail">
                  <p>VIDEO FORMAT</p>
                  <strong>{section === 3 ? '540 × 960' : '1080 × 1920'} · 30 fps</strong>
                </div>
              )}
            </aside>
          </div>
        </main>
      </div>
      {(settings || logJob) && (
        <div
          className="overlay"
          onClick={() => {
            setSettings(false)
            setLogJob(undefined)
          }}
        >
          <section
            className="panel dialog"
            role="dialog"
            aria-modal="true"
            aria-label={settings ? 'Local setup' : 'Render log'}
            onClick={(event) => event.stopPropagation()}
          >
            <div className="panel-title">
              <h2>{settings ? 'Local setup' : 'Render log'}</h2>
              <button
                className="icon"
                aria-label="Close dialog"
                onClick={() => {
                  setSettings(false)
                  setLogJob(undefined)
                }}
              >
                <X size={20} />
              </button>
            </div>
            {settings ? (
              <div className="setup">
                <p>
                  Configure local paths in <code>.env</code> and restart the backend.
                </p>
                {Object.entries(tools?.checks ?? {}).map(([name, available]) => (
                  <div className="check" key={name}>
                    <strong>{name}</strong>
                    <span className={'tag ' + (available ? 'completed' : 'failed')}>
                      {available ? 'Available' : 'Missing'}
                    </span>
                  </div>
                ))}
                <div className="paths">
                  <FolderOpen size={18} />
                  <div>
                    <b>Narration</b>
                    <p>{lesson?.source ?? 'Backend unavailable'}</p>
                    <b>Voice model</b>
                    <p>{tools?.model}</p>
                    <b>Manim project</b>
                    <p>{tools?.manim}</p>
                    <b>Output directory</b>
                    <p>{tools?.data}</p>
                  </div>
                </div>
              </div>
            ) : (
              <pre>{logs || 'Waiting for command output…'}</pre>
            )}
          </section>
        </div>
      )}
    </div>
  )
}
