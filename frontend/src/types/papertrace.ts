// The shape of the data that the server sends. It matches backend/app/routers.

export type Progress = {
  id: string
  state: 'reading' | 'thinking' | 'ready' | 'needs_key' | 'failed'
  message: string
  pages: number | null
}

export type Topic = {
  title: string
  summary: string
  page: number | null // null when the page could not be confirmed
}

export type Formula = {
  name: string
  latex: string
  page: number | null
  meaning: string
  symbols: { symbol: string; meaning: string }[]
}

export type Brief = {
  id: string
  title: string
  about: string
  page_count: number
  pdf: string | null // a web address for the demo paper, null for an uploaded one
  topics: Topic[]
  formulas: Formula[]
}

export type Concept = {
  id: string
  name: string
  page: number | null // null when the paper uses the idea but doesn't explain it
  used_on: number | null
  needs: string[]
  x: number
  y: number
}

export type NewQuiz = {
  questions: { id: string; text: string; options: string[] }[] // one for each topic
  note: string | null // set when some questions had to repeat
}

export type Mark = { correct: boolean; right: number; why: string }

export type Status = 'passed' | 'likely' | 'missed' | 'blocked' | 'unknown'

export type Answer = { concept: string; question: string; choice: number }

export type Lesson = { id: string; name: string; idea: string; example: string; page: number | null; used_on: number | null }

export type Question = {
  concept: string
  question: string // its id
  text: string
  options: string[]
  reason: 'start' | 'next' | 'trace' | 'retry' | 'check' | 'clicked'
  because: string | null
}

export type Step = {
  status: Record<string, Status>
  last: Mark | null
  lesson: Lesson | null
  question: Question | null
}
