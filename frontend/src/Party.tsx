import {
  Scenery,
  Cabin,
  Social,
  Teams,
  Tools,
  Recap,
  Trivia,
  type Extras,
} from './Festival'
import {
  Camera,
  CircleHelp,
  Users,
  CandyCane,
  Gift,
  BookHeart,
} from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import {
  TreePine,
  Copy,
  Hash,
  Crown,
  Brain,
  Grid3X3,
  BarChart3,
  Trophy,
  Settings2,
  Lock,
  Snowflake,
  LogOut,
  ArrowRight,
  Send,
  Sparkles,
} from 'lucide-react'
import { auth, api, demo, identity, Expired } from './session'
import './party.css'
import './hub.css'
import './festival.css'
import { useRef } from 'react'

const message = (e: unknown) =>
  e instanceof Error ? e.message : 'Please try again.'

function Login({ done }: { done: () => void }) {
  const [mode, setMode] = useState('Sign in')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [repeat, setRepeat] = useState('')
  const [code, setCode] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const username = email.trim()
    setBusy(true)
    setNotice('')
    try {
      if (demo) {
        sessionStorage.setItem(
          'demoUser',
          String(new FormData(e.currentTarget).get('player')),
        )
        done()
        return
      }
      if (mode === 'Register') {
        if (repeat !== password) throw Error('Passwords do not match.')
        await auth.signUp({
          username,
          password,
          options: { userAttributes: { email: username } },
        })
        setMode('Verify email')
        setNotice('Check your inbox for the confirmation code.')
        return
      }
      if (mode === 'Verify email') {
        await auth.confirmSignUp({ username, confirmationCode: code.trim() })
        setMode('Sign in')
        setNotice('Email verified. Sign in to play.')
        return
      }
      const result = await auth.signIn({ username, password })
      if (result.isSignedIn) done()
      else if (result.nextStep.signInStep === 'CONFIRM_SIGN_UP')
        setMode('Verify email')
      else setNotice('Additional authentication required. Contact the host.')
    } catch (err) {
      if (err instanceof Error && err.name === 'UserNotConfirmedException')
        setMode('Verify email')
      setNotice(message(err))
    } finally {
      setBusy(false)
    }
  }
  return (
    <form onSubmit={submit}>
      <h1>{demo ? 'Local player' : mode}</h1>
      {!demo && (
        <p>
          {mode === 'Sign in'
            ? 'Sign in to host a party or join your friends.'
            : mode === 'Register'
              ? 'Use an email where you can receive your confirmation code.'
              : 'Enter the code from your email, then sign in.'}
        </p>
      )}
      {demo ? (
        <label>
          Demo identity
          <select name="player">
            {[1, 2, 3, 4, 5, 6].map((n) => (
              <option key={n}>user-00{n}</option>
            ))}
          </select>
        </label>
      ) : (
        <>
          <label>
            Email
            <input
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </label>
          {mode === 'Verify email' ? (
            <>
              <label>
                Confirmation code
                <input
                  required
                  autoComplete="one-time-code"
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                />
              </label>
              <button
                type="button"
                disabled={busy || !email}
                onClick={() =>
                  auth
                    .resendSignUpCode({ username: email.trim() })
                    .then(() => setNotice('Code sent.'))
                    .catch((e) => setNotice(message(e)))
                }
              >
                Resend code
              </button>
            </>
          ) : (
            <label>
              Password
              <input
                type="password"
                required
                autoComplete={
                  mode === 'Register' ? 'new-password' : 'current-password'
                }
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
              {mode === 'Register' && (
                <small>
                  At least 12 characters with uppercase, lowercase, number and
                  symbol.
                </small>
              )}
            </label>
          )}
        </>
      )}
      {!demo && mode === 'Register' && (
        <label>
          Confirm password
          <input
            type="password"
            required
            autoComplete="new-password"
            value={repeat}
            onChange={(e) => setRepeat(e.target.value)}
          />
        </label>
      )}
      {notice && <p role="alert">{notice}</p>}
      <button className="gold" disabled={busy}>
        {busy ? 'Please wait…' : demo ? 'Continue' : mode}
      </button>
      {!demo && (
        <div className="choices">
          {['Sign in', 'Register', 'Verify email']
            .filter((x) => x !== mode)
            .map((x) => (
              <button
                key={x}
                type="button"
                disabled={busy}
                onClick={() => {
                  setRepeat('')
                  setMode(x)
                  setNotice('')
                }}
              >
                {x}
              </button>
            ))}
        </div>
      )}
    </form>
  )
}

import {
  Club,
  type ClubState,
  Stats,
  History,
  useMusic,
  StoryPanel,
} from './Club'
import { Music, MessagesSquare, Image as Frame } from 'lucide-react'
const pages = {
  lounge: ['Lounge', Hash],
  fireside: ['Ask Santa', MessagesSquare],
  gifts: ['Secret Santa', Gift],
  music: ['Music lounge', Music],
  booth: ['Photo booth', Frame],
  trivia: ['Trivia', Brain],
  spin: ['Spin the Bottle', CandyCane],
  santa: ['Santa’s List', Gift],
  fib: ['Two Truths & a Fib', CircleHelp],
  caption: ['Caption the Cabin', Camera],
  likely: ['Most Likely To', Users],
  recap: ['Recap & awards', BookHeart],
  board: ['Tic-tac-toe', Grid3X3],
  poll: ['Party poll', BarChart3],
  tree: ['Shared tree', TreePine],
  scores: ['Leaderboard', Trophy],
  manage: ['Host controls', Settings2],
} as const
type Page = keyof typeof pages
const games: Page[] = [
  'gifts',
  'music',
  'booth',
  'fireside',
  'trivia',
  'spin',
  'santa',
  'fib',
  'caption',
  'likely',
  'board',
  'poll',
  'tree',
]
const colors = ['#ffc96c', '#ff766e', '#88dbb3', '#88bffc', '#eee8ff']
export type Hub = ClubState &
  Extras & {
    roomId: string
    version: number
    name: string
    hostId: string
    selfId: string
    locked: boolean
    closed: Partial<Record<Page, boolean>>
    announcement: string
    members: {
      id: string
      name: string
      shareName: boolean
      avatar: string
      online: boolean
      quick: number | null
      played: number
      best: number
      location: Page
      score: number
      vibe: string
    }[]
    messages: { name: string; at: number; text: string; id: string }[]
    quiz: null | { prompt: string; options: string[] }
    total: number
    number: number
    result: null | {
      points: number
      expired: boolean
      speed: number
      correct: boolean
      answer: string
      why: string
    }
    tree: Record<
      string,
      {
        name: string
        color: number
        text: string
        share: boolean
        hearts: number
        liked: boolean
      }
    >
    board: { cells: string[]; players: string[]; turn: number; outcome: string }
    plan: null | {
      greeting?: string
      source: string
      prompt: string
      tone: string
    }
    votes: number[]
    myVote: number | null
  }
const roomPath = (code: string) => '/room/' + code
const codePattern = /^[A-HJ-NP-Z2-9]{8}$/
export default function Party() {
  const loc = useLocation(),
    nav = useNavigate()
  const [, route, code = '', channel = 'lounge'] = loc.pathname.split('/')
  const [ready, setReady] = useState<boolean>(),
    [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    identity()
      .then((v) => setReady(!!v))
      .catch(() => setReady(false))
  }, [])
  function expire() {
    setReady(false)
    setError('Sign in again to continue.')
  }
  async function logout() {
    try {
      if (!demo) await auth.signOut()
    } catch (e) {
      setError(message(e))
      return
    }
    sessionStorage.removeItem('demoUser')
    sessionStorage.removeItem('lastRoom')
    setReady(false)
    nav('/', { replace: true })
  }
  const join = route === 'join-room'
  async function enter(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const d = new FormData(e.currentTarget),
      displayName = String(d.get('displayName')).trim()
    const input = String(d.get('code')).toUpperCase().replace(/[\s-]/g, '')
    if (join && !codePattern.test(input)) {
      setError('Enter the eight characters from the room code.')
      return
    }
    setBusy(true)
    setError('')
    try {
      const { room } = await api<Hub>(
        join ? '/rooms/H-' + input + '/join' : '/rooms',
        join
          ? { displayName }
          : { displayName, name: String(d.get('name')).trim(), mode: 'hub' },
      )
      sessionStorage.setItem('lastRoom', room.roomId.slice(2))
      nav(roomPath(room.roomId.slice(2)) + '/lounge', { replace: true })
    } catch (e) {
      if (e instanceof Expired) expire()
      else
        setError(
          message(e) === 'RATE_LIMITED'
            ? 'Please wait before requesting another message.'
            : message(e),
        )
    } finally {
      setBusy(false)
    }
  }
  const last = sessionStorage.getItem('lastRoom')
  if (ready && route === 'room' && codePattern.test(code))
    return (
      <Workspace
        key={code}
        code={code}
        page={Object.hasOwn(pages, channel) ? (channel as Page) : 'lounge'}
        expire={expire}
        logout={logout}
      />
    )
  return (
    <main className="jv">
      <header>
        <Link to="/">
          <TreePine />
          JingleVerse
        </Link>
        {ready && <button onClick={logout}>Sign out</button>}
      </header>
      <section>
        <div className="crest">
          <Snowflake /> {demo ? 'Local demo' : 'Private rooms'}
        </div>
        {error && <p role="alert">{error}</p>}
        {ready === undefined ? (
          'Connecting…'
        ) : !ready ? (
          <Login
            done={() => {
              setError('')
              setReady(true)
            }}
          />
        ) : (
          <form onSubmit={enter} key={route}>
            <h1>{join ? 'Join a room' : 'Create a room'}</h1>
            <p>
              {join
                ? 'Get the room code from your host.'
                : 'One code for everyone. Friends can come and go while you play.'}
            </p>
            <label>
              Your name
              <input name="displayName" maxLength={24} required />
            </label>
            {join ? (
              <label>
                Room code
                <input
                  name="code"
                  defaultValue={loc.hash.slice(1)}
                  placeholder="ABCD 2345"
                  autoCapitalize="characters"
                  autoComplete="off"
                  maxLength={12}
                  required
                />
              </label>
            ) : (
              <label>
                Room name
                <input
                  name="name"
                  maxLength={48}
                  placeholder="The North Pole"
                  required
                />
              </label>
            )}
            <button className="gold" disabled={busy}>
              {busy ? 'Connecting…' : join ? 'Join room' : 'Create room'}
              <ArrowRight size={17} />
            </button>
            <Link
              onClick={() => setError('')}
              to={join ? '/create-room' : '/join-room'}
            >
              {join ? 'Create a room' : 'Join with a code'}
            </Link>
            {last && (
              <p>
                <Link to={roomPath(last) + '/lounge'}>Return to {last}</Link>
              </p>
            )}
          </form>
        )}
      </section>
    </main>
  )
}

function Workspace({
  code,
  page,
  expire,
  logout,
}: {
  code: string
  page: Page
  expire: () => void
  logout: () => void
}) {
  const nav = useNavigate(),
    base = '/rooms/H-' + code,
    path = roomPath(code) + '/'
  const [r, set] = useState<Hub>(),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(''),
    [offline, setOffline] = useState(''),
    [copied, copy] = useState(false)
  const last = useRef<HTMLDivElement>(null)
  const audio = useMusic(r)
  const host = !!r && r.hostId === r.selfId
  const current = page === 'manage' && !host ? 'lounge' : page
  const me = r?.members.find((x) => x.id === r.selfId)
  const [seen, markRead] = useState(
    Number(sessionStorage.getItem('chat-' + code) || 0),
  )
  useEffect(() => {
    if (current === 'lounge' && r) {
      markRead(r.messages.length ? r.messages.at(-1)!.at : 0)
      sessionStorage.setItem('chat-' + code, String(r.messages.at(-1)?.at || 0))
    }
  }, [r?.messages.at(-1)?.at, current])
  useEffect(() => {
    let live = true
    const beat = () => {
      if (!document.hidden)
        api<Hub>(base + '/actions', { type: 'heartbeat' })
          .then((x) => {
            if (live) update(x.room)
          })
          .catch(() => {})
    }
    beat()
    const interval = setInterval(beat, 22000)
    document.addEventListener('visibilitychange', beat)
    return () => {
      live = false
      clearInterval(interval)
      document.removeEventListener('visibilitychange', beat)
    }
  }, [base])
  function update(next: Hub) {
    set((old) => (!old || old.version < next.version ? next : old))
  }
  function fail(e: unknown) {
    if (e instanceof Expired) {
      expire()
      return
    }
    if (message(e) === 'Room not found.') {
      sessionStorage.removeItem('lastRoom')
      set(undefined)
    }
    setOffline(message(e))
  }
  useEffect(() => {
    let active = true,
      timer = 0
    async function read() {
      try {
        const response = await api<Hub>(base)
        if (active) {
          update(response.room)
          setOffline('')
        }
      } catch (e) {
        if (active) fail(e)
      }
      if (active)
        timer = window.setTimeout(
          read,
          document.hidden ? 10000 : 3000 + Math.random() * 800,
        )
    }
    void read()
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [base])
  useEffect(() => {
    if (!me || me.location === current) return
    let active = true
    const timer = setTimeout(() => {
      api<Hub>(base + '/actions', { type: 'move', location: current })
        .then((x) => {
          if (active) update(x.room)
        })
        .catch((e) => {
          if (active) fail(e)
        })
    }, 100)
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [current, me?.location, base])
  useEffect(() => {
    if (last.current) last.current.scrollTop = last.current.scrollHeight
  }, [current, r?.messages.at(-1)?.text, r?.messages.length])
  async function act(type: string, details: object = {}) {
    if (busy) return false
    setBusy(true)
    setError('')
    try {
      const res = await api<Hub>(base + '/actions', { type, ...details })
      if (type === 'leave') {
        sessionStorage.removeItem('lastRoom')
        nav('/', { replace: true })
      } else update(res.room)
      return true
    } catch (e) {
      if (e instanceof Expired) expire()
      else
        setError(
          message(e) === 'RATE_LIMITED'
            ? 'Please wait before requesting another message.'
            : message(e),
        )
      return false
    } finally {
      setBusy(false)
    }
  }
  if (!r || !me)
    return (
      <main className="jv">
        <section>
          <p role="status">{offline || 'Opening your room…'}</p>
          <Link to="/join-room">Join another room</Link>
        </section>
      </main>
    )
  const [title, Icon] = pages[current]
  const b = r.board,
    seat = b.cells.filter(Boolean).length % 2,
    mark = 'XO'[seat]
  const name = (id: string) => r.members.find((m) => m.id === id)?.name
  const canPlay =
    !b.outcome &&
    (b.players[seat] === r.selfId ||
      (!b.players[seat] && !b.players.includes(r.selfId)))
  const entries = Object.entries(r.tree)
  const choices = ['Hot cocoa', 'Spiced apple cider', 'Peppermint tea']
  const votes = r.votes.reduce((a, b) => a + b, 0)
  return (
    <main className="hub">
      <Scenery />
      <aside className="rail">
        <Link className="logo" to="/">
          <TreePine /> JingleVerse
        </Link>
        <div className="room-name">
          <small>Private room</small>
          <h2>{r.name}</h2>
          <button
            className="code"
            aria-label="Copy code"
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(code)
                copy(true)
                setTimeout(() => copy(false), 1800)
              } catch {
                setError('Select and copy the room code manually.')
              }
            }}
          >
            <strong>{code}</strong>
            {copied ? 'Copied' : <Copy size={15} />}
          </button>
        </div>
        <Tools r={r} act={act} busy={busy} />
        <nav aria-label="Room channels">
          {(Object.keys(pages) as Page[])
            .filter((k) => host || k !== 'manage')
            .map((k) => {
              const [label, Glyph] = pages[k]
              return (
                <Link
                  to={path + k}
                  key={k}
                  onClick={() => setError('')}
                  aria-current={k === current ? 'page' : undefined}
                >
                  <Glyph size={18} />
                  {label}
                  {k === 'lounge' &&
                    current !== 'lounge' &&
                    r.messages.some((m) => m.at > seen) && (
                      <b className="fresh">New</b>
                    )}
                  {r.closed[k] ? (
                    <Lock size={14} />
                  ) : (
                    <span>
                      {r.members.filter((m) => m.online && m.location === k)
                        .length || ''}
                    </span>
                  )}
                </Link>
              )
            })}
        </nav>
        <div className="account">
          <b>
            {me.name} · {host ? 'Host' : 'Guest'}
          </b>
          <div>
            {!host && (
              <button disabled={busy} onClick={() => act('leave')}>
                Leave room
              </button>
            )}
            <button onClick={logout}>
              <LogOut size={14} /> Sign out
            </button>
          </div>
        </div>
      </aside>
      <section className="channel" key={current}>
        <div className="lights" aria-hidden />
        <span className="sleigh" aria-hidden>
          🛷
        </span>
        <header>
          <Icon />
          <h1>{title}</h1>
          <small>{offline ? 'Reconnecting' : '● Synced'}</small>
        </header>
        {(error || offline) && <p role="alert">{error || offline}</p>}
        {r.announcement && (
          <div className="notice">
            <Crown size={16} /> {r.announcement}
          </div>
        )}
        <History r={r} />
        {r.closed[current] ? (
          <p>The host paused this activity. You can use the other channels.</p>
        ) : ['gifts', 'fireside', 'music', 'booth'].includes(current) ? (
          <Club r={r} act={act} busy={busy} page={current} audio={audio} />
        ) : current === 'lounge' ? (
          <>
            <div className="welcome">
              <small>Welcome to {r.name}</small>
              <h2>Make yourself at home.</h2>
              <p>Pick a channel anytime. What’s your vibe?</p>
              <div className="row">
                {['cozy', 'playful', 'competitive'].map((v) => (
                  <button
                    key={v}
                    disabled={busy}
                    aria-pressed={me.vibe === v}
                    onClick={() => act('vibe', { vibe: v })}
                  >
                    {v}
                  </button>
                ))}
              </div>
            </div>
            <Cabin r={r} busy={busy} act={act} />
            <div className="history" ref={last} role="log">
              {!r.messages.length && (
                <p>Start the conversation with your friends.</p>
              )}
              {r.messages.map((m, i) => (
                <div key={i}>
                  <b>{m.name}</b>{' '}
                  <small>
                    {new Date(m.at * 1000).toLocaleTimeString([], {
                      hour: '2-digit',
                      minute: '2-digit',
                    })}
                  </small>
                  <p>{m.text}</p>
                </div>
              ))}
            </div>
            <form
              className="composer"
              onSubmit={async (e) => {
                e.preventDefault()
                const f = e.currentTarget
                const text = String(new FormData(f).get('text')).trim()
                if (text && (await act('chat', { text }))) f.reset()
              }}
            >
              <input
                name="text"
                aria-label="Message"
                maxLength={300}
                required
                placeholder="Message the lounge…"
                disabled={busy}
              />
              <button className="hot" aria-label="Send" disabled={busy}>
                <Send size={17} />
              </button>
            </form>
          </>
        ) : current === 'trivia' ? (
          <Trivia r={r} busy={busy} act={act} />
        ) : current === 'recap' ? (
          <>
            <StoryPanel r={r} busy={busy} act={act} />
            <Recap r={r} busy={busy} act={act} />
          </>
        ) : r.social[current] ? (
          <Social r={r} busy={busy} act={act} game={current} />
        ) : current === 'board' ? (
          <>
            <h2>
              {b.outcome
                ? b.outcome === 'draw'
                  ? 'A draw!'
                  : name(b.players['XO'.indexOf(b.outcome)]) + ' wins!'
                : canPlay
                  ? 'Your turn · ' + mark
                  : 'Waiting for ' +
                    (name(b.players[seat]) || 'a second player')}
            </h2>
            <p>
              X · {name(b.players[0]) || 'Open seat'}　 O ·{' '}
              {name(b.players[1]) || 'Open seat'}
            </p>
            <div className="board">
              {b.cells.map((x, index) => (
                <button
                  key={index}
                  aria-label={'Square ' + (index + 1) + (x ? ' ' + x : '')}
                  disabled={busy || !!x || !canPlay}
                  onClick={() => act('board', { turn: b.turn, index })}
                >
                  {x}
                </button>
              ))}
            </div>
            {b.outcome && b.players.includes(r.selfId) && (
              <button
                className="hot"
                disabled={busy}
                onClick={() => act('board', { turn: b.turn, restart: true })}
              >
                Play again
              </button>
            )}
            <p>
              Two players share the board. Everyone else can watch. Your host
              can reset a stalled match.
            </p>
          </>
        ) : current === 'poll' ? (
          <>
            <h2>What’s in your winter mug?</h2>
            {choices.map((choice, index) => (
              <button
                key={choice}
                className="option"
                aria-pressed={r.myVote === index}
                disabled={busy}
                onClick={() => act('poll', { index })}
              >
                {choice}
                <b>
                  {r.votes[index]} {r.votes[index] === 1 ? 'vote' : 'votes'}
                </b>
              </button>
            ))}
            <p>
              {votes} {votes === 1 ? 'vote' : 'votes'} · Switch your vote
              anytime.
            </p>
          </>
        ) : current === 'tree' ? (
          <>
            <div className="pine">
              <TreePine size={228} fill="#1e6654" />
              {entries.map(([id, o], i) => (
                <i
                  key={id}
                  style={{
                    background: colors[o.color],
                    left: 106 + ((i % 6) - 2.5) * (10 + 4 * Math.floor(i / 6)),
                    top: 68 + Math.floor(i / 6) * 31 + (i % 2) * 6,
                  }}
                />
              ))}
            </div>
            <form
              className="composer"
              onSubmit={(e) => {
                e.preventDefault()
                const f = new FormData(e.currentTarget)
                void act('tree', {
                  share: f.has('share'),
                  text: f.get('text'),
                  index: Number(f.get('index')),
                })
              }}
            >
              <select
                name="index"
                aria-label="Ornament color"
                defaultValue={r.tree[r.selfId]?.color}
              >
                {['Gold', 'Red', 'Green', 'Blue', 'Silver'].map((c, i) => (
                  <option key={c} value={i}>
                    {c}
                  </option>
                ))}
              </select>
              <input
                name="text"
                aria-label="Wish"
                defaultValue={r.tree[r.selfId]?.text}
                required
                maxLength={90}
                placeholder="Leave a wish"
              />
              <small>Everyone in this room can read your wish.</small>
              <label className="consent">
                <input
                  name="share"
                  type="checkbox"
                  defaultChecked={r.tree[r.selfId]?.share}
                />{' '}
                Allow this wish in the gallery and on postcards
              </label>
              <button disabled={busy} className="hot">
                Hang wish
              </button>
            </form>
            {entries.map(([id, o]) => (
              <p key={id}>
                <b style={{ color: colors[o.color] }}>{o.name}</b> · {o.text}{' '}
                <button
                  aria-label={'Like ' + o.name}
                  disabled={busy || id === r.selfId}
                  aria-pressed={o.liked}
                  onClick={() => act('like', { id })}
                >
                  ♥ {o.hearts}
                </button>
              </p>
            ))}
          </>
        ) : current === 'scores' ? (
          <>
            <h2>Party standings</h2>
            <Teams r={r} />
            {[...r.members]
              .sort((a, b) => b.score - a.score)
              .map((m, i) => (
                <div className="line" key={m.id}>
                  <b>
                    {i + 1}. {m.name}
                  </b>
                  <span>{m.score} pts</span>
                </div>
              ))}
          </>
        ) : (
          host && (
            <>
              <Stats r={r} labels={pages} />
              <form
                className="composer"
                onSubmit={(e) => {
                  e.preventDefault()
                  void act('announce', {
                    text: new FormData(e.currentTarget).get('text'),
                  })
                }}
              >
                <input
                  name="text"
                  aria-label="Announcement"
                  defaultValue={r.announcement}
                  placeholder="Announce to all channels"
                  maxLength={180}
                />
                <button disabled={busy} className="hot">
                  Publish
                </button>
              </form>
              <div className="row">
                <button
                  disabled={busy}
                  onClick={() => act('lock', { locked: !r.locked })}
                >
                  {r.locked ? 'Unlock room' : 'Lock room'}
                </button>
                <button disabled={busy} onClick={() => act('suggest')}>
                  Suggest icebreaker
                </button>
                <button
                  disabled={busy}
                  onClick={() =>
                    confirm('Reset the current board?') && act('reset')
                  }
                >
                  Reset board
                </button>
                <button
                  disabled={busy}
                  onClick={() =>
                    confirm('Clear all lounge messages?') && act('clear')
                  }
                >
                  Clear chat
                </button>
              </div>
              <button
                disabled={
                  busy ||
                  (!r.teams && (r.members.length < 4 || r.members.length > 6))
                }
                onClick={() => act('teams')}
              >
                {r.teams ? 'End teams' : 'Split into teams · 4–6 members'}
              </button>
              <Teams r={r} />
              <p>
                Team totals use individual scores. Membership changes end team
                mode.
              </p>
              <h2>Channels</h2>
              {games.map((k) => (
                <div className="line" key={k}>
                  {pages[k][0]}
                  <button
                    disabled={busy}
                    onClick={() =>
                      act('toggle', { game: k, closed: !r.closed[k] })
                    }
                  >
                    {r.closed[k] ? 'Resume' : 'Pause'} {pages[k][0]}
                  </button>
                </div>
              ))}
              <h2>Members</h2>
              {r.members
                .filter((m) => m.id !== r.selfId)
                .map((m) => (
                  <div className="line" key={m.id}>
                    {m.name}
                    <div className="row">
                      {['transfer', 'kick'].map((type) => (
                        <button
                          key={type}
                          disabled={busy}
                          onClick={() =>
                            confirm(
                              type === 'kick'
                                ? 'Block ' + m.name + ' for this room?'
                                : 'Make ' + m.name + ' the host?',
                            ) && act(type, { id: m.id })
                          }
                        >
                          {type === 'kick' ? 'Remove' : 'Make host'}
                        </button>
                      ))}
                    </div>
                  </div>
                ))}
            </>
          )
        )}
      </section>
      <aside className="members">
        <small>Members · {r.members.length}/24</small>
        {r.members.map((m, i) => (
          <div className="member" key={m.id}>
            <span style={{ background: colors[i % 5] }}>{m.avatar}</span>
            <div>
              <b>
                {m.name} {m.id === r.hostId && <Crown size={14} />}
              </b>
              <small>
                {m.online ? pages[m.location][0] : 'Away'}{' '}
                {m.vibe && ' · ' + m.vibe}
              </small>
            </div>
          </div>
        ))}
        <p>Active in the last 50 seconds</p>
      </aside>
    </main>
  )
}
