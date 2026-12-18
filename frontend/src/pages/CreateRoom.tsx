
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ArrowLeft,
  ArrowRight,
  TreePine,
  Users,
  Sparkles,
} from 'lucide-react'
import '../assets/CreateRoom.css'

function CreateRoom() {
  const navigate = useNavigate()
  const [hostName, setHostName] = useState('')
  const [vibe, setVibe] = useState('cozy')

  const handleCreate = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()

    // Navigate to the Party Lobby
    navigate('/room')
  }

  return (
    <main className="create-room-page">
      <button className="create-back" onClick={() => navigate('/')}>
        <ArrowLeft size={18} />
        Back to Home
      </button>

      <section className="create-room-card">
        <div className="create-room-logo">
          <TreePine size={32} />
        </div>

        <span className="create-eyebrow">
          <Sparkles size={15} /> LET THE MAGIC BEGIN
        </span>

        <h1>Create your party</h1>

        <p className="create-subtitle">
          Set up your private Christmas celebration.
        </p>

        <form onSubmit={handleCreate}>
          <label htmlFor="hostName">Your name</label>

          <input
            id="hostName"
            type="text"
            placeholder="Enter your name"
            value={hostName}
            onChange={(event) => setHostName(event.target.value)}
            required
          />

          <label>Choose your party vibe</label>

          <div className="vibe-options">
            <button
              type="button"
              className={
                vibe === 'cozy'
                  ? 'vibe-option selected'
                  : 'vibe-option'
              }
              onClick={() => setVibe('cozy')}
            >
              <span>🕯️</span>
              <strong>Cozy</strong>
              <small>Warm & relaxing</small>
            </button>

            <button
              type="button"
              className={
                vibe === 'playful'
                  ? 'vibe-option selected'
                  : 'vibe-option'
              }
              onClick={() => setVibe('playful')}
            >
              <span>🎉</span>
              <strong>Playful</strong>
              <small>Fun & cheerful</small>
            </button>

            <button
              type="button"
              className={
                vibe === 'competitive'
                  ? 'vibe-option selected'
                  : 'vibe-option'
              }
              onClick={() => setVibe('competitive')}
            >
              <span>🏆</span>
              <strong>Competitive</strong>
              <small>Games & challenges</small>
            </button>
          </div>

          <div className="party-info">
            <Users size={19} />
            <span>
              Your private room can host 2–6 participants.
            </span>
          </div>

          <button className="create-submit" type="submit">
            Create Party <ArrowRight size={18} />
          </button>
        </form>
      </section>
    </main>
  )
}

export default CreateRoom
