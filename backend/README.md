# Claude Basic Practice — SEO Blog Generator

An AI-powered blog generation API built with **FastAPI**, **LangGraph**, and **Groq**. Given a topic, it creates an SEO-optimized blog post with structured JSON output ready for rendering on a website or CMS.

## Features

- **LangGraph workflow** — outline → draft → evaluate → revise (if score &lt; 8)
- **SEO-optimized content** — meta title, meta description, slug, focus keywords, FAQ section, proper heading hierarchy
- **Structured JSON output** — blog content as typed blocks (`title`, `heading`, `paragraph`, `bullet`)
- **Automated SEO scoring** — validates keyword placement, heading structure, meta lengths, and more
- **Clean formatting** — strips markdown artifacts (`**`, inline bullets) into readable blocks

## Tech Stack

| Layer | Technology |
|-------|------------|
| API | FastAPI + Uvicorn |
| Workflow | LangGraph |
| LLM | Groq (`llama-3.3-70b-versatile`) |
| Config | python-dotenv |

## Project Structure

```
ClaudeBasicPractice/
├── backend/
│   ├── app/
│   │   ├── api/route/v1/
│   │   │   └── blog_router.py      # API routes & response models
│   │   └── services/
│   │       ├── blog.py             # LangGraph workflow
│   │       ├── blog_formatter.py   # Markdown → structured blocks
│   │       └── blog_seo.py         # SEO rules, frontmatter, validation
│   ├── main.py                     # FastAPI app entry point
│   ├── requirements.txt
│   ├── langgraph.json              # LangGraph CLI config
│   └── .env.example
└── README.md
```

## Prerequisites

- Python 3.10+
- A [Groq API key](https://console.groq.com/)

## Setup

1. **Clone the repository**

   ```bash
   git clone <your-repo-url>
   cd ClaudeBasicPractice
   ```

2. **Create and activate a virtual environment**

   ```bash
   cd backend
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # macOS / Linux
   source venv/bin/activate
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**

   ```bash
   copy .env.example .env   # Windows
   cp .env.example .env     # macOS / Linux
   ```

   Edit `.env` and set your Groq API key:

   ```
   GROQ_API_KEY=your-groq-api-key-here
   ```

5. **Run the server**

   ```bash
   python main.py
   ```

   The API starts at `http://127.0.0.1:8000`.

   Interactive docs: `http://127.0.0.1:8000/docs`

## API

### Health Check

```
GET /health
```

**Response:**

```json
{ "status": "ok" }
```

### Generate Blog

```
POST /api/v1/blog/generate
```

**Request body:**

```json
{
  "topic": "Explain deep Learning"
}
```

**Example (curl):**

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/blog/generate" \
  -H "Content-Type: application/json" \
  -d "{\"topic\": \"Explain deep Learning\"}"
```

**Example (PowerShell):**

```powershell
Invoke-RestMethod -Method POST `
  -Uri "http://127.0.0.1:8000/api/v1/blog/generate" `
  -ContentType "application/json" `
  -Body '{"topic": "Explain deep Learning"}'
```

## Response Format

```json
{
  "topic": "Explain deep Learning",
  "seo": {
    "meta_title": "Deep Learning Explained: A Complete Guide",
    "meta_description": "Learn deep learning from scratch...",
    "slug": "deep-learning-guide",
    "focus_keyword": "deep learning",
    "secondary_keywords": ["neural networks", "machine learning"],
    "word_count": 1450,
    "reading_time_minutes": 7,
    "checks": {
      "meta_title_length_ok": true,
      "meta_description_length_ok": true,
      "slug_format_ok": true,
      "keyword_in_title": true,
      "keyword_in_intro": true,
      "keyword_in_h2": true,
      "has_faq_section": true,
      "heading_hierarchy_ok": true
    },
    "warnings": [],
    "seo_score": 10
  },
  "outline": [
    {
      "number": "I",
      "title": "Introduction to Deep Learning",
      "items": [
        { "type": "bullet", "text": "Definition of deep learning" }
      ]
    }
  ],
  "blog": [
    { "type": "title", "text": "Deep Learning Explained" },
    { "type": "paragraph", "text": "Deep learning is a subset of machine learning..." },
    { "type": "heading", "level": 2, "text": "What Is Deep Learning?" },
    { "type": "bullet", "text": "Used in image recognition and NLP" }
  ],
  "feedback": {
    "score_label": "8/10",
    "summary": "",
    "strengths": ["Well structured"],
    "issues": ["Could add more examples"],
    "revisions": ["Add case studies"]
  },
  "score": 8,
  "revised_blog": [ ... ]
}
```

### Content Block Types

| Type | Description |
|------|-------------|
| `title` | Main H1 heading (one per post) |
| `heading` | Section heading with `level` (1–6) |
| `paragraph` | Body text |
| `bullet` | List item |

Use `revised_blog` as the final published content. The `seo` object provides metadata for your page `<title>`, meta description, and URL slug.

## Workflow

```mermaid
flowchart LR
    A[Topic] --> B[Create Outline]
    B --> C[Write Blog Draft]
    C --> D[Evaluate Blog]
    D -->|score >= 8| E[Finalize]
    D -->|score < 8| F[Revise Blog]
    F --> G[Structured JSON + SEO]
    E --> G
```

## LangGraph CLI (optional)

You can inspect the workflow graph with the LangGraph CLI:

```bash
cd backend
langgraph dev
```

Graph definition: `backend/langgraph.json` → `blog_workflow`

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `GROQ_API_KEY` | Yes | API key from [Groq Console](https://console.groq.com/) |

## License

MIT (or your preferred license)

