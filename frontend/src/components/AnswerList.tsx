// The questions of one quiz. Open one to see the answers.
import { isRight, type GivenAnswer } from '../record'
import type { Brief } from '../types/papertrace'
import { MathText } from './MathText'
import { PageLink } from './PageLink'

export function AnswerList({ brief, answers }: { brief: Brief; answers: GivenAnswer[] }) {
  return (
    <ul className="answers">
      {answers.map((a, i) => (
        <li key={i} className={isRight(a) ? 'good' : 'bad'}>
          <details>
            <summary>
              <span className="tick" aria-hidden="true">{isRight(a) ? '✓' : '✕'}</span>
              <span><MathText text={a.text} /><span className="small">{a.topic}<span className="hidden">{isRight(a) ? ', correct' : ', missed'}</span></span></span>
            </summary>
            {!isRight(a) && <p>You chose: <MathText text={a.options[a.choice]} /></p>}
            <p>Right answer: <b><MathText text={a.options[a.right]} /></b></p>
            <p><MathText text={a.why} /> <PageLink brief={brief} page={a.page} /></p>
          </details>
        </li>
      ))}
    </ul>
  )
}
