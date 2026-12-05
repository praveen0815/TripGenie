import { FoundationCard } from './components/FoundationCard'

function App() {
  return (
    <main className="min-h-screen bg-slate-50">
      <div className="mx-auto flex min-h-screen max-w-5xl items-center px-6 py-12">
        <section className="w-full rounded-3xl border border-slate-200 bg-white p-8 shadow-xl shadow-slate-200/60 sm:p-12">
          <div className="mb-8 flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-indigo-600 text-xl font-bold text-white">
              TG
            </div>
            <div>
              <p className="text-sm font-semibold uppercase tracking-[0.2em] text-indigo-600">
                Foundation
              </p>
              <h1 className="text-2xl font-bold text-slate-950">TripGenie</h1>
            </div>
          </div>

          <h2 className="max-w-2xl text-4xl font-bold tracking-tight text-slate-950 sm:text-5xl">
            AI-powered travel planning, ready to build.
          </h2>
          <p className="mt-5 max-w-2xl text-lg leading-8 text-slate-600">
            Phase 1 provides the React, Vite, Tailwind, and FastAPI foundation.
            AI agents and live travel integrations are intentionally not enabled yet.
          </p>

          <div className="mt-8 grid gap-4 sm:grid-cols-2">
            <FoundationCard
              label="Frontend"
              value="React + TypeScript + Tailwind"
            />
            <FoundationCard
              label="Backend"
              value="FastAPI + Pydantic"
            />
          </div>
        </section>
      </div>
    </main>
  )
}

export default App
