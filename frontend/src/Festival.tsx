import { useEffect, useState, useRef } from 'react'
import { Link } from 'react-router-dom'
import { QRCodeSVG } from 'qrcode.react'
import { Volume2, VolumeX, Sun, Moon, Share2 } from 'lucide-react'
import type { Hub } from './Party'

type Game = {
  key: string
  stage: string
  players: string[]
  round: number
  prompt: string
  target?: string
  summary: string
  submitted: boolean
  submissions: number
  vote: number | null
  votes: number
  choices: {
    label: string
    mine: boolean
    count: number | null
    author?: string
  }[]
}
export type Extras = {
  server: number
  end: number | null
  streak: number
  best: number
  runId?: string
  rounds: number
  teams: false | Record<string, string>
  social: Record<string, Game>
  reactions: { at: number; id: string; emoji: string }[]
}
type Props = {
  r: Hub
  busy: boolean
  act: (type: string, details?: object) => Promise<boolean>
}
const icons = ['🦊', '🐻', '🦌', '🐧', '🐰', '🐱', '🦉', '🐼']
const faces = ['🎄', '🔥', '😂', '👏', '❤️', '❄️']
const paint = ['#ffc96c', '#ff766e', '#88dbb3', '#88bffc', '#eee8ff']
const self = (r: Hub) => r.members.find((x) => x.id === r.selfId)!
const who = (r: Hub, id?: string) =>
  r.members.find((x) => x.id === id)?.name || 'Former player'
let audio: AudioContext | undefined
function sound(kind: string) {
  if (localStorage.getItem('jv-sound') !== 'yes' || !window.AudioContext) return
  try {
    const ctx = (audio ??= new AudioContext())
    void ctx.resume()
    const notes =
      kind === 'win'
        ? [523, 659, 784, 1047]
        : kind === 'yes'
          ? [880, 1319]
          : [147, 110]
    notes.forEach((freq, i) => {
      const o = ctx.createOscillator(),
        g = ctx.createGain(),
        t = ctx.currentTime + i * 0.12
      o.frequency.value = freq
      o.type = kind === 'no' ? 'triangle' : 'sine'
      g.gain.setValueAtTime(0.065, t)
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.48)
      o.connect(g)
      g.connect(ctx.destination)
      o.start(t)
      o.stop(t + 0.5)
    })
  } catch {
    /* Audio may be disabled in embedded browsers. */
  }
}
export function Burst() {
  return (
    <div className="burst" aria-hidden>
      {Array.from({ length: 33 }, (_, i) => (
        <i
          key={i}
          style={{
            left: ((i * 37) % 100) + '%',
            background: paint[i % 5],
            animationDelay: (i % 8) * 0.06 + 's',
          }}
        />
      ))}
    </div>
  )
}
export function Scenery() {
  const layer = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const shift = (e: PointerEvent) =>
      layer.current?.style.setProperty(
        '--drift',
        (e.clientX / innerWidth - 0.5) * 18 + 'px',
      )
    window.addEventListener('pointermove', shift)
    return () => window.removeEventListener('pointermove', shift)
  }, [])
  return (
    <div className="snowfall" ref={layer} aria-hidden>
      {Array.from({ length: 30 }, (_, i) => (
        <i
          key={i}
          style={{
            left: ((i * 37) % 100) + '%',
            animationDuration: 10 + (i % 9) + 's',
            animationDelay: -i * 0.81 + 's',
            fontSize: (i % 4) * 2 + 7,
          }}
        >
          {i % 5 ? '•' : '✦'}
        </i>
      ))}
    </div>
  )
}
export function Tools({ r, busy, act }: Props) {
  const [on, toggle] = useState(localStorage.getItem('jv-sound') === 'yes')
  const [light, setLight] = useState(
    localStorage.getItem('jv-theme') === 'light',
  )
  const [status, setStatus] = useState('')
  const dialog = useRef<HTMLDialogElement>(null)
  const href = location.origin + '/join-room#' + r.roomId.slice(2)
  useEffect(() => {
    document.documentElement.dataset.season = light ? 'light' : 'dark'
    localStorage.setItem('jv-theme', light ? 'light' : 'dark')
  }, [light])
  return (
    <>
      <div className="festTools">
        <button
          title="Invite friends"
          aria-label="Invite friends"
          onClick={() => {
            setStatus('')
            dialog.current?.showModal()
          }}
        >
          <Share2 size={16} />
        </button>
        <button
          title="Toggle sound"
          aria-label="Sound"
          aria-pressed={on}
          onClick={() => {
            localStorage.setItem('jv-sound', on ? 'no' : 'yes')
            toggle(!on)
            if (!on) sound('yes')
            else window.speechSynthesis?.cancel()
          }}
        >
          {on ? <Volume2 size={16} /> : <VolumeX size={16} />}
        </button>
        <button
          title="Change theme"
          aria-label="Light mode"
          aria-pressed={light}
          onClick={() => setLight(!light)}
        >
          {light ? <Moon size={16} /> : <Sun size={16} />}
        </button>
      </div>
      <dialog ref={dialog} className="invite">
        <button onClick={() => dialog.current?.close()}>Close</button>
        <h2>Invite friends</h2>
        <QRCodeSVG size={178} value={href} marginSize={3} />
        <strong>{r.roomId.slice(2)}</strong>
        <input
          readOnly
          value={href}
          aria-label="Room link"
          onFocus={(e) => e.target.select()}
        />
        <button
          onClick={async () => {
            try {
              await navigator.clipboard.writeText(href)
              setStatus('Copied!')
            } catch {
              setStatus('Select the link above to copy.')
            }
          }}
        >
          Copy link
        </button>
        <p role="status">{status}</p>
        <p>Only share with friends. Sign-in required.</p>
      </dialog>
      <div className="emojis" aria-label="Reactions">
        {faces.map((emoji) => (
          <button
            disabled={busy}
            key={emoji}
            onClick={() => act('react', { emoji })}
          >
            {emoji}
          </button>
        ))}
      </div>
      <div className="floaters" aria-hidden>
        {r.reactions.map((e, i) => (
          <span key={e.id} style={{ left: 25 + ((i * 27) % 55) + '%' }}>
            {e.emoji}
          </span>
        ))}
      </div>
    </>
  )
}
export function Cabin({ r, act, busy }: Props) {
  const line = r.plan
    ? (r.plan.greeting || 'Ho ho ho! A ' + r.plan.tone + ' crowd!') +
      ' ' +
      r.plan.prompt
    : 'Ho ho ho! Welcome to the cabin, ' +
      self(r).name +
      '! Try the spin circle or leave a wish on our tree.'
  const [speech, setSpeech] = useState('')
  return (
    <>
      <div className="hearth">
        <div className="fire" aria-hidden>
          <span>🔥</span>
        </div>
        <div className="avatars">
          {r.members.map((m) => (
            <div key={m.id}>
              <span>
                {m.avatar}
                <i>
                  {m.vibe === 'cozy'
                    ? '🧣'
                    : m.vibe === 'playful'
                      ? '🎉'
                      : m.vibe === 'competitive'
                        ? '👑'
                        : ''}
                </i>
              </span>
              {m.name}
            </div>
          ))}
        </div>
      </div>
      <details>
        <summary>Change avatar</summary>
        <div className="row">
          {icons.map((avatar) => (
            <button
              disabled={busy}
              key={avatar}
              aria-pressed={avatar === self(r).avatar}
              onClick={() => act('avatar', { avatar })}
            >
              {avatar}
            </button>
          ))}
        </div>
      </details>
      <div className="santa">
        <span aria-hidden>🎅</span>
        <div>
          <small>Santa · {r.plan?.source || 'welcome'}</small>
          <p>{line}</p>
          <button
            onClick={() => {
              if (localStorage.getItem('jv-sound') !== 'yes') {
                setSpeech('Turn on sound above the channels first.')
                return
              }
              if (!window.speechSynthesis) {
                setSpeech('Voice is unavailable in this browser.')
                return
              }
              window.speechSynthesis.cancel()
              const u = new SpeechSynthesisUtterance(line)
              u.rate = 0.91
              u.pitch = 0.8
              u.onerror = () =>
                setSpeech('Voice unavailable. Read the message above.')
              setSpeech('')
              speechSynthesis.speak(u)
            }}
          >
            Hear Santa
          </button>{' '}
          {speech}
        </div>
      </div>
    </>
  )
}
export function Trivia({ r, busy, act }: Props) {
  const [remaining, time] = useState(25)
  const sent = useRef('')
  const last = useRef(r.number)
  const ended = r.total > 0 && r.number === r.total
  const final = r.total > 1 && r.number === r.total - 1
  const answer = (index: number) =>
    act('trivia', { runId: r.runId, number: r.number, index })
  useEffect(() => {
    if (!r.end) return
    const start = performance.now()
    const tick = () => {
      const left = Math.max(
        0,
        Math.ceil((r.end! - r.server - performance.now() + start) / 1000),
      )
      time(left)
      const nonce = r.runId + '-' + r.number
      if (!left && !busy && sent.current !== nonce) {
        sent.current = nonce
        void answer(-1).then((ok) => {
          if (!ok) sent.current = ''
        })
      }
    }
    tick()
    const t = setInterval(tick, 250)
    return () => clearInterval(t)
  }, [r.end, r.server, busy])
  useEffect(() => {
    if (r.number > last.current)
      sound(ended ? 'win' : r.result?.correct ? 'yes' : 'no')
    last.current = r.number
  }, [r.number])
  return (
    <>
      <div className="line">
        <b>
          Personal round · {r.number}/{r.total}
        </b>
        <small>
          {self(r).score} pts · 🔥 {r.streak} in a row{' '}
          {r.streak >= 3 ? '×2' : ''}
        </small>
      </div>
      <progress max={r.total || 1} value={r.number} />
      {r.quiz ? (
        <div key={r.number} className="stack">
          <div className="line">
            <small>
              {final ? 'DOUBLE OR NOTHING · 200 BASE' : '100 BASE'} · UP TO 50
              EXTRA
            </small>
            <span
              className={'ring ' + (remaining <= 5 ? 'urgent' : '')}
              style={{
                background:
                  'conic-gradient(currentColor ' +
                  remaining * 4 +
                  '%, #7c949433 0)',
              }}
            >
              <b>{remaining}s</b>
            </span>
          </div>
          <h2>{r.quiz.prompt}</h2>
          {r.quiz.options.map((op, index) => (
            <button
              key={index}
              disabled={busy || !remaining}
              className="option"
              onClick={() => answer(index)}
            >
              <b>{'ABCD'[index]}</b>
              {op}
            </button>
          ))}
          <p>
            25 seconds per question. The clock keeps running across channels.
          </p>
        </div>
      ) : (
        <>
          {r.result && (
            <div className="notice" role="status">
              {(r.result.correct || ended) && <Burst />}
              <b>
                {r.result.correct
                  ? 'Correct!'
                  : r.result.expired
                    ? 'Time’s up'
                    : 'Not quite'}{' '}
                +{r.result.points} pts · {r.result.speed} speed bonus
              </b>
              <p>
                {r.result.answer} · {r.result.why}
              </p>
            </div>
          )}
          {ended && (
            <>
              <h2>Round complete!</h2>
              <div className="row">
                <Link to="../spin" relative="path">
                  Spin the Bottle →
                </Link>
                <Link to="../recap" relative="path">
                  View awards →
                </Link>
              </div>
            </>
          )}
          {!r.total || ended ? (
            <>
              <h2>Pick a round</h2>
              <p>
                Score 100 per answer, plus up to 50 for speed. From three in a
                row, base points double. Multi-question finales start at 200. A
                miss resets your streak.
              </p>
              <div className="row">
                {['short', 'standard', 'long'].map((duration, i) => (
                  <button
                    key={duration}
                    className="hot"
                    disabled={busy}
                    onClick={() => act('trivia', { op: 'start', duration })}
                  >
                    {duration} · {[1, 2, 4][i]}
                  </button>
                ))}
              </div>
            </>
          ) : (
            <button
              className="hot"
              disabled={busy}
              onClick={() =>
                act('trivia', { op: 'next', number: r.number, runId: r.runId })
              }
            >
              Next question
            </button>
          )}
        </>
      )}
    </>
  )
}
export function Social({ r, busy, act, game }: Props & { game: string }) {
  const a = r.social[game],
    id = r.selfId,
    inGame = a.players.includes(id),
    leader = a.players[0] === id || id === r.hostId
  const send = (op: string, details: object = {}) =>
    act(game, { op, key: a.key, ...details })
  const isTarget = a.target === id,
    done = a.stage === 'reveal'
  useEffect(() => {
    if (done) sound('win')
  }, [done])
  return (
    <>
      <small>
        Round {a.round} ·{' '}
        {inGame
          ? 'Playing'
          : a.stage === 'waiting'
            ? 'Open seats'
            : 'Spectating'}
      </small>
      {game === 'caption' && (
        <div
          className="cabinPic"
          role="img"
          aria-label="A snowman tipping over beside a warm cabin and a mystery present"
        />
      )}
      {game === 'spin' && (
        <div className="spinCircle">
          <span key={a.target || 'idle'} className={a.target ? 'spinning' : ''}>
            🍾
          </span>
          <b>{a.target ? who(r, a.target) : 'Ready?'}</b>
        </div>
      )}
      <h2>{a.prompt}</h2>
      <div className="row">
        {a.players.map((uid) => (
          <span className="chip" key={uid}>
            {who(r, uid)} {uid === a.players[0] ? '★' : ''}
          </span>
        ))}
      </div>
      {a.stage === 'waiting' ? (
        <>
          <p>
            {a.summary} At least two people. The first player or a participating
            host can start.{' '}
            {game === 'fib'
              ? 'One player writes two truths and one fib. The storyteller rotates on replay.'
              : game === 'santa'
                ? 'Pick the most popular answer for 100 points. Ties are unscored.'
                : game === 'caption'
                  ? 'Write a caption, then vote anonymously. Top captions earn 100 points.'
                  : game === 'likely'
                    ? 'Pick a friend. No wrong answers.'
                    : 'Every challenge is optional.'}
          </p>
          <div className="row">
            <button
              disabled={busy}
              onClick={() => send(inGame ? 'exit' : 'join')}
            >
              {inGame ? 'Leave circle' : 'Join round'}
            </button>
            {leader && inGame && (
              <button
                className="hot"
                disabled={busy || a.players.length < 2}
                onClick={() => send('start')}
              >
                {game === 'spin' ? 'Spin bottle' : 'Start round'}
              </button>
            )}
          </div>
        </>
      ) : done ? (
        <>
          <Burst />
          <div className="notice">{a.summary}</div>
          {a.choices.map((c, i) => (
            <div key={i} className="line">
              <span>
                {c.label} {c.author && '· ' + c.author}
              </span>
              <b>{c.count} votes</b>
            </div>
          ))}
          <div className="row">
            <button disabled={busy} onClick={() => send('reset')}>
              New round
            </button>
            {game === 'spin' && (
              <Link to="../tree" relative="path">
                Hang an ornament →
              </Link>
            )}
          </div>
        </>
      ) : a.stage === 'challenge' ? (
        isTarget ? (
          <div className="row">
            <button disabled={busy} onClick={() => send('done')}>
              Done!
            </button>
            <button disabled={busy} onClick={() => send('pass')}>
              Pass
            </button>
          </div>
        ) : (
          <p>{who(r, a.target)} can complete or pass.</p>
        )
      ) : a.stage === 'write' ? (
        inGame && !a.submitted && (game === 'caption' || isTarget) ? (
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault()
              void send(
                'write',
                Object.fromEntries(new FormData(e.currentTarget)),
              )
            }}
          >
            {(game === 'caption'
              ? ['caption']
              : ['first', 'second', 'fib']
            ).map((key) => (
              <label key={key}>
                {key === 'caption'
                  ? 'Your caption'
                  : key === 'fib'
                    ? 'Your fib'
                    : key + ' true holiday fact'}
                <input required maxLength={100} name={key} />
              </label>
            ))}
            <button disabled={busy} className="hot">
              Submit
            </button>
          </form>
        ) : (
          <p>
            {game === 'caption'
              ? a.submissions + ' / ' + a.players.length + ' captions submitted'
              : 'Waiting for ' + who(r, a.target) + ' to write the clues.'}
          </p>
        )
      ) : (
        <>
          <p>
            {a.target && who(r, a.target) + ' wrote these clues. '}
            {a.votes} votes cast.{' '}
            {a.vote !== null
              ? 'Vote saved.'
              : 'Everyone eligible gets one vote.'}
          </p>
          {a.choices.map((c, index) => (
            <button
              key={index}
              className="option"
              aria-pressed={a.vote === index}
              disabled={
                !inGame || busy || a.vote !== null || c.mine || isTarget
              }
              onClick={() => send('vote', { index })}
            >
              {c.label}
              {c.mine ? ' · yours' : ''}
            </button>
          ))}
        </>
      )}
      {leader && !done && a.stage !== 'waiting' && (
        <button
          disabled={busy}
          onClick={() =>
            confirm('Cancel this round for the group?') && send('reset')
          }
        >
          Cancel round
        </button>
      )}
    </>
  )
}
export function Teams({ r }: Pick<Props, 'r'>) {
  const teams = r.teams
  return teams ? (
    <div className="row">
      {['Elves', 'Reindeer'].map((t) => {
        const players = r.members.filter((m) => teams[m.id] === t)
        return (
          <div key={t} className="notice">
            <b>
              {t} · {players.reduce((sum, m) => sum + m.score, 0)} pts
            </b>
            <p>{players.map((m) => m.name).join(', ')}</p>
          </div>
        )
      })}
    </div>
  ) : null
}
function postcard(r: Hub, personal: boolean) {
  const canvas = document.createElement('canvas'),
    ctx = canvas.getContext('2d')!
  const ranked = [...r.members].sort((a, b) => b.score - a.score)
  const rows = Math.ceil(ranked.length / 2)
  const wishes = personal ? Object.values(r.tree).filter((o) => o.share) : []
  canvas.width = 1200
  canvas.height = 810 + rows * 54 + wishes.length * 74
  const sky = ctx.createLinearGradient(0, 0, 0, canvas.height)
  sky.addColorStop(0, '#092329')
  sky.addColorStop(1, '#185649')
  ctx.fillStyle = sky
  ctx.fillRect(0, 0, canvas.width, canvas.height)
  function dot(x: number, y: number, radius: number, color: string) {
    ctx.fillStyle = color
    ctx.beginPath()
    ctx.arc(x, y, radius, 0, Math.PI * 2)
    ctx.fill()
  }
  for (let i = 0; i < 140; i++)
    dot((i * 137) % 1200, (i * 199) % canvas.height, 1 + (i % 3), '#ffffff52')
  function label(
    t: string,
    x: number,
    y: number,
    size: number,
    limit = 1050,
    color = '#fff6de',
  ) {
    ctx.fillStyle = color
    ctx.textAlign = 'center'
    ctx.font = 'bold ' + size + 'px Georgia,serif'
    ctx.fillText(t, x, y, limit)
  }
  label(
    'J I N G L E V E R S E    •    ' + new Date().toLocaleDateString(),
    600,
    74,
    26,
    1050,
    '#fed892',
  )
  label('Christmas together', 600, 165, 75)
  for (let j = 0; j < 3; j++) {
    const w = 115 + 50 * j,
      y = 240 + 85 * j
    ctx.beginPath()
    ctx.moveTo(600, y)
    ctx.lineTo(600 - w, y + 170)
    ctx.lineTo(600 + w, y + 170)
    ctx.closePath()
    ctx.fillStyle = ['#51a189', '#338169', '#24634d'][j]
    ctx.fill()
  }
  label('★', 600, 270, 66, 90, '#ffd47e')
  Object.values(r.tree).forEach((o, i) =>
    dot(
      600 + ((i % 6) - 2.5) * (22 + 11 * Math.floor(i / 6)),
      338 + Math.floor(i / 6) * 64 + 10 * (i % 2),
      14,
      paint[o.color],
    ),
  )
  label(
    r.rounds +
      ' rounds   •   ' +
      ranked.length +
      ' friends   •   ' +
      ranked[0].score +
      ' top score',
    600,
    660,
    37,
  )
  ranked.forEach((m, i) =>
    label(
      (personal && m.shareName ? m.name : 'Player ' + (i + 1)) +
        '   ·   ' +
        m.score,
      330 + 540 * (i % 2),
      730 + Math.floor(i / 2) * 54,
      29,
      500,
    ),
  )
  wishes.forEach((o, i) => label(o.text, 600, 750 + rows * 54 + i * 74, 29))
  const a = document.createElement('a')
  a.href = canvas.toDataURL('image/png')
  a.download = 'JingleVerse-postcard.png'
  a.click()
}
export function Recap({ r, busy, act }: Props) {
  const [personal, setPersonal] = useState(false)
  const played = r.members.filter((m) => m.played)
  const quick = played
    .filter((m) => m.quick !== null)
    .sort((a, b) => a.quick! - b.quick!)[0]
  const fav = Object.entries(r.tree)
    .filter(([, o]) => o.hearts > 0)
    .sort((a, b) => b[1].hearts - a[1].hearts)[0]
  const scores = played.map((x) => x.score),
    highest = Math.max(0, ...scores)
  const awards = [
    ['⚡ Quickest Elf', quick?.name],
    ['🎁 Santa’s Favorite', fav?.[1].name],
    [
      '🔥 Streak Star',
      [...played].filter((m) => m.best > 0).sort((a, b) => b.best - a.best)[0]
        ?.name,
    ],
    [
      '💚 Grinch of the Night · here for the fun',
      played.length > 1 && Math.min(...scores) < highest
        ? [...played].sort((a, b) => a.score - b.score)[0].name
        : null,
    ],
  ]
  return (
    <>
      <div className="welcome">
        <small>Live room recap</small>
        <h2>
          {r.rounds} rounds · {highest} top score
        </h2>
        <p>
          {r.members.length} friends · {Object.keys(r.tree).length} ornaments
        </p>
      </div>
      <Teams r={r} />
      <h2>Cabin awards</h2>
      {awards.map(([title, name]) => (
        <div className="line" key={title}>
          {title}
          <b>{name || 'Still open'}</b>
        </div>
      ))}
      <h2>Take the party home</h2>
      <label>
        <input
          type="checkbox"
          disabled={busy}
          checked={self(r).shareName}
          onChange={() => act('consent', { shareName: !self(r).shareName })}
        />{' '}
        Allow my name on shared postcards
      </label>
      <label>
        <input
          type="checkbox"
          checked={personal}
          onChange={(e) => setPersonal(e.target.checked)}
        />{' '}
        Include only names and wishes approved by their authors
      </label>
      <button className="hot" onClick={() => postcard(r, personal)}>
        Download PNG postcard
      </button>
      <p>
        By default, the card has the date, tree and anonymous scores. Choose
        wish sharing on the tree page.
      </p>
      <h2>Ornament gallery</h2>
      <div className="gallery">
        {Object.entries(r.tree)
          .filter(([, o]) => o.share)
          .map(([id, o]) => (
            <div key={id} style={{ borderColor: paint[o.color] }}>
              {o.text}
            </div>
          ))}
      </div>
    </>
  )
}
