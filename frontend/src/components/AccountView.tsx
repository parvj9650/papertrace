// Create an account, sign in, or sign out.
import { useState, type FormEvent } from 'react'
import { signIn, signInWithGoogle, signUp, type Session } from '../api/client'
import { allPapers, enter, leave } from '../record'
import { account, nameSignedOut } from '../session'
import { GoogleButton } from './GoogleButton'

type Props = { creating: boolean; onDone: () => void }

export function AccountView({ creating, onDone }: Props) {
  const me = account()
  const [email, setEmail] = useState('')
  const [name, setName] = useState(nameSignedOut)
  const [password, setPassword] = useState('')
  const [visible, setVisible] = useState(false)
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState('')

  async function start(signingIn: Promise<Session>) {
    setBusy(true)
    setProblem('')
    try {
      await enter(signingIn)
      onDone()
    } catch (error) {
      setProblem((error as Error).message)
      setBusy(false)
    }
  }

  function send(event: FormEvent) {
    event.preventDefault()
    if (!busy) void start(creating ? signUp(email, name, password) : signIn(name, password))
  }

  if (me && !busy) {
    const papers = allPapers()
    const quizzes = papers.reduce((sum, paper) => sum + paper.quizzes.length, 0)
    return (
      <main className="card single">
        <h1>Hello, {me.name}</h1>
        <p>Your account has {papers.length} {papers.length === 1 ? 'paper' : 'papers'} and {quizzes} {quizzes === 1 ? 'quiz' : 'quizzes'}. Sign in the same way on any phone or laptop to open them there.</p>
        <div className="actions">
          <a className="primary" href="#">See my papers</a>
          <button className="secondary" onClick={() => { setBusy(true); leave().then(onDone) }}>Sign out</button>
        </div>
      </main>
    )
  }

  const again = nameSignedOut()
  return (
    <main className="card single">
      <div className="ways">
        <a href="#signin" aria-current={creating ? undefined : 'page'} onClick={() => setProblem('')}>Sign in</a>
        <a href="#signup" aria-current={creating ? 'page' : undefined} onClick={() => setProblem('')}>Create account</a>
      </div>
      <h1>{creating ? 'Keep every paper you read' : 'Welcome back'}</h1>
      <p>{creating
        ? 'Your papers, briefs, quizzes and scores are saved to your account, so you can open them again on any phone or laptop.'
        : again ? `You were signed out, ${again}. Sign in again to see your saved papers.` : 'Sign in to see your saved papers.'}</p>
      <GoogleButton creating={creating} onSignIn={(credential) => void start(signInWithGoogle(credential))} />
      <form className="form" onSubmit={send}>
        {creating && (
          <>
            <label htmlFor="email">Email</label>
            <input id="email" type="email" autoComplete="email" maxLength={254} required value={email} onChange={(e) => setEmail(e.target.value)} />
          </>
        )}
        <label htmlFor="name">{creating ? 'Username' : 'Username or email'}</label>
        <input id="name" autoComplete="username" autoCapitalize="none" spellCheck={false} maxLength={254} required value={name} onChange={(e) => setName(e.target.value)} />
        <label htmlFor="password">Password</label>
        <div className="password">
          <input id="password" type={visible ? 'text' : 'password'} autoComplete={creating ? 'new-password' : 'current-password'} maxLength={200} required
            aria-describedby={creating ? 'password-help' : undefined} value={password} onChange={(e) => setPassword(e.target.value)} />
          <button type="button" aria-label={visible ? 'Hide the password' : 'Show the password'} onClick={() => setVisible(!visible)}>{visible ? 'Hide' : 'Show'}</button>
        </div>
        {creating && <p className="small" id="password-help">At least 8 characters. We can’t send you a new one, so choose one you will remember, and don’t use it anywhere else.</p>}
        {problem && <p className="note" role="alert">{problem}</p>}
        <button className="primary" disabled={busy}>{busy ? 'One moment' : creating ? 'Create my account' : 'Sign in'}</button>
      </form>
      <p className="small under">You don’t need an account to use PaperTrace. Without one, your papers are listed in this browser only. If you opened papers here as a guest, they move into your account when you sign in.</p>
    </main>
  )
}
