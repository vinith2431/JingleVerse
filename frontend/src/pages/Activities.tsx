
import { useNavigate } from 'react-router-dom'
import {
  ArrowLeft,
  Sparkles,
  Gift,
  Music2,
  TreePine,
  Gamepad2,
} from 'lucide-react'
import '../assets/Activities.css'

function Activities() {
  const navigate = useNavigate()

  return (
    <main className="activities-page">
      <button className="activities-back" onClick={() => navigate('/room')}>
        <ArrowLeft size={18} />
        Back to Lobby
      </button>

      <section className="activities-container">
        <div className="activities-logo">
          <TreePine size={34} />
        </div>

        <span className="activities-eyebrow">
          <Sparkles size={15} /> LET THE FUN BEGIN
        </span>

        <h1>Choose your activity</h1>

        <p className="activities-subtitle">
          Make unforgettable Christmas memories with your friends!
        </p>

        <div className="activities-grid">
          <article className="activity-card">
            <div className="activity-icon">🎄</div>
            <h2>Christmas Warm-up</h2>
            <p>Fun icebreaker questions to get everyone talking.</p>
            <button onClick={() => navigate('/warmup')}>
              Start Warm-up <ArrowLeft size={16} />
            </button>
          </article>

          <article className="activity-card">
            <div className="activity-icon">🎁</div>
            <h2>Christmas Trivia</h2>
            <p>Test your Christmas knowledge with exciting questions.</p>
            <button onClick={() => navigate('/trivia')}>
              Play Trivia <Gamepad2 size={16} />
            </button>
          </article>

          <article className="activity-card">
            <div className="activity-icon">✨</div>
            <h2>Shared Christmas Tree</h2>
            <p>Add your own ornament to your group's festive tree.</p>
            <button onClick={() => navigate('/shared-tree')}>
              Decorate Tree <Gift size={16} />
            </button>
          </article>
        </div>

        <div className="activities-note">
          <Music2 size={19} />
          <span>
            Every activity is better when celebrated together!
          </span>
        </div>
      </section>
    </main>
  )
}

export default Activities
