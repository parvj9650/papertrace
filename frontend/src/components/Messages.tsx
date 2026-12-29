// What the student sees while waiting, and when something goes wrong.
import { useEffect, useState } from 'react'

/** After a few seconds, "slow" explains why it takes longer. */
export function Loading({ text, slow }: { text: string; slow: string }) {
  const [late, setLate] = useState(false)
  useEffect(() => {
    const timer = setTimeout(() => setLate(true), 4000)
    return () => clearTimeout(timer)
  }, [])
  return (
    <div className="loading" role="status">
      <div className="spinner" />
      <h2>{text}</h2>
      {late && <p>{slow}</p>}
    </div>
  )
}

type ProblemProps = { title: string; message: string; onRetry?: () => void; children?: React.ReactNode }

export function Problem({ title, message, onRetry, children }: ProblemProps) {
  return (
    <div className="problem" role="alert">
      <h2>{title}</h2>
      <p>{message}</p>
      {children}
      {onRetry && <button className="primary" onClick={onRetry}>Try again</button>}
    </div>
  )
}
