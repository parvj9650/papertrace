// The student's record on one paper: every quiz, the score over time, and the topics to read again.
import { useState, type CSSProperties } from 'react'
import { deleteQuizzes, isRight, quizzesOf, scoreOf, showDate } from '../record'
import { account } from '../session'
import type { Brief } from '../types/papertrace'
import { AnswerList } from './AnswerList'
import { PageLink } from './PageLink'

const SHOWN = 12 // bars in the chart

export function RecordView({ brief, onQuiz }: { brief: Brief; onQuiz: () => void }) {
  const quizzes = quizzesOf(brief.id)
  const [open, setOpen] = useState<number | null>(null)
  const [sure, setSure] = useState(false)
  const [problem, setProblem] = useState('')

  if (quizzes.length === 0) {
    return (
      <main className="card single">
        <h1>Your record</h1>
        <p>You have not finished a quiz on this paper yet. Every quiz you finish is saved here, with your score and all your answers.</p>
        <button className="primary" onClick={onQuiz}>Take the first quiz</button>
      </main>
    )
  }

  const share = (quiz: (typeof quizzes)[number]) => scoreOf(quiz) / quiz.answers.length
  const percent = (part: number) => `${Math.round(part * 100)}%`
  const shares = quizzes.map(share)
  const first = Math.max(quizzes.length - SHOWN, 0)
  const topics = brief.topics.map((topic) => {
    const answers = quizzes.flatMap((quiz) => quiz.answers).filter((a) => a.topic === topic.title)
    return { ...topic, asked: answers.length, right: answers.filter(isRight).length }
  }).filter((t) => t.asked > 0).sort((a, b) => a.right / a.asked - b.right / b.asked)

  function show(number: number) {
    setOpen(number)
    requestAnimationFrame(() => document.getElementById(`quiz-${number}`)?.scrollIntoView({ block: 'center' }))
  }

  return (
    <main className="card record">
      <h1>Your record</h1>
      <dl className="facts">
        <div><dt>Quizzes taken</dt><dd>{quizzes.length}</dd></div>
        <div><dt>Latest score</dt><dd>{percent(shares.at(-1)!)}</dd></div>
        <div><dt>Best score</dt><dd>{percent(Math.max(...shares))}</dd></div>
        <div><dt>Average</dt><dd>{percent(shares.reduce((a, b) => a + b) / shares.length)}</dd></div>
      </dl>

      <h2>Your score over time</h2>
      <div className="chart">
        {quizzes.slice(first).map((quiz, i) => (
          <button key={quiz.date} onClick={() => show(first + i)} aria-label={`Quiz ${first + i + 1}: ${scoreOf(quiz)} of ${quiz.answers.length}. Show the answers.`}>
            <span>{scoreOf(quiz)}/{quiz.answers.length}</span>
            <span className="column" style={{ '--share': share(quiz) } as CSSProperties} />
            <span>{first + i + 1}</span>
          </button>
        ))}
      </div>

      <h2>Your topics, weakest first</h2>
      <ul className="strengths">
        {topics.map((t) => (
          <li key={t.title}>
            <span>{t.title} <PageLink brief={brief} page={t.page} /></span>
            <span className="track" aria-hidden="true"><span style={{ '--share': t.right / t.asked } as CSSProperties} /></span>
            <span>{t.right} of {t.asked} right</span>
          </li>
        ))}
      </ul>

      <h2>Every quiz</h2>
      {quizzes.map((quiz, i) => (
        <details key={quiz.date} id={`quiz-${i}`} className="quiz" open={open === i} onToggle={(e) => { if (e.currentTarget.open) setOpen(i); else if (open === i) setOpen(null) }}>
          <summary><b>Quiz {i + 1}</b><span>{showDate(quiz.date)}</span><span>{scoreOf(quiz)} of {quiz.answers.length} right</span></summary>
          <AnswerList brief={brief} answers={quiz.answers} />
        </details>
      )).reverse()}

      <div className="actions">
        <button className="primary" onClick={onQuiz}>Take a new quiz</button>
        {sure
          ? <><button className="secondary danger" onClick={() => deleteQuizzes(brief.id).catch((error: Error) => setProblem(error.message))}>Yes, delete all {quizzes.length}</button><button className="secondary" onClick={() => setSure(false)}>Keep them</button></>
          : <button className="secondary" onClick={() => setSure(true)}>Delete this record</button>}
      </div>
      {problem && <p className="note" role="alert">{problem}</p>}
      <p className="small">{account()
        ? 'Your record is saved in your account. Sign in on any device to see it.'
        : <>Your record is saved in this browser only. <a href="#signup">Create an account</a> to see it on any device.</>}</p>
    </main>
  )
}
