"""Operator-written, report-bound client summary for the private valuation pilot."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from pydantic import BaseModel, ConfigDict, Field, model_validator
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepInFrame, Paragraph, SimpleDocTemplate, Spacer
from reportlab.platypus.doctemplate import LayoutError

_FONT = TTFont("AccountIQGeist", str(Path(__file__).parent / "assets/fonts/Geist-Regular.ttf"))
pdfmetrics.registerFont(_FONT)


class SummaryFields(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class SummaryAction(SummaryFields):
    action: str = Field(min_length=8, max_length=110)
    reason: str = Field(min_length=8, max_length=110)
    owner_timing: str = Field(min_length=3, max_length=80)


class ClientSummary(SummaryFields):
    purpose: str = Field(min_length=8, max_length=180)
    reviewer: str = Field(min_length=3, max_length=120)
    evidence: str = Field(min_length=20, max_length=420)
    issues: list[str] = Field(min_length=3, max_length=3)
    actions: list[SummaryAction] = Field(min_length=3, max_length=3)
    conversation: str = Field(min_length=8, max_length=160)

    @model_validator(mode="after")
    def validate_content(self):
        if any(not 12 <= len(issue.strip()) <= 180 for issue in self.issues):
            raise ValueError("Enter three specific issues of 12 to 180 characters each.")
        values = [self.purpose, self.reviewer, self.evidence, self.conversation, *self.issues,
                  *(value for action in self.actions for value in action.model_dump().values())]
        if any(re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff]", value) for value in values):
            raise ValueError("The summary contains unsupported control characters.")
        return self


def suggested_evidence(content: object) -> str | None:
    """Extract a reviewable draft from the report's displayed DCF equity rows."""
    try:
        document = json.loads(content) if isinstance(content, str) else content
        table = document["valuation_summary"]["table"]
        headers = table["headers"]
        if headers[0] != "Method / scenario" or headers[5] != "Indicated equity value":
            return None
        rows = table["rows"]
        values = {}
        for label in ("DCF - low valuation", "DCF - high valuation"):
            matches = [row for row in rows if isinstance(row, list) and len(row) == len(headers) and row[0] == label]
            if len(matches) != 1 or not isinstance(matches[0][5], str):
                return None
            amount = matches[0][5]
            if not re.fullmatch(r"\$-?\d[\d,]*", amount) or len(amount) > 30:
                return None
            values[label] = amount
        if int(values["DCF - low valuation"][1:].replace(",", "")) > int(values["DCF - high valuation"][1:].replace(",", "")):
            return None
        return (
            "The report's DCF scenarios show indicative equity values after the marketability discount "
            f"of {values['DCF - low valuation']} to {values['DCF - high valuation']}. "
            "Confirm the reporting currency, valuation date and assumptions before relying on this range."
        )
    except (KeyError, IndexError, TypeError, ValueError):
        return None


def summary_fingerprint(summary: dict, report_fingerprint: str) -> str:
    encoded = json.dumps({"summary": summary, "report": report_fingerprint},
                         sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


def validate_summary_glyphs(summary: ClientSummary, business: str) -> None:
    values = [business, summary.purpose, summary.reviewer, summary.evidence, summary.conversation,
              *summary.issues, *(value for action in summary.actions for value in action.model_dump().values())]
    if any(ord(char) not in _FONT.face.charToGlyph and char not in "\n\r\t"
           for value in values for char in unicodedata.normalize("NFC", value)):
        raise ValueError("The summary contains characters the PDF font cannot render. Review the text before saving.")


def render_client_summary(summary: ClientSummary, *, business: str, report_id: int,
                          report_fingerprint: str, reviewed_at: str | None = None) -> bytes:
    """Render only the explicitly supplied client fields. Internal notes are excluded."""
    validate_summary_glyphs(summary, business)
    for size in (9.5, 9.0, 8.5):
        output = BytesIO()
        document = SimpleDocTemplate(output, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                                     topMargin=15 * mm, bottomMargin=15 * mm,
                                     title=f"AccountIQ client summary — report {report_id}")
        story = _summary_story(summary, business, report_id, report_fingerprint, reviewed_at, size)
        frame = KeepInFrame(document.width - 12, document.height - 12, story, mode="error")
        try:
            document.build([frame])
            return output.getvalue()
        except LayoutError:
            continue
    raise ValueError("The client summary cannot fit on one readable page. Shorten the evidence, issues or next steps and save again.")


def _summary_story(summary, business, report_id, report_fingerprint, reviewed_at, size):
    body = ParagraphStyle("summary-body", fontName="AccountIQGeist", fontSize=size, leading=size * 1.26,
                          textColor=colors.HexColor("#173953"), alignment=TA_LEFT, spaceAfter=3)
    heading = ParagraphStyle("summary-heading", parent=body, fontName="AccountIQGeist",
                             fontSize=11, leading=14, spaceBefore=7, spaceAfter=3)
    title = ParagraphStyle("summary-title", parent=heading, fontSize=17, leading=20)

    def paragraph(text: str, style=body):
        return Paragraph(escape(unicodedata.normalize("NFC", text)).replace("\n", "<br/>"), style)

    story = [paragraph("AccountIQ · Client findings and exit readiness", title),
             paragraph(f"{business} · Report #{report_id}"),
             paragraph(f"Reviewed {reviewed_at}" if reviewed_at else "OPERATOR DRAFT — not released"),
             paragraph("Purpose and reviewer", heading), paragraph(summary.purpose),
             paragraph(summary.reviewer), paragraph("What the evidence supports", heading),
             paragraph(summary.evidence), paragraph("Three issues affecting interpretation", heading)]
    story.extend(paragraph(f"{index}. {issue}") for index, issue in enumerate(summary.issues, 1))
    story.append(paragraph("Practical next steps", heading))
    for index, action in enumerate(summary.actions, 1):
        story.append(paragraph(f"{index}. {action.action} · Why: {action.reason} · Owner / timing: {action.owner_timing}"))
    story.extend([paragraph("Review conversation", heading), paragraph(summary.conversation),
                  Spacer(1, 4 * mm),
                  paragraph("Read with the reviewed report and its scope and limitations. This summary does not guarantee a sale price or lending approval."),
                  paragraph(f"Report version {report_fingerprint[:16]}")])
    return story
