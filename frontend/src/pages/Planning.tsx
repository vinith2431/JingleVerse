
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
  Clock,
  Users,
  WandSparkles,
  Star,
} from 'lucide-react'

import '../assets/Planning.css'

const planningSteps = [
  'Understanding your party vibe',
  'Choosing exciting Christmas activities',
  'Preparing your warm-up questions',
  'Organizing your festive celebration',
]

const activities = [
  {
    icon: Music2,
    title: 'Christmas Warm-up',
    description: 'Break the ice with fun festive questions.',
    duration: '3 minutes',
    tag: 'Get started',
  },
  {
    icon: Gamepad2,
    title: 'Festive Trivia',
    description: 'Challenge your friends with Christmas trivia.',
    duration: '5 minutes',
    tag: 'Team challenge',
  },
  {
    icon: Gift,
    title: 'Shared Christmas Tree',
    description: 'Decorate your shared tree with memories and wishes.',
    duration: '5 minutes',
    tag: 'Creative time',
  },
]

function Planning() {
  const navigate = useNavigate()

  const [progress, setProgress] = useState(0)

  const completed = progress >= 100

  useEffect(() => {
    if (completed) {
      return
    }

    const timer = window.setTimeout(() => {
      setProgress((current) => Math.min(current + 2, 100))
    }, 100)

    return () => window.clearTimeout(timer)
  }, [progress, completed])

  const handleRestart = () => {
    setProgress(0)
  }

  return (
    <main className="planning-page">

      <div className="planning-snow snow-one">❄</div>
      <div className="planning-snow snow-two">✦</div>
      <div className="planning-snow snow-three">❄</div>
      <div className="planning-snow snow-four">✧</div>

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
              <WandSparkles size={55} />
            )}
          </div>

          <span className="planning-eyebrow">
            <Snowflake size={15} />
            {completed
              ? 'YOUR FESTIVE PLAN IS READY'
              : 'YOUR CHRISTMAS MAGIC IS COMING'}
            <Snowflake size={15} />
          </span>

          <h1>
            {completed
              ? 'Your party is ready!'
              : 'Creating your party magic...'}
          </h1>

          <p className="planning-description">
            {completed
              ? 'We have prepared a festive activity schedule for your group. Let the celebration begin!'
              : 'Our AI-inspired party planner is organizing a special Christmas experience for your group.'}
          </p>

          <div className="planning-progress-section">

            <div className="planning-progress-heading">
              <span>
                {completed
                  ? 'Planning completed'
                  : 'Preparing your celebration'}
              </span>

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

                  <div
                    className={`planning-step-icon ${stepComplete ? 'step-done' : ''}`}
                  >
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

          {completed && (

            <div className="planning-result">

              <div className="planning-result-heading">

                <div>
                  <span className="planning-result-label">
                    <Sparkles size={15} />
                    YOUR PARTY SCHEDULE
                  </span>

                  <h2>Let the fun begin!</h2>
                </div>

                <div className="planning-result-star">
                  <Star size={23} />
                </div>

              </div>

              <div className="planning-summary">

                <div>
                  <Users size={18} />
                  <span>Group celebration</span>
                </div>

                <div>
                  <Clock size={18} />
                  <span>13 minutes</span>
                </div>

                <div>
                  <Gift size={18} />
                  <span>3 activities</span>
                </div>

              </div>

              <div className="planning-activity-list">

                {activities.map((activity, index) => {
                  const Icon = activity.icon

                  return (
                    <div
                      className="planning-activity-card"
                      key={activity.title}
                    >

                      <div className="planning-activity-number">
                        0{index + 1}
                      </div>

                      <div className="planning-activity-icon">
                        <Icon size={23} />
                      </div>

                      <div className="planning-activity-info">

                        <span className="planning-activity-tag">
                          {activity.tag}
                        </span>

                        <h3>{activity.title}</h3>

                        <p>{activity.description}</p>

                      </div>

                      <span className="planning-activity-duration">
                        {activity.duration}
                      </span>

                    </div>
                  )
                })}

              </div>

              <button
                className="planning-continue"
                onClick={() => navigate('/warmup')}
              >
                Enter the Celebration
                <Sparkles size={19} />
              </button>

              <button
                className="planning-restart"
                onClick={handleRestart}
              >
                <Sparkles size={15} />
                Generate plan again
              </button>

            </div>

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
