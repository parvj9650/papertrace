// The concept map with a card beside it. After a missed topic, the card finds the missing idea.
import { useCallback, useEffect, useState } from 'react'
import { findGap, getMap } from '../api/client'
import { rememberSeen, seenIn } from '../record'
import type { Answer, Brief, Concept, Question, Step } from '../types/papertrace'
import { ConceptMap } from './ConceptMap'
import { LessonCard } from './LessonCard'
import { Loading, Problem } from './Messages'
import { PageLink } from './PageLink'
import { QuestionCard } from './QuestionCard'

type Props = { brief: Brief; missed: number[]; answers: Answer[]; onAnswers: (answers: Answer[]) => void }

export function MapPanel({ brief, missed, answers, onAnswers }: Props) {
  const [concepts, setConcepts] = useState<Concept[]>([])
  const [step, setStep] = useState<Step | null>(null) // what the card shows
  const [after, setAfter] = useState<Step | null>(null) // what comes next, once a question is answered
  const [count, setCount] = useState(0) // goes up at every step, so each question starts fresh
  const [testing, setTesting] = useState(false)
  const [problem, setProblem] = useState('')

  const go = useCallback((next: Step) => {
    if (next.question) rememberSeen(brief.id, [next.question.question])
    setStep(next)
    setAfter(null)
    setCount((n) => n + 1)
    setTesting(!next.lesson || next.question?.reason === 'clicked')
    setProblem('')
  }, [brief.id])

  function open() {
    let left = false
    Promise.all([getMap(brief.id), findGap(brief.id, missed, answers, seenIn(brief.id))])
      .then(([map, first]) => {
        if (left) return
        setConcepts(map)
        go(first)
      })
      .catch((error: Error) => { if (!left) setProblem(error.message) })
    return () => { left = true }
  }
  // Runs once when the map opens. Later steps come from the buttons.
  // oxlint-disable-next-line react-hooks/exhaustive-deps
  useEffect(open, [])

  const pick = (id: string) => findGap(brief.id, missed, answers, seenIn(brief.id), id).then(go).catch((error: Error) => setProblem(error.message))

  async function choose(question: Question, choice: number) {
    const all = [...answers, { concept: question.concept, question: question.question, choice }]
    const next = await findGap(brief.id, missed, all, seenIn(brief.id))
    onAnswers(all)
    setAfter(next)
    return next.last!
  }

  if (!step) {
    return (
      <main className="card single">
        {problem ? <Problem title="The map could not be opened" message={problem} onRetry={() => { setProblem(''); open() }} /> : <Loading text="Opening the map" slow="The server may be waking up. This can take about a minute." />}
      </main>
    )
  }

  const name = (id: string | null) => concepts.find((c) => c.id === id)?.name ?? ''
  const shown = after ?? step
  const gap = shown.lesson && shown.question?.reason === 'check' ? shown.lesson.id : null
  const { lesson, question } = step
  const settled = Object.values(shown.status).filter((s) => s !== 'unknown' && s !== 'blocked').length
  const blocks = concepts.find((c) => step.status[c.id] === 'missed' && c.id !== lesson?.id)?.name

  const note = question && {
    start: 'First idea.',
    next: 'Next idea.',
    trace: `You missed ${name(question.because)}. Checking what it needs.`,
    retry: `Back to ${name(question.concept)}. Try it again.`,
    check: `Let’s check ${name(question.concept)} again.`,
    clicked: `You picked ${name(question.concept)}.`,
  }[question.reason]

  return (
    <main className="with-map">
      <section>
        <ConceptMap concepts={concepts} status={shown.status} gap={gap} asking={testing && !after ? question?.concept ?? null : null} onPick={pick} />
        <p className="settled">{settled} of {concepts.length} ideas checked</p>
        <p className="hint">Click any idea to be quizzed on it. Arrows go from an idea to what builds on it. A dashed box is a background idea the paper doesn’t explain. Drag to move the map.</p>
      </section>

      <section className="card">
        {problem && <p className="note" role="alert">{problem}</p>}
        {lesson && !testing ? (
          <LessonCard brief={brief} lesson={lesson} isGap={question?.reason === 'check'} blocks={question?.reason === 'check' ? blocks : undefined} onTest={() => setTesting(true)} />
        ) : question ? (
          <QuestionCard
            key={count}
            note={note!}
            text={question.text}
            options={question.options}
            onChoose={(choice) => choose(question, choice)}
            nextLabel={after?.lesson ? 'Show me what to learn' : after?.question ? 'Next question' : 'Continue'}
            onNext={() => after && go(after)}
          >
            {lesson && <button className="link-button" onClick={() => setTesting(false)}>{question.reason === 'clicked' ? 'Explain it to me first' : 'Show the lesson again'}</button>}
          </QuestionCard>
        ) : missed.length > 0 ? (
          <>
            <span className="chip done">No gaps left</span>
            <h2>You’re ready to read on</h2>
            <p>You know the ideas behind the topics you missed. Now read those topics again:</p>
            <ul className="again">{missed.map((t) => <li key={t}>{brief.topics[t].title} <PageLink brief={brief} page={brief.topics[t].page} /></li>)}</ul>
            <p>You can also click any other idea on the map to test yourself.</p>
          </>
        ) : answers.length > 0 ? (
          <>
            <span className="chip done">No gap here</span>
            <h2>Pick another idea</h2>
            <p>You know this one, and probably everything it is built on. Click any other idea on the map to test yourself.</p>
          </>
        ) : (
          <>
            <h2>This is how the ideas connect</h2>
            <p>Start on the left with the basic ideas and move right. Click an idea to test yourself or have it explained.</p>
            <p>If you get one wrong, PaperTrace checks what it is built on until it finds the first idea you’re missing.</p>
          </>
        )}
      </section>
    </main>
  )
}
