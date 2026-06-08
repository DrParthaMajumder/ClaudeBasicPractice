import re
from typing import Literal

BlockType = Literal["title", "heading", "paragraph", "bullet"]

_HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.+)$")
_BULLET_LINE = re.compile(r"^[\*\-]\s+(.+)$")
_ROMAN_SECTION = re.compile(r"^([IVXLC]+)\.\s+(.+)$")
_BULLET_ITEM = re.compile(r"^\*\s+(.+)$")
_SUB_BULLET_ITEM = re.compile(r"^\+\s+(.+)$")
_NUMBERED_ITEM = re.compile(r"^\d+\.\s+(.+)$")
_INLINE_BULLET_SPLIT = re.compile(r"\s+\*\s+(?=\*\*|[A-Za-z0-9\"'])")

_SCORE_LINE = re.compile(
    r"overall\s+score\s*:\s*(\d{1,2})\s*/\s*10",
    re.IGNORECASE,
)
_SECTION_HEADERS = {
    "strengths": re.compile(r"^strengths\s*:?\s*$", re.IGNORECASE),
    "issues": re.compile(r"^issues\s+to\s+fix\s*:?\s*$", re.IGNORECASE),
    "revisions": re.compile(
        r"^(?:specific\s+)?revision\s+instructions\s*:?\s*$",
        re.IGNORECASE,
    ),
}


def _strip_markdown(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"__(.+?)__", r"\1", text)
    text = re.sub(r"`(.+?)`", r"\1", text)
    text = re.sub(r"\[(.+?)\]\([^)]*\)", r"\1", text)
    return text


def _clean_text(text: str) -> str:
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = _strip_markdown(cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def _split_inline_bullets(text: str) -> list[str]:
    stripped = _strip_markdown(text.strip())
    if stripped.startswith("*"):
        stripped = stripped[1:].strip()

    parts = _INLINE_BULLET_SPLIT.split(stripped)
    items: list[str] = []
    for part in parts:
        cleaned = _clean_text(part)
        if cleaned:
            items.append(cleaned)
    return items


def _append_bullets_or_paragraph(blocks: list[dict], text: str) -> None:
    raw = text.strip()
    if not raw:
        return

    is_bullet_line = raw.startswith("*") or raw.startswith("-") or " * " in raw
    if is_bullet_line:
        items = _split_inline_bullets(raw)
        if items:
            for item in items:
                blocks.append({"type": "bullet", "text": item})
            return

    cleaned = _clean_text(raw)
    if cleaned:
        blocks.append({"type": "paragraph", "text": cleaned})


def parse_markdown_to_blocks(markdown: str) -> list[dict]:
    """Convert markdown blog text into typed content blocks."""
    if not markdown or not markdown.strip():
        return []

    blocks: list[dict] = []
    paragraph_lines: list[str] = []
    seen_title = False

    def flush_paragraph() -> None:
        if not paragraph_lines:
            return
        _append_bullets_or_paragraph(blocks, " ".join(paragraph_lines))
        paragraph_lines.clear()

    for raw_line in markdown.split("\n"):
        line = raw_line.strip()
        if not line:
            flush_paragraph()
            continue

        heading_match = _HEADING_PATTERN.match(line)
        if heading_match:
            flush_paragraph()
            level = len(heading_match.group(1))
            text = _clean_text(heading_match.group(2))
            if level == 1 and not seen_title:
                blocks.append({"type": "title", "text": text})
                seen_title = True
            else:
                blocks.append({"type": "heading", "level": level, "text": text})
            continue

        bullet_match = _BULLET_LINE.match(line)
        if bullet_match:
            flush_paragraph()
            _append_bullets_or_paragraph(blocks, line)
            continue

        paragraph_lines.append(line)

    flush_paragraph()
    return blocks


def parse_outline(outline: str) -> list[dict]:
    """Convert outline text into structured sections with bullet items."""
    if not outline or not outline.strip():
        return []

    sections: list[dict] = []
    current_section: dict | None = None

    for raw_line in outline.split("\n"):
        line = raw_line.strip()
        if not line:
            continue

        section_match = _ROMAN_SECTION.match(line)
        if section_match:
            if current_section:
                sections.append(current_section)
            current_section = {
                "number": section_match.group(1),
                "title": _clean_text(section_match.group(2)),
                "items": [],
            }
            continue

        bullet_match = _BULLET_ITEM.match(line)
        if bullet_match and current_section is not None:
            current_section["items"].append(
                {"type": "bullet", "text": _clean_text(bullet_match.group(1))}
            )
            continue

        sub_bullet_match = _SUB_BULLET_ITEM.match(line)
        if sub_bullet_match and current_section is not None:
            current_section["items"].append(
                {"type": "bullet", "text": _clean_text(sub_bullet_match.group(1))}
            )
            continue

        if current_section is not None:
            current_section["items"].append(
                {"type": "text", "text": _clean_text(line.lstrip("+ ").strip())}
            )

    if current_section:
        sections.append(current_section)

    return sections


def parse_feedback(feedback: str) -> dict:
    """Convert evaluator feedback into structured sections."""
    if not feedback or not feedback.strip():
        return {
            "score_label": "",
            "summary": "",
            "strengths": [],
            "issues": [],
            "revisions": [],
        }

    lines = [line.strip() for line in feedback.split("\n") if line.strip()]
    score_label = ""
    summary_lines: list[str] = []
    strengths: list[str] = []
    issues: list[str] = []
    revisions: list[str] = []

    current_section: str | None = None

    for line in lines:
        score_match = _SCORE_LINE.search(line)
        if score_match:
            score_label = f"{score_match.group(1)}/10"
            remainder = _SCORE_LINE.sub("", line).strip(" :-")
            if remainder:
                summary_lines.append(_clean_text(remainder))
            continue

        if _SECTION_HEADERS["strengths"].match(line):
            current_section = "strengths"
            continue
        if _SECTION_HEADERS["issues"].match(line):
            current_section = "issues"
            continue
        if _SECTION_HEADERS["revisions"].match(line):
            current_section = "revisions"
            continue

        numbered = _NUMBERED_ITEM.match(line)
        text = _clean_text(numbered.group(1) if numbered else line.lstrip("* ").strip())

        if not text:
            continue

        if current_section == "strengths":
            strengths.append(text)
        elif current_section == "issues":
            issues.append(text)
        elif current_section == "revisions":
            revisions.append(text)
        elif not current_section and not score_label:
            summary_lines.append(text)

    return {
        "score_label": score_label,
        "summary": _clean_text(" ".join(summary_lines)),
        "strengths": strengths,
        "issues": issues,
        "revisions": revisions,
    }
