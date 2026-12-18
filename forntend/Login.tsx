
import { useNavigate } from 'react-router-dom'
import type { FormEvent } from 'react'
import {
  TreePine,
  ArrowLeft,
  Mail,
  Lock,
  Sparkles,
  Snowflake,
} from 'lucide-react'
import '../assets/Login.css'

function Login() {
  const navigate = useNavigate()

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    alert('Sign In UI is working! Authentication will be connected later.')
  }

  return (
    <main className="login-page">

      <div className="login-snow login-snow-one">❄</div>
      <div className="login-snow login-snow-two">✦</div>
      <div className="login-snow login-snow-three">❄</div>
      <div className="login-snow login-snow-four">✧</div>

      <button
        className="back-home"
        onClick={() => navigate('/')}
      >
        <ArrowLeft size={18} />
        Back to Home
      </button>

      <section className="login-card">

        <div className="login-top-decoration">
          <TreePine size={48} />
        </div>

        <div className="login-logo">
          <TreePine size={34} />
        </div>

        <span className="login-eyebrow">
          <Sparkles size={15} />
          WELCOME TO JINGLEVERSE
          <Sparkles size={15} />
        </span>

        <h1>Welcome back!</h1>

        <p className="login-subtitle">
          Your Christmas celebration is waiting for you.
        </p>

        <div className="login-divider">
          <span></span>
          <Snowflake size={20} />
          <span></span>
        </div>

        <form onSubmit={handleSubmit}>

          <label htmlFor="email">Email address</label>

          <div className="login-input">
            <Mail size={19} />
            <input
              id="email"
              type="email"
              placeholder="Enter your email"
              required
            />
          </div>

          <label htmlFor="password">Password</label>

          <div className="login-input">
            <Lock size={19} />
            <input
              id="password"
              type="password"
              placeholder="Enter your password"
              required
            />
          </div>

          <button className="login-submit" type="submit">
            <TreePine size={19} />
            Sign In
            <Sparkles size={17} />
          </button>

        </form>

        <div className="login-divider bottom-divider">
          <span></span>
          <Snowflake size={18} />
          <span></span>
        </div>

        <p className="register-link">
          New to JingleVerse?
          <button onClick={() => navigate('/register')}>
            Create an account
          </button>
        </p>

        <div className="login-decoration">
          ✦ ❄ ✧ ❄ ✦
        </div>

      </section>

      <p className="login-footer">
        <Snowflake size={14} />
        Made with ♥ for the joy of Christmas.
        <Snowflake size={14} />
      </p>

    </main>
  )
}

export default Login
