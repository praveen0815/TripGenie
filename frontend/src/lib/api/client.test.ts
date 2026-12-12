import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiRequest } from './client'

describe('apiRequest', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('includes field details in validation errors', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            error: {
              message: 'The request contains invalid fields.',
              details: [{ loc: ['body', 'password'], msg: 'Password is too long.' }],
            },
          }),
          { status: 422, headers: { 'Content-Type': 'application/json' } },
        ),
      ),
    )

    await expect(apiRequest('/auth/register', 'POST', {})).rejects.toThrow(
      'The request contains invalid fields. password: Password is too long.',
    )
  })
})
