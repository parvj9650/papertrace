// One paper in the list on the home page.
import { useState } from 'react'
import { removePaper, scoreOf, showDate, type PaperRecord } from '../record'

export function PaperRow({ paper }: { paper: PaperRecord }) {
  const [sure, setSure] = useState(false)
  const [problem, setProblem] = useState('')
  const count = paper.quizzes.length
  const quizzes = `${count}\u00a0${count === 1 ? 'quiz' : 'quizzes'}` // \u00a0 is a space that never breaks the line
  const last = paper.quizzes.at(-1)

  if (sure) {
    return (
      <li>
        <p role="alert">{problem || `Remove “${paper.title}”${count > 0 ? ` and its ${quizzes}` : ''}?`}</p>
        <button autoFocus onClick={() => removePaper(paper.id).catch((error: Error) => setProblem(error.message))}>{problem ? 'Try again' : 'Remove'}</button>
        <button onClick={() => { setSure(false); setProblem('') }}>Keep</button>
      </li>
    )
  }
  return (
    <li>
      <a href={`#${paper.id}`}>
        <b>{paper.title || 'Untitled paper'}</b>
        <span>Opened {showDate(paper.opened)}. {last ? `${quizzes}, last score ${scoreOf(last)}\u00a0of\u00a0${last.answers.length}.` : 'No quiz yet.'}</span>
      </a>
      <button aria-label={`Remove ${paper.title}`} onClick={() => setSure(true)}>Remove</button>
    </li>
  )
}
