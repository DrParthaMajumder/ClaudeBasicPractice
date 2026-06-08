from typing import Annotated, Literal, Union

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.blog import generate_blog

router = APIRouter(tags=["blog"])


class BlogRequest(BaseModel):
    topic: str = Field(..., min_length=3, description="Blog topic to generate")


class OutlineItem(BaseModel):
    type: Literal["bullet", "text"]
    text: str


class OutlineSection(BaseModel):
    number: str
    title: str
    items: list[OutlineItem]


class TitleBlock(BaseModel):
    type: Literal["title"]
    text: str


class HeadingBlock(BaseModel):
    type: Literal["heading"]
    level: int = Field(..., ge=1, le=6)
    text: str


class ParagraphBlock(BaseModel):
    type: Literal["paragraph"]
    text: str


class BulletBlock(BaseModel):
    type: Literal["bullet"]
    text: str


BlogBlock = Annotated[
    Union[TitleBlock, HeadingBlock, ParagraphBlock, BulletBlock],
    Field(discriminator="type"),
]


class FeedbackStructured(BaseModel):
    score_label: str = Field(..., description='Formatted score, e.g. "8/10"')
    summary: str = ""
    strengths: list[str]
    issues: list[str]
    revisions: list[str]


class SeoChecks(BaseModel):
    meta_title_length_ok: bool
    meta_description_length_ok: bool
    slug_format_ok: bool
    keyword_in_title: bool
    keyword_in_intro: bool
    keyword_in_h2: bool
    has_faq_section: bool
    heading_hierarchy_ok: bool


class SeoMetadata(BaseModel):
    meta_title: str = Field(..., description="SEO page title (50-60 characters)")
    meta_description: str = Field(..., description="SEO meta description (150-160 characters)")
    slug: str = Field(..., description="URL-friendly slug")
    focus_keyword: str
    secondary_keywords: list[str]
    word_count: int
    reading_time_minutes: int
    checks: SeoChecks
    warnings: list[str]
    seo_score: int = Field(..., ge=0, le=10, description="Automated SEO quality score out of 10")


class BlogResponse(BaseModel):
    topic: str
    seo: SeoMetadata
    outline: list[OutlineSection]
    blog: list[BlogBlock]
    feedback: FeedbackStructured
    score: int = Field(..., ge=0, le=10, description="Evaluator score out of 10")
    revised_blog: list[BlogBlock]


@router.post("/blog/generate", response_model=BlogResponse)
def generate_blog_endpoint(request: BlogRequest):
    try:
        return generate_blog(request.topic)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Blog generation failed: {exc}",
        ) from exc
