import '@testing-library/jest-dom/vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import App from './App'

describe('TripGenie frontend', () => {
  beforeEach(() => {
    localStorage.clear()
  })
  afterEach(() => {
    cleanup()
  })

  it('renders a professional landing page', () => {
    render(<App />)
    expect(screen.getByText(/Turn a simple idea/i)).toBeInTheDocument()
    expect(screen.getByText(/Start planning/i)).toBeInTheDocument()
  })

  it('opens the registration view', () => {
    render(<App />)
    fireEvent.click(screen.getByRole('button', { name: 'Create account' }))
    expect(screen.getByText('Create your account')).toBeInTheDocument()
  })
})
