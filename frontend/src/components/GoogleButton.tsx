// The "Sign in with Google" button. Google draws it and asks for the password, so we never see it.
import { useEffect, useEffectEvent, useRef, useState } from 'react'
import { getGoogleId } from '../api/client'

type Google = {
  initialize: (options: { client_id: string; callback: (reply: { credential: string }) => void }) => void
  renderButton: (place: HTMLElement, options: Record<string, string | number>) => void
}
declare global {
  interface Window { google?: { accounts: { id: Google } } }
}

let loading: Promise<Google> | null = null

/** Gets Google's script, once. */
function loadGoogle(): Promise<Google> {
  loading ??= new Promise<Google>((ready, failed) => {
    const script = document.createElement('script')
    script.src = 'https://accounts.google.com/gsi/client'
    script.onload = () => (window.google ? ready(window.google.accounts.id) : failed(new Error('blocked')))
    script.onerror = () => failed(new Error('blocked'))
    document.head.append(script)
  }).catch((error) => {
    loading = null // try again next time
    throw error
  })
  return loading
}

type Props = { creating: boolean; onSignIn: (credential: string) => void }

export function GoogleButton({ creating, onSignIn }: Props) {
  const [google, setGoogle] = useState<Google | null>(null)
  const place = useRef<HTMLDivElement>(null)
  const signIn = useEffectEvent(onSignIn)

  // If Google is not set up or can't be reached, there is no button. The email form below still works.
  useEffect(() => {
    let left = false
    getGoogleId().then(async ({ client_id }) => {
      if (!client_id) return
      const loaded = await loadGoogle()
      if (left) return
      loaded.initialize({ client_id, callback: ({ credential }) => signIn(credential) })
      setGoogle(loaded)
    }).catch(() => {})
    return () => { left = true }
  }, [])

  useEffect(() => {
    if (!google || !place.current) return
    place.current.replaceChildren()
    google.renderButton(place.current, { size: 'large', text: creating ? 'signup_with' : 'signin_with', width: Math.min(place.current.clientWidth, 400) })
  }, [google, creating])

  if (!google) return null
  return (
    <>
      <div className="google" ref={place} />
      <p className="or">or use your email</p>
    </>
  )
}
