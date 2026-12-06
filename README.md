# AI-Powered Financial Document Research Assistant

**Group final project | SEC 10-K document research | Retrieval-augmented generation (RAG)**

This repository implements the project proposal: upload a financial report, ask source-grounded questions, inspect retrieved evidence, view risk themes, and compare risk-theme mentions across filings. It has two operating modes:

- **Fully offline demo (default):** TF-IDF + extractive, evidence-linked responses. No key or network needed. This is **not** generative LLM inference.
- **Actual generative RAG (opt-in):** OpenAI neural text embeddings (optional) and OpenAI chat completion to synthesize a cited answer **from retrieved passages**. This mode requires an API key, internet access, and an account with available API credits. The project does **not** bundle an API key or claim that a paid API call was executed during authoring.

## File overview

| File | What it does |
|---|---|
| `app/core.py` | Parses files, chunks documents, builds TF-IDF or neural-embedding retrieval indexes, returns source evidence, risk-theme comparison |
| `app/generative.py` | Embedding API and cited LLM synthesis; validates source IDs |
| `app/main.py` | FastAPI upload, question-answering, risk and comparison endpoints |
| `Dockerfile` | Runnable Python API container |
| `tests/test_api.py` | Offline endpoint tests plus mocked LLM/embedding API tests |
| `demo_data/` | Clearly fictional, synthetic financial-risk examples |
| `docs/` | PDF final report, PPTX slides, editable presentation script |

## Start locally

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export DEMO_DOC_PATH=demo_data/synthetic_10k_example.txt
uvicorn app.main:app --reload
```

Open **http://localhost:8000/docs** to upload PDF, DOCX, HTML, or TXT documents and try every API endpoint from the browser.

## Run in Docker (required by class)

```bash
docker build -t financial-rag .
docker run --rm -p 8000:8000 financial-rag
```

Then open **http://localhost:8000/docs**. The Dockerfile is included, but Docker Engine was **not available** in the authoring environment, so container execution still needs to be verified by the team.

### Enable the real LLM and embeddings mode

Install the dependencies and set these environment variables before launching the API:

```bash
export OPENAI_API_KEY='YOUR_KEY_HERE'
export RAG_MODE=generative
export RETRIEVAL_MODE=embeddings
export LLM_MODEL=gpt-4o-mini
export EMBEDDING_MODEL=text-embedding-3-small
export DEMO_DOC_PATH=demo_data/synthetic_10k_example.txt
uvicorn app.main:app --reload
```

For Docker, **do not put credentials in the Dockerfile**. Instead:

```bash
docker run --rm -p 8000:8000 \
  -e OPENAI_API_KEY="$OPENAI_API_KEY" \
  -e RAG_MODE=generative \
  -e RETRIEVAL_MODE=embeddings \
  financial-rag
```

`RAG_MODE=generative` invokes a real chat-completions model and requires `OPENAI_API_KEY`. `RETRIEVAL_MODE=embeddings` builds and queries a real neural embedding index and also requires `OPENAI_API_KEY`. You may enable generation without neural embeddings (TF-IDF retrieval + LLM synthesis). The default offline behavior is useful for reproducing tests or avoiding costs.

**Privacy:** When model mode is enabled, extracted financial filing passages and user questions are transmitted to the configured external API provider. Do not upload confidential/private financial material without approval. There is no built-in authentication, persistence, or production security hardening.

## Example API commands

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/ask -H 'Content-Type: application/json' \
  -d '{"question":"What cybersecurity risks are described?","document_id":"demo"}'
curl http://localhost:8000/risks/demo
curl -F 'document_id=previous' -F 'file=@demo_data/synthetic_previous_year.txt' \
  http://localhost:8000/documents
curl -X POST http://localhost:8000/risks/compare -H 'Content-Type: application/json' \
  -d '{"left_id":"previous","right_id":"demo"}'
```

## Real SEC 10-K usage and evaluation

Download genuine **Form 10-K** annual filings from [SEC EDGAR](https://www.sec.gov/edgar/search/), save the filing URL and company/year in a research log, and upload the HTML/TXT or text-based PDF via `/documents`. PDF scans without extractable text need OCR outside this project. SEC filing HTML can exceed the 8 MB upload limit, so extract the relevant Item 1A section or split it into smaller files if necessary. Do not present the included synthetic examples as actual SEC reports.

A solid evaluation would manually annotate 20 questions and corresponding evidence in two real filings, measure evidence recall@3, citation validity, faithfulness, and risk-theme precision. **No real-SEC benchmark was conducted.** The automated tests confirm software behavior only, not factual accuracy or investment suitability.

## Testing

```bash
python -m pytest -q
```

The test suite mocks network model calls; passing it does *not* certify access to real OpenAI endpoints. The code enforces known citation IDs but **does not** automatically verify that each generated claim is semantically supported by its cited passage. LLMs can hallucinate even when a cited ID is valid.

## Submission checklist

1. Add team members, class details and GitHub link to the final report and presentation.
2. Upload repository to GitHub; never commit `.env` or API keys.
3. Test Docker build/run and `/docs` on a team member's computer.
4. Run real-10-K trial, ideally with `RAG_MODE=generative`, save actual anonymized sample outputs and model/cost details; update report and slides accordingly.
5. Record the required 5–10 minute presentation and submit the recording, slide deck, report and GitHub URL as directed.
