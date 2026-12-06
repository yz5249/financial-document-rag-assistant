from pathlib import Path
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.units import inch
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

ROOT=Path(__file__).parent
DOC=ROOT/'docs'; DOC.mkdir(exist_ok=True)
navy=colors.HexColor('#12304B'); teal=colors.HexColor('#0E7490'); grey=colors.HexColor('#465467')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='CoverTitleX',parent=styles['Title'],fontName='Helvetica-Bold',fontSize=23,leading=29,textColor=navy,spaceAfter=18,alignment=0))
styles.add(ParagraphStyle(name='HeadingX',parent=styles['Heading2'],fontName='Helvetica-Bold',fontSize=12.2,leading=17,textColor=teal,spaceBefore=14,spaceAfter=6))
styles.add(ParagraphStyle(name='BodyX',parent=styles['BodyText'],fontName='Helvetica',fontSize=9.6,leading=14.7,spaceAfter=7))
styles.add(ParagraphStyle(name='SmallX',parent=styles['BodyText'],fontSize=8.5,leading=12,spaceAfter=6))
content=[]
def p(t,small=False): content.append(Paragraph(t, styles['SmallX' if small else 'BodyX']))
def h(t): content.append(Paragraph(t,styles['HeadingX']))
content.append(Paragraph('AI-Powered Financial Document Research Assistant',styles['CoverTitleX']))
p('<b>Final Project Report | Generative AI Course | Prototype Evaluation</b>')
p('<b>Prepared for group submission.</b> Add the full team roster, course number, section, and repository URL before uploading.')
p('<b>Summary.</b> This project implements a reproducible financial-document research prototype designed for SEC Form 10-K filing analysis. The system ingests text-based documents, chunks them, retrieves matching passages, presents extractive evidence-linked answers, and tags eight predefined risk categories. It also compares risk-theme presence across two documents. These additions provide a more structured workflow than a basic chat-with-PDF interface. The delivered application supports two modes: a fully offline TF-IDF extractive baseline, and a configurable generative RAG pathway using external neural embeddings and an LLM. External model execution requires API credentials and was not tested against the live provider in this submission.')
h('1. Problem and Objective')
p('Annual financial filings are lengthy and can be difficult to examine efficiently. Analysts need to locate relevant statements, verify sources, and compare disclosed risks. Our objective is a document-aware assistant that reduces document-navigation friction while preserving an evidence trail. The scope is intentionally constrained to a demonstrable, explainable prototype, with risk classification marked as exploratory rather than a financial conclusion.')
h('2. Dataset and Provenance')
p('The proposed production data source is publicly accessible U.S. SEC EDGAR Form 10-K annual filings. SEC offers filing search and programmatic submissions metadata. The accompanying code supports user-supplied SEC HTML and text-based PDF files, along with DOCX and TXT. No externally sourced company filings are bundled in the tested package. For a reproducible smoke test, we include two clearly labeled <b>synthetic</b> Harbor Electronics examples; they are fictional and must not be presented as actual corporate filings or empirical evidence about a real issuer.')
p('Data sourcing plan: choose two consecutive Form 10-K filings for one issuer; save original URLs, filing dates, and access dates; select the full filing or the Item 1A risk factor content; and record text extraction limitations. SEC references: https://www.sec.gov/edgar/search/ and https://www.sec.gov/search-filings/edgar-application-programming-interfaces .', True)
h('3. System Architecture and Implementation')
p('<b>Ingestion.</b> FastAPI POST /documents accepts a named document and extracts its text using pypdf (PDF), python-docx (DOCX), BeautifulSoup (HTML), or a UTF-8 decoder (TXT). A file-size limit of 8 MB is applied. Image-only PDFs are not OCR processed.')
p('<b>Preprocessing.</b> Each file is split into 140-word chunks with 30 words of overlap. Passage IDs record a document identifier, chunk index, and uploaded source filename. Index state is held in memory.')
p('<b>Retrieval.</b> By default scikit-learn TF-IDF encodes unigrams and bigrams and cosine similarity ranks chunks. If RETRIEVAL_MODE=embeddings and an OpenAI API key are supplied, pretrained neural embeddings replace lexical retrieval; this live mode was not independently benchmarked.')
p('<b>Grounded answer.</b> A lightweight extractive stage ranks sentences within the retrieved passages using question word overlap. Returned text includes [document_id:chunk_id] provenance and the source chunks with scores. When no relevant retrieval is found, the API explicitly reports insufficient evidence. In optional RAG_MODE=generative, an LLM composes a response from retrieved excerpts and validates returned source identifiers. The offline default remains extractive.')
p('<b>Additional features.</b> The risk endpoint detects eight interpretable categories (cybersecurity, regulatory, supply chain, macroeconomic, competition, climate, liquidity, geopolitical) based on literal term matching. A comparison endpoint contrasts the detected theme sets from two documents. Because the method scans the entire text, its findings may include mentions outside Item 1A and must be manually reviewed.')
h('4. API and Deployment')
p('The application exposes GET /health, GET /documents, POST /documents, POST /ask, GET /risks/{document_id}, and POST /risks/compare. Interactive OpenAPI documentation is served at /docs. A Dockerfile installs dependencies and runs uvicorn on port 8000; the container defaults to a synthetic sample document so it can be demonstrated without network access. Local package tests were executed; Docker execution was not independently confirmed in the authoring environment.')
h('5. Results and Verification')
p('The test suite includes eight passing automated API tests (four API baselines and four tests of configuration/model integration): (1) ingestion, evidence-linked retrieval, and risk themes; (2) empty-evidence handling and missing-document response; (3) two-document risk comparison; and (4) unsupported format rejection. Run the tests locally using <font face="Courier">python -m pytest -q</font>. The environment used for this report returned <b>8 passed</b>. Optional external model responses were mocked; no live LLM benchmark was conducted. These are functional tests on small synthetic content, not estimates of accuracy on real SEC 10-K documents.')
p('<b>Illustrative demonstration:</b> Ask "What cybersecurity risks are described?" against document ID demo; the API returns retrieved source text and a document/chunk identifier. The risk endpoint reveals detected categories. Upload synthetic_previous_year.txt as ID prior; the comparison endpoint reports shared and differing categories. No claim of accurate year-over-year real-issuer financial risk shifts follows from this demonstration.')
h('6. Evaluation Design (Proposed; Not Yet Completed)')
p('For a credible empirical assessment, the team should select two authentic 10-Ks and independently annotate a set of approximately 20 factual questions with correct evidence passages. Evaluate Recall@3 on aligned chunks, supported-answer rate by human review, citation validity, and qualitative risk-tag precision and recall against a labeled Item 1A subset. Save question prompts and reference answers in version control. No real-document accuracy scores are reported because this study has not yet been performed.')
h('7. Limitations and Responsible Use')
p('Major limitations include offline-mode lexical retrieval, unverified faithfulness of LLM output even when citation IDs are valid, paid model/API dependencies in optional generative mode, simplistic keyword tagging, fragile sentence segmentation at chunk boundaries, inaccurate matches outside intended risk sections, missing OCR, no durable data storage, no user authentication, and citations to chunk identifiers rather than PDF page numbers. Extractive evidence can be incomplete or out of context. No financial or investment action should rely on these outputs alone. The document is a class prototype and is not investment advice.')
h('8. Connection to Course Concepts')
p('The pipeline applies text tokenization and numeric feature representations, conceptually related to sequence representations and embeddings discussed in Module 6. Module 5 introduces latent-space representations and autoencoder/VAE architectures; those models are <b>not</b> implemented here. The offline baseline is TF-IDF; optional pretrained neural embeddings and pretrained LLM generation are integrated but not trained from scratch. The project does not train RNN, LSTM, VAE, or GAN models. An optional semantic retriever and LLM strengthen the project\'s direct connection to neural generative AI.')
h('9. Future Development')
p('The code now includes optional neural embeddings and evidence-constrained LLM synthesis. Next steps are to (a) test the live provider and quantify cost, (b) add persistent indexing and semantic faithfulness checks, (c) isolate Item 1A risk sections, (d) evaluate on genuine SEC filings, and (e) deploy securely with access controls. These steps are not completed deliverables.')
h('10. Reproducibility and References')
p('Install dependencies with pip install -r requirements.txt, then run DEMO_DOC_PATH=demo_data/synthetic_10k_example.txt uvicorn app.main:app --reload. For Docker: docker build -t financial-rag . and docker run --rm -p 8000:8000 financial-rag. Open http://localhost:8000/docs and follow the README demonstration calls. A project repository link must be added after uploading code to GitHub.')
p('References: U.S. Securities and Exchange Commission, EDGAR Search (https://www.sec.gov/edgar/search/); SEC EDGAR APIs (https://www.sec.gov/search-filings/edgar-application-programming-interfaces); course Module 5 and Module 6 slide decks supplied by the project group. Access and publication details for any actual chosen filings should be added before final submission.',True)

def foot(canvas,doc):
 canvas.setFont('Helvetica',8); canvas.setFillColor(grey)
 canvas.drawString(47,32,'Financial Document Research Assistant | Course final project')
 canvas.drawRightString(566,32,str(doc.page))
SimpleDocTemplate(str(DOC/'Final_Project_Report.pdf'),pagesize=(612,792),rightMargin=47,leftMargin=47,topMargin=48,bottomMargin=48,title='Financial Document Research Assistant — Final Project Report').build(content,onFirstPage=foot,onLaterPages=foot)

slides=[
('FINANCIAL DOCUMENT RESEARCH','An evidence-first prototype for SEC 10-K research','Research question: Can structured retrieval make annual-filing review easier to verify?'),
('THE PROBLEM','Financial filings are long and difficult to navigate','Target users need evidence-linked questions, traceable passages, and risk-theme comparisons.'),
('PROJECT OBJECTIVE','Beyond a generic chat-with-PDF workflow','Upload documents  |  retrieve relevant passages  |  show evidence  |  tag risk themes  |  compare documents'),
('DATA & PROVENANCE','SEC EDGAR Form 10-K is the intended real-world source','Current package uses only clearly labeled synthetic demonstration documents. Real 10-K evaluation is still pending.'),
('ARCHITECTURE','Document → chunks → retrieval → evidence answer','PDF / DOCX / HTML / TXT  →  140-word chunks  →  TF-IDF or neural embeddings → ranked passages → extractive or LLM answer'),
('VALUE-ADDED FEATURES','Explainable analysis beyond search','Eight risk themes detected by transparent keywords; evidence snippets returned; two-document theme comparison.'),
('API + DOCKER','Container-oriented, interactive prototype','FastAPI routes: /documents, /ask, /risks/{id}, /risks/compare. Swagger UI: localhost:8000/docs. Dockerfile included.'),
('DEMONSTRATION','Reproducible synthetic example','1. Ask about cybersecurity in demo.  2. Inspect source references.  3. Upload prior.  4. Compare theme sets. Synthetic data only.'),
('TESTING & RESULTS','8 of 8 automated tests passed','Covers upload, evidence, risks, validation, and mocked LLM/embedding paths. No real SEC benchmark or live API verification claimed.'),
('LIMITATIONS','Why this is a prototype, not a production model','Offline TF-IDF; optional external LLM needs key; unverified semantic faithfulness; no OCR or persistence; chunk citations, not page citations.'),
('NEXT STEPS','Roadmap to a full generative RAG application','Test live LLM + embeddings; authentic EDGAR filings; Item 1A parsing; human-scored faithfulness and citation evaluation.'),
('THANK YOU','Questions and discussion','Repository URL: [insert link]   |   Team names: [insert full roster]')]
prs=Presentation(); prs.slide_width=Inches(13.333); prs.slide_height=Inches(7.5)
for idx,(title,subtitle,body) in enumerate(slides):
 s=prs.slides.add_slide(prs.slide_layouts[6]); bg=s.background.fill; bg.solid(); bg.fore_color.rgb=RGBColor(246,248,251)
 shape=s.shapes.add_shape(1,0,0,Inches(.17),Inches(7.5)); shape.fill.solid(); shape.fill.fore_color.rgb=RGBColor(12,115,143); shape.line.fill.background()
 textbox=s.shapes.add_textbox(Inches(.72),Inches(.6),Inches(11.6),Inches(.52)); tf=textbox.text_frame; tf.text='GENERATIVE AI  /  FINAL PROJECT'; r=tf.paragraphs[0].runs[0];r.font.size=Pt(15);r.font.bold=True;r.font.color.rgb=RGBColor(12,115,143)
 textbox=s.shapes.add_textbox(Inches(.72),Inches(1.52),Inches(11.6),Inches(1.15)); tf=textbox.text_frame;tf.word_wrap=True;tf.text=title;r=tf.paragraphs[0].runs[0];r.font.size=Pt(39 if len(title)<26 else 32);r.font.bold=True;r.font.color.rgb=RGBColor(18,48,75)
 textbox=s.shapes.add_textbox(Inches(.76),Inches(3.05),Inches(11.25),Inches(.94));tf=textbox.text_frame;tf.word_wrap=True;tf.text=subtitle;r=tf.paragraphs[0].runs[0];r.font.size=Pt(23);r.font.bold=True;r.font.color.rgb=RGBColor(30,86,108)
 box=s.shapes.add_shape(1,Inches(.73),Inches(4.26),Inches(11.72),Inches(1.63));box.fill.solid();box.fill.fore_color.rgb=RGBColor(233,240,246);box.line.fill.background()
 textbox=s.shapes.add_textbox(Inches(1.05),Inches(4.59),Inches(10.9),Inches(1.1));tf=textbox.text_frame;tf.word_wrap=True;tf.text=body;r=tf.paragraphs[0].runs[0];r.font.size=Pt(19);r.font.color.rgb=RGBColor(40,62,76)
 textbox=s.shapes.add_textbox(Inches(11.65),Inches(6.84),Inches(.6),Inches(.33));tf=textbox.text_frame;tf.text=f'{idx+1:02d}';r=tf.paragraphs[0].runs[0];r.font.size=Pt(12);r.font.color.rgb=RGBColor(130,144,160)
prs.save(str(DOC/'Final_Project_Presentation.pptx'))

speech='''PRESENTATION SCRIPT — roughly 6–8 minutes at a moderate speaking pace.
Complete names and GitHub URL before recording. Do not claim the synthetic examples are real SEC filings.

Slide 1 — Hello everyone. Our project is called AI-Powered Financial Document Research Assistant. We wanted to make financial reports easier to explore, while allowing users to verify the source of each answer.

Slide 2 — Annual 10-K filings can be very long. Financial analysts, researchers, and students may spend substantial time looking for relevant information. A helpful assistant should not only find a sentence, but also make it possible to check the original supporting evidence.

Slide 3 — Our proposed solution is a document research workflow. The user uploads a filing, asks a question, receives source-linked passages, and explores relevant risk topics. We also provide a comparison of risk themes across two uploaded documents. These extra features are intended to add value beyond a generic PDF chat interface.

Slide 4 — Our intended real-world data source is SEC EDGAR, which provides public annual Form 10-K filings. For the reproducible version included with this submission, we use two synthetic files about a fictional company. These demonstrate functionality, but they are not real SEC data. A real-filings evaluation is still a future task.

Slide 5 — First, our system reads PDF, DOCX, HTML, or plain text. It divides the document into overlapping chunks. It then creates TF-IDF text vectors and calculates cosine similarity between the question and each passage. The highest-scoring passages support an extractive answer. The returned citations contain the document and chunk identifiers. This is a retrieval baseline: the optional LLM pathway requires external credentials and was not tested live.

Slide 6 — We implemented structured risk analysis using eight transparent keyword categories, including cybersecurity, supply chain, regulation, and macroeconomic risks. We return matching evidence snippets for review. We also compare which categories are detected across two documents. These are heuristic indicators, not verified statements about a company's actual risk exposure.

Slide 7 — The application is implemented in Python using FastAPI. The important endpoints let users upload documents, ask questions, list detected risks, and compare two risk profiles. An interactive interface is available through the automatic Swagger documentation. We also provide a Dockerfile and requirements file, so the service can be run in a container.

Slide 8 — In our synthetic demonstration, we ask the system to find cybersecurity risk statements. The API returns matching text with chunk citations. We then upload the prior-period synthetic example and compare the detected risk categories. The purpose is to show the complete API workflow, rather than to claim an empirical finding about a real company.

Slide 9 — We ran eight automated tests and all eight passed. The tests cover ingestion and question answering, missing evidence, risk comparison, and invalid file handling. This verifies that basic API paths work. We have not yet measured retrieval accuracy on authentic company filings, so we do not report performance scores for those documents.

Slide 10 — There are several limitations. TF-IDF may miss paraphrased questions. Keyword risk categories may contain false positives. Citations reference chunks rather than original pages. The offline mode uses extractive answers; optional LLM mode requires external API credentials and can still hallucinate. These limitations matter when interpreting the results.

Slide 11 — The next step is to collect authentic 10-K reports, test our implemented optional semantic embedding and LLM integrations live, and evaluate answers with human-annotated source passages. We also plan to focus risk extraction on Item 1A and improve citation validation.

Slide 12 — In conclusion, we implemented a working document retrieval and risk exploration prototype with a reproducible API workflow. Its central strength is making evidence visible. Thank you, and we welcome your questions.
'''
(DOC/'Presentation_Script.txt').write_text(speech,encoding='utf-8')
print('created report, pptx, script')
