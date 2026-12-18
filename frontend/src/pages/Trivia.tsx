
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ArrowLeft,
  ArrowRight,
  Gift,
  Sparkles,
  TreePine,
  Trophy,
  RotateCcw,
  Star,
  Snowflake,
} from 'lucide-react'
import '../assets/Trivia.css'

const questions = [
  {
    question: 'How does Santa traditionally travel around the world?',
    options: ['A flying sleigh', 'A school bus', 'A spaceship', 'A train'],
    answer: 'A flying sleigh',
    fact: 'Santa is traditionally pictured travelling in a sleigh pulled by reindeer!',
    emoji: '🛷',
  },
  {
    question: 'What do people traditionally put inside Christmas stockings?',
    options: ['Gifts and treats', 'Sand', 'School books', 'Shoes'],
    answer: 'Gifts and treats',
    fact: 'Christmas stockings are often filled with little surprises and sweets.',
    emoji: '🧦',
  },
  {
    question: 'Which decoration makes a Christmas tree sparkle?',
    options: ['Beach umbrellas', 'Christmas lights', 'School bags', 'Traffic cones'],
    answer: 'Christmas lights',
    fact: 'Twinkling lights make Christmas trees shine brightly!',
    emoji: '✨',
  },
  {
    question: 'What is Frosty the Snowman made of?',
    options: ['Chocolate', 'Cotton candy', 'Snow', 'Ice cream'],
    answer: 'Snow',
    fact: 'Frosty is the famous snowman from the classic Christmas song.',
    emoji: '☃️',
  },
  {
    question: 'Which sweet treat is shaped like a little walking stick?',
    options: ['Cupcake', 'Candy cane', 'Doughnut', 'Cookie'],
    answer: 'Candy cane',
    fact: 'Candy canes are a classic festive treat, often striped red and white.',
    emoji: '🍬',
  },
  {
    question: 'What is commonly placed under a Christmas tree?',
    options: ['Umbrellas', 'School desks', 'Wrapped presents', 'Pillows'],
    answer: 'Wrapped presents',
    fact: 'Wrapped gifts are placed under the tree, ready for the celebrations!',
    emoji: '🎁',
  },
]

const snowflakes = Array.from({ length: 35 }, (_, i) => i)
const confetti = Array.from({ length: 42 }, (_, i) => i)

function Trivia() {
  const navigate = useNavigate()

  const [currentQuestion, setCurrentQuestion] = useState(0)
  const [selectedAnswer, setSelectedAnswer] = useState('')
  const [score, setScore] = useState(0)
  const [finished, setFinished] = useState(false)
  const [showFeedback, setShowFeedback] = useState(false)
  const [questionKey, setQuestionKey] = useState(0)

  const question = questions[currentQuestion]
  const isCorrect = selectedAnswer === question.answer
  const progress = finished
    ? 100
    : ((currentQuestion + (showFeedback ? 1 : 0)) / questions.length) * 100

  const chooseAnswer = (answer: string) => {
    if (selectedAnswer) return

    setSelectedAnswer(answer)
    setShowFeedback(true)

    if (answer === question.answer) {
      setScore((previous) => previous + 1)
    }
  }

  const nextQuestion = () => {
    if (currentQuestion === questions.length - 1) {
      setFinished(true)
      return
    }

    setCurrentQuestion((previous) => previous + 1)
    setSelectedAnswer('')
    setShowFeedback(false)
    setQuestionKey((previous) => previous + 1)
  }

  const restartQuiz = () => {
    setCurrentQuestion(0)
    setSelectedAnswer('')
    setScore(0)
    setFinished(false)
    setShowFeedback(false)
    setQuestionKey((previous) => previous + 1)
  }

  return (
    <main className="trivia-page">
      <div className="trivia-glow trivia-glow-one" />
      <div className="trivia-glow trivia-glow-two" />

      <div className="trivia-snow">
        {snowflakes.map((flake) => (
          <span
            key={flake}
            className="snowflake"
            style={{
              left: `${(flake * 37) % 100}%`,
              animationDelay: `${(flake % 9) * -1.7}s`,
              animationDuration: `${9 + (flake % 8)}s`,
              opacity: 0.3 + (flake % 6) * 0.1,
            }}
          >
            {flake % 3 === 0 ? '✦' : '❄'}
          </span>
        ))}
      </div>

      <div className="trivia-decoration decoration-tree">
        <TreePine />
      </div>
      <div className="trivia-decoration decoration-gift">
        <Gift />
      </div>
      <div className="trivia-decoration decoration-star">
        <Star />
      </div>
      <div className="trivia-decoration decoration-snow">
        <Snowflake />
      </div>

      <button
        className="trivia-back-button"
        onClick={() => navigate('/activities')}
      >
        <ArrowLeft size={18} />
        Back to Activities
      </button>

      <section className="trivia-container">
        <div className="trivia-heading">
          <div className="trivia-heading-icon">
            <Sparkles size={22} />
          </div>
          <p className="trivia-eyebrow">THE JINGLEVERSE WINTER CHALLENGE</p>
          <h1>
            Christmas <span>Trivia</span>
          </h1>
          <p className="trivia-subtitle">
            A little festive knowledge, a lot of Christmas magic!
          </p>
        </div>

        {!finished ? (
          <div className="trivia-card">
            <div className="trivia-card-top">
              <span className="trivia-round">
                <Snowflake size={15} />
                QUESTION {currentQuestion + 1} OF {questions.length}
              </span>
              <span className="trivia-score">
                <Star size={15} />
                {score} POINTS
              </span>
            </div>

            <div className="trivia-progress-track">
              <div
                className="trivia-progress-fill"
                style={{ width: `${progress}%` }}
              />
            </div>

            <div className="trivia-question-content" key={questionKey}>
              <div className="trivia-question-emoji">{question.emoji}</div>
              <h2>{question.question}</h2>
              <p className="trivia-instruction">
                Choose the answer you think is correct
              </p>

              <div className="trivia-options">
                {question.options.map((option, index) => {
                  const correct = option === question.answer
                  const selected = option === selectedAnswer

                  let optionClass = ''
                  if (showFeedback && correct) optionClass = 'correct'
                  else if (showFeedback && selected) optionClass = 'incorrect'

                  return (
                    <button
                      key={option}
                      className={`trivia-option ${optionClass}`}
                      onClick={() => chooseAnswer(option)}
                      disabled={showFeedback}
                    >
                      <span className="trivia-option-letter">
                        {String.fromCharCode(65 + index)}
                      </span>
                      <span>{option}</span>
                      {showFeedback && correct && (
                        <span className="trivia-option-result">✓</span>
                      )}
                      {showFeedback && selected && !correct && (
                        <span className="trivia-option-result">✕</span>
                      )}
                    </button>
                  )
                })}
              </div>

              {showFeedback && (
                <div
                  className={`trivia-feedback ${isCorrect ? 'feedback-correct' : 'feedback-incorrect'}`}
                >
                  <div className="trivia-feedback-title">
                    {isCorrect ? '🎉 Brilliant! That is correct!' : '💫 Good try!'}
                  </div>
                  <p>
                    {isCorrect
                      ? question.fact
                      : `The correct answer is: ${question.answer}. ${question.fact}`}
                  </p>
                </div>
              )}
            </div>

            <div className="trivia-card-footer">
              <span className="trivia-footer-note">
                ✨ Keep the Christmas magic going
              </span>
              <button
                className="trivia-next-button"
                onClick={nextQuestion}
                disabled={!showFeedback}
              >
                {currentQuestion === questions.length - 1
                  ? 'See My Score'
                  : 'Next Question'}
                <ArrowRight size={18} />
              </button>
            </div>
          </div>
        ) : (
          <div className="trivia-result-card">
            <div className="trivia-confetti">
              {confetti.map((piece) => (
                <span
                  key={piece}
                  className="confetti-piece"
                  style={{
                    left: `${(piece * 29) % 100}%`,
                    animationDelay: `${(piece % 12) * 0.12}s`,
                    animationDuration: `${2.5 + (piece % 5) * 0.4}s`,
                  }}
                />
              ))}
            </div>

            <div className="trivia-result-trophy">
              <Trophy size={58} />
              <span className="trophy-sparkle">✦</span>
            </div>

            <p className="trivia-eyebrow">THE FESTIVE CHALLENGE IS COMPLETE</p>
            <h2>
              {score === 6
                ? 'Christmas Superstar!'
                : score >= 4
                  ? 'Festive Champion!'
                  : score >= 2
                    ? 'Wonderful Effort!'
                    : 'Keep the Christmas Spirit!'}
            </h2>
            <p className="trivia-result-description">
              You made it through all six festive questions!
            </p>

            <div className="trivia-final-score">
              <span className="trivia-score-number">{score}</span>
              <span className="trivia-score-divider">/</span>
              <span className="trivia-score-total">6</span>
              <p>YOUR FINAL SCORE</p>
            </div>

            <p className="trivia-result-message">
              {score === 6
                ? 'You know your Christmas magic! Absolutely amazing!'
                : 'Every Christmas adventure is better when you learn something new!'}
            </p>

            <div className="trivia-result-actions">
              <button className="trivia-replay-button" onClick={restartQuiz}>
                <RotateCcw size={17} />
                Play Again
              </button>
              <button
                className="trivia-home-button"
                onClick={() => navigate('/activities')}
              >
                Back to Activities
                <ArrowRight size={17} />
              </button>
            </div>
          </div>
        )}

        <p className="trivia-bottom-note">
          MADE WITH <span>♥</span> FOR THE JINGLEVERSE CHRISTMAS PARTY
        </p>
      </section>
    </main>
  )
}

export default Trivia
