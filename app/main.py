"""FastAPI interface for SEC 10-K research (in-memory demo, no user authentication)."""
import os
import re
from contextlib import asynccontextmanager
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from .core import Corpus, extract_text
from .generative import configured_mode, llm_ready, semantic_ready

corpus = Corpus()

@asynccontextmanager
async def lifespan(app: FastAPI):
    demo = os.getenv('DEMO_DOC_PATH')
    if demo and os.path.exists(demo):
        with open(demo, 'rb') as f:
            corpus.add('demo', extract_text(f.read(), demo), demo)
    yield

app = FastAPI(title='Financial Document Research Assistant', version='1.0.0', lifespan=lifespan,
              description='Evidence-linked, extractive question answering and rule-based risk comparison. Not financial advice.')

class Query(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    document_id: str | None = None
    top_k: int = Field(default=3, ge=1, le=10)

class Comparison(BaseModel):
    left_id: str
    right_id: str

@app.get('/health')
def health():
    return {'status': 'ok', 'rag_mode': 'generative' if llm_ready() else 'extractive', 'retrieval_mode': 'embeddings' if semantic_ready() else 'tfidf', 'documents': len(set(p.document_id for p in corpus.passages)), 'chunks': len(corpus.passages)}

@app.post('/documents')
async def upload(document_id: str = Form(...), file: UploadFile = File(...)):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', document_id):
        raise HTTPException(422, 'Use a 1-80 character alphanumeric document ID')
    content = await file.read(8_000_001)
    if len(content) > 8_000_000:
        raise HTTPException(413, 'File larger than 8MB; split into parts before uploading')
    try:
        text = extract_text(content, file.filename or '')
        n = corpus.add(document_id, text, file.filename or 'upload')
    except Exception as exc:
        raise HTTPException(422, f'Could not index file: {str(exc)}')
    return {'document_id': document_id, 'chunks': n, 'extracted_characters': len(text)}

@app.post('/ask')
def ask(query: Query):
    if configured_mode() == 'generative' and not llm_ready():
        raise HTTPException(503, 'Generative mode requested but OPENAI_API_KEY is missing')
    try:
        return corpus.answer(query.question, query.document_id, query.top_k)
    except Exception as exc:
        raise HTTPException(502, f'Model or embedding request failed: {type(exc).__name__}')

@app.get('/risks/{document_id}')
def risks(document_id: str):
    try:
        return corpus.risk_profile(document_id)
    except KeyError:
        raise HTTPException(404, 'Document not found')

@app.post('/risks/compare')
def compare(payload: Comparison):
    try:
        return corpus.compare(payload.left_id, payload.right_id)
    except KeyError:
        raise HTTPException(404, 'One or both documents not found')

@app.get('/documents')
def docs():
    return {'documents': sorted(set(p.document_id for p in corpus.passages))}
