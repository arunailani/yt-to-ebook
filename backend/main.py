import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from .transcript import get_transcript, extract_video_id, get_video_title
from .claude_api import generate_ebook_and_quiz, load_cache
from .pdf_generator import convert_markdown_to_pdf

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend")
app.mount("/static", StaticFiles(directory=frontend_path), name="static")

@app.get("/")
def serve_frontend():
    return FileResponse(os.path.join(frontend_path, "index.html"))

class VideoRequest(BaseModel):
    url: str

@app.post("/generate")
def generate(request: VideoRequest):
    try:
        video_id = extract_video_id(request.url)
        master = load_cache(video_id, "master")
        if master:
            print(f"⚡ Cache found for {video_id}")
        transcript = get_transcript(request.url)
        video_title = get_video_title(request.url)
        print(f"🎬 Video title: {video_title}")
        result = generate_ebook_and_quiz(transcript, video_id)
        result["title"] = video_title
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

class PDFRequest(BaseModel):
    content: str
    filename: str = "ebook"
    video_title: str = ""

@app.post("/download-pdf")
def download_pdf(request: PDFRequest):
    try:
        output_dir = os.path.join(os.path.dirname(__file__), "..", "cache")
        safe_filename = request.filename.replace(" ", "_")[:60]
        output_path = os.path.join(output_dir, f"{safe_filename}.pdf")

        convert_markdown_to_pdf(request.content, output_path, request.video_title)

        return FileResponse(
            path=output_path,
            media_type="application/pdf",
            filename=f"{safe_filename}.pdf"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))