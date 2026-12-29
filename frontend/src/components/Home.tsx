// The first screen: choose a PDF and watch it being read, or open a paper from before.
import { useEffect, useRef, useState } from 'react'
import { cancelUpload, getProgress, uploadPdf, warmUp } from '../api/client'
import { allPapers, sync, syncProblem } from '../record'
import { account, nameSignedOut } from '../session'
import type { Progress } from '../types/papertrace'
import { Loading, Problem } from './Messages'
import { PaperRow } from './PaperRow'
import { Stack } from './Stack'

const TRIES = 5 // one lost reply should not stop the whole upload

export function Home({ onReady }: { onReady: (paper: string) => void }) {
  const [progress, setProgress] = useState<Progress | null>(null)
  const [problem, setProblem] = useState('')
  const [dragging, setDragging] = useState(false)
  const picker = useRef<HTMLInputElement>(null)
  const failures = useRef(0)
  const job = useRef(0)
  const controller = useRef<AbortController | null>(null)
  const papers = allPapers()
  const signedOut = nameSignedOut()
  const busy = progress?.state === 'reading' || progress?.state === 'thinking'
  const message = problem || (progress?.state === 'failed' ? progress.message : '')

  // Quietly wake the backend as soon as the homepage opens.
  useEffect(() => { warmUp() }, [])

  // Ask the server every 1.5 seconds how it is going.
  useEffect(() => {
    if (progress?.state === 'ready') onReady(progress.id)
    if (!progress?.id || !busy) return
    const current = job.current
    const timer = setTimeout(() => {
      getProgress(progress.id).then((next) => {
        if (job.current !== current) return
        failures.current = 0
        setProgress(next)
      }).catch((error: Error) => {
        if (job.current !== current) return
        failures.current += 1
        if (failures.current < TRIES) setProgress({ ...progress })
        else fail(error)
      })
    }, 1500)
    return () => clearTimeout(timer)
  }, [progress, busy, onReady])

  function fail(error: Error) {
    if (error.name === 'AbortError') return
    setProgress(null)
    setProblem(error.message)
  }

  function cancel() {
    job.current += 1
    controller.current?.abort()
    controller.current = null
    if (progress?.id) cancelUpload(progress.id).catch(() => {})
    failures.current = 0
    setProgress(null)
    setProblem('')
  }

  function send(file: File | undefined) {
    if (!file || busy) return
    const current = ++job.current
    const abort = new AbortController()
    controller.current = abort
    failures.current = 0
    setProblem('')
    setProgress({ id: '', state: 'reading', message: 'Uploading your PDF', pages: null })
    uploadPdf(file, abort.signal)
      .then((next) => { if (job.current === current) setProgress(next) })
      .catch((error: Error) => { if (job.current === current) fail(error) })
  }

  return (
    <main className="home">
      <div>
        <h1>Decode boring papers, one idea at a time</h1>
        <p className="lead">Upload a research paper or lecture PDF. You get a short brief, a new quiz every time, and a map that finds the one idea you’re missing.</p>

        <div
          className={dragging ? 'drop dragging' : 'drop'}
          onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => { e.preventDefault(); setDragging(false); send(e.dataTransfer.files[0]) }}
        >
          {busy ? (
            <>
              <Loading
                key={progress.pages ? 'thinking' : 'reading'}
                text={progress.message}
                slow={progress.pages ? `All ${progress.pages} pages are read. Building your brief and concept map.` : 'Getting things ready. This can take a moment.'}
              />
              <button type="button" className="secondary" onClick={cancel}>Cancel</button>
            </>
          ) : (
            <>
              <h2>Drop your PDF here</h2>
              <p>Up to 60 pages and 20 MB. You must be able to select its text.</p>
              <button className="primary" onClick={() => picker.current?.click()}>Choose a PDF</button>
              <input ref={picker} type="file" accept="application/pdf,.pdf" hidden aria-label="PDF file" onChange={(e) => { send(e.target.files?.[0]); e.target.value = '' }} />
            </>
          )}
        </div>

        {message && <Problem title="That didn’t work" message={message} />}
        {progress?.state === 'needs_key' && (
          <Problem title="Your PDF was read. One thing is missing." message={progress.message}>
            <p>If you run PaperTrace yourself, put a free Gemini key after <code>LLM_API_KEY=</code> in <code>backend/.env</code>, save the file, then choose the PDF again.</p>
          </Problem>
        )}
        {!busy && <p className="try">No PDF with you? <button className="link-button" onClick={() => onReady('demo')}>Try it with “Attention Is All You Need”</button></p>}
      </div>
      <Stack />

      {(papers.length > 0 || account() || signedOut) && (
        <section className="papers">
          <h2>Your papers</h2>
          <p>{account()
            ? papers.length > 0 ? 'Saved in your account. Open one to see its brief, map and quizzes again.' : 'Every paper you open is saved here, with its brief, map and quizzes.'
            : signedOut ? <>You were signed out, {signedOut}. <a href="#signin">Sign in again</a> to see all your papers.</>
            : <>Saved in this browser only. <a href="#signup">Create an account</a> to open them on any device.</>}</p>
          {syncProblem() && <p className="note" role="alert">Your newest papers could not be loaded. {syncProblem()} <button className="link-button" onClick={() => void sync()}>Try again</button></p>}
          {papers.length > 0 && <ul>{papers.map((paper) => <PaperRow key={paper.id} paper={paper} />)}</ul>}
        </section>
      )}
    </main>
  )
}
