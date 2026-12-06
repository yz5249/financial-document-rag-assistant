from fastapi.testclient import TestClient
from app.main import app, corpus

client = TestClient(app)

def setup_function():
    corpus.passages = []
    corpus._refresh()

def test_end_to_end():
    assert client.get('/health').status_code == 200
    text = b'The company faces cybersecurity risks including data breach incidents. Supply chain disruptions could affect suppliers and manufacturing. The company is exposed to inflation.'
    res = client.post('/documents', data={'document_id': 'acme_2024'}, files={'file': ('sample.txt', text, 'text/plain')})
    assert res.status_code == 200, res.text
    result = client.post('/ask', json={'question': 'What are cybersecurity risks?', 'document_id': 'acme_2024'}).json()
    assert result['grounded'] and result['citations']
    assert '[acme_2024:0]' in result['answer']
    risks = client.get('/risks/acme_2024').json()
    assert 'cybersecurity' in risks['themes']
    assert 'supply_chain' in risks['themes']

def test_unknown_and_low_evidence():
    res = client.post('/ask', json={'question': 'What is revenue?'}).json()
    assert res['grounded'] is False
    assert client.get('/risks/missing').status_code == 404

def test_compare():
    corpus.add('a', 'Cybersecurity and data breach are major exposures.', 'a.txt')
    corpus.add('b', 'Inflation and economic conditions are major exposures.', 'b.txt')
    result = client.post('/risks/compare', json={'left_id': 'a', 'right_id': 'b'}).json()
    assert 'cybersecurity' in result['only_left']
    assert 'macroeconomic' in result['only_right']

def test_disallowed_type():
    res = client.post('/documents', data={'document_id':'x'}, files={'file':('bad.exe',b'abc')})
    assert res.status_code == 422

def test_optional_generation_rejects_missing_key(monkeypatch):
    monkeypatch.setenv('RAG_MODE', 'generative')
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    result = client.post('/ask', json={'question': 'What risks are disclosed?'})
    assert result.status_code == 503


def test_llm_generation_with_fake_sdk_response(monkeypatch):
    # Tests the synthesis path without sending data to a paid external API.
    from types import SimpleNamespace
    from app import generative
    fake = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(
        create=lambda **kw: SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='The report identifies cybersecurity risk [demo:0].'))])
    )))
    monkeypatch.setattr(generative, '_client', lambda: fake)
    hits = [{'document_id':'demo', 'chunk_id':0, 'text':'Cybersecurity risk may affect operations.', 'source':'demo.txt', 'score':0.9}]
    result = generative.answer_with_llm('What risks?', hits)
    assert result['mode'] == 'generative'
    assert result['grounded'] and '[demo:0]' in result['answer']


def test_llm_invalid_citation_rejected(monkeypatch):
    from types import SimpleNamespace
    from app import generative
    fake = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(
        create=lambda **kw: SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='Unverified [fake:99]'))])
    )))
    monkeypatch.setattr(generative, '_client', lambda: fake)
    hit = [{'document_id':'demo', 'chunk_id':0, 'text':'Some risk.', 'source':'demo.txt', 'score':0.9}]
    result = generative.answer_with_llm('What risks?', hit)
    assert result['mode'] == 'generative_validation_failed'


def test_embedding_retriever_with_mock_model(monkeypatch):
    from app import core
    monkeypatch.setattr(core, 'semantic_ready', lambda: True)
    def fake_vectors(texts):
        return [[1., 0.] if 'cyber' in t.lower() else [0., 1.] for t in texts]
    monkeypatch.setattr(core, 'embed_texts', fake_vectors)
    c = core.Corpus()
    c.add('x','Cybersecurity breach was disclosed.','x.txt', chunk_size=40)
    c.add('y','The supply chain relies on overseas shipments.','y.txt', chunk_size=40)
    hits = c.retrieve('cyber attack', k=1)
    assert hits[0]['document_id'] == 'x'
