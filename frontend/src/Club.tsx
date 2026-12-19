import { useEffect, useRef, useState } from 'react'
import type { Hub } from './Party'
import './club.css'
type Note = { text: string; at: number }
type Story = Note & { source: string }
export type ClubState = {
  gifts: { players: string[]; recipient: string | null; drawn: boolean }
  photos: string[]
  music: { track: number; start: number; offset: number }
  fireside: (Story & { name: string; question: string })[]
  bulletins: Note[]
  story: Story | null
}
type Props = {
  r: Hub
  busy: boolean
  act: (k: string, d?: object) => Promise<boolean>
}
const tracks = ['Lantern Waltz', 'Polar Express Bells', 'Midnight Cocoa']
const notes = [
  [60, 64, 67, 72, 71, 67, 64, 62, 57, 60, 65, 69, 67, 64, 62, 55],
  [76, 74, 72, 67, 69, 71, 72, 76, 79, 76, 74, 71, 67, 69, 71, 74],
  [62, 65, 69, 72, 74, 72, 69, 65, 58, 62, 65, 69, 67, 64, 60, 57],
]
function loop(ctx: AudioContext, i: number) {
  const beat = [0.36, 0.24, 0.5][i],
    rate = ctx.sampleRate
  const b = ctx.createBuffer(1, Math.round(16 * beat * rate), rate),
    out = b.getChannelData(0)
  notes[i].forEach((n, j) => {
    const hz = 440 * 2 ** ((n - 69) / 12)
    for (let x = 0; x < rate * 1.4; x++) {
      const t = x / rate,
        p = t * hz * Math.PI * 2
      out[(Math.round(j * beat * rate) + x) % out.length] +=
        Math.min(1, t * 70) *
        Math.exp(-5 * t) *
        (0.32 * Math.sin(p) +
          0.08 * Math.sin(2 * p) +
          0.035 * Math.sin(3 * p) +
          (j % 4 === 0 ? 0.15 * Math.sin(p / 2) : 0))
    }
  })
  return b
}
export function useMusic(r?: Hub) {
  const [ctx, set] = useState<AudioContext | null>(null),
    [volume, adjust] = useState(35)
  const [error, warn] = useState('')
  const gain = useRef<GainNode | null>(null)
  const anchor = useRef({ server: 0, at: 0 })
  const song = r?.music
  useEffect(() => {
    if (r) anchor.current = { server: r.server, at: performance.now() }
  }, [r?.server])
  useEffect(
    () => () => {
      if (ctx) void ctx.close()
    },
    [ctx],
  )
  useEffect(() => {
    if (!ctx || !song?.start || r?.closed.music) return
    const source = ctx.createBufferSource(),
      g = ctx.createGain()
    gain.current = g
    g.gain.value = volume / 100
    source.buffer = loop(ctx, song.track)
    source.loop = true
    source.connect(g).connect(ctx.destination)
    const a = anchor.current
    source.start(
      0,
      (Math.max(
        0,
        a.server + performance.now() - a.at - song.start + song.offset,
      ) /
        1000) %
        source.buffer.duration,
    )
    return () => {
      source.stop()
      g.disconnect()
      gain.current = null
    }
  }, [ctx, song?.track, song?.start, song?.offset, r?.closed.music])
  return {
    on: !!ctx,
    volume,
    error,
    toggle: async () => {
      if (ctx) {
        set(null)
        return
      }
      try {
        const audio = new AudioContext()
        await audio.resume()
        set(audio)
        warn('')
      } catch {
        warn('Audio unavailable in this browser.')
      }
    },
    change: (v: number) => {
      adjust(v)
      if (gain.current) gain.current.gain.value = v / 100
    },
  }
}
type Audio = ReturnType<typeof useMusic>
const clock = (t: number) =>
  new Date(t * 1000).toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
  })
export function History({ r }: { r: Hub }) {
  return r.bulletins.length ? (
    <details>
      <summary>Host notices · {r.bulletins.length}</summary>
      {[...r.bulletins].reverse().map((n, i) => (
        <p key={i}>
          {clock(n.at)} · {n.text}
        </p>
      ))}
    </details>
  ) : null
}
export function Stats({
  r,
  labels,
}: {
  r: Hub
  labels: Record<string, readonly [string, unknown]>
}) {
  return (
    <>
      <div className="welcome">
        <small>HOST DASHBOARD</small>
        <h2>
          {r.members.filter((m) => m.online).length} active · {r.members.length}{' '}
          joined
        </h2>
        <p>
          {r.rounds} rounds · {r.members.filter((m) => m.played).length} players
          with completed activities · {Object.keys(r.tree).length} ornaments
        </p>
        <div className="row">
          {Object.entries(labels).map(([k, [name]]) => {
            const n = r.members.filter(
              (m) => m.location === k && m.online,
            ).length
            return n ? (
              <span className="chip" key={k}>
                {name} · {n}
              </span>
            ) : null
          })}
        </div>
      </div>
      <h2>Announcements</h2>
      <p>
        Post across all channels. Sending an empty notice clears the history.
      </p>
    </>
  )
}
export function StoryPanel({ r, busy, act }: Props) {
  return (
    <div className="welcome">
      <small>Santa’s dispatch · {r.story?.source || 'room recap'}</small>
      <p aria-live="polite">
        {r.story?.text ||
          'The host can turn the room totals into a short winter story.'}
      </p>
      {r.story && <small>Captured at {clock(r.story.at)}</small>}
      {r.hostId === r.selfId && (
        <>
          <p>
            Only participant count, rounds, ornaments and top score go to Groq.
            Once per minute.
          </p>
          <button disabled={busy} onClick={() => act('story')}>
            {busy ? 'Working…' : 'Generate recap'}
          </button>
        </>
      )}
    </div>
  )
}
function Booth({ r, busy, act }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const guests = r.members.filter((m) => r.photos.includes(m.id))
  const signature = JSON.stringify(guests.map((m) => [m.id, m.avatar]))
  useEffect(() => {
    const c = canvas.current!.getContext('2d')!
    const grad = c.createLinearGradient(0, 0, 0, 800)
    grad.addColorStop(0, '#10213f')
    grad.addColorStop(1, '#197065')
    c.fillStyle = grad
    c.fillRect(0, 0, 1200, 800)
    c.fillStyle = '#fff6d9'
    for (let i = 1; i < 170; i++) {
      c.beginPath()
      c.arc((i * 193) % 1200, (i * i * 79) % 780, 1 + (i % 4), 0, 7)
      c.fill()
    }
    c.fillStyle = '#e5f8f1'
    c.beginPath()
    c.ellipse(600, 820, 960, 175, 0, 0, 7)
    c.fill()
    c.textAlign = 'center'
    c.font = 'bold 76px Georgia'
    c.fillStyle = '#ffe1a3'
    c.fillText('Snow together', 600, 118)
    c.font = '30px sans-serif'
    c.fillText('JINGLEVERSE   /   ' + new Date().toLocaleDateString(), 600, 175)
    const cols = Math.min(6, Math.ceil(Math.sqrt(guests.length * 1.6))),
      rows = Math.ceil(guests.length / cols)
    guests.forEach((m, i) => {
      const row = Math.floor(i / cols),
        count = Math.min(cols, guests.length - row * cols)
      const x = 600 + ((i % cols) - (count - 1) / 2) * 175,
        y = 435 + (row - (rows - 1) / 2) * 115
      const radius = guests.length < 3 ? 104 : guests.length <= 6 ? 76 : 54
      c.beginPath()
      c.arc(x, y, radius, 0, 7)
      c.fillStyle = ['#ffd58c', '#b1ecda', '#ffc2ae'][i % 3]
      c.fill()
      c.font = radius * 1.28 + 'px sans-serif'
      c.fillText(m.avatar, x, y + radius * 0.43)
    })
    c.fillStyle = '#16423e'
    c.font = 'bold 34px Georgia'
    c.fillText(
      guests.length ? guests.length + ' in the frame' : 'Waiting for friends',
      600,
      743,
    )
  }, [signature])
  const inside = r.photos.includes(r.selfId)
  return (
    <>
      <canvas
        className="groupPhoto"
        width="1200"
        height="800"
        ref={canvas}
        aria-label="Festive avatar group portrait"
      />
      <p>
        Only opted-in avatars appear. Anyone here can save the picture. No
        camera, names or wishes.
      </p>
      <div className="row">
        <button
          disabled={busy}
          onClick={() => act('booth', { include: !inside })}
        >
          {inside ? 'Step out' : 'Step into frame'}
        </button>
        <button
          className="hot"
          disabled={!guests.length}
          onClick={() => {
            const a = document.createElement('a')
            a.download = 'Snow-together.png'
            a.href = canvas.current!.toDataURL()
            a.click()
          }}
        >
          Save group PNG
        </button>
      </div>
    </>
  )
}
export function Club({
  r,
  busy,
  act,
  page,
  audio,
}: Props & { page: string; audio: Audio }) {
  const [show, reveal] = useState(false)
  const host = r.hostId === r.selfId,
    g = r.gifts,
    inDraw = g.players.includes(r.selfId),
    song = r.music
  const who = (id: string) => r.members.find((m) => m.id === id)?.name
  if (page === 'booth') return <Booth {...{ r, busy, act }} />
  if (page === 'music')
    return (
      <>
        <div className="jukebox">
          <div className={'disc ' + (audio.on && song.start ? 'playing' : '')}>
            ♫
          </div>
          <small>{song.start ? 'NOW PLAYING' : 'PAUSED'}</small>
          <h2>{tracks[song.track]}</h2>
          <button className="hot" onClick={audio.toggle}>
            {audio.on ? 'Mute music' : 'Listen along'}
          </button>
          <label>
            Volume{' '}
            <input
              type="range"
              min={0}
              max={100}
              value={audio.volume}
              onChange={(e) => audio.change(+e.target.value)}
            />
          </label>
          {audio.error}
        </div>
        <p>
          Host controls the playlist. Your sound follows you between channels.
          Playback syncs on room updates.
        </p>
        {tracks.map((t, i) => (
          <div className="line" key={t}>
            <b>
              0{i + 1} · {t}
            </b>
            {host ? (
              <button
                disabled={busy}
                onClick={() =>
                  act('music', {
                    op: song.track === i && song.start ? 'pause' : 'play',
                    track: i,
                  })
                }
              >
                {song.track === i && song.start ? 'Pause' : 'Play'} {t}
              </button>
            ) : song.track === i ? (
              'Selected'
            ) : (
              ''
            )}
          </div>
        ))}
      </>
    )
  if (page === 'gifts')
    return (
      <>
        <div className="welcome">
          <small>GIFT EXCHANGE · {g.players.length} signed up</small>
          <h2>
            {g.drawn ? 'The draw is sealed' : 'Who’s bringing a surprise?'}
          </h2>
          <p>
            Everyone who joins gives one gift and receives one. Three people
            minimum. If a participant leaves the room the draw is cancelled.
          </p>
          <div className="row">
            {g.players.map((id) => (
              <span className="chip" key={id}>
                {who(id)}
              </span>
            ))}
          </div>
          {!g.drawn ? (
            <div className="row">
              <button
                disabled={busy}
                onClick={() => act('gifts', { op: inDraw ? 'exit' : 'join' })}
              >
                {inDraw ? 'Withdraw' : 'Join exchange'}
              </button>
              {host && (
                <button
                  className="hot"
                  disabled={busy || g.players.length < 3}
                  onClick={() => act('gifts', { op: 'draw' })}
                >
                  Draw names
                </button>
              )}
            </div>
          ) : g.recipient ? (
            <>
              <button onClick={() => reveal(!show)}>
                {show ? 'Hide name' : 'Reveal my recipient'}
              </button>
              {show && <h2>You’re giving to {who(g.recipient)}</h2>}
            </>
          ) : (
            <p>You sat this one out.</p>
          )}
        </div>
        {host && g.drawn && (
          <button
            disabled={busy}
            onClick={() =>
              confirm('Erase all assignments and signups?') &&
              act('gifts', { op: 'reset' })
            }
          >
            Reset exchange
          </button>
        )}
      </>
    )
  return (
    <>
      <div className="welcome">
        <small>FIRESIDE · AI SANTA</small>
        <h2>What’s on your wish list?</h2>
        <p>
          Everyone here sees your question. Only the question goes to Groq.
          Leave out private details. One question per room every 10 seconds.
        </p>
        <form
          className="composer"
          onSubmit={async (e) => {
            e.preventDefault()
            const f = e.currentTarget
            const question = new FormData(f).get('question')
            if (await act('fireside', { question })) f.reset()
          }}
        >
          <input
            name="question"
            aria-label="Ask Santa"
            maxLength={200}
            placeholder="Suggest a festive game…"
            required
          />
          <button className="hot" disabled={busy}>
            {busy ? 'Thinking…' : 'Ask Santa'}
          </button>
        </form>
      </div>
      <div aria-live="polite">
        {[...r.fireside].reverse().map((x, i) => (
          <article className="letter" key={i}>
            <b>
              {x.name} · {clock(x.at)}
            </b>
            <p>{x.question}</p>
            <small>🎅 Santa · {x.source}</small>
            <p>{x.text}</p>
          </article>
        ))}
      </div>
      {host && r.fireside.length > 0 && (
        <button
          disabled={busy}
          onClick={() =>
            confirm('Clear all Santa questions?') && act('clearSanta')
          }
        >
          Clear Santa chat
        </button>
      )}
    </>
  )
}
