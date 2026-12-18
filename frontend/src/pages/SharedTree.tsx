
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ArrowLeft,
  Gift,
  Sparkles,
  RotateCcw,
  Star,
  Snowflake,
  Music2,
} from 'lucide-react'
import '../assets/SharedTree.css'

type Ornament = {
  id: number
  emoji: string
  guest: string
  wish: string
  x: number
  y: number
}

const STORAGE_KEY = 'jingleverse-tree-ornaments'

const ornamentChoices = [
  '🔴', '🔵', '🟡', '💜',
  '⭐', '🎀', '❄️', '🔔',
]

const positions = [
  { x: 50, y: 18 },
  { x: 35, y: 30 },
  { x: 65, y: 30 },
  { x: 25, y: 48 },
  { x: 50, y: 43 },
  { x: 75, y: 48 },
  { x: 38, y: 63 },
  { x: 62, y: 63 },
  { x: 50, y: 77 },
  { x: 28, y: 70 },
  { x: 72, y: 70 },
]

const fairyLights = [
  { x: 34, y: 19 },
  { x: 58, y: 25 },
  { x: 43, y: 35 },
  { x: 70, y: 40 },
  { x: 26, y: 50 },
  { x: 55, y: 53 },
  { x: 75, y: 60 },
  { x: 38, y: 67 },
  { x: 61, y: 75 },
  { x: 48, y: 85 },
]

function loadSavedOrnaments(): Ornament[] {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)

    if (!saved) return []

    const parsed: unknown = JSON.parse(saved)

    if (!Array.isArray(parsed)) return []

    return parsed.filter(
      (item): item is Ornament =>
        item !== null &&
        typeof item === 'object' &&
        typeof item.id === 'number' &&
        typeof item.emoji === 'string' &&
        typeof item.guest === 'string' &&
        typeof item.wish === 'string' &&
        typeof item.x === 'number' &&
        typeof item.y === 'number'
    )
  } catch {
    return []
  }
}

function SharedTree() {
  const navigate = useNavigate()

  const [guestName, setGuestName] = useState('')
  const [wish, setWish] = useState('')
  const [selectedOrnament, setSelectedOrnament] = useState('🔴')

  // Load previously saved ornaments when the page opens.
  const [ornaments, setOrnaments] = useState<Ornament[]>(
    loadSavedOrnaments
  )

  const [showCelebration, setShowCelebration] = useState(false)
  const [newestOrnamentId, setNewestOrnamentId] = useState<number | null>(null)

  // Automatically save ornaments whenever the list changes.
  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(ornaments))
    } catch {
      console.warn('Unable to save tree decorations in this browser.')
    }
  }, [ornaments])

  const addOrnament = () => {
    const name = guestName.trim()

    if (!name) {
      alert('Please enter your name!')
      return
    }

    if (
      ornaments.some(
        (item) => item.guest.toLowerCase() === name.toLowerCase()
      )
    ) {
      alert('You have already added an ornament!')
      return
    }

    const position = positions[ornaments.length % positions.length]

    const newOrnament: Ornament = {
      id: Date.now(),
      emoji: selectedOrnament,
      guest: name,
      wish: wish.trim(),
      ...position,
    }

    setOrnaments((previous) => [...previous, newOrnament])
    setNewestOrnamentId(newOrnament.id)
    setGuestName('')
    setWish('')
    setShowCelebration(true)

    window.setTimeout(() => {
      setShowCelebration(false)
      setNewestOrnamentId(null)
    }, 2200)
  }

  const resetTree = () => {
    if (window.confirm('Are you sure you want to clear the tree?')) {
      setOrnaments([])
      setNewestOrnamentId(null)
      setShowCelebration(false)
    }
  }

  return (
    <main className="shared-tree-page">

      {/* Magical background */}
      <div className="tree-snow">
        {Array.from({ length: 35 }, (_, index) => (
          <span
            key={index}
            style={{
              left: `${(index * 37) % 100}%`,
              animationDelay: `${(index % 9) * 0.8}s`,
              animationDuration: `${7 + (index % 6) * 2}s`,
            }}
          >
            ❄
          </span>
        ))}
      </div>

      <div className="tree-background-stars">
        {Array.from({ length: 16 }, (_, index) => (
          <Star
            key={index}
            className="background-star"
            size={index % 3 === 0 ? 20 : 12}
            style={{
              left: `${(index * 53) % 100}%`,
              top: `${(index * 31) % 95}%`,
              animationDelay: `${index * 0.3}s`,
            }}
          />
        ))}
      </div>

      {/* Navigation */}
      <button
        className="tree-back"
        onClick={() => navigate('/activities')}
      >
        <ArrowLeft size={18} />
        Back to Activities
      </button>

      {/* Heading */}
      <header className="tree-heading">
        <span>
          <Sparkles size={16} />
          THE JINGLEVERSE CHRISTMAS WONDERLAND
        </span>

        <h1>Our Magical Christmas Tree</h1>

        <p>
          A little sparkle from everyone makes our Christmas unforgettable.
        </p>

        <div className="heading-decoration">
          <span>✦</span>
          <span>❄</span>
          <span>✦</span>
        </div>
      </header>

      <section className="tree-content">

        {/* Christmas tree display */}
        <div className={`tree-display ${showCelebration ? 'is-celebrating' : ''}`}>

          <div className="tree-glow" />
          <div className="tree-glow tree-glow-two" />

          <div className="floating-decoration floating-bell">🔔</div>
          <div className="floating-decoration floating-star">✨</div>
          <div className="floating-decoration floating-candy">🍭</div>
          <div className="floating-decoration floating-snow">❄️</div>

          <div className="tree-star">⭐</div>

          <div className="christmas-tree">

            {/* Tree branches */}
            <div className="tree-layer layer-one" />
            <div className="tree-layer layer-two" />
            <div className="tree-layer layer-three" />

            {/* Decorative garlands */}
            <div className="tree-garland garland-one" />
            <div className="tree-garland garland-two" />
            <div className="tree-garland garland-three" />

            {/* Fairy lights */}
            {fairyLights.map((light, index) => (
              <span
                key={index}
                className={`fairy-light light-${index % 4}`}
                style={{
                  left: `${light.x}%`,
                  top: `${light.y}%`,
                  animationDelay: `${index * 0.25}s`,
                }}
              />
            ))}

            {/* Ribbons */}
            <span className="tree-ribbon ribbon-one">🎀</span>
            <span className="tree-ribbon ribbon-two">🎀</span>

            {/* Guest ornaments */}
            {ornaments.map((ornament) => (
              <div
                key={ornament.id}
                className={
                  ornament.id === newestOrnamentId
                    ? 'tree-ornament tree-ornament-new'
                    : 'tree-ornament'
                }
                style={{
                  left: `${ornament.x}%`,
                  top: `${ornament.y}%`,
                }}
                title={`${ornament.guest}: ${ornament.wish}`}
              >
                {ornament.emoji}
              </div>
            ))}

            {/* Trunk */}
            <div className="tree-trunk" />
          </div>

          <div className="tree-ground" />

          {/* Christmas presents */}
          <div className="tree-presents">
            <div className="present present-one">🎁</div>
            <div className="present present-two">🎁</div>
            <div className="present present-three">🎁</div>
          </div>

          <div className="tree-counter">
            <Gift size={18} />
            {ornaments.length}{' '}
            {ornaments.length === 1 ? 'ornament' : 'ornaments'} added
          </div>

          {/* Confetti celebration */}
          {showCelebration && (
            <div className="tree-confetti" aria-hidden="true">
              {Array.from({ length: 28 }, (_, index) => (
                <span
                  key={index}
                  style={{
                    left: `${(index * 37) % 100}%`,
                    animationDelay: `${(index % 7) * 0.08}s`,
                  }}
                >
                  {['✦', '✧', '❄', '•', '✨'][index % 5]}
                </span>
              ))}
            </div>
          )}

        </div>

        {/* Decoration form */}
        <div className="tree-form-card">

          <div className="form-heading">
            <div className="form-icon">
              <Gift size={24} />
            </div>

            <div>
              <h2>Add your ornament</h2>
              <p>Make your mark on our magical tree!</p>
            </div>
          </div>

          <label htmlFor="guest-name">Your name</label>

          <input
            id="guest-name"
            type="text"
            placeholder="Enter your name"
            value={guestName}
            maxLength={30}
            onChange={(event) => setGuestName(event.target.value)}
          />

          <label>Choose your ornament</label>

          <div className="ornament-choices">
            {ornamentChoices.map((ornament) => (
              <button
                key={ornament}
                type="button"
                className={
                  selectedOrnament === ornament
                    ? 'ornament-choice selected'
                    : 'ornament-choice'
                }
                onClick={() => setSelectedOrnament(ornament)}
                aria-label={`Choose ${ornament}`}
                aria-pressed={selectedOrnament === ornament}
              >
                {ornament}
              </button>
            ))}
          </div>

          <label htmlFor="tree-wish">
            Your Christmas wish (optional)
          </label>

          <textarea
            id="tree-wish"
            placeholder="Write a little wish for your friends..."
            value={wish}
            maxLength={100}
            onChange={(event) => setWish(event.target.value)}
          />

          <div className="wish-hint">
            <Sparkles size={14} />
            Spread a little happiness this Christmas!
          </div>

          <button
            className="add-ornament-btn"
            onClick={addOrnament}
          >
            <Sparkles size={18} />
            Add to our magical tree
          </button>

          {showCelebration && (
            <div className="tree-success" role="status">
              <span>✨</span>
              Your ornament is shining on our tree!
              <span>✨</span>
            </div>
          )}

        </div>
      </section>

      {/* Guest memories */}
      <section className="tree-guest-section">

        <h2>
          <Star size={21} />
          Our Christmas Memories
          <Star size={21} />
        </h2>

        <p className="memory-subtitle">
          Every decoration tells a little story.
        </p>

        {ornaments.length === 0 ? (
          <div className="empty-tree">
            <Gift size={35} />
            <p>
              Our magical tree is waiting for its first decoration!
            </p>
            <span>Be the first to spread some Christmas joy.</span>
          </div>
        ) : (
          <div className="tree-guest-grid">
            {ornaments.map((ornament) => (
              <article className="guest-memory" key={ornament.id}>
                <span>{ornament.emoji}</span>

                <div>
                  <h3>{ornament.guest}</h3>
                  <p>
                    {ornament.wish ||
                      'Added a little Christmas sparkle!'}
                  </p>
                </div>
              </article>
            ))}
          </div>
        )}

        {ornaments.length > 0 && (
          <button className="reset-tree-btn" onClick={resetTree}>
            <RotateCcw size={16} />
            Reset tree
          </button>
        )}
      </section>

      <footer className="tree-footer">
        <Music2 size={15} />
        Made with <span>♥</span> and Christmas magic
        <Snowflake size={15} />
      </footer>

    </main>
  )
}

export default SharedTree
