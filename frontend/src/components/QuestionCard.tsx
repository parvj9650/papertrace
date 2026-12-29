// One question with four options. The short quiz and the gap-finder both use it.
import { useEffect, useEffectEvent, useState, type ReactNode } from 'react'
import type { Mark } from '../types/papertrace'
import { MathText } from './MathText'

type Props = {
  note: string
  text: string
  options: string[]
  onChoose: (choice: number) => Promise<Mark>
  nextLabel: string
  onNext: () => void
  children?: ReactNode // shown under the options until an answer is chosen
}

export function QuestionCard({ note, text, options, onChoose, nextLabel, onNext, children }: Props) {
  const [choice, setChoice] = useState<number | null>(null)
  const [mark, setMark] = useState<Mark | null>(null)
  const [problem, setProblem] = useState('')

  async function choose(i: number) {
    setChoice(i)
    setProblem('')
    try {
      setMark(await onChoose(i))
    } catch (error) {
      setChoice(null) // let the student try again
      setProblem((error as Error).message)
    }
  }

  // A to D on the keyboard choose an answer. Enter then presses the next button, because it has the focus.
  const onKey = useEffectEvent((event: KeyboardEvent) => {
    const i = 'abcd'.indexOf(event.key.toLowerCase())
    if (choice === null && i >= 0 && i < options.length && !event.ctrlKey && !event.metaKey && !event.altKey) choose(i)
  })
  useEffect(() => {
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  function look(i: number) {
    if (mark && i === mark.right) return 'option right'
    if (mark && i === choice) return 'option wrong'
    return i === choice ? 'option chosen' : 'option'
  }

  return (
    <>
      <p className="small">{note}</p>
      <h2><MathText text={text} /></h2>
      <div className="options">
        {options.map((option, i) => (
          <button key={i} className={look(i)} disabled={choice !== null} onClick={() => choose(i)}><span><MathText text={option} /></span></button>
        ))}
      </div>
      {choice === null && children}
      <div aria-live="polite">
        {problem && <p className="note">{problem}</p>}
        {mark && (
          <>
            <p className={mark.correct ? 'verdict good' : 'verdict bad'}>{mark.correct ? 'Correct' : 'Not quite'}</p>
            <p><MathText text={mark.why} /></p>
          </>
        )}
      </div>
      {mark && <button className="primary" autoFocus onClick={onNext}>{nextLabel}</button>}
    </>
  )
}
