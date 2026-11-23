import { useState } from 'react'
import { api, type CatalogVoice, type Voice } from './api'

type Props = { onInstall: (voices: Voice[]) => void }

export default function VoiceCatalog({ onInstall }: Props) {
  const [items, setItems] = useState<CatalogVoice[]>()
  const [selected, setSelected] = useState('')
  const [filter, setFilter] = useState('')
  const [pending, setPending] = useState(false)
  const [message, setMessage] = useState('')

  async function load() {
    setPending(true)
    setMessage('')
    try {
      setItems(await api<CatalogVoice[]>('/voices/catalog'))
    } catch (error) {
      setMessage(String(error))
    } finally {
      setPending(false)
    }
  }

  async function download() {
    setPending(true)
    setMessage('')
    try {
      const result = await api<{ voices: Voice[] }>('/voices/download', 'POST', {
        voice_id: selected,
      })
      onInstall(result.voices)
      setItems((current) =>
        current?.map((voice) => (voice.id === selected ? { ...voice, installed: true } : voice)),
      )
      setSelected('')
      setMessage('Voice installed. Select it above to use it for this lesson.')
    } catch (error) {
      setMessage(String(error))
    } finally {
      setPending(false)
    }
  }

  const choices = items?.filter((voice) =>
    (voice.label + ' ' + voice.language + ' ' + voice.quality)
      .toLowerCase()
      .includes(filter.toLowerCase()),
  )

  return (
    <div className="voice-catalog">
      {!items ? (
        <button type="button" className="secondary" onClick={load} disabled={pending}>
          {pending ? 'Loading voices' : 'Browse Hugging Face voices'}
        </button>
      ) : (
        <>
          <label>
            Filter voices
            <input
              type="search"
              value={filter}
              onChange={(event) => {
                setFilter(event.target.value)
                setSelected('')
              }}
            />
          </label>
          <label>
            Catalog voice
            <select
              value={selected}
              disabled={pending}
              onChange={(event) => setSelected(event.target.value)}
            >
              <option value="">Choose a voice</option>
              {choices?.map((voice) => (
                <option key={voice.id} value={voice.id} disabled={voice.installed}>
                  {voice.language} / {voice.label}
                  {voice.installed ? ' (installed)' : ''}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            className="secondary"
            onClick={download}
            disabled={pending || !selected}
          >
            {pending ? 'Downloading voice' : 'Download voice'}
          </button>
        </>
      )}
      {message && <p role="status">{message}</p>}
    </div>
  )
}
