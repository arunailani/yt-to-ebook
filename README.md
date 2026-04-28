# YouTube → eBook + Quiz

Convert any YouTube video into a structured eBook and quiz using AI.

Paste a YouTube URL, click Generate, and get a multi-chapter eBook with a 10-question quiz — downloadable as a PDF.

## How it works

1. Fetches the video transcript via YouTube Transcript API
2. Splits it into chunks and summarizes each one with Groq/Llama
3. Groups summaries into chapters and writes each one as detailed prose
4. Assembles the full eBook with a title, intro, and all chapters
5. Generates a 10-question multiple choice quiz from the content
6. Renders everything in the browser — download as PDF with one click

## Tech stack

- **Backend** — FastAPI + Python
- **AI** — Groq API (llama-3.1-8b-instant)
- **Transcript** — youtube-transcript-api
- **PDF** — fpdf2
- **Frontend** — plain HTML/CSS/JS (no framework)
- **Deployment** — Railway

## Running locally

```bash
# Install dependencies
pip install uv
uv sync

# Add your Groq API key
echo "GROQ_API_KEY=your-key-here" > backend/.env

# Start the server
uvicorn backend.main:app --reload --port 8000
```

Open `http://localhost:8000` in your browser.

## Environment variables

| Variable | Description |
|---|---|
| `GROQ_API_KEY` | Your Groq API key — get one free at console.groq.com |

## Features

- Caching — chunks and chapters are cached locally so re-runs on the same video are instant
- PDF export — beautifully styled PDF with cover page, chapter headings, and page numbers
- Works on any video with captions/subtitles enabled
