
import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import {
  ArrowLeft,
  TreePine,
  Users,
  Copy,
  Check,
  Crown,
  Sparkles,
  Gift,
  Music2,
  Snowflake,
  Star,
  PartyPopper,
} from 'lucide-react'

import type { RoomState } from '../api/types'
import '../assets/Room.css'

function Room() {
  const navigate = useNavigate()
  const location = useLocation()
  const [copied, setCopied] = useState(false)

  const room = (location.state as { room?: RoomState } | null)?.room

  const vibeDetails: Record<
    RoomState['vibe'],
    { label: string; emoji: string }
  > = {
    cozy: {
      label: 'Cozy & Relaxing',
      emoji: '🕯️',
    },
    playful: {
      label: 'Fun & Cheerful',
      emoji: '🎉',
    },
    competitive: {
      label: 'Games & Challenges',
      emoji: '🏆',
    },
  }

  if (!room) {
    return (
      <main className="room-page">
        <section className="room-container">
          <div className="room-welcome">
            <h1>No active party found</h1>
            <p>Please create a party before opening the lobby.</p>
            <button
              className="start-party-button"
              onClick={() => navigate('/create-room')}
            >
              Create a Party
            </button>
          </div>
        </section>
      </main>
    )
  }

  const roomCode = room.inviteCode
  const selectedVibe = vibeDetails[room.vibe]
  const waitingCount = Math.max(0, 6 - room.participants.length)

  const copyRoomCode = async () => {
    try {
      await navigator.clipboard.writeText(roomCode)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 2500)
    } catch {
      window.prompt('Copy your invitation code:', roomCode)
    }
  }

  return (
    <main className="room-page">
      <div className="room-snow room-snow-one">❄</div>
      <div className="room-snow room-snow-two">✦</div>
      <div className="room-snow room-snow-three">❄</div>

      <button className="room-back" onClick={() => navigate('/')}>
        <ArrowLeft size={18} />
        Leave Lobby
      </button>

      <section className="room-container">
        <header className="room-header">
          <div className="room-brand">
            <TreePine size={30} />
            <span>JingleVerse<span className="room-dot">.</span></span>
          </div>

          <span className="room-status">
            <span className="status-dot"></span>
            Waiting for guests
          </span>
        </header>

        <div className="room-welcome">
          <span className="room-eyebrow">
            <Sparkles size={15} />
            YOUR CHRISTMAS CELEBRATION
            <Sparkles size={15} />
          </span>

          <h1>Welcome to the party!</h1>

          <p>
            A little magic, a lot of laughter, and memories waiting to happen.
          </p>
        </div>

        <section className="room-code-card">
          <div className="room-code-decoration">✦</div>

          <div>
            <span className="room-label">
              YOUR PARTY INVITATION CODE
            </span>

            <h2>{roomCode}</h2>

            <p>Share this special code with your friends.</p>
          </div>

          <button className="copy-code-button" onClick={copyRoomCode}>
            {copied ? <Check size={18} /> : <Copy size={18} />}
            {copied ? 'Copied!' : 'Copy Code'}
          </button>
        </section>

        <div className="room-content-grid">
          <section className="participants-card">
            <div className="room-section-heading">
              <h3>
                <Users size={20} />
                Party Guests
              </h3>

              <span className="guest-count">
                {room.participants.length} / 6
              </span>
            </div>

            <div className="participant-list">
              {room.participants.map((participant) => (
                <div className="participant-item" key={participant.id}>
                  <div
                    className={
                      participant.isHost
                        ? 'participant-avatar host-avatar'
                        : 'participant-avatar'
                    }
                  >
                    {participant.isHost
                      ? '🎅'
                      : participant.name.charAt(0).toUpperCase()}
                  </div>

                  <div className="participant-details">
                    <strong>
                      {participant.name}
                      {participant.isHost ? ' (Host)' : ''}
                    </strong>

                    <small>
                      {participant.isHost ? 'Party Host' : 'Party Guest'}
                    </small>
                  </div>

                  {participant.isHost && (
                    <Crown size={19} className="host-crown" />
                  )}
                </div>
              ))}

              <div className="waiting-guests">
                {Array.from({ length: waitingCount }).map((_, index) => (
                  <div className="waiting-slot" key={index}>
                    <div className="waiting-avatar">
                      <Users size={18} />
                    </div>
                    <span>Waiting...</span>
                  </div>
                ))}
              </div>
            </div>

            <p className="participant-note">
              <Sparkles size={15} />
              Invite your friends to fill the Christmas room!
            </p>
          </section>

          <section className="party-settings-card">
            <h3>
              <Sparkles size={20} />
              Party Settings
            </h3>

            <div className="setting-item">
              <span className="setting-icon">{selectedVibe.emoji}</span>
              <div>
                <small>Party Vibe</small>
                <strong>{selectedVibe.label}</strong>
              </div>
            </div>

            <div className="setting-item">
              <span className="setting-icon">
                <Gift size={21} />
              </span>
              <div>
                <small>Celebration</small>
                <strong>Christmas Party</strong>
              </div>
            </div>

            <div className="setting-item">
              <span className="setting-icon">
                <Music2 size={21} />
              </span>
              <div>
                <small>Activities</small>
                <strong>Games & Surprises</strong>
              </div>
            </div>

            <div className="setting-item">
              <span className="setting-icon">🎄</span>
              <div>
                <small>Room Mood</small>
                <strong>Festive Magic</strong>
              </div>
            </div>
          </section>
        </div>

        <section className="room-celebration">
          <div className="celebration-tree">
            <div className="tree-star">★</div>
            <div className="tree-layer tree-layer-one"></div>
            <div className="tree-layer tree-layer-two"></div>
            <div className="tree-layer tree-layer-three"></div>
            <div className="tree-trunk"></div>
          </div>

          <div className="celebration-message">
            <span>✦ A MAGICAL NIGHT AWAITS ✦</span>
            <h2>Let the celebration begin!</h2>
            <p>Your Christmas memories are just one click away.</p>
          </div>

          <div className="celebration-gifts">
            🎁 🎁
          </div>
        </section>

        <div className="room-bottom">
          <div className="waiting-message">
            <PartyPopper size={21} />
            <p>Everything is ready. Let the fun begin!</p>
          </div>

          <button
            className="start-party-button"
            onClick={() => navigate('/activities')}
          >
            Start Party
            <Sparkles size={19} />
          </button>
        </div>

        <footer className="room-footer">
          <Snowflake size={14} />
          Made with love for the joy of Christmas.
          <Star size={13} />
        </footer>
      </section>
    </main>
  )
}

export default Room
