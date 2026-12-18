
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ArrowLeft,
  ArrowRight,
  Sparkles,
  TreePine,
  Gift,
  Star,
  Snowflake,
  RotateCcw,
} from 'lucide-react'
import '../assets/Warmup.css'

const questions = [
  {
    question:
      'You become the Christmas manager for one day! What is the first thing you would do?',
    options: [
      'Give everyone unlimited Christmas gifts 🎁',
      'Make it snow everywhere ❄️',
      'Organize the biggest Christmas party 🎉',
      'Declare every day a holiday 🏖️',
    ],
    emoji: '🎄',
  },
  {
    question:
      'If your friends were Christmas characters, which role would you give yourself?',
    options: [
      'Santa — the generous one 🎅',
      'Grinch — the funny troublemaker 💚',
      'Elf — the energetic one 🧝',
      'Rudolph — the one who leads the way 🦌',
    ],
    emoji: '🧝',
  },
  {
    question:
      'You can celebrate Christmas anywhere in the world with your friends. Where would you go?',
    options: [
      'A snowy cabin in Switzerland 🏔️',
      'A magical Christmas market in Germany 🎄',
      'A cozy Christmas village in Finland ✨',
      'A beach Christmas celebration in Australia 🏝️',
    ],
    emoji: '🌍',
  },
]

const snowflakes = Array.from({ length: 35 }, (_, i) => i)
const confetti = Array.from({ length: 38 }, (_, i) => i)

function Warmup() {
  const navigate = useNavigate()

  const [currentQuestion, setCurrentQuestion] = useState(0)
  const [selectedAnswer, setSelectedAnswer] = useState('')
  const [answers, setAnswers] = useState<string[]>([])
  const [finished, setFinished] = useState(false)
  const [questionKey, setQuestionKey] = useState(0)

  const question = questions[currentQuestion]
  const progress = ((currentQuestion + 1) / questions.length) * 100

  const handleNext = () => {
    if (!selectedAnswer) return

    const updatedAnswers = [...answers, selectedAnswer]
    setAnswers(updatedAnswers)
    setSelectedAnswer('')

    if (currentQuestion < questions.length - 1) {
      setCurrentQuestion((previous) => previous + 1)
      setQuestionKey((previous) => previous + 1)
    } else {
      setFinished(true)
    }
  }

  const restartWarmup = () => {
    setCurrentQuestion(0)
    setSelectedAnswer('')
    setAnswers([])
    setFinished(false)
    setQuestionKey((previous) => previous + 1)
  }

  return (
    <main className="warmup-page">
      <div className="warmup-glow warmup-glow-one" />
      <div className="warmup-glow warmup-glow-two" />

      <div className="warmup-snow">
        {snowflakes.map((flake) => (
          <span
            key={flake}
            className="warmup-snowflake"
            style={{
              left: `${(flake * 37) % 100}%`,
              animationDelay: `${(flake % 9) * -1.5}s`,
              animationDuration: `${9 + (flake % 8)}s`,
            }}
          >
            {flake % 3 === 0 ? '✦' : '❄'}
          </span>
        ))}
      </div>

      <div className="warmup-floating warmup-tree">
        <TreePine />
      </div>
      <div className="warmup-floating warmup-gift">
        <Gift />
      </div>
      <div className="warmup-floating warmup-star">
        <Star />
      </div>
      <div className="warmup-floating warmup-snow-icon">
        <Snowflake />
      </div>

      <button
        className="warmup-back"
        onClick={() => navigate('/activities')}
      >
        <ArrowLeft size={18} />
        Back to Activities
      </button>

      <section className="warmup-container">
        <div className="warmup-heading">
          <div className="warmup-logo">
            <TreePine size={30} />
          </div>

          <span className="warmup-eyebrow">
            <Sparkles size={15} />
            THE JINGLEVERSE CHRISTMAS EXPERIENCE
          </span>

          <h1>
            Christmas <span>Warm-up</span>
          </h1>

          <p className="warmup-subtitle">
            Three fun questions. Lots of Christmas memories!
          </p>
        </div>

        {!finished ? (
          <div className="warmup-card">
            <div className="warmup-card-top">
              <span className="warmup-question-count">
                <Snowflake size={15} />
                QUESTION {currentQuestion + 1} OF {questions.length}
              </span>
              <span className="warmup-progress-label">
                {Math.round(progress)}% COMPLETE
              </span>
            </div>

            <div className="warmup-progress-track">
              <div
                className="warmup-progress-fill"
                style={{ width: `${progress}%` }}
              />
            </div>

            <div className="warmup-question-content" key={questionKey}>
              <div className="warmup-question-emoji">
                {question.emoji}
              </div>

              <h2>{question.question}</h2>

              <p className="warmup-instruction">
                Pick the answer that feels most like you!
              </p>

              <div className="warmup-options">
                {question.options.map((option, index) => (
                  <button
                    key={option}
                    className={
                      selectedAnswer === option
                        ? 'warmup-option selected'
                        : 'warmup-option'
                    }
                    onClick={() => setSelectedAnswer(option)}
                  >
                    <span className="warmup-option-letter">
                      {String.fromCharCode(65 + index)}
                    </span>
                    <span className="warmup-option-text">{option}</span>
                    {selectedAnswer === option && (
                      <span className="warmup-option-check">✓</span>
                    )}
                  </button>
                ))}
              </div>
            </div>

            <div className="warmup-card-footer">
              <span className="warmup-footer-note">
                ✨ There are no wrong answers!
              </span>

              <button
                className="warmup-next"
                onClick={handleNext}
                disabled={!selectedAnswer}
              >
                {currentQuestion === questions.length - 1
                  ? 'Finish Warm-up'
                  : 'Next Question'}
                <ArrowRight size={18} />
              </button>
            </div>
          </div>
        ) : (
          <div className="warmup-complete">
            <div className="warmup-confetti">
              {confetti.map((piece) => (
                <span
                  key={piece}
                  className="warmup-confetti-piece"
                  style={{
                    left: `${(piece * 29) % 100}%`,
                    animationDelay: `${(piece % 12) * 0.12}s`,
                    animationDuration: `${2.5 + (piece % 5) * 0.4}s`,
                  }}
                />
              ))}
            </div>

            <div className="warmup-celebration">🎉</div>

            <span className="warmup-eyebrow">
              <Sparkles size={15} />
              WARM-UP COMPLETED
            </span>

            <h2>You're a Christmas star!</h2>

            <p className="warmup-complete-description">
              You've completed all three festive questions. Your Christmas
              personality is ready to shine!
            </p>

            <div className="warmup-summary-heading">
              <Star size={17} />
              YOUR FESTIVE ANSWERS
            </div>

            <div className="warmup-summary">
              {answers.map((answer, index) => (
                <div key={index} className="warmup-answer">
                  <span className="warmup-answer-number">
                    0{index + 1}
                  </span>
                  <div>
                    <strong>Question {index + 1}</strong>
                    <p>{answer}</p>
                  </div>
                  <span className="warmup-answer-star">✦</span>
                </div>
              ))}
            </div>

            <div className="warmup-result-actions">
              <button
                className="warmup-replay"
                onClick={restartWarmup}
              >
                <RotateCcw size={17} />
                Play Again
              </button>

              <button
                className="warmup-next"
                onClick={() => navigate('/activities')}
              >
                Continue Celebration
                <ArrowRight size={18} />
              </button>
            </div>
          </div>
        )}

        <p className="warmup-bottom-note">
          MADE WITH <span>♥</span> FOR THE JINGLEVERSE CHRISTMAS PARTY
        </p>
      </section>
    </main>
  )
}

export default Warmup
