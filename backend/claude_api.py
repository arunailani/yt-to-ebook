import os
import json
import time
from groq import Groq
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))

CACHE_DIR = os.path.join(os.path.dirname(__file__), "..", "cache")
os.makedirs(CACHE_DIR, exist_ok=True)

def _client():
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY environment variable is not set")
    return Groq(api_key=key)

def get_cache_path(video_id: str, level: str) -> str:
    return os.path.join(CACHE_DIR, f"{video_id}_{level}.json")

def save_cache(video_id: str, level: str, data) -> None:
    path = get_cache_path(video_id, level)
    with open(path, "w") as f:
        json.dump(data, f)
    print(f"💾 Saved {level} cache for {video_id}")

def load_cache(video_id: str, level: str):
    path = get_cache_path(video_id, level)
    if os.path.exists(path):
        with open(path, "r") as f:
            print(f"⚡ Loaded {level} from cache — skipping this step")
            return json.load(f)
    return None

def chunk_text(text: str, chunk_size: int = 6000) -> list:
    words = text.split()
    chunks = []
    current_chunk = []
    current_length = 0

    for word in words:
        current_length += len(word) + 1
        current_chunk.append(word)
        if current_length >= chunk_size:
            chunks.append(" ".join(current_chunk))
            current_chunk = []
            current_length = 0

    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks

def summarize_chunk(chunk: str, index: int) -> str:
    response = _client().chat.completions.create(
        model="llama-3.1-8b-instant",
        max_tokens=500,
        messages=[{
            "role": "user",
            "content": f"""Summarize this portion of a video transcript clearly.
Extract all key points, concepts, definitions, and important details.
Be thorough — do not lose any important information.

Transcript portion {index + 1}:
{chunk}"""
        }]
    )
    return response.choices[0].message.content

def generate_chapter(summaries_batch: list, chapter_num: int, total_chapters: int) -> str:
    """Generate one rich detailed chapter from a batch of 5 summaries."""
    batch_text = "\n\n".join([f"Part {i+1}:\n{s}" for i, s in enumerate(summaries_batch)])

    response = _client().chat.completions.create(
        model="llama-3.1-8b-instant",
        max_tokens=2000,
        messages=[{
            "role": "user",
            "content": f"""You are an expert educator and technical writer.

You are writing Chapter {chapter_num} of {total_chapters} of a comprehensive eBook
based on a YouTube video transcript.

Using the content below, write a detailed and thorough chapter that includes:
- A clear chapter title that reflects the content
- An introduction paragraph for this chapter
- At least 5 key concepts explained in detail
- Real examples or use cases for each concept where applicable
- Code snippets or step by step instructions if relevant
- A summary paragraph at the end of the chapter

Be comprehensive and detailed. A learner should be able to understand
this topic fully just by reading this chapter.

Content for this chapter:
{batch_text}"""
        }]
    )
    return response.choices[0].message.content

def generate_quiz(chapter_titles: str, combined_content: str) -> str:
    """Generate a comprehensive quiz from chapter titles and content."""
    response = _client().chat.completions.create(
        model="llama-3.1-8b-instant",
        max_tokens=3000,
        messages=[{
            "role": "user",
            "content": f"""You are an expert educator.

Based on the following content from a YouTube video, create a comprehensive quiz.

Requirements:
- 10 multiple choice questions (4 options each)
- Cover different topics from across the entire video
- Mix easy, medium, and hard questions
- Mark the correct answer clearly with ✅
- Add a one-line explanation for each answer

Chapters covered:
{chapter_titles}

Content:
{combined_content}"""
        }]
    )
    return response.choices[0].message.content

def generate_ebook_and_quiz(transcript: str, video_id: str) -> dict:

    start_time = time.time()

    # ── LEVEL 1 — Chunk Summaries (cached) ─────────────────
    summaries = load_cache(video_id, "chunks")

    if summaries is None:
        chunks = chunk_text(transcript)
        total_chunks = len(chunks)
        print(f"\n📦 Total chunks: {total_chunks}")
        print(f"⏱️  Estimated time: {(total_chunks * 9) // 60}m {(total_chunks * 9) % 60}s")

        summaries = []
        for i, chunk in enumerate(chunks):
            elapsed = time.time() - start_time
            avg = elapsed / i if i > 0 else 9
            eta = int(avg * (total_chunks - i))
            print(f"\n⏳ Chunk {i + 1}/{total_chunks} | "
                  f"Elapsed: {int(elapsed)}s | "
                  f"ETA: {eta // 60}m {eta % 60}s")

            summary = summarize_chunk(chunk, i)
            summaries.append(summary)
            print(f"✅ Chunk {i + 1} done")

            if i < total_chunks - 1:
                print(f"⏱️  Waiting 6 seconds...")
                time.sleep(6)

        save_cache(video_id, "chunks", summaries)
    else:
        print(f"📦 {len(summaries)} chunk summaries loaded from cache")

    # ── LEVEL 2 — Generate One Chapter Per Batch ───────────
    chapters = load_cache(video_id, "chapters")

    if chapters is None:
        batch_size = 5
        total_chapters = (len(summaries) + batch_size - 1) // batch_size
        print(f"\n📖 Generating {total_chapters} chapters...")
        chapters = []

        for i in range(0, len(summaries), batch_size):
            batch = summaries[i:i + batch_size]
            chapter_num = i // batch_size + 1
            print(f"\n✍️  Writing chapter {chapter_num} of {total_chapters}...")

            chapter = generate_chapter(batch, chapter_num, total_chapters)
            chapters.append(chapter)
            print(f"✅ Chapter {chapter_num} done")

            if chapter_num < total_chapters:
                print(f"⏱️  Waiting 6 seconds...")
                time.sleep(6)

        save_cache(video_id, "chapters", chapters)
    else:
        print(f"📖 {len(chapters)} chapters loaded from cache")

    # ── ASSEMBLE FULL eBOOK ─────────────────────────────────
    print(f"\n📚 Assembling full eBook...")

    # Generate title and intro from first chapter content
    title_response = _client().chat.completions.create(
        model="llama-3.1-8b-instant",
        max_tokens=300,
        messages=[{
            "role": "user",
            "content": f"""Based on this first chapter of an eBook, suggest:
1. A compelling eBook title
2. A 2-3 sentence introduction for the whole eBook

First chapter:
{chapters[0][:1000]}

Respond in this format:
TITLE: <title here>
INTRO: <intro here>"""
        }]
    )

    title_intro = title_response.choices[0].message.content
    time.sleep(6)

    # Build full ebook
    ebook_parts = [title_intro, "\n\n---\n\n"]
    for i, chapter in enumerate(chapters):
        ebook_parts.append(f"## Chapter {i + 1}\n\n{chapter}\n\n---\n\n")

    ebook = "\n".join(ebook_parts)

    # ── GENERATE QUIZ ───────────────────────────────────────
    print(f"📝 Generating Quiz...")

    # Use first 3 chapters as context for quiz to stay under token limit
    quiz_context = "\n\n".join(chapters[:3])
    chapter_titles = "\n".join([f"Chapter {i+1}" for i in range(len(chapters))])

    quiz = generate_quiz(chapter_titles, quiz_context)
    print(f"✅ Quiz generated")

    total_time = int(time.time() - start_time)
    print(f"\n🎉 All done! Total time: {total_time // 60}m {total_time % 60}s")
    print(f"📊 eBook size: {len(ebook)} characters across {len(chapters)} chapters")

    return {"ebook": ebook.strip(), "quiz": quiz.strip()}