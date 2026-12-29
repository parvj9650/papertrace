import { pageLink } from '../api/client'
import type { Brief } from '../types/papertrace'

/** Opens the PDF at the page where the paper says this. */
export function PageLink({ brief, page }: { brief: Brief; page: number | null }) {
  if (!page) return <span className="page unsure">page not confirmed</span>
  return <a className="page" href={pageLink(brief, page)} target="_blank" rel="noreferrer">page {page}</a>
}
