// The student's papers, every finished quiz, and which questions were already asked.
// The browser always keeps a copy, so the list opens at once. With an account, every change also goes to the server.
import { deleteSavedPaper, deleteSavedQuizzes, getSavedPapers, savePaper, ServerError, signOut, type Session } from './api/client'
import { account, changed, setSession } from './session'

export type GivenAnswer = {
  topic: string
  page: number | null
  text: string
  options: string[]
  choice: number
  right: number
  why: string
}
export type FinishedQuiz = { date: string; answers: GivenAnswer[] }
export type PaperRecord = { id: string; title: string; opened: string; seen: string[]; quizzes: FinishedQuiz[]; unsent?: boolean }
type Papers = Record<string, PaperRecord>

const GUEST = 'papertrace-record'
const place = () => { const me = account(); return me ? `${GUEST}-${me.name}` : GUEST } // each account has its own copy

function load(from = place()): Papers {
  try {
    return JSON.parse(localStorage.getItem(from) ?? '{}')
  } catch {
    return {} // the browser blocks storage, or the record is damaged
  }
}

/** Returns false if the browser would not save it. */
function store(papers: Papers): boolean {
  try {
    localStorage.setItem(place(), JSON.stringify(papers))
    return true
  } catch {
    return false
  } finally {
    changed()
  }
}

/** Change one paper here, and send what is new to the account. */
function change(id: string, update: (paper: PaperRecord) => Partial<PaperRecord>, news?: Partial<PaperRecord>): boolean {
  const all = load()
  const old = all[id] ?? { id, title: '', opened: new Date().toISOString(), seen: [], quizzes: [] }
  const paper = { ...old, ...update(old) }
  const saved = store({ ...all, [id]: paper })
  if (news && account()) send(id, { title: paper.title, opened: paper.opened, ...news })
  return saved
}

export const allPapers = () => Object.values(load()).sort((a, b) => b.opened.localeCompare(a.opened))
export const quizzesOf = (id: string) => load()[id]?.quizzes ?? []
export const seenIn = (id: string) => load()[id]?.seen ?? []

export const rememberPaper = (id: string, title: string) => change(id, () => ({ title, opened: new Date().toISOString() }), {})
export const rememberSeen = (id: string, questions: string[]) =>
  change(id, ({ seen }) => ({ seen: [...seen.filter((q) => !questions.includes(q)), ...questions].slice(-1000) }), { seen: questions }) // the newest last
export function saveQuiz(id: string, answers: GivenAnswer[]) {
  const quiz = { date: new Date().toISOString(), answers }
  return change(id, ({ quizzes }) => ({ quizzes: [...quizzes, quiz] }), { quizzes: [quiz] })
}

export async function deleteQuizzes(id: string) {
  if (account()) await inOrder(() => deleteSavedQuizzes(id))
  change(id, () => ({ quizzes: [] }))
}
export async function removePaper(id: string) {
  if (account()) await inOrder(() => deleteSavedPaper(id))
  const { [id]: _, ...others } = load()
  store(others)
}

export const isRight = (answer: GivenAnswer) => answer.choice === answer.right
export const scoreOf = (quiz: { answers: GivenAnswer[] }) => quiz.answers.filter(isRight).length
export const showDate = (date: string) => new Date(date).toLocaleString(undefined, { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' })

// ---- the account ----

let edits = 0
let problem = ''
/** Why the saved papers could not be loaded, or nothing. */
export const syncProblem = () => (account() ? problem : '')

// One request at a time, so that the server gets every change in the order it was made.
let queue: Promise<unknown> = Promise.resolve()
function inOrder<T>(job: () => Promise<T>): Promise<T> {
  const result = queue.then(job)
  queue = result.catch(noteProblem)
  return result
}

/** The session ended on the server. Keep the name and this browser's copy, and ask the student to sign in again. */
function noteProblem(error: unknown) {
  const me = account()
  if (me && error instanceof ServerError && error.status === 401) setSession({ name: me.name, token: '' })
}

function send(id: string, news: Partial<PaperRecord>) {
  const me = account()
  edits += 1
  inOrder(async () => {
    if (account()?.token === me?.token) await savePaper(id, news)
  }).catch(() => {
    if (load()[id]) change(id, () => ({ unsent: true })) // sync() sends it again
  })
}

/** Send what could not be sent before, then get the newest list, with what was done on other devices. */
export function sync(): Promise<void> {
  if (!account()) return Promise.resolve()
  return inOrder(async () => {
    const me = account()
    if (!me) return
    for (const paper of Object.values(load()).filter((p) => p.unsent)) {
      try {
        await savePaper(paper.id, paper)
        change(paper.id, () => ({ unsent: false }))
      } catch (error) {
        if (!(error instanceof ServerError && error.status === 422)) throw error // 422: this copy is damaged, so it stays in this browser only
      }
    }
    const before = edits
    const papers = await getSavedPapers()
    if (account()?.token !== me.token) return
    problem = ''
    const damaged = Object.values(load()).filter((p) => p.unsent)
    if (edits === before) store(Object.fromEntries([...papers, ...damaged].map((p) => [p.id, p])))
    else void sync() // something changed meanwhile, so this list is already old
  }).catch((error: Error) => {
    problem = error.message
    changed()
  })
}

/** Call this with signUp(...), signIn(...) or signInWithGoogle(...). */
export async function enter(signingIn: Promise<Session>) {
  const me = await signingIn
  const guest = load(GUEST)
  setSession(me)
  // What this student did here as a guest moves into the account.
  const mine = load()
  for (const paper of Object.values(guest)) {
    const old = mine[paper.id]
    const dates = new Set(old?.quizzes.map((q) => q.date))
    mine[paper.id] = {
      ...paper,
      title: paper.title || old?.title || '',
      opened: (old && old.opened > paper.opened ? old.opened : paper.opened) || new Date().toISOString(),
      seen: [...new Set([...(old?.seen ?? []), ...paper.seen])],
      quizzes: [...(old?.quizzes ?? []), ...paper.quizzes.filter((q) => !dates.has(q.date))],
      unsent: true,
    }
  }
  if (store(mine)) localStorage.removeItem(GUEST)
  changed()
  await sync()
}

/** Someone else may use this browser next, so its copy goes too, but only if the server has everything. */
export async function leave() {
  await sync()
  const me = account()
  if (!me) return
  const here = place()
  const allSent = !problem && !Object.values(load()).some((p) => p.unsent)
  await signOut().catch(() => {})
  setSession(null)
  if (allSent) localStorage.removeItem(here)
}
