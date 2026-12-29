// The brief: what the paper is about, its important topics and its important formulas.
import type { Brief } from '../types/papertrace'
import { Formula, MathText } from './MathText'
import { PageLink } from './PageLink'

type Props = { brief: Brief; onQuiz: () => void; onMap: () => void }

export function BriefView({ brief, onQuiz, onMap }: Props) {
  return (
    <main className="sheet">
      <div className="cover">
        <h1>{brief.title}</h1>
        <p className="lead"><MathText text={brief.about} /></p>
        <div className="actions">
          <button className="primary" onClick={onQuiz}>Start a quiz</button>
          <button className="secondary" onClick={() => window.print()}>Print the brief</button>
        </div>
      </div>

      <div className="inside">
        <h2>Important topics</h2>
        <ol className="topics">
          {brief.topics.map((topic, i) => (
            <li key={i}>
              <h3>{topic.title} <PageLink brief={brief} page={topic.page} /></h3>
              <p><MathText text={topic.summary} /></p>
            </li>
          ))}
        </ol>

        <h2>Important formulas</h2>
        {brief.formulas.length === 0 && <p>This paper has no key formulas.</p>}
        <div className="formulas">
          {brief.formulas.map((formula, i) => (
            <section key={i}>
              <h3>{formula.name} <PageLink brief={brief} page={formula.page} /></h3>
              <Formula latex={formula.latex} block />
              <p><MathText text={formula.meaning} /></p>
              <dl>
                {formula.symbols.map((s, k) => (
                  <div key={k}><dt><Formula latex={s.symbol} /></dt><dd><MathText text={s.meaning} /></dd></div>
                ))}
              </dl>
            </section>
          ))}
        </div>

        <div className="next">
          <h2>Check what you understood</h2>
          <p>{brief.topics.length} questions, one for each topic, and new ones every time. If you miss one, PaperTrace finds the idea behind it.</p>
          <div className="actions">
            <button className="primary" onClick={onQuiz}>Start a quiz</button>
            <button className="secondary" onClick={onMap}>Open the concept map</button>
          </div>
        </div>
      </div>
    </main>
  )
}
