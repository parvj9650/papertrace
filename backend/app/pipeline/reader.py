"""Read: get the text of each page from the PDF. No AI is needed here."""
import pymupdf

MAX_PAGES = 60


class PdfProblem(Exception):
    """Something is wrong with the PDF. The message is written for the student."""


def read_pdf(data: bytes) -> list[str]:
    """Return the text of every page. pages[0] is page 1."""
    try:
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            if pdf.needs_pass:
                raise PdfProblem("This PDF is locked with a password. Save a copy without the password, then upload that.")
            if len(pdf) > MAX_PAGES:
                raise PdfProblem(f"This PDF has {len(pdf)} pages, and the limit is {MAX_PAGES}. Upload only the chapter or pages you need.")
            pages = [page.get_text() for page in pdf]
    except PdfProblem:
        raise
    except Exception as problem:
        raise PdfProblem("This PDF could not be opened. It may be damaged. Download it again, then upload the new copy.") from problem

    if sum(len(text.strip()) for text in pages) < 200:
        raise PdfProblem("This PDF has no text in it, only pictures. It looks like a scan, which PaperTrace can't read yet. Try a PDF where you can select the words.")
    return pages
