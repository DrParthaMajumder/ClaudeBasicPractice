import re
from typing import Any

_SEO_WRITING_RULES = """
SEO requirements (must follow strictly):
1. Start the post with YAML frontmatter between --- markers containing:
   meta_title: (50-60 chars, includes primary keyword, compelling for clicks)
   meta_description: (150-160 chars, includes primary keyword and a clear benefit/CTA)
   slug: (lowercase, hyphen-separated, 3-6 words, no stop words like "the" or "a")
   focus_keyword: (primary target keyword phrase)
   secondary_keywords: (comma-separated list of 3-5 related terms)
2. Use exactly ONE H1 (#) as the blog title — include the focus keyword naturally.
3. Use H2 (##) for main sections and H3 (###) for subsections. Never skip heading levels.
4. Place the focus keyword in: the H1, the first paragraph, at least one H2, and the conclusion.
5. Write short paragraphs (2-4 sentences). Use bullet lists for scannable content.
6. Include a "Frequently Asked Questions" H2 section with 3-5 H3 questions and concise answers.
7. End with a conclusion H2 that includes a clear takeaway and call to action.
8. Avoid keyword stuffing. Keep language natural and reader-first.
9. Do not use bold markdown (**). Use plain text only.
10. Do not use inline bullet lists in a single paragraph — put each list item on its own line starting with "- ".
"""

_FRONTMATTER_PATTERN = re.compile(r"^---\s*\n(.*?)\n---\s*\n?", re.DOTALL)
_SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_LIST_VALUE_PATTERN = re.compile(r"^\[(.*)\]$")


def seo_writing_rules() -> str:
    return _SEO_WRITING_RULES.strip()


def slugify(text: str) -> str:
    slug = text.lower()
    slug = re.sub(r"[^a-z0-9\s-]", "", slug)
    slug = re.sub(r"\s+", "-", slug.strip())
    slug = re.sub(r"-{2,}", "-", slug)
    stop_words = {"a", "an", "the", "and", "or", "of", "to", "in", "for", "on", "with"}
    parts = [part for part in slug.split("-") if part and part not in stop_words]
    return "-".join(parts[:6]) or slug


def _parse_frontmatter_value(raw_value: str) -> Any:
    value = raw_value.strip().strip('"').strip("'")
    list_match = _LIST_VALUE_PATTERN.match(value)
    if list_match:
        items = [item.strip().strip('"').strip("'") for item in list_match.group(1).split(",")]
        return [item for item in items if item]
    if ", " in value and not value.startswith("http"):
        parts = [part.strip() for part in value.split(",")]
        if len(parts) > 1 and all(len(part) < 40 for part in parts):
            return parts
    return value


def parse_seo_frontmatter(markdown: str) -> tuple[dict[str, Any], str]:
    """Extract SEO YAML frontmatter and return metadata plus remaining markdown."""
    if not markdown:
        return {}, markdown

    match = _FRONTMATTER_PATTERN.match(markdown)
    if not match:
        return {}, markdown

    metadata: dict[str, Any] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip().lower()
        value = _parse_frontmatter_value(value)
        if key:
            metadata[key] = value

    body = markdown[match.end() :].lstrip("\n")
    return metadata, body


def _keyword_in_text(keyword: str, text: str) -> bool:
    if not keyword or not text:
        return False
    return keyword.lower() in text.lower()


def _first_paragraph(blocks: list[dict]) -> str:
    for block in blocks:
        if block.get("type") == "paragraph":
            return block.get("text", "")
    return ""


def _heading_texts(blocks: list[dict], level: int | None = None) -> list[str]:
    headings: list[str] = []
    for block in blocks:
        if block.get("type") == "title":
            headings.append(block.get("text", ""))
        elif block.get("type") == "heading":
            if level is None or block.get("level") == level:
                headings.append(block.get("text", ""))
    return headings


def _word_count(blocks: list[dict]) -> int:
    words = 0
    for block in blocks:
        text = block.get("text", "")
        if text:
            words += len(text.split())
    return words


def _validate_heading_hierarchy(blocks: list[dict]) -> list[str]:
    issues: list[str] = []
    title_count = sum(1 for block in blocks if block.get("type") == "title")
    if title_count != 1:
        issues.append(f"Expected exactly 1 title (H1), found {title_count}.")

    previous_level = 1
    for block in blocks:
        if block.get("type") != "heading":
            continue
        level = block.get("level", 2)
        if level > previous_level + 1:
            issues.append(
                f"Heading level skipped: '{block.get('text')}' uses H{level} after H{previous_level}."
            )
        previous_level = level
    return issues


def build_seo_metadata(
    topic: str,
    raw_markdown: str,
    blocks: list[dict],
) -> dict[str, Any]:
    """Build normalized SEO metadata with validation checks."""
    frontmatter, _ = parse_seo_frontmatter(raw_markdown)

    focus_keyword = str(frontmatter.get("focus_keyword") or topic).strip()
    meta_title = str(frontmatter.get("meta_title") or topic).strip()
    meta_description = str(frontmatter.get("meta_description") or "").strip()
    slug = str(frontmatter.get("slug") or slugify(focus_keyword or topic)).strip()

    secondary_raw = frontmatter.get("secondary_keywords", [])
    if isinstance(secondary_raw, list):
        secondary_keywords = [str(item).strip() for item in secondary_raw if str(item).strip()]
    elif isinstance(secondary_raw, str):
        secondary_keywords = [
            item.strip() for item in secondary_raw.split(",") if item.strip()
        ]
    else:
        secondary_keywords = []

    word_count = _word_count(blocks)
    reading_time = max(1, round(word_count / 200))

    checks = {
        "meta_title_length_ok": 40 <= len(meta_title) <= 65,
        "meta_description_length_ok": 120 <= len(meta_description) <= 165,
        "slug_format_ok": bool(_SLUG_PATTERN.match(slug)),
        "keyword_in_title": _keyword_in_text(focus_keyword, _heading_texts(blocks)[0] if _heading_texts(blocks) else meta_title),
        "keyword_in_intro": _keyword_in_text(focus_keyword, _first_paragraph(blocks)),
        "keyword_in_h2": any(_keyword_in_text(focus_keyword, h2) for h2 in _heading_texts(blocks, 2)),
        "has_faq_section": any("frequently asked question" in h.lower() for h in _heading_texts(blocks, 2)),
        "heading_hierarchy_ok": len(_validate_heading_hierarchy(blocks)) == 0,
    }

    warnings: list[str] = []
    if not checks["meta_title_length_ok"]:
        warnings.append(f"Meta title length is {len(meta_title)} chars (target: 50-60).")
    if not checks["meta_description_length_ok"]:
        warnings.append(
            f"Meta description length is {len(meta_description)} chars (target: 150-160)."
        )
    if not checks["slug_format_ok"]:
        warnings.append("Slug should be lowercase, hyphen-separated, and URL-safe.")
    if not checks["keyword_in_title"]:
        warnings.append("Focus keyword missing from H1 title.")
    if not checks["keyword_in_intro"]:
        warnings.append("Focus keyword missing from the introduction.")
    if not checks["keyword_in_h2"]:
        warnings.append("Focus keyword missing from at least one H2 section.")
    if not checks["has_faq_section"]:
        warnings.append("Missing a 'Frequently Asked Questions' H2 section.")
    warnings.extend(_validate_heading_hierarchy(blocks))

    score = round(sum(1 for passed in checks.values() if passed) / len(checks) * 10)

    return {
        "meta_title": meta_title,
        "meta_description": meta_description,
        "slug": slug,
        "focus_keyword": focus_keyword,
        "secondary_keywords": secondary_keywords,
        "word_count": word_count,
        "reading_time_minutes": reading_time,
        "checks": checks,
        "warnings": warnings,
        "seo_score": score,
    }
