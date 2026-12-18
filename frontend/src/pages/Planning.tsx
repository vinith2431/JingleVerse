
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ArrowLeft,
  Sparkles,
  TreePine,
  Gift,
  Music2,
  Gamepad2,
  CheckCircle2,
  PartyPopper,
  Snowflake,
} from 'lucide-react'
import '../assets/Planning.css'

const planningSteps = [
  'Understanding your party vibe',
  'Choosing exciting Christmas activities',
  'Preparing your warm-up questions',
  'Organizing your festive celebration',
]

function Planning() {
  const navigate = useNavigate()
  const [progress, setProgress] = useState(0)
  const [completed, setCompleted] = useState(false)

  useEffect(() => {
    const interval = window.setInterval(() => {
      setProgress((previous) => {
        if (previous >= 100) {
          window.clearInterval(interval)
          setCompleted(true)
          return 100
        }

        return Math.min(previous + 2, 100)
      })
    }, 100)

    return () => window.clearInterval(interval)
  }, [])

  return (
    <main className="planning-page">
      <div className="planning-snow snow-one">❄</div>
      <div className="planning-snow snow-two">✦</div>
      <div className="planning-snow snow-three">❄</div>

      <button
        className="planning-back"
        onClick={() => navigate('/room')}
      >
        <ArrowLeft size={18} />
        Back to Lobby
      </button>

      <section className="planning-container">
        <div className="planning-brand">
          <TreePine size={30} />
          <span>JingleVerse<span>.</span></span>
        </div>

        <div className="planning-card">
          <div className={`planning-animation ${completed ? 'planning-complete' : ''}`}>
            {completed ? (
              <PartyPopper size={55} />
            ) : (
              <Sparkles size={55} />
            )}
          </div>

          <span className="planning-eyebrow">
            <Snowflake size={15} />
            YOUR CHRISTMAS MAGIC IS COMING
            <Snowflake size={15} />
          </span>

          <h1>
            {completed ? 'Your party is ready!' : 'Creating your party magic...'}
          </h1>

          <p className="planning-description">
            {completed
              ? 'Your festive activity plan is ready. Let the celebration begin!'
              : 'Our AI party planner is preparing a special Christmas experience for your group.'}
          </p>

          <div className="planning-progress-section">
            <div className="planning-progress-heading">
              <span>{completed ? 'Planning completed' : 'Preparing your celebration'}</span>
              <strong>{progress}%</strong>
            </div>

            <div
              className="planning-progress-track"
              role="progressbar"
              aria-label="Party planning progress"
              aria-valuenow={progress}
              aria-valuemin={0}
              aria-valuemax={100}
            >
              <div
                className="planning-progress-fill"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>

          <div className="planning-steps">
            {planningSteps.map((step, index) => {
              const stepComplete = progress >= (index + 1) * 25

              return (
                <div className="planning-step" key={step}>
                  <div className={`planning-step-icon ${stepComplete ? 'step-done' : ''}`}>
                    {stepComplete ? (
                      <CheckCircle2 size={19} />
                    ) : (
                      <Sparkles size={18} />
                    )}
                  </div>

                  <span className={stepComplete ? 'step-text-done' : ''}>
                    {step}
                  </span>

                  {stepComplete && (
                    <span className="step-status">Done</span>
                  )}
                </div>
              )
            })}
          </div>

          <div className="planning-activities">
            <div>
              <Music2 size={20} />
              <span>Warm-up</span>
            </div>
            <div>
              <Gamepad2 size={20} />
              <span>Trivia</span>
            </div>
            <div>
              <Gift size={20} />
              <span>Tree decorating</span>
            </div>
          </div>

          {completed && (
            <button
              className="planning-continue"
              onClick={() => navigate('/warmup')}
            >
              Enter the Celebration
              <Sparkles size={19} />
            </button>
          )}

          {!completed && (
            <p className="planning-wait-message">
              Please wait while we add a little Christmas magic...
            </p>
          )}
        </div>

        <footer className="planning-footer">
          <Snowflake size={14} />
          Made with love for the joy of Christmas.
          <Snowflake size={14} />
        </footer>
      </section>
    </main>
  )
}

export default Planning
