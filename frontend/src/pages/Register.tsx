
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  ArrowLeft,
  ArrowRight,
  TreePine,
  Sparkles,
  Mail,
  Lock,
  User,
  Snowflake,
  Gift,
} from 'lucide-react'
import '../assets/Register.css'

function Register() {
  const navigate = useNavigate()

  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [message, setMessage] = useState('')

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setMessage('')

    if (password !== confirmPassword) {
      setMessage('Passwords do not match.')
      return
    }

    setMessage(
      'Registration form is ready! Account creation will be connected to authentication later.'
    )
  }

  return (
    <main className="register-page">
      <div className="register-snow register-snow-one">❄</div>
      <div className="register-snow register-snow-two">✦</div>
      <div className="register-snow register-snow-three">❄</div>

      <Link to="/" className="register-brand">
        <TreePine size={27} />
        <span>
          JingleVerse<span className="register-brand-dot">.</span>
        </span>
      </Link>

      <button
        className="register-back"
        onClick={() => navigate('/')}
        type="button"
      >
        <ArrowLeft size={17} />
        Back to Home
      </button>

      <section className="register-card">
        <div className="register-icon">
          <Gift size={30} />
        </div>

        <div className="register-heading">
          <span className="register-eyebrow">
            <Sparkles size={15} />
            JOIN THE CELEBRATION
          </span>

          <h1>Create your account</h1>
          <p>
            Join JingleVerse and make your Christmas moments memorable.
          </p>
        </div>

        <form className="register-form" onSubmit={handleSubmit}>
          <label htmlFor="register-name">Full Name</label>
          <div className="register-input-wrapper">
            <User size={18} />
            <input
              id="register-name"
              type="text"
              placeholder="Enter your name"
              value={name}
              onChange={(event) => setName(event.target.value)}
              required
            />
          </div>

          <label htmlFor="register-email">Email Address</label>
          <div className="register-input-wrapper">
            <Mail size={18} />
            <input
              id="register-email"
              type="email"
              placeholder="Enter your email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </div>

          <label htmlFor="register-password">Password</label>
          <div className="register-input-wrapper">
            <Lock size={18} />
            <input
              id="register-password"
              type="password"
              placeholder="Create a password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              minLength={8}
              required
            />
          </div>

          <label htmlFor="register-confirm-password">
            Confirm Password
          </label>
          <div className="register-input-wrapper">
            <Lock size={18} />
            <input
              id="register-confirm-password"
              type="password"
              placeholder="Confirm your password"
              value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)}
              minLength={8}
              required
            />
          </div>

          {message && (
            <p className="register-message" role="status">
              {message}
            </p>
          )}

          <button type="submit" className="register-submit">
            Create Account
            <ArrowRight size={18} />
          </button>
        </form>

        <div className="register-divider">
          <span>Already part of the celebration?</span>
        </div>

        <p className="register-login-link">
          Already have an account? <Link to="/login">Sign in</Link>
        </p>
      </section>

      <p className="register-footer">
        <Snowflake size={15} />
        Made with love for the joy of Christmas.
        <Snowflake size={15} />
      </p>
    </main>
  )
}

export default Register
