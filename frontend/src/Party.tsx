import './party.css'
import { useEffect, useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { TreePine, Users, Clock, Copy } from 'lucide-react'
import { auth, api, demo, identity, Expired, type Room } from './session'
import './party.css'

const message = (e: unknown) =>
  e instanceof Error ? e.message : 'Please try again.'
const validId = /^[0-9a-f-]{36}$/i
function parseInvite(value: string) {
  const params = new URLSearchParams(value.split('#').pop())
  const id = params.get('r') || '',
    token = params.get('t') || ''
  if (!validId.test(id) || !/^[-_a-z0-9]{16,128}$/i.test(token))
    throw Error('Paste a complete invitation link.')
  return { id, token }
}
function Login({ done }: { done: () => void }) {
  const [mode, setMode] = useState('Sign in')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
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

export default function Party() {
  const nav = useNavigate()
  const loc = useLocation()
  const id = loc.pathname.split('/')[2] || ''
  const [ready, setReady] = useState<boolean>()
  const [error, setError] = useState('')
  useEffect(() => {
    identity()
      .then((v) => setReady(!!v))
      .catch(() => setReady(false))
  }, [])
  async function logout() {
    setReady(false)
    try {
      if (!demo) await auth.signOut()
    } finally {
      sessionStorage.removeItem('demoUser')
      Object.keys(sessionStorage)
        .filter((k) => k.startsWith('invite:'))
        .forEach((k) => sessionStorage.removeItem(k))
      nav('/', { replace: true })
    }
  }
  return (
    <main className="jv">
      <header>
        <Link to="/">
          <TreePine /> JingleVerse
        </Link>
        {ready && <button onClick={logout}>Sign out</button>}
      </header>
      <section>
        <small>
          {demo ? 'Local demo · offline planner' : 'Private Christmas party'}
        </small>
        {error && <p role="alert">{error}</p>}
        {ready === undefined ? (
          'Connecting…'
        ) : !ready ? (
          <Login
            done={() => {
              setReady(true)
              setError('')
            }}
          />
        ) : (
          <Game
            key={loc.key}
            id={validId.test(id) ? id : ''}
            expired={() => {
              void auth.signOut().catch(() => {})
              setReady(false)
              setError('Session expired. Please sign in again.')
            }}
          />
        )}
      </section>
    </main>
  )
}

function Game({ id, expired }: { id: string; expired: () => void }) {
  const nav = useNavigate()
  const loc = useLocation()
  const join = loc.pathname === '/join-room'
  const [room, setRoom] = useState<Room>()
  const [error, setError] = useState('')
  const [network, setNetwork] = useState('')
  const [busy, setBusy] = useState(false)
  const [duration, setDuration] = useState('short')
  const [color, setColor] = useState('gold')
  const [now, setNow] = useState(Date.now())
  const [offset, setOffset] = useState(0)
  const [copied, setCopied] = useState(false)
  function update(r: Room) {
    setRoom((prev) =>
      prev &&
      (prev.version > r.version ||
        (prev.version === r.version && prev.serverNowMs > r.serverNowMs))
        ? prev
        : r,
    )
    setOffset(r.serverNowMs - Date.now())
  }
  useEffect(() => {
    if (!id) return
    let live = true,
      timer: number
    async function poll() {
      try {
        const res = await api('/rooms/' + id)
        if (live) {
          update(res.room)
          setNetwork('')
        }
      } catch (e) {
        if (!live) return
        if (e instanceof Expired) {
          expired()
          return
        }
        setNetwork(message(e) + ' Retrying…')
      }
      if (live) timer = window.setTimeout(poll, 2000)
    }
    poll()
    const tick = setInterval(() => setNow(Date.now()), 500)
    return () => {
      live = false
      clearTimeout(timer)
      clearInterval(tick)
    }
  }, [id])
  async function send(work: () => Promise<void>) {
    if (busy) return
    setBusy(true)
    setError('')
    try {
      await work()
    } catch (e) {
      if (e instanceof Expired) expired()
      else setError(message(e))
    } finally {
      setBusy(false)
    }
  }
  function action(type: string, data: object = {}) {
    if (!room) return
    return send(async () => {
      const result = await api('/rooms/' + id + '/actions', {
        type,
        data,
        phaseId: room.phaseId,
        actionId: crypto.randomUUID(),
      })
      update(result.room)
    })
  }
  const feedback = (
    <>
      {(error || network) && <p role="alert">{error || network}</p>}
      {busy && <p role="status">Updating your party…</p>}
    </>
  )
  if (!id)
    return (
      <form
        onSubmit={(e) => {
          e.preventDefault()
          const form = new FormData(e.currentTarget)
          send(async () => {
            const displayName = String(form.get('displayName')).trim()
            const invite = join
              ? parseInvite(String(form.get('invite')).trim())
              : null
            const res = invite
              ? await api('/rooms/' + invite.id + '/join', {
                  displayName,
                  inviteToken: invite.token,
                })
              : await api('/rooms', {
                  name: String(form.get('name')).trim(),
                  displayName,
                })
            if (res.inviteToken)
              sessionStorage.setItem(
                'invite:' + res.room.roomId,
                res.inviteToken,
              )
            nav('/room/' + res.room.roomId, { replace: true })
          })
        }}
      >
        <h1>{join ? 'Join a party' : 'Create a party'}</h1>
        <label>
          Your name
          <input name="displayName" maxLength={24} required />
        </label>
        {join ? (
          <label>
            Invitation link
            <input
              name="invite"
              required
              defaultValue={loc.hash ? location.href : ''}
              autoComplete="off"
            />
          </label>
        ) : (
          <label>
            Party name
            <input
              name="name"
              required
              maxLength={48}
              placeholder="Christmas at home"
            />
          </label>
        )}
        {feedback}
        <button disabled={busy} className="gold">
          {join ? 'Join room' : 'Create room'}
        </button>
        <Link to={join ? '/create-room' : '/join-room'}>
          {join ? 'Host a party' : 'Have an invitation? Join a party'}
        </Link>
      </form>
    )
  if (!room)
    return (
      <>
        {feedback}
        <p>Opening room…</p>
        <Link to="/join-room">Use another invitation</Link>
      </>
    )
  const r = room,
    host = r.selfId === r.hostId
  const token = sessionStorage.getItem('invite:' + id)
  const link = location.origin + '/join-room#r=' + id + '&t=' + token
  const seconds =
    r.phaseEndsAtMs === null
      ? null
      : Math.max(0, Math.ceil((r.phaseEndsAtMs - now - offset) / 1000))
  const complete = r.phase === 'COMPLETE'
  return (
    <>
      <h1>{r.name}</h1>
      <div className="meta">
        <Users size={17} />
        {r.members.length}/6 · {host ? 'Host' : 'Guest'} ·{' '}
        {r.phase.replaceAll('_', ' ')}
        {seconds !== null && (
          <>
            <Clock size={16} />
            {seconds}s
          </>
        )}
      </div>
      {feedback}
      {r.phase === 'LOBBY' && (
        <>
          {host && token && (
            <button
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(link)
                  setCopied(true)
                } catch {
                  window.prompt('Copy this private invitation', link)
                }
              }}
            >
              <Copy size={16} /> {copied ? 'Invite copied' : 'Copy invite link'}
            </button>
          )}
          <ul>
            {r.members.map((m) => (
              <li key={m.id}>
                {m.displayName}
                {m.id === r.selfId ? ' (you)' : ''}
                <b>{m.vibe || 'Choosing…'}</b>
              </li>
            ))}
          </ul>
          <h2>Choose your vibe</h2>
          <div className="choices">
            {['cozy', 'playful', 'competitive'].map((vibe) => (
              <button
                key={vibe}
                disabled={busy}
                aria-pressed={r.myVibe === vibe}
                onClick={() => action('set_vibe', { vibe })}
              >
                {vibe}
              </button>
            ))}
          </div>
          {host ? (
            <>
              <label>
                Party length
                <select
                  value={duration}
                  onChange={(e) => setDuration(e.target.value)}
                >
                  <option value="short">Short</option>
                  <option value="standard">Standard</option>
                </select>
              </label>
              <button
                className="gold"
                disabled={busy || !r.canStart}
                onClick={() => action('start', { duration })}
              >
                {r.canStart ? 'Start party' : 'Waiting for a guest'}
              </button>
            </>
          ) : (
            <p>Waiting for the host to start.</p>
          )}
        </>
      )}
      {r.phase === 'PLANNING' && <h2>Choosing your activities…</h2>}
      {r.plan && (
        <p>
          {r.plan.tone} ·{' '}
          {r.plan.source === 'fallback'
            ? 'Catalog plan'
            : r.plan.source + ' plan'}
        </p>
      )}
      {r.current && (
        <>
          <small>
            {r.current.number
              ? r.plan?.quizTitle +
                ' · ' +
                r.current.number +
                '/' +
                r.current.total
              : r.plan?.warmupTitle}
          </small>
          <h2>{r.current.prompt}</h2>
          {r.current.options.map((opt, optionIndex) => (
            <button
              className="answer"
              key={optionIndex}
              disabled={busy || !r.canRespond}
              aria-pressed={r.myAnswer === optionIndex}
              onClick={() => action('respond', { optionIndex })}
            >
              {opt}
              {r.myAnswer === optionIndex ? ' · You' : ''}
              {r.reveal?.correctIndex === optionIndex ? ' · Correct ✓' : ''}
              {r.reveal ? ' · ' + r.reveal.counts[optionIndex] + ' votes' : ''}
            </button>
          ))}
          <p>
            {r.answeredCount}/{r.eligibleCount} answered
          </p>
          {r.reveal?.explanation && <p>{r.reveal.explanation}</p>}
        </>
      )}
      {(complete || r.phase === 'ORNAMENTS') && (
        <>
          <h2>{complete ? 'Our Christmas tree' : r.plan?.ornamentPrompt}</h2>
          <div className="fir" aria-hidden="true">
            <TreePine size={200} fill="#196548" strokeWidth={1} />
            {r.ornaments.map((o, i) => (
              <i
                key={o.memberId}
                style={{
                  background: o.color,
                  left: [94, 69, 118, 52, 94, 136][i],
                  top: [52, 91, 91, 133, 133, 133][i],
                }}
              />
            ))}
          </div>
          <ul>
            {r.ornaments.map((o) => (
              <li key={o.memberId}>
                <b>
                  {o.displayName} · {o.color}
                </b>
                {o.sharedText}
              </li>
            ))}
          </ul>
          {r.canAddOrnament && (
            <form
              onSubmit={(e) => {
                e.preventDefault()
                const text = String(
                  new FormData(e.currentTarget).get('wish'),
                ).trim()
                action(
                  'add_ornament',
                  text
                    ? { color, shareText: true, text }
                    : { color, shareText: false },
                )
              }}
            >
              <label>
                Ornament color
                <select
                  value={color}
                  onChange={(e) => setColor(e.target.value)}
                >
                  {['gold', 'red', 'green', 'blue', 'silver'].map((c) => (
                    <option key={c}>{c}</option>
                  ))}
                </select>
              </label>
              <label>
                Wish to share with everyone (optional)
                <input name="wish" maxLength={100} />
              </label>
              <button disabled={busy} className="gold">
                Hang ornament
              </button>
            </form>
          )}
        </>
      )}
      {r.canAdvance && (
        <button
          className="gold"
          disabled={busy}
          onClick={() => action('advance')}
        >
          Continue party
        </button>
      )}
      {r.phase !== 'LOBBY' && r.phase !== 'PLANNING' && (
        <>
          <h2>{complete ? 'Final scores' : 'Scores'}</h2>
          <ul>
            {r.scores.map((s) => (
              <li key={s.memberId}>
                {s.displayName}
                <b>{s.points} pts</b>
              </li>
            ))}
          </ul>
          {complete && <Link to="/create-room">Host another party →</Link>}
        </>
      )}
    </>
  )
}
