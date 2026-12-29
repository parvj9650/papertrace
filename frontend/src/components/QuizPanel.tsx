// The short quiz: one new question for each topic in the brief, then the result.
import { useState, type CSSProperties } from 'react'
import { checkAnswer } from '../api/client'
import { isRight, quizzesOf, scoreOf, type GivenAnswer } from '../record'
import type { Brief, NewQuiz } from '../types/papertrace'
import { AnswerList } from './AnswerList'
import { Loading, Problem } from './Messages'
import { QuestionCard } from './QuestionCard'

export type Quiz = NewQuiz & { answers: GivenAnswer[]; saved: boolean }

type Props = {
  brief: Brief
  quiz: Quiz | null
  problem: string
  onAnswer: (answer: GivenAnswer) => void
  onNew: () => void
  onMap: () => void
  onRecord: () => void
}

export function QuizPanel({ brief, quiz, problem, onAnswer, onNew, onMap, onRecord }: Props) {
  const [given, setGiven] = useState<GivenAnswer | null>(null) // saved when the student moves on

  if (problem) return <main className="card single"><Problem title="The quiz could not start" message={problem} onRetry={onNew} /></main>
  if (!quiz) return <main className="card single"><Loading text="Getting your new quiz" slow="The AI is writing questions you haven’t seen before. This can take up to a minute." /></main>

  const total = quiz.questions.length
  const number = quiz.answers.length
  if (number < total) {
    const question = quiz.questions[number]
    const topic = brief.topics[number]
    return (
      <main className="card single">
        <div className="steps" aria-hidden="true">{quiz.questions.map((q, i) => <span key={q.id} className={i < number ? 'done' : i === number ? 'now' : ''} />)}</div>
        {quiz.note && number === 0 && <p className="note">{quiz.note}</p>}
        <QuestionCard
          key={question.id}
          note={`Question ${number + 1} of ${total}`}
          text={question.text}
          options={question.options}
          onChoose={async (choice) => {
            const mark = await checkAnswer(brief.id, number, question.id, choice)
            setGiven({ topic: topic.title, page: topic.page, text: question.text, options: question.options, choice, right: mark.right, why: mark.why })
            return mark
          }}
          nextLabel={number + 1 < total ? 'Next question' : 'See my result'}
          onNext={() => given && onAnswer(given)}
        >
          <button className="link-button" onClick={onNew}>Start again with new questions</button>
        </QuestionCard>
      </main>
    )
  }

  const score = scoreOf(quiz)
  const before = quizzesOf(brief.id).at(quiz.saved ? -2 : -1)
  const change = before ? score - scoreOf(before) : 0
  return (
    <main className="card single">
      <div className="score">
        <div className="ring" style={{ '--share': score / total } as CSSProperties} aria-hidden="true"><span>{score}/{total}</span></div>
        <div>
          <h1>{score === total ? 'You got them all' : `You got ${score} of ${total}`}</h1>
          <p>{score === total ? 'You understood every topic in the brief.' : 'A wrong answer often means an earlier idea is missing. PaperTrace can find which one.'}</p>
          {change > 0 && <p>That is {change} more than last time.</p>}
        </div>
      </div>
      {!quiz.saved && <p className="note">Your browser is blocking storage, so this quiz is not in your record.</p>}
      <p className="small">Open a question to see the answer.</p>
      <AnswerList brief={brief} answers={quiz.answers} />
      <div className="actions">
        {quiz.answers.every(isRight)
          ? <button className="primary" onClick={onNew}>Take a new quiz</button>
          : <><button className="primary" onClick={onMap}>Find the idea I’m missing</button><button className="secondary" onClick={onNew}>Take a new quiz</button></>}
        <button className="secondary" onClick={onRecord}>See my record</button>
      </div>
    </main>
  )
}
