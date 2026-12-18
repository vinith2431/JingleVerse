
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ArrowLeft,
  ArrowRight,
  TreePine,
  Users,
  Sparkles,
  KeyRound,
} from 'lucide-react'
import '../assets/JoinRoom.css'

function JoinRoom() {
  const navigate = useNavigate()

  const [guestName, setGuestName] = useState('')
  const [roomCode, setRoomCode] = useState('')

  const handleJoin = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()

    // Navigate to the Party Lobby
    navigate('/room')
  }

  return (
    <main className="join-room-page">
      <button className="join-back" onClick={() => navigate('/')}>
        <ArrowLeft size={18} />
        Back to Home
      </button>

      <section className="join-room-card">
        <div className="join-room-logo">
          <TreePine size={32} />
        </div>

        <span className="join-eyebrow">
          <Sparkles size={15} /> YOU'RE INVITED!
        </span>

        <h1>Join the celebration</h1>

        <p className="join-subtitle">
          Your friends are waiting. Enter your details to join their Christmas party.
        </p>

        <form onSubmit={handleJoin}>
          <label htmlFor="guestName">Your name</label>

          <div className="join-input">
            <Users size={19} />
            <input
              id="guestName"
              type="text"
              placeholder="Enter your name"
              value={guestName}
              onChange={(event) => setGuestName(event.target.value)}
              required
            />
          </div>

          <label htmlFor="roomCode">Party room code</label>

          <div className="join-input">
            <KeyRound size={19} />
            <input
              id="roomCode"
              type="text"
              placeholder="Enter your invitation code"
              value={roomCode}
              onChange={(event) => setRoomCode(event.target.value)}
              required
            />
          </div>

          <div className="join-info">
            <Sparkles size={18} />
            <span>
              Get the room code from the friend who invited you.
            </span>
          </div>

          <button className="join-submit" type="submit">
            Join Party <ArrowRight size={18} />
          </button>
        </form>

        <p className="join-footer-text">
          Don't have an invitation?
          <button onClick={() => navigate('/create-room')}>
            Create your own party
          </button>
        </p>

        <div className="join-decoration">✦ ❄ ✧</div>
      </section>
    </main>
  )
}

export default JoinRoom
