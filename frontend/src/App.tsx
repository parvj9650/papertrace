// Joins the screens: the home page, the account, then the brief, quiz, concept map and record of one paper.
import { useCallback, useEffect, useState } from 'react'
import { getBrief, newQuiz } from './api/client'
import { AccountView } from './components/AccountView'
import { BriefView } from './components/BriefView'
import { Home } from './components/Home'
import { MapPanel } from './components/MapPanel'
import { Loading, Problem } from './components/Messages'
import { QuizPanel, type Quiz } from './components/QuizPanel'
import { RecordView } from './components/RecordView'
import { TermsView } from './components/TermsView'
import { isRight, rememberPaper, rememberSeen, saveQuiz, seenIn, sync, type GivenAnswer } from './record'
import { account, useChanges } from './session'
import type { Answer, Brief } from './types/papertrace'

const SCREENS = { brief: 'Brief', quiz: 'Quiz', map: 'Concept map', record: 'My record' }
type Screen = keyof typeof SCREENS

// The open paper is kept in the address (localhost:5173/#demo), so reload and Back work. These are the addresses that are not papers:
const ACCOUNT = ['signin', 'signup', 'account']
const OVERLAY = ['terms', ...ACCOUNT]
const paperInAddress = () => window.location.hash.slice(1)
const openPaper = (paper: string) => { window.location.hash = paper }
let lastPage = ''

export default function App() {
  const [paper, setPaper] = useState(paperInAddress)
  useChanges()

  // Get what was done on other devices, when the page opens and each time the student goes somewhere else.
  useEffect(() => { void sync() }, [paper])

  useEffect(() => {
    const update = () => {
      const next = paperInAddress()
      setPaper((current) => {
        if (OVERLAY.includes(next) && !OVERLAY.includes(current)) lastPage = current
        return next
      })
      window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', update)
    return () => window.removeEventListener('hashchange', update)
  }, [])

  if (paper === 'terms') return <><Header termsOpen /><TermsView /><TitleBlock cells={['Terms & conditions']} /></>
  if (ACCOUNT.includes(paper)) return <><Header accountOpen /><AccountView creating={paper === 'signup'} onDone={() => openPaper('')} /><TitleBlock cells={['Your account']} /></>
  if (!paper) return <><Header /><Home onReady={openPaper} /><TitleBlock cells={['Decode the boring']} /></>
  return <Paper key={paper} id={paper} /> // the key makes React start fresh when another paper is opened
}

function Header({
  children,
  termsOpen = false,
  accountOpen = false,
}: {
  children?: React.ReactNode
  termsOpen?: boolean
  accountOpen?: boolean
}) {
  const name = account()?.name
  const toggleTerms = (event: React.MouseEvent<HTMLAnchorElement>) => {
    event.preventDefault()
    if (termsOpen) {
      openPaper(lastPage)
    } else {
      const current = paperInAddress()
      if (!OVERLAY.includes(current)) lastPage = current
      openPaper('terms')
    }
  }
  const toggleAccount = (event: React.MouseEvent<HTMLAnchorElement>) => {
    event.preventDefault()
    if (accountOpen) {
      openPaper(lastPage)
    } else {
      const current = paperInAddress()
      if (!OVERLAY.includes(current)) lastPage = current
      openPaper(name ? 'account' : 'signin')
    }
  }
  return (
    <header>
      <a className="logo" href="#">
        <svg viewBox="0 0 32 32" aria-hidden="true">
          <path d="M16 2 30 10 16 18 2 10Z" fill="currentColor" /><path d="M2 16 16 24 30 16" />
          <path className="missing" d="M2 22 16 30 30 22" />
        </svg>
        PaperTrace
      </a>
      {children}
      <div className="side">
        {children && <a href="#">All papers</a>}
        <a
          className={termsOpen ? 'terms-link active' : 'terms-link'}
          href={termsOpen ? `#${lastPage}` : '#terms'}
          aria-pressed={termsOpen}
          onClick={toggleTerms}
        >
          Terms &amp; Conditions
        </a>
        {name ? (
          <a
            className={accountOpen ? 'who active' : 'who'}
            href={accountOpen ? `#${lastPage}` : '#account'}
            aria-pressed={accountOpen}
            onClick={toggleAccount}
            title={`Signed in as ${name}`}
          >
            <svg className="user-icon" viewBox="0 0 24 24" aria-hidden="true">
              <circle cx="12" cy="8" r="4" />
              <path d="M4 20c0-4 3.6-7 8-7s8 3 8 7" />
            </svg>
            <span>{name}</span>
          </a>
        ) : (
          <a
            className={accountOpen ? 'active' : undefined}
            href={accountOpen ? `#${lastPage}` : '#signin'}
            aria-pressed={accountOpen}
            onClick={toggleAccount}
          >
            Sign in
          </a>
        )}
      </div>
    </header>
  )
}

/** The label in the corner of the page, like on a technical drawing. */
function TitleBlock({ cells }: { cells: string[] }) {
  return <footer><b>PaperTrace</b>{cells.map((cell) => <span key={cell}>{cell}</span>)}</footer>
}

function Paper({ id }: { id: string }) {
  const [brief, setBrief] = useState<Brief | null>(null)
  const [problem, setProblem] = useState('')
  const [screen, setScreen] = useState<Screen>('brief')
  const [quiz, setQuiz] = useState<Quiz | null>(null)
  const [quizProblem, setQuizProblem] = useState('')
  const [answers, setAnswers] = useState<Answer[]>([]) // the questions on the map

  const open = useCallback(() => {
    getBrief(id).then((paper) => {
      setBrief(paper)
      rememberPaper(id, paper.title)
    }).catch((error: Error) => setProblem(error.message))
  }, [id])
  useEffect(open, [open])

  function show(next: Screen) {
    if (next === 'quiz' && !quiz) return startQuiz()
    setScreen(next)
    window.scrollTo(0, 0)
  }

  function startQuiz() {
    setQuiz(null)
    setQuizProblem('')
    setAnswers([])
    setScreen('quiz')
    window.scrollTo(0, 0)
    newQuiz(id, seenIn(id)).then((fresh) => {
      rememberSeen(id, fresh.questions.map((q) => q.id))
      setQuiz({ ...fresh, answers: [], saved: true })
    }).catch((error: Error) => setQuizProblem(error.message))
  }

  function answerQuiz(answer: GivenAnswer) {
    if (!quiz) return
    const all = [...quiz.answers, answer]
    const saved = all.length < quiz.questions.length || saveQuiz(id, all)
    setQuiz({ ...quiz, answers: all, saved })
  }

  if (!brief) {
    return (
      <>
        <Header />
        <main className="card single">
          {problem
            ? <Problem title="This paper could not be opened" message={problem} onRetry={() => { setProblem(''); open() }}><p><a href="#">Choose a PDF</a></p></Problem>
            : <Loading text="Opening the brief" slow="The server may be waking up. This can take about a minute." />}
        </main>
      </>
    )
  }

  const missed = quiz?.answers.flatMap((a, topic) => (isRight(a) ? [] : [topic])) ?? []
  const quizDone = quiz !== null && quiz.answers.length === quiz.questions.length
  return (
    <>
      <Header>
        <nav aria-label="Parts of this paper">
          {(Object.keys(SCREENS) as Screen[]).map((key) => (
            <button key={key} aria-current={screen === key ? 'page' : undefined} onClick={() => show(key)}>{SCREENS[key]}</button>
          ))}
        </nav>
      </Header>
      {screen === 'brief' && <BriefView brief={brief} onQuiz={quiz && !quizDone ? () => show('quiz') : startQuiz} onMap={() => show('map')} />}
      {screen === 'quiz' && <QuizPanel brief={brief} quiz={quiz} problem={quizProblem} onAnswer={answerQuiz} onNew={startQuiz} onMap={() => show('map')} onRecord={() => show('record')} />}
      {screen === 'map' && <MapPanel brief={brief} missed={missed} answers={answers} onAnswers={setAnswers} />}
      {screen === 'record' && <RecordView brief={brief} onQuiz={startQuiz} />}
      <TitleBlock cells={[brief.title, SCREENS[screen]]} />
    </>
  )
}
