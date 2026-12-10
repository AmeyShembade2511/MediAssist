# main.py
from fastapi import FastAPI, HTTPException, File, UploadFile
from .schemas import UploadResponse, ChatRequest
from typing import List
from .ingest import ingest_file
from pathlib import Path
from .embeddings import embed_texts
from .retriever import retrieve
from .pinecone_client import init_pinecone, get_index
from .llm_gemini import call_gemini
from app.firebase_client import upload_to_firebase  # NEW IMPORT
import os
import logging
from app.ingest import chunk_text, read_file
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="MediAssist RAG")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# initialize pinecone at startup
@app.on_event("startup")
def startup_event():
    init_pinecone()
    # validate index exists
    try:
        get_index()
    except Exception as e:
        # Informative error: index must exist and have correct dimension
        print("Pinecone index check failed:", str(e))

@app.post("/upload", response_model=List[UploadResponse])
async def upload_documents(files: List[UploadFile] = File(...)):
    """
    Upload multiple .txt, .docx, or .pdf files:
      1️⃣ Save temporarily
      2️⃣ Upload to Firebase
      3️⃣ Ingest into Pinecone
    """
    upload_dir = Path("data")
    upload_dir.mkdir(exist_ok=True)
    responses = []

    logger.info("Starting upload for %d file(s)", len(files))

    for file in files:
        file_path = upload_dir / file.filename
        logger.info("Processing upload: %s", file.filename)
        try:
            # Save file temporarily
            with open(file_path, "wb") as f:
                content = await file.read()
                f.write(content)
            logger.info("Saved temporary file: %s", file_path)

            # 1️⃣ Upload to Firebase
            firebase_url = upload_to_firebase(str(file_path), file.filename)
            logger.info("Uploaded %s to Firebase: %s", file.filename, firebase_url)

            # 2️⃣ Ingest file for embeddings
            ingest_file(str(file_path))
            logger.info("Ingested %s into Pinecone", file.filename)

            # 3️⃣ Count number of chunks ingested
            text_content = read_file(str(file_path))
            num_chunks = len(chunk_text(text_content))

            responses.append(UploadResponse(
                filename=file.filename,
                chunks_uploaded=num_chunks,
                message=f"File uploaded & indexed successfully.",
            ))

            logger.info("Finished upload: %s (%d chunks)", file.filename, num_chunks)

        except Exception as e:
            logger.exception("Failed to process upload: %s", file.filename)
            raise HTTPException(status_code=500, detail=f"Error processing {file.filename}: {str(e)}")

    return responses


@app.post("/chat")
def chat(req: ChatRequest):
    if not req.question:
        raise HTTPException(status_code=400, detail="question required")

    # 1. embed
    q_vec = embed_texts([req.question])[0]

    # 2. retrieve
    matches = retrieve(q_vec, top_k=req.top_k or 5)

    # 3. build context snippets
    snippets = []
    for i, m in enumerate(matches):
        meta = m.get("metadata", {})
        src = meta.get("source", "unknown")
        chunk_text = meta.get("text", "")
        chunk_index = meta.get("chunk_index", "n/a")
        snippets.append(f"[{i+1}] Source: {src} | chunk_index: {chunk_index}\n{chunk_text}\n")

    # 4. build simplified prompt (no citations)
    role = req.role or "doctor"
    system_preamble = (
        "You are a helpful and knowledgeable medical assistant. "
        "Use the information provided in the snippets to give an accurate and concise answer. "
        "Do not include citations, snippet numbers, or references. "
        "If information is missing or uncertain, respond carefully and mention that it may require clinical judgment."
    )

    snippet_block = "\n---\n".join(snippets) if snippets else ""
    prompt = (
        f"{system_preamble}\n\n"
        f"User role: {role}\n"
        f"Question: {req.question}\n\n"
        f"Relevant context from retrieved snippets:\n{snippet_block}\n\n"
        "Instructions: Provide a short, well-structured answer (2–3 sentences) written naturally without any citation markers or source numbers. "
        "Avoid listing snippet identifiers or file names."
    )

    # 5. call Gemini
    llm_resp = call_gemini(prompt, temperature=0.2, max_tokens=512)

    # Return response
    return {
        "answer": llm_resp["text"],
        "retrieved": matches
    }
