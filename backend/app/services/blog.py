import os
import re
from typing import Literal, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, START, StateGraph

from app.services.blog_formatter import (
    parse_feedback,
    parse_markdown_to_blocks,
    parse_outline,
)
from app.services.blog_seo import build_seo_metadata, parse_seo_frontmatter, seo_writing_rules

MODEL = "llama-3.3-70b-versatile"
PASS_THRESHOLD = 8

_SCORE_PATTERN = re.compile(
    r"(?:overall\s+)?score\s*(?:out\s+of\s+10)?\s*[:=\-]?\s*(\d{1,2})(?:\s*/\s*10)?",
    re.IGNORECASE,
)


# --- State ---


class BlogWorkflowState(TypedDict):
    topic: str
    outline: str
    blog: str
    feedback: str
    score: int
    revised_blog: str


def _initial_state(topic: str) -> BlogWorkflowState:
    return {
        "topic": topic,
        "outline": "",
        "blog": "",
        "feedback": "",
        "score": 0,
        "revised_blog": "",
    }


# --- LLM ---


def _get_groq_api_key() -> str:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY is not set. Add it to backend/.env")
    return api_key


def _writer_llm() -> ChatGroq:
    return ChatGroq(
        model=MODEL,
        groq_api_key=_get_groq_api_key(),
        temperature=0.7,
    )


def _evaluator_llm() -> ChatGroq:
    return ChatGroq(
        model=MODEL,
        groq_api_key=_get_groq_api_key(),
        temperature=0.3,
    )


def _parse_score(feedback: str) -> int:
    match = _SCORE_PATTERN.search(feedback)
    if not match:
        return 5
    return max(0, min(10, int(match.group(1))))


# --- Nodes ---


def create_outline(state: BlogWorkflowState) -> dict:
    response = _writer_llm().invoke(
        [
            SystemMessage(
                content=(
                    "You are an expert SEO content strategist. "
                    "Create a search-optimized blog outline designed to rank on Google. "
                    "Use Roman numeral sections (I., II., III., etc.) with bullet points. "
                    "Include sections for: introduction, core topic sections, "
                    "practical examples, Frequently Asked Questions, and conclusion. "
                    "Use keyword-rich section titles based on the topic. "
                    "Return only the outline."
                )
            ),
            HumanMessage(content=f"Create an SEO-optimized blog outline for this topic:\n\n{state['topic']}"),
        ]
    )
    return {"outline": response.content}


def create_blog(state: BlogWorkflowState) -> dict:
    response = _writer_llm().invoke(
        [
            SystemMessage(
                content=(
                    "You are an expert SEO blog writer. "
                    "Write a complete, search-optimized blog post using the provided outline.\n\n"
                    f"{seo_writing_rules()}"
                )
            ),
            HumanMessage(
                content=(
                    f"Topic:\n{state['topic']}\n\n"
                    f"Outline:\n{state['outline']}\n\n"
                    "Write the full SEO-optimized blog post with YAML frontmatter."
                )
            ),
        ]
    )
    return {"blog": response.content}


def evaluate_blog(state: BlogWorkflowState) -> dict:
    response = _evaluator_llm().invoke(
        [
            SystemMessage(
                content=(
                    "You are a strict SEO blog editor and evaluator. "
                    "Review the blog for SEO, clarity, structure, accuracy, tone, and engagement. "
                    "Check: meta title/description length, keyword placement, heading hierarchy, "
                    "FAQ section, scannable formatting, and natural language. "
                    "Provide actionable feedback with:\n"
                    "1) Overall score out of 10 (format exactly: Overall score: X/10)\n"
                    "2) Strengths\n"
                    "3) Issues to fix\n"
                    "4) Specific revision instructions"
                )
            ),
            HumanMessage(
                content=(
                    f"Topic:\n{state['topic']}\n\n"
                    f"Outline:\n{state['outline']}\n\n"
                    f"Blog draft:\n{state['blog']}\n\n"
                    "Evaluate this blog for SEO quality and provide revision feedback."
                )
            ),
        ]
    )
    feedback = response.content
    return {"feedback": feedback, "score": _parse_score(feedback)}


def modify_blog(state: BlogWorkflowState) -> dict:
    response = _writer_llm().invoke(
        [
            SystemMessage(
                content=(
                    "You are an expert SEO blog editor. "
                    "Revise the blog using the evaluator feedback while preserving the core message. "
                    "Return only the improved final blog in markdown with YAML frontmatter.\n\n"
                    f"{seo_writing_rules()}"
                )
            ),
            HumanMessage(
                content=(
                    f"Topic:\n{state['topic']}\n\n"
                    f"Original outline:\n{state['outline']}\n\n"
                    f"Current blog draft:\n{state['blog']}\n\n"
                    f"Evaluator feedback:\n{state['feedback']}\n\n"
                    "Produce the revised final SEO-optimized blog."
                )
            ),
        ]
    )
    return {"revised_blog": response.content}


def finalize_blog(state: BlogWorkflowState) -> dict:
    return {"revised_blog": state["blog"]}


# --- Edges ---


def route_after_evaluation(
    state: BlogWorkflowState,
) -> Literal["modify_blog", "finalize_blog"]:
    if state.get("score", 0) >= PASS_THRESHOLD:
        return "finalize_blog"
    return "modify_blog"


# --- Graph ---


def _build_blog_graph():
    builder = StateGraph(BlogWorkflowState)

    builder.add_node("create_outline", create_outline)
    builder.add_node("create_blog", create_blog)
    builder.add_node("evaluate_blog", evaluate_blog)
    builder.add_node("modify_blog", modify_blog)
    builder.add_node("finalize_blog", finalize_blog)

    builder.add_edge(START, "create_outline")
    builder.add_edge("create_outline", "create_blog")
    builder.add_edge("create_blog", "evaluate_blog")
    builder.add_conditional_edges(
        "evaluate_blog",
        route_after_evaluation,
        {
            "modify_blog": "modify_blog",
            "finalize_blog": "finalize_blog",
        },
    )
    builder.add_edge("modify_blog", END)
    builder.add_edge("finalize_blog", END)

    return builder.compile()


blog_graph = _build_blog_graph()


# --- Public API ---


def generate_blog(topic: str) -> dict:
    result = blog_graph.invoke(_initial_state(topic))
    blog_markdown = result["blog"]
    revised_markdown = result["revised_blog"]
    outline_text = result["outline"]
    feedback_text = result["feedback"]

    _, blog_body = parse_seo_frontmatter(blog_markdown)
    _, revised_body = parse_seo_frontmatter(revised_markdown)

    blog_blocks = parse_markdown_to_blocks(blog_body)
    revised_blocks = parse_markdown_to_blocks(revised_body)

    return {
        "topic": result["topic"],
        "seo": build_seo_metadata(result["topic"], revised_markdown, revised_blocks),
        "outline": parse_outline(outline_text),
        "blog": blog_blocks,
        "feedback": parse_feedback(feedback_text),
        "score": result["score"],
        "revised_blog": revised_blocks,
    }
