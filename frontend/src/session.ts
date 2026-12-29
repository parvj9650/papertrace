// Who is signed in on this browser. Also tells the screens when something they show has changed.
import { useSyncExternalStore } from 'react'

type Session = { name: string; token: string } // the token is empty when the student has to sign in again

const KEY = 'papertrace-account'

function read(): Session | null {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? 'null')
  } catch {
    return null
  }
}

/** The account that is signed in, or null for a guest. */
export function account(): Session | null {
  const session = read()
  return session?.token ? session : null
}

/** The name to sign in with again, after the server ended the session. */
export const nameSignedOut = () => (account() ? '' : read()?.name ?? '')

export function setSession(session: Session | null) {
  try {
    if (session) localStorage.setItem(KEY, JSON.stringify(session))
    else localStorage.removeItem(KEY)
  } catch {
    throw new Error('Your browser is blocking storage, so it can’t keep you signed in. Leave private mode or allow storage for this site, then try again.')
  }
  changed()
}

// Screens that use useChanges() are drawn again after every changed().
let changes = 0
const screens = new Set<() => void>()

export function changed() {
  changes += 1
  screens.forEach((draw) => draw())
}

function listen(draw: () => void) {
  screens.add(draw)
  window.addEventListener('storage', changed) // another tab changed something
  return () => {
    screens.delete(draw)
    if (screens.size === 0) window.removeEventListener('storage', changed)
  }
}

export const useChanges = () => useSyncExternalStore(listen, () => changes)
