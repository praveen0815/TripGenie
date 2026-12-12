import { useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { apiRequest } from './lib/api/client'

type View = 'home' | 'login' | 'register' | 'dashboard' | 'trips' | 'create'

type Trip = {
  id: string
  title: string
  origin?: string
  status: string
  start_date?: string
  end_date?: string
  destinations: Array<{ name: string }>
  budget_amount?: number
  budget_currency?: string
}

type Draft = {
  title: string
  provider: 'mock' | 'gemini' | 'openai-compatible'
  destination_summary: string
  duration_days: number
  travelers: number
  budget_summary?: string
  disclaimer: string
  days: Array<{ day_number: number; theme: string; suggested_activities: string[] }>
}

function App() {
  const [view, setView] = useState<View>('home')
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('tripgenie_token'))
  const [trips, setTrips] = useState<Trip[]>([])
  const [draft, setDraft] = useState<Draft | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [progress, setProgress] = useState(0)

  useEffect(() => {
    if (token) setView((current) => current === 'home' || current === 'login' || current === 'register' ? 'dashboard' : current)
  }, [token])

  useEffect(() => {
    if (!token) return
    apiRequest<Trip[]>('/trips', 'GET', undefined, token)
      .then(setTrips)
      .catch((caught) => setError(caught instanceof Error ? caught.message : 'Could not load trips'))
  }, [token, view])

  const navigate = (next: View) => {
    setError('')
    setView(next)
  }

  const logout = () => {
    localStorage.removeItem('tripgenie_token')
    setToken(null)
    setTrips([])
    navigate('home')
  }

  const auth = async (event: FormEvent<HTMLFormElement>, mode: 'login' | 'register') => {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setBusy(true)
    setError('')
    try {
      if (mode === 'register') {
        await apiRequest('/auth/register', 'POST', {
          email: String(form.get('email')),
          password: String(form.get('password')),
          display_name: String(form.get('name') || ''),
        })
      }
      const response = await apiRequest<{ access_token: string }>('/auth/login', 'POST', {
        email: String(form.get('email')),
        password: String(form.get('password')),
      })
      localStorage.setItem('tripgenie_token', response.access_token)
      setToken(response.access_token)
      navigate('dashboard')
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Authentication failed')
    } finally {
      setBusy(false)
    }
  }

  const generateTrip = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!token) return
    const form = new FormData(event.currentTarget)
    const request = String(form.get('request'))
    setBusy(true)
    setProgress(18)
    setError('')
    try {
      setProgress(52)
      const result = await apiRequest<Draft>('/planning/draft', 'POST', { request }, token)
      setProgress(88)
      setDraft(result)
      setProgress(100)
      navigate('dashboard')
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Trip generation failed')
    } finally {
      setTimeout(() => setProgress(0), 500)
      setBusy(false)
    }
  }

  const deleteTrip = async (tripId: string) => {
    if (!token) return
    try {
      await apiRequest(`/trips/${tripId}`, 'DELETE', undefined, token)
      setTrips((current) => current.filter((trip) => trip.id !== tripId))
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not delete trip')
    }
  }

  const currentLabel = useMemo(() => trips.length === 1 ? '1 saved trip' : `${trips.length} saved trips`, [trips])

  return (
    <div className="app-shell">
      <header className="topbar">
        <button className="brand" onClick={() => navigate(token ? 'dashboard' : 'home')} aria-label="TripGenie home">
          <span className="brand-mark">TG</span>
          <span>TripGenie</span>
        </button>
        {token ? (
          <nav className="nav-links" aria-label="Main navigation">
            <button className={view === 'dashboard' ? 'active' : ''} onClick={() => navigate('dashboard')}>Overview</button>
            <button className={view === 'trips' ? 'active' : ''} onClick={() => navigate('trips')}>My trips</button>
            <button className="primary compact" onClick={() => navigate('create')}>Plan a trip</button>
            <button className="avatar" onClick={logout} title="Log out">T</button>
          </nav>
        ) : (
          <nav className="nav-links">
            <button onClick={() => navigate('login')}>Sign in</button>
            <button className="primary compact" onClick={() => navigate('register')}>Create account</button>
          </nav>
        )}
      </header>

      {error && <div className="notice error" role="alert">{error}</div>}

      {view === 'home' && (
        <main>
          <section className="hero">
            <div className="hero-copy">
              <span className="eyebrow">AI-powered travel planning</span>
              <h1>Turn a simple idea into a remarkable journey.</h1>
              <p>Tell TripGenie what you want. Shape your route, budget, and pace in one thoughtfully designed plan.</p>
              <div className="hero-actions">
                <button className="primary" onClick={() => navigate(token ? 'create' : 'register')}>Start planning</button>
                <button className="text-button" onClick={() => navigate('login')}>Explore the app</button>
              </div>
              <div className="trust-row"><span>Structured itineraries</span><span>Smart budgets</span><span>Sourced research</span></div>
            </div>
            <div className="hero-card">
              <img src="https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=900&q=85" alt="Mountain lake destination" />
              <div className="hero-card-overlay">
                <span>Next escape</span>
                <strong>Alpine lakes &amp; old towns</strong>
                <small>6 days · balanced pace</small>
              </div>
            </div>
          </section>
        </main>
      )}

      {(view === 'login' || view === 'register') && (
        <main className="auth-layout">
          <section className="auth-image" aria-hidden="true">
            <div>
              <span>Wander well</span>
              <p>One place for every part of your next journey.</p>
            </div>
          </section>
          <section className="auth-card">
            <span className="eyebrow">{view === 'login' ? 'Welcome back' : 'Begin your journey'}</span>
            <h1>{view === 'login' ? 'Sign in to TripGenie' : 'Create your account'}</h1>
            <form onSubmit={(event) => auth(event, view)}>
              {view === 'register' && (
                <label>Full name<input name="name" type="text" placeholder="Alex Morgan" maxLength={100} required /></label>
              )}
              <label>Email address<input name="email" type="email" placeholder="you@example.com" required /></label>
              <label>Password<input name="password" type="password" minLength={12} maxLength={128} placeholder="At least 12 characters" required /></label>
              <button className="primary full" disabled={busy}>{busy ? 'Please wait…' : view === 'login' ? 'Sign in' : 'Create account'}</button>
            </form>
            <p className="auth-switch">
              {view === 'login' ? 'New to TripGenie?' : 'Already have an account?'}
              <button onClick={() => navigate(view === 'login' ? 'register' : 'login')}>{view === 'login' ? 'Create account' : 'Sign in'}</button>
            </p>
          </section>
        </main>
      )}

      {token && (view === 'dashboard' || view === 'create') && (
        <main className="dashboard">
          {view === 'create' ? (
            <section className="creator">
              <div className="section-heading">
                <span className="eyebrow">New trip</span>
                <h1>Where should we take you?</h1>
                <p>Describe your destination, dates, travelers, interests, and budget naturally.</p>
              </div>
              <form className="prompt-card" onSubmit={generateTrip}>
                <textarea name="request" rows={5} required placeholder="Plan a 5 day Rome trip for 2 adults with a $3000 USD budget, interested in history and food..." />
                {busy && (
                  <div className="progress" aria-label="Trip generation progress">
                    <span style={{ width: `${progress}%` }} />
                    <small>Generating and validating your plan…</small>
                  </div>
                )}
                <button className="primary" disabled={busy}>{busy ? 'Planning…' : 'Generate itinerary'}</button>
              </form>
            </section>
          ) : (
            <>
              <section className="section-heading">
                <span className="eyebrow">Your travel desk</span>
                <h1>Good morning, traveler.</h1>
                <p>{currentLabel} · {draft ? 'Latest AI draft ready' : 'Start a new journey'}</p>
              </section>
              <section className="quick-grid">
                <button className="quick-card featured" onClick={() => navigate('create')}>
                  <span className="quick-icon">✦</span>
                  <div><small>Create with AI</small><strong>Plan a new trip</strong></div>
                  <span>→</span>
                </button>
                <button className="quick-card" onClick={() => navigate('trips')}>
                  <span className="quick-icon">⌂</span>
                  <div><small>Saved journeys</small><strong>{currentLabel}</strong></div>
                  <span>→</span>
                </button>
              </section>
            </>
          )}

          {draft && (
            <section className="plan-section">
              <div className="plan-header">
                <div>
                  <span className="status-chip">{draft.provider === 'mock' ? 'Illustrative draft' : 'AI draft'}</span>
                  <h2>{draft.title}</h2>
                  <p>{draft.destination_summary} · {draft.duration_days} days · {draft.travelers} travelers</p>
                </div>
                <strong>{draft.budget_summary ?? 'Budget not provided'}</strong>
              </div>
              <div className="day-grid">
                {draft.days.map((day) => (
                  <article className="day-card" key={day.day_number}>
                    <span>Day {day.day_number}</span>
                    <h3>{day.theme}</h3>
                    <ul>{day.suggested_activities.map((activity) => <li key={activity}>{activity}</li>)}</ul>
                  </article>
                ))}
              </div>
              <p className="disclaimer">{draft.disclaimer}</p>
            </section>
          )}
        </main>
      )}

      {token && view === 'trips' && (
        <main className="dashboard">
          <section className="section-heading">
            <span className="eyebrow">Saved trips</span>
            <h1>Your journeys</h1>
          </section>
          {trips.length === 0 ? (
            <section className="empty-state"><span>✈</span><h2>No trips yet</h2><p>Create your first travel plan with TripGenie.</p><button className="primary" onClick={() => navigate('create')}>Plan a trip</button></section>
          ) : (
            <section className="trip-grid">
              {trips.map((trip) => (
                <article className="trip-card" key={trip.id}>
                  <div className="trip-card-image" />
                  <div className="trip-card-body">
                    <span className="status-chip">{trip.status}</span>
                    <h2>{trip.title}</h2>
                    <p>{trip.destinations.map((destination) => destination.name).join(', ') || 'Flexible destination'}</p>
                    <small>{trip.start_date ?? 'Flexible dates'}{trip.end_date ? ` — ${trip.end_date}` : ''}</small>
                    <div className="trip-actions"><button onClick={() => navigate('dashboard')}>View</button><button className="danger" onClick={() => deleteTrip(trip.id)}>Delete</button></div>
                  </div>
                </article>
              ))}
            </section>
          )}
        </main>
      )}
    </div>
  )
}

export default App
