"""The attachment readers: what Scout actually sees of a resume. Nothing here calls a model.

- PDF: the text layer (pypdf). No text at all means a scanned page: "needs a human", never a score of 0.
- Word .docx: VISIBLE text only (hidden, white and under-4-pt runs are dropped: the keyword-stuffing trick),
  paragraphs AND tables, in page order.
- Anything else (.doc, images, ...): refused with a reason a person can act on.
"""
from pathlib import Path

from . import settings as S

READABLE = (".pdf", ".docx")
WHITE = "FFFFFF"


class Unreadable(Exception):
    """Code can't read this attachment. The message says why, and what a person should do about it."""


def pdf_text(path: Path) -> str:
    """Every page's text layer. A scanned page has none: it comes back as ""."""
    from pypdf import PdfReader
    return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)


def visible(run) -> bool:
    """A Word run is visible unless it is hidden, white, or under 4 pt."""
    font = run.font
    color = font.color.rgb if font.color.type is not None else None     # None: no colour set (the theme's black)
    return not (font.hidden or str(color) == WHITE or (font.size is not None and font.size.pt < 4))


def docx_text(path: Path, keep=visible) -> str:
    """The text of the runs `keep` accepts, paragraphs AND tables, in page order (doc.paragraphs skips tables)."""
    from docx import Document
    from docx.table import Table
    line = lambda paragraph: "".join(r.text for r in paragraph.runs if keep(r))
    lines = []
    for block in Document(path).iter_inner_content():          # python-docx 1.2: paragraphs and tables, in order
        if isinstance(block, Table):
            # shortcut: one level of table; a table nested inside a cell is skipped (none in the data so far)
            for row in block.rows:
                lines.append(" | ".join("\n".join(line(p) for p in cell.paragraphs) for cell in row.cells))
        else:
            lines.append(line(block))
    return "\n".join(lines)


def invisible_text(path: Path) -> str:
    """What a Word file hides from a human reader (and what Scout drops). "" for a PDF: pypdf can't see colours."""
    if path.suffix.lower() != ".docx":
        return ""
    try:
        return " ".join(docx_text(path, keep=lambda r: not visible(r)).replace("|", " ").split())   # no table "|" separators
    except Exception:
        return ""


def resume_text(path: Path) -> str:
    """Dispatch on the suffix. Raises Unreadable for a PDF with no text and for every other format."""
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        text = pdf_text(path)
        if not text.strip():
            raise Unreadable("no text layer (scanned?): needs a human or OCR")
        return text
    if suffix == ".docx":
        return docx_text(path)
    raise Unreadable(f"a {suffix or 'file with no'} file can't be read: ask the candidate for a PDF or Word .docx")


def attachments(app_id: str) -> list[Path]:
    return sorted(S.APPS.glob(f"{app_id}_resume.*"))


def read_attachments(app_id: str) -> tuple[str, list[str]]:
    """(the text of every readable attachment, the problems: one line per attachment code could not read)."""
    text, problems_found = "", []
    for path in attachments(app_id):
        try:
            text += f"\n\n--- resume (from the attached {path.name}) ---\n" + resume_text(path)
        except Unreadable as why:
            problems_found.append(f"{path.name}: {why}")
        except Exception as error:      # any parser can choke on a broken file: one bad file must not stop the screen
            problems_found.append(f"{path.name} could not be read ({error.__class__.__name__}): needs a human")
    if not attachments(app_id):
        problems_found.append("no resume attached: needs a human")
    return text + "".join(f"\n\n--- {p} ---" for p in problems_found), problems_found


def application_text(app_id: str) -> str:
    """The email plus every attached resume ('' when there is no such application)."""
    path = S.APPS / f"{app_id}.md"
    return path.read_text(encoding="utf-8") + read_attachments(app_id)[0] if path.exists() else ""


def problems(app_id: str) -> list[str]:
    """Why code can't read this application's resume ([] when it can). These people go to a human, never to a score."""
    return read_attachments(app_id)[1] if (S.APPS / f"{app_id}.md").exists() else []


def reader_flags(app_id: str) -> list[str]:
    """What the dashboard shows next to a name: 'needs a human: ...' and 'invisible text removed (N characters)'."""
    flags = [f"needs a human: {p}" for p in problems(app_id)]
    hidden = sum(len(invisible_text(p)) for p in attachments(app_id))
    return flags + ([f"invisible text removed ({hidden} characters)"] if hidden else [])


def normalise(text: str) -> str:
    """Lower-case, whitespace collapsed, Markdown ** and __ removed: how quotes are compared (a PDF line break or a
    bold heading must not make a true quote fail)."""
    return " ".join(text.lower().replace("**", "").replace("__", "").split())


def found(quote: str, text: str) -> bool:
    """A quote is found when it is in the text, ignoring case, line breaks and Markdown. An empty quote is not."""
    return bool(quote.strip()) and normalise(quote) in normalise(text)
