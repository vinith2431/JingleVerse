
import { useNavigate, Routes, Route } from 'react-router-dom'
import {
  ArrowRight,
  Gift,
  Sparkles,
  Users,
  Music2,
  TreePine,
  Star,
} from 'lucide-react'

import Login from './pages/Login'
import Register from './pages/Register'
import CreateRoom from './pages/CreateRoom'
import JoinRoom from './pages/JoinRoom'
import Room from './pages/Room'
import Activities from './pages/Activities'
import Warmup from './pages/Warmup'
import Trivia from './pages/Trivia'
import SharedTree from './pages/SharedTree'
import Planning from './pages/Planning'

import './App.css'

function HomePage() {
  const navigate = useNavigate()

  const handleCardKeyDown = (
    event: React.KeyboardEvent<HTMLElement>,
    path: string,
  ) => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault()
      navigate(path)
    }
  }

  return (
    <main className="home-page">
      <nav className="navbar">
        <a className="brand" href="/">
          <span className="brand-icon">
            <TreePine size={25} />
          </span>
          JingleVerse<span className="brand-dot">.</span>
        </a>

        <div className="nav-links">
          <a href="#features">Features</a>

          <button onClick={() => navigate('/activities')}>
            Activities
          </button>

          <button onClick={() => navigate('/planning')}>
            Planning
          </button>

          <a href="#about">About</a>

          <button
            className="nav-login"
            onClick={() => navigate('/login')}
          >
            Sign in <ArrowRight size={16} />
          </button>
        </div>
      </nav>

      <section className="hero-section">
        <div className="hero-content">
          <div className="eyebrow">
            <Sparkles size={15} />
            THE MAGIC OF CHRISTMAS TOGETHER
          </div>

          <h1>
            This Christmas,
            <br />
            make <span>memories</span>
            <br />
            that sparkle.
          </h1>

          <p className="hero-description">
            Bring your favourite people together. Play festive games,
            share joyful moments and create a Christmas celebration
            that everyone will remember.
          </p>

          <div className="hero-buttons">
            <button
              className="primary-button"
              onClick={() => navigate('/create-room')}
            >
              Create a Party <ArrowRight size={18} />
            </button>

            <button
              className="secondary-button"
              onClick={() => navigate('/join-room')}
            >
              <Users size={18} /> Join a Party
            </button>
          </div>

          <div className="hero-note">
            <span className="note-stars">★★★★★</span>
            <span>Made for friends, families and festive fun</span>
          </div>
        </div>

        <div className="hero-art">
          <div className="glow-circle"></div>
          <div className="snow snow-one">✦</div>
          <div className="snow snow-two">❄</div>
          <div className="snow snow-three">✧</div>

          <div className="tree-scene">
            <div className="tree-star">★</div>
            <div className="tree-layer layer-one"></div>
            <div className="tree-layer layer-two"></div>
            <div className="tree-layer layer-three"></div>
            <div className="tree-layer layer-four"></div>
            <div className="tree-trunk"></div>

            <span className="ornament ornament-one"></span>
            <span className="ornament ornament-two"></span>
            <span className="ornament ornament-three"></span>
            <span className="ornament ornament-four"></span>
            <span className="ornament ornament-five"></span>

            <div className="tree-gift gift-one">🎁</div>
            <div className="tree-gift gift-two">🎁</div>
          </div>

          <div className="floating-card card-top">
            <span className="floating-icon">
              <Gift size={20} />
            </span>
            <div>
              <strong>Share the joy</strong>
              <small>Little moments, big memories</small>
            </div>
          </div>

          <div className="floating-card card-bottom">
            <span className="floating-icon">
              <Users size={20} />
            </span>
            <div>
              <strong>Party together</strong>
              <small>Your people, your celebration</small>
            </div>
          </div>
        </div>
      </section>

      <section className="features-section" id="features">
        <div className="section-heading">
          <span className="eyebrow">
            <Sparkles size={14} /> THE FESTIVE EXPERIENCE
          </span>

          <h2>
            One room. <span>Endless memories.</span>
          </h2>

          <p>
            Everything you need for a magical virtual Christmas party.
          </p>
        </div>

        <div className="feature-grid">
          <article
            className="feature-card"
            role="button"
            tabIndex={0}
            onClick={() => navigate('/create-room')}
            onKeyDown={(event) =>
              handleCardKeyDown(event, '/create-room')
            }
          >
            <div className="feature-icon pink">
              <Users />
            </div>
            <h3>Party Together</h3>
            <p>
              Invite friends and family into your own private Christmas room.
            </p>
          </article>

          <article
            className="feature-card"
            role="button"
            tabIndex={0}
            onClick={() => navigate('/create-room')}
            onKeyDown={(event) =>
              handleCardKeyDown(event, '/create-room')
            }
          >
            <div className="feature-icon gold">
              <Sparkles />
            </div>
            <h3>Choose Your Vibe</h3>
            <p>
              Make your celebration cozy, playful or competitive.
            </p>
          </article>

          <article
            className="feature-card"
            role="button"
            tabIndex={0}
            onClick={() => navigate('/activities')}
            onKeyDown={(event) =>
              handleCardKeyDown(event, '/activities')
            }
          >
            <div className="feature-icon green">
              <Music2 />
            </div>
            <h3>Play & Celebrate</h3>
            <p>
              Enjoy festive activities, quizzes and shared surprises.
            </p>
          </article>

          <article
            className="feature-card"
            role="button"
            tabIndex={0}
            onClick={() => navigate('/shared-tree')}
            onKeyDown={(event) =>
              handleCardKeyDown(event, '/shared-tree')
            }
          >
            <div className="feature-icon blue">
              <TreePine />
            </div>
            <h3>Build Together</h3>
            <p>
              Decorate one beautiful digital Christmas tree as a group.
            </p>
          </article>
        </div>
      </section>

      <section className="closing-section" id="about">
        <div className="closing-sparkle">
          <Star size={24} />
        </div>

        <h2>Let the celebrations begin.</h2>
        <p>Your Christmas story starts with one party.</p>

        <button
          className="primary-button"
          onClick={() => navigate('/create-room')}
        >
          Start your celebration <ArrowRight size={18} />
        </button>
      </section>

      <footer className="footer">
        <a className="brand" href="/">
          <TreePine size={22} />
          JingleVerse<span className="brand-dot">.</span>
        </a>

        <span>
          Made with <span className="heart">♥</span> for the joy of Christmas.
        </span>
      </footer>
    </main>
  )
}

function App() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/create-room" element={<CreateRoom />} />
      <Route path="/join-room" element={<JoinRoom />} />
      <Route path="/room" element={<Room />} />
      <Route path="/activities" element={<Activities />} />
      <Route path="/warmup" element={<Warmup />} />
      <Route path="/trivia" element={<Trivia />} />
      <Route path="/shared-tree" element={<SharedTree />} />
      <Route path="/planning" element={<Planning />} />
    </Routes>
  )
}

export default App
