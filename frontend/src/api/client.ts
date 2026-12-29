// Every call to the FastAPI server is in this file.
import type { PaperRecord } from '../record'
import { account } from '../session'
import type { Answer, Brief, Concept, Mark, NewQuiz, Progress, Step } from '../types/papertrace'

const API: string = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'
const ON_THIS_LAPTOP = /localhost|127\.0\.0\.1/.test(API)
const MAX_MB = 20
const MAX_WAIT = 120_000 // 2 minutes

/** The server answered, but not with what we asked for. */
export class ServerError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

/** Every error the student sees has a message that says what happened and what to do. */
async function call<T>(path: string, options?: RequestInit): Promise<T> {
  let reply: Response
  const token = account()?.token
  try {
    const headers = { ...options?.headers, ...(token && { Authorization: `Bearer ${token}` }) }
    reply = await fetch(API + path, { signal: AbortSignal.timeout(MAX_WAIT), ...options, headers })
  } catch (error) {
    if ((error as Error).name === 'AbortError') throw error
    if ((error as Error).name === 'TimeoutError') throw new Error('The server is taking too long to answer. Please try again.')
    if (!ON_THIS_LAPTOP && !navigator.onLine) throw new Error('You are offline. Check your internet connection, then try again.')
    throw new Error(ON_THIS_LAPTOP
      ? 'The PaperTrace server is not running. Run app.py again and keep its window open, then try again.'
      : 'The PaperTrace server did not answer. It may still be waking up. Wait a minute, then try again.')
  }
  if (!reply.ok) {
    const problem = await reply.json().catch(() => null)
    throw new ServerError(typeof problem?.detail === 'string' ? problem.detail : 'The server had a problem. Please try again in a moment.', reply.status)
  }
  return reply.json()
}

function post<T>(path: string, body: unknown): Promise<T> {
  return call(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
}

/** cancelled is the signal from the Cancel button. */
export async function uploadPdf(file: File, cancelled: AbortSignal): Promise<Progress> {
  // Check here first, so nobody waits for an upload that can't work.
  if (!/\.pdf$/i.test(file.name) && file.type !== 'application/pdf') throw new Error(`“${file.name}” is not a PDF. Save or print it as a PDF, then choose that file.`)
  if (file.size === 0) throw new Error(`“${file.name}” is empty. Download it again, then choose the new copy.`)
  if (file.size > MAX_MB * 1024 * 1024) throw new Error(`“${file.name}” is ${Math.ceil(file.size / 1024 / 1024)} MB, and the limit is ${MAX_MB} MB. Make it smaller, or upload only the pages you need.`)
  const form = new FormData()
  form.append('file', file)
  // Older browsers can't join two signals. There, only the Cancel button stops an upload.
  const signal = AbortSignal.any ? AbortSignal.any([cancelled, AbortSignal.timeout(MAX_WAIT)]) : cancelled
  return call('/papers/upload', { method: 'POST', body: form, signal })
}

export const cancelUpload = (paper: string) => call(`/papers/${paper}/cancel`, { method: 'POST' })
export const getProgress = (paper: string) => call<Progress>(`/papers/${paper}/status`)
export const getBrief = (paper: string) => call<Brief>(`/papers/${paper}`)
export const getMap = (paper: string) => call<Concept[]>(`/papers/${paper}/map`)
export const newQuiz = (paper: string, seen: string[]) => post<NewQuiz>('/quiz/new', { paper, seen })
export const checkAnswer = (paper: string, topic: number, question: string, choice: number) => post<Mark>('/quiz/answer', { paper, topic, question, choice })
export const findGap = (paper: string, missed_topics: number[], answers: Answer[], seen: string[], clicked: string | null = null) =>
  post<Step>('/quiz/trace', { paper, missed_topics, answers, seen, clicked })

export type Session = { name: string; token: string }
export const signUp = (email: string, name: string, password: string) => post<Session>('/account/signup', { email, name, password })
export const signIn = (nameOrEmail: string, password: string) => post<Session>('/account/signin', { name: nameOrEmail, password })
export const signInWithGoogle = (credential: string) => post<Session>('/account/google', { credential })
export const getGoogleId = () => call<{ client_id: string }>('/account/google')
export const signOut = () => post('/account/signout', {})
export const getSavedPapers = () => call<PaperRecord[]>('/account/papers')
export const savePaper = (paper: string, { title, opened, seen, quizzes }: Partial<PaperRecord>) => post(`/account/papers/${paper}`, { title, opened, seen, quizzes })
export const deleteSavedPaper = (paper: string) => call(`/account/papers/${paper}`, { method: 'DELETE' })
export const deleteSavedQuizzes = (paper: string) => call(`/account/papers/${paper}/quizzes`, { method: 'DELETE' })

/** A link that opens the PDF at one page. */
export const pageLink = (brief: Pick<Brief, 'id' | 'pdf'>, page: number) => `${brief.pdf ?? `${API}/papers/${brief.id}/pdf`}#page=${page}`
