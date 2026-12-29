// Terms & conditions screen: explains which types of papers PaperTrace supports.
export function TermsView({ onDone }: { onDone: () => void }) {
  return (
    <main className="card single terms">
      <h1>Terms &amp; Conditions</h1>
      <p className="terms-lead">
        PaperTrace is designed for structured scientific and technical papers. By uploading a PDF, you agree to use PaperTrace only with supported content and within these terms.
      </p>

      <div className="terms-grid">
        <section className="terms-box ok">
          <h2>Supported</h2>
          <ul>
            <li>Scientific research papers (CS, AI/ML, math, physics, biology, chemistry, engineering)</li>
            <li>Technical preprints and conference/journal papers with clear sections</li>
            <li>STEM lecture notes and structured academic handouts</li>
            <li>PDFs with selectable text, up to 60 pages and 20 MB</li>
          </ul>
        </section>

        <section className="terms-box no">
          <h2>Not supported</h2>
          <ul>
            <li>Literature, novels, short stories, poetry, and fiction</li>
            <li>Philosophy, humanities, and long unstructured essays</li>
            <li>Opinion pieces, articles, books, and general reading PDFs</li>
            <li>Scanned or image-only PDFs without selectable text</li>
          </ul>
        </section>
      </div>

      <section className="terms-note">
        <h2>Why scientific papers only?</h2>
        <p>
          PaperTrace breaks papers into core topics, formulas, and a prerequisite concept map. Unstructured essays or literary works often lack clear prerequisite chains, which leads to slow processing, timeouts, or inaccurate maps.
        </p>
      </section>

      <section className="terms-note">
        <h2>AI processing &amp; privacy</h2>
        <p>
          Uploaded PDFs (or extracted text for larger files) are sent to external AI services to generate your brief, quiz, and concept map. Do not upload private, confidential, or copyrighted documents you do not have permission to share.
        </p>
      </section>

      <div className="actions">
        <button type="button" className="primary" onClick={onDone}>Back to PaperTrace</button>
      </div>
    </main>
  )
}
