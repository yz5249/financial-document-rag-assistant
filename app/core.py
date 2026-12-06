"""Document processing, grounded retrieval, and structured risk comparison.
All answers are extractive unless an optional LLM is separately configured.
"""
import io
import re
import math
import numpy as np
from .generative import semantic_ready, embed_texts, llm_ready, answer_with_llm
from dataclasses import dataclass, asdict
from typing import List

from bs4 import BeautifulSoup
from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

RISK_TERMS = {
    'cybersecurity': ['cybersecurity','cyberattack','data breach','information security','ransomware'],
    'regulatory': ['regulation','regulatory','compliance','laws','litigation'],
    'supply_chain': ['supply chain','suppliers','manufacturing','logistics'],
    'macroeconomic': ['inflation','interest rates','recession','economic conditions'],
    'competition': ['competition','competitors','competitive'],
    'climate': ['climate','environmental','extreme weather'],
    'liquidity': ['liquidity','cash flow','financing','credit facilities'],
    'geopolitical': ['geopolitical','tariffs','trade restrictions','sanctions'],
}

@dataclass
class Passage:
    document_id: str
    chunk_id: int
    text: str
    source: str

class Corpus:
    def __init__(self):
        self.passages: List[Passage] = []
        self.vectorizer = None
        self.matrix = None
        self.semantic_vectors = None

    def add(self, document_id: str, text: str, source: str, chunk_size=140, overlap=30):
        if not text or not text.strip():
            raise ValueError('No extractable text found')
        if not (40 <= chunk_size <= 1000 and 0 <= overlap < chunk_size):
            raise ValueError('Invalid chunk configuration')
        words = text.split()
        if not words:
            raise ValueError('No words found')
        self.passages = [p for p in self.passages if p.document_id != document_id]
        step = chunk_size - overlap
        for i, start in enumerate(range(0, len(words), step)):
            chunk = ' '.join(words[start:start + chunk_size])
            if chunk:
                self.passages.append(Passage(document_id, i, chunk, source))
            if start + chunk_size >= len(words):
                break
        self._refresh()
        return sum(p.document_id == document_id for p in self.passages)

    def _refresh(self):
        if not self.passages:
            self.vectorizer, self.matrix, self.semantic_vectors = None, None, None
            return
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words='english', max_features=35000)
        self.matrix = self.vectorizer.fit_transform([p.text for p in self.passages])
        self.semantic_vectors = None
        if semantic_ready():
            # Batch requests for long reports; index may be rebuilt after each upload.
            texts = [p.text for p in self.passages]
            vectors = []
            for start in range(0, len(texts), 64):
                vectors.extend(embed_texts(texts[start:start+64]))
            self.semantic_vectors = np.asarray(vectors, dtype=float)

    def retrieve(self, question: str, document_id=None, k=3):
        if self.matrix is None:
            return []
        valid = [i for i, p in enumerate(self.passages) if not document_id or p.document_id == document_id]
        if not valid:
            return []
        if semantic_ready():
            if self.semantic_vectors is None:
                raise RuntimeError('Semantic index unavailable; re-index documents with embedding configuration enabled')
            qv = np.asarray(embed_texts([question]), dtype=float)
            sims = cosine_similarity(qv, self.semantic_vectors[valid]).ravel()
        else:
            qv = self.vectorizer.transform([question])
            sims = cosine_similarity(qv, self.matrix[valid]).ravel()
        ranked = sorted(zip(valid, sims), key=lambda item: item[1], reverse=True)[:k]
        return [{'document_id': self.passages[i].document_id, 'chunk_id': self.passages[i].chunk_id,
                 'source': self.passages[i].source, 'text': self.passages[i].text,
                 'score': round(float(score), 4)} for i, score in ranked if score > 0]

    def answer(self, question, document_id=None, k=3):
        hits = self.retrieve(question, document_id, k)
        if llm_ready():
            return answer_with_llm(question, hits)
        if not hits:
            return {'answer': 'Insufficient evidence in the indexed documents to answer this question.', 'citations': [], 'grounded': False, 'mode': 'extractive'}
        question_terms = set(re.findall(r'[a-z]{3,}', question.lower()))
        sentences = []
        for hit in hits:
            for sentence in re.split(r'(?<=[.!?])\s+', hit['text']):
                score = len(question_terms & set(re.findall(r'[a-z]{3,}', sentence.lower())))
                if score > 0 and len(sentence) > 20:
                    sentences.append((score * hit['score'], sentence.strip(), hit))
        sentences.sort(key=lambda item: item[0], reverse=True)
        selected = []
        seen = set()
        for _, sentence, hit in sentences:
            if sentence in seen:
                continue
            seen.add(sentence)
            selected.append((sentence, hit))
            if len(selected) >= 3:
                break
        if not selected:
            selected = [(hits[0]['text'][:450], hits[0])]
        return {'answer': ' '.join(f'{sentence} [{hit["document_id"]}:{hit["chunk_id"]}]' for sentence, hit in selected),
                'citations': hits, 'grounded': True, 'mode': 'extractive'}

    def risk_profile(self, document_id):
        docs = [p for p in self.passages if p.document_id == document_id]
        if not docs:
            raise KeyError('Unknown document_id')
        found = {}
        for label, terms in RISK_TERMS.items():
            evidence = []
            for p in docs:
                if any(re.search(r'\b' + re.escape(t) + r'\b', p.text.lower()) for t in terms):
                    evidence.append({'chunk_id': p.chunk_id, 'source': p.source, 'excerpt': p.text[:350]})
            if evidence:
                found[label] = {'matching_chunks': len(evidence), 'evidence': evidence[:3]}
        return {'document_id': document_id, 'themes': found, 'method': 'Transparent keyword-tagging (not model-verified risk classification). Entire uploaded document is scanned; validate Item 1A context.'}

    def compare(self, left, right):
        l = self.risk_profile(left)['themes']
        r = self.risk_profile(right)['themes']
        return {'left': left, 'right': right, 'shared': sorted(set(l) & set(r)),
                'only_left': sorted(set(l) - set(r)), 'only_right': sorted(set(r) - set(l)),
                'caution': 'Exploratory keyword differences do not prove that disclosed business risks appeared or disappeared. Confirm against the filings.'}


def extract_text(data: bytes, filename: str) -> str:
    suffix = filename.lower().rsplit('.', 1)[-1]
    if suffix == 'pdf':
        reader = PdfReader(io.BytesIO(data))
        return '\n'.join(page.extract_text() or '' for page in reader.pages)
    if suffix == 'docx':
        from docx import Document
        return '\n'.join(p.text for p in Document(io.BytesIO(data)).paragraphs)
    if suffix in ('html', 'htm'):
        soup = BeautifulSoup(data, 'html.parser')
        for element in soup(['script','style','ix:header']): element.decompose()
        return soup.get_text(' ', strip=True)
    if suffix == 'txt':
        return data.decode('utf-8-sig', errors='replace')
    raise ValueError('Supported formats: PDF, DOCX, HTML, TXT')
