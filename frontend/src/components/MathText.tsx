// Shows formulas neatly with KaTeX.
import katex from 'katex'

export function Formula({ latex, block = false }: { latex: string; block?: boolean }) {
  // KaTeX escapes its input, so this HTML is safe. A formula it can't read is shown as plain text.
  const html = katex.renderToString(latex, { displayMode: block, throwOnError: false, errorColor: 'currentColor' })
  return <span className={block ? 'formula' : undefined} dangerouslySetInnerHTML={{ __html: html }} />
}

/** Normal text that may have small formulas between $ signs. */
export function MathText({ text }: { text: string }) {
  return text.split(/\$([^$\n]+)\$/).map((part, i) => (i % 2 ? <Formula key={i} latex={part} /> : part))
}
