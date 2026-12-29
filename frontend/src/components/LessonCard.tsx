// A short lesson about one idea, with a link to the page it is on.
import { useState } from 'react'
import type { Brief, Lesson } from '../types/papertrace'
import { MathText } from './MathText'
import { PageLink } from './PageLink'

type Props = { brief: Brief; lesson: Lesson; isGap: boolean; blocks?: string; onTest: () => void }

export function LessonCard({ brief, lesson, isGap, blocks, onTest }: Props) {
  return (
    <>
      {isGap && <span className="chip">This is your gap</span>}
      <h2>{lesson.name}</h2>
      {blocks && <p className="small">{blocks} builds on this, so learn this first.</p>}
      <p><MathText text={lesson.idea} /></p>
      {/^softmax$/i.test(lesson.name) ? <SoftmaxPicture /> : (
        <>
          <h3>Example</h3>
          <p><MathText text={lesson.example} /></p>
        </>
      )}
      <p className="small lesson-page">
        {lesson.page
          ? <>Read it in the paper: <PageLink brief={brief} page={lesson.page} /></>
          : lesson.used_on
            ? <>Background idea. The paper uses it but doesn’t explain it: <PageLink brief={brief} page={lesson.used_on} /></>
            : 'The page for this idea could not be confirmed.'}
      </p>
      <button className="primary" onClick={onTest}>I’ve got it. Test me</button>
    </>
  )
}

/** Three scores become three shares. Moving the slider makes the scores larger. */
function SoftmaxPicture() {
  const [times, setTimes] = useState(1)
  const scores = [1, 2, 3]
  const raised = scores.map((s) => Math.exp(s * times))
  const total = raised.reduce((a, b) => a + b)
  return (
    <div className="softmax">
      <div className="bars">
        {raised.map((r, i) => (
          <div className="bar" key={i}>
            <span>{Math.round((r / total) * 100)}%</span>
            <div style={{ height: (r / total) * 130 }} />
          </div>
        ))}
      </div>
      <div className="scores small">{scores.map((s) => <span key={s}>score {s * times}</span>)}</div>
      <label className="small">
        {times === 1 ? 'Drag to make the scores larger' : `Scores are ${times} times larger`}
        <input type="range" min={1} max={4} step={0.5} value={times} onChange={(e) => setTimes(Number(e.target.value))} />
      </label>
    </div>
  )
}
