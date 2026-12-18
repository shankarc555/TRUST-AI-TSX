# TSX-TRUST-AI --- Project Handoff & Technical Knowledge Base

**Purpose:** Portable handoff for continuing development on another
Windows laptop or an official workstation.\
**Project location (current machine):**
`C:\WORKING FOLDER\TSX-TRUST-AI`\
**Status date:** 18 December 2026\
**Project status:** Local inference API working; 13 TSX Trust tutorial
videos transcribed; RAG indexing and production UI remain to be
implemented.

------------------------------------------------------------------------

## 1. Project objective

Build a locally hosted AI assistant for a Canada-based
financial-services / transfer-agent context, using publicly available
TSX Trust website content and tutorial videos.

The assistant should answer end-user questions about estate settlement
and securities transfer guidance using approved public information, with
traceable source references and video timestamps.

### Core requirements

-   Use public content from `https://myportal.tsxtrust.com/?lang=en` and
    approved public TSX Trust material.
-   Run LLM inference locally using Ollama and Microsoft
    Phi-4-mini-instruct as the baseline.
-   Do not call external LLM APIs.
-   Keep the LLM replaceable behind a stable application interface.
-   Keep retrieval and the knowledge base local in the initial design.
-   Provide grounded answers, source titles and timestamp references
    where applicable.
-   Do not process authenticated/customer-specific workflows or collect
    personal/account information.
-   Clearly state when the knowledge base does not support an answer; do
    not invent policies, fees, eligibility rules or legal requirements.
-   Treat public information as informational guidance, not financial or
    legal advice.
-   Design with Canadian privacy, security, auditability, data residency
    and model governance in mind.

**Model decision:** Microsoft Phi-4-mini-instruct via Ollama. Chinese
models were explicitly ruled out.

------------------------------------------------------------------------

## 2. Current architecture

### 2.1 Data and ingestion

1.  Discover public website pages and tutorial links.
2.  Catalogue the video metadata.
3.  Download video files with resumable HTTP range requests.
4.  Extract audio locally using Chromium / Playwright.
5.  Convert audio to mono 16 kHz WAV.
6.  Transcribe using Faster-Whisper `base.en` on CPU.
7.  Clean and split source text into retrieval chunks.
8.  Generate local embeddings.
9.  Store vectors, metadata and source mappings in a local vector index.

### 2.2 Runtime RAG

1.  User submits a question through the web interface.
2.  Backend embeds the question.
3.  Retriever searches the local vector database.
4.  Relevant text chunks and source metadata are assembled into context.
5.  Ollama runs Phi-4-mini using retrieved context only.
6.  The response includes concise guidance and citations to source
    documents/videos, including timestamps where available.
7.  If relevant support is absent, the assistant says it cannot confirm
    the answer from the available TSX Trust material.

### 2.3 Current implementation versus planned components

  Component                                 Status
  ----------------------------------------- -------------------------------------------
  Ollama + Phi-4-mini local inference       Working
  FastAPI backend                           Working
  Health endpoint                           Working
  Basic chat endpoint                       Working
  Static HTML crawler                       Implemented; insufficient for SPA content
  Playwright website inspection             Working
  Tutorial catalogue                        Completed: 13 videos
  Resumable video downloader                Working
  Browser-based audio extraction            Working
  Faster-Whisper transcription              Working
  All 13 video transcripts                  Completed
  Text cleaning and semantic chunking       Planned
  Local embedding model                     Planned
  FAISS or Chroma vector store              Planned
  Retrieval and source-grounded prompting   Planned
  Citation/timestamp rendering              Planned
  Production frontend                       Planned
  Evaluation and deployment hardening       Planned

------------------------------------------------------------------------

## 3. Development environment

### Current development machine

-   Windows 11 environment.
-   HP Victus laptop.
-   AMD Ryzen processor.
-   NVIDIA RTX 2050 with 4 GB VRAM.
-   16 GB system RAM.
-   Windows PowerShell.
-   Miniconda.

The current machine is adequate for development and testing Phi-4-mini,
but it is not the recommended production hardware.

### Conda environment

-   Environment name: `tsxtrust-ai`
-   Python: 3.14.11
-   Environment path: `C:\ProgramData\miniconda3\envs\tsxtrust-ai`
-   `PYTHONNOUSERSITE=1` is configured for this environment to avoid
    accidental imports from the Windows user site-packages directory.

Activate:

``` powershell
conda activate tsxtrust-ai
```

Verify:

``` powershell
python --version
python -c "import sys; print(sys.executable)"
```

Expected Python executable:

``` text
C:\ProgramData\miniconda3\envs\tsxtrust-ai\python.exe
```

### Important installed tools and libraries

-   Ollama 0.40.23 (as installed/verified on the development machine)
-   Model: `phi4-mini`
-   FastAPI
-   Uvicorn
-   Ollama Python client
-   HTTPX
-   BeautifulSoup
-   PyMuPDF
-   Playwright
-   Chromium installed for Playwright
-   Faster-Whisper 1.2.1
-   PyAV 19.1.0
-   FFmpeg installed from conda-forge
-   Conda environment uses Python 3.14.11

**Compatibility patch:** Faster-Whisper 1.2.1 called
`av.open(..., metadata_errors="ignore")`, which failed with the
installed PyAV 19.1.0. The local file `faster_whisper\audio.py` was
patched to remove the unsupported `metadata_errors` argument. A backup
was created as `audio.py.bak` in the package directory. Recheck
compatibility when rebuilding the environment on another machine; do not
blindly copy the patched site-packages directory.

### Hugging Face warning

Faster-Whisper may display an unauthenticated Hugging Face Hub warning
when downloading its model. This is a download-rate notice, not a
transcription failure. A token is not required for public model
downloads under normal conditions.

------------------------------------------------------------------------

## 4. Ollama and model configuration

-   Ollama endpoint: `http://localhost:11434`
-   Model name: `phi4-mini`
-   Model identifier observed: `78fad5d182a7`
-   Model size downloaded: approximately 2.5 GB
-   Loaded memory observation: approximately 3.7 GB
-   Initial context window observed: 4096
-   GPU/CPU split observed: approximately 64% GPU / 36% CPU on RTX 2050.

Check model:

``` powershell
ollama list
ollama ps
```

Test model:

``` powershell
ollama run phi4-mini
```

Keep inference local. Do not replace the model with an external hosted
LLM endpoint without an explicit architecture decision.

------------------------------------------------------------------------

## 5. Ports and running services

  Service                           Port URL
  ------------------------------ ------- --------------------------
  SmartMLRO (separate project)      8000 Do not disturb
  TSX-TRUST-AI FastAPI              8010 `http://127.0.0.1:8010`
  Ollama                           11434 `http://localhost:11434`

Start the TSX backend from the project root:

``` powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8010 --reload
```

Useful endpoints:

-   API health: `http://127.0.0.1:8010/health`
-   Swagger UI: `http://127.0.0.1:8010/docs`

The health endpoint was verified to return a healthy API, connected
Ollama service and available `phi4-mini` model.

**Do not use port 8000**; it belongs to the user's separate SmartMLRO
project.

------------------------------------------------------------------------

## 6. Project folder structure

Current known project structure:

``` text
TSX-TRUST-AI/
├── backend/
│   ├── api/
│   ├── ingestion/
│   │   ├── browser_diagnostic.py
│   │   ├── catalogue_videos.py
│   │   ├── check_browser_audio.py
│   │   ├── download_sample_video.py
│   │   ├── extract_audio_browser.py
│   │   ├── inspect_controls.py
│   │   ├── inspect_first_video.py
│   │   ├── inspect_tutorials.py
│   │   ├── inspect_video_controls.py
│   │   ├── inspect_video_metadata.py
│   │   ├── transcribe_sample.py
│   │   ├── transcribe_all_videos.py
│   │   └── website_crawler.py
│   ├── rag/
│   ├── services/
│   └── main.py
├── frontend/
├── knowledge_base/
│   ├── web/
│   ├── pdf/
│   ├── videos/
│   └── processed/
├── vector_db/
├── logs/
├── tests/
└── config/
```

Some folders are currently empty or reserved for upcoming
implementation.

### Important generated files

-   `knowledge_base\processed\video_catalogue.json`
-   `knowledge_base\processed\batch_transcription_log.json`
-   `knowledge_base\processed\*_transcript.txt`
-   `knowledge_base\processed\*.wav`
-   `knowledge_base\videos\*.mp4`
-   `knowledge_base\web\crawl_report.json`
-   `knowledge_base\processed\pages.jsonl` (crawler output, currently
    not populated with SPA body content)

The sample transcript generated earlier is also present as:

`knowledge_base\processed\01_probated_canadian_estate_transcript.txt`

The batch pipeline uses a title-derived filename:

`01_a_simple_guide_to_settling_a_probated_canadian_estate_transcript.txt`

The batch transcript should be treated as the canonical batch output.
The earlier sample file is a duplicate/earlier naming convention.

------------------------------------------------------------------------

## 7. TSX Trust website findings

Target landing page:

`https://myportal.tsxtrust.com/?lang=en`

### Website technology and crawling

-   Initial HTTP GET returned a small HTML shell (739 bytes).
-   HTML contains a root `div` and JavaScript bundle.
-   Static BeautifulSoup extraction returned no page body text.
-   Playwright/Chromium successfully rendered the visible application.
-   The site is a JavaScript-rendered SPA.
-   Initial network inspection showed no meaningful application
    XHR/fetch calls on the landing page.
-   The tutorial list appears after clicking the "Watch Tutorials"
    button.
-   Do not enter customer-specific workflows, submit personal details or
    interact with authenticated flows.

### Landing-page content observed

-   TSX TRUST
-   Watch Tutorials
-   Français
-   Estate settlement help prompt
-   Launch now
-   Contact Us
-   Terms of Use
-   Privacy Policy
-   Accessibility
-   Complaint Procedure
-   Regulatory Disclosures
-   Fraud Prevention

Some footer links point to public TSX Trust website pages.

### Tutorial catalogue

The catalogue contains 13 videos, with approximately 21.6 minutes of
total audio.

1.  A Simple Guide to Settling a Probated Canadian Estate --- 141.9 sec
2.  A Simple Guide to Settling a Non-Probated Canadian Estate --- 174.5
    sec
3.  A Simple Guide to Settling a Quebec Estate --- 139.5 sec
4.  A Simple Guide to Settling an International Estate --- 123.2 sec
5.  Medallion Signature & Signature Guarantees --- 151.0 sec
6.  TSX Trust's ID Guarantee Program --- 130.7 sec
7.  How to Replace Lost Certificates --- 111.8 sec
8.  Understanding Estate Transfer Fees --- 80.6 sec
9.  How Does the Paperless Legal Process Work? --- 75.7 sec
10. Getting Started --- 54.6 sec
11. Settling Probated Estates --- 52.9 sec
12. Settling Non-Probated Estates --- 22.6 sec
13. Final Steps --- 38.0 sec

The first nine are Canadian/international estate tutorial subjects; the
final four include U.S. estate guidance.

------------------------------------------------------------------------

## 8. Completed video transcription milestone

**Status: 13/13 videos successfully processed.**

The final batch command was:

``` powershell
python -m backend.ingestion.transcribe_all_videos
```

The final console output confirmed:

``` text
Batch processing finished.
Progress log: knowledge_base\processed\batch_transcription_log.json
Transcripts: C:\WORKING FOLDER\TSX-TRUST-AI\knowledge_base\processed
```

All 13 transcript files were saved. No failed video is shown in the
supplied final batch output.

### Processing pipeline

-   Download: HTTPX streaming with byte-range resume and retry.
-   Audio decode: Chromium AudioContext through Playwright.
-   Output audio: mono, 16 kHz, 16-bit WAV.
-   Transcription: Faster-Whisper `base.en`, CPU, `int8`.
-   VAD: enabled.
-   Beam size: 5.
-   Output: timestamped transcript lines.

### Important transcription quality notes

The transcripts are machine-generated and need review before they become
authoritative retrieval material. Examples of possible recognition
errors observed:

-   "Proof of Executiveship" in the first video may be a recognition
    error.
-   "We'll search certificates" in the Quebec video may be a recognition
    error.
-   Some legal terms and amounts should be checked against the original
    video, captions or official written source.

Do not silently correct legal terminology or amounts based only on
general knowledge. Preserve the raw transcript and create a separate
reviewed/corrected version with provenance.

The first video also contains statements about fees and eligibility
thresholds. Treat all such figures as source-version-specific and verify
against current official TSX Trust material before answering users.

------------------------------------------------------------------------

## 9. Website crawler and public content scope

The initial crawler uses HTTPX and BeautifulSoup, robots.txt policy, URL
normalization, a page cap and output files. It encountered the SPA shell
and extracted zero useful body pages.

Playwright confirmed that the tutorial catalogue is interactive. The
next crawler iteration should use browser-rendered DOM extraction for
approved public pages.

Recommended ingestion scope:

-   Landing page and public help content.
-   Public tutorial descriptions and videos.
-   Public FAQs and written guidance.
-   Public forms/checklists and their instructions, if available.
-   Public fee descriptions, with publication/review dates.
-   Public contact information and complaint/accessibility/legal pages
    only if in scope.

Keep a source registry with URL, title, content type, retrieval date,
language, source version, approval status and checksum.

Do not crawl beyond public/approved content or attempt to bypass access
controls.

------------------------------------------------------------------------

## 10. Next development milestones

### Milestone 1 --- Review and normalize content

1.  Confirm all 13 transcript files exist.
2.  Review machine transcription against the videos.
3.  Preserve raw transcripts.
4.  Create reviewed transcripts as separate files.
5.  Extract public written content and approved PDF materials.
6.  Add source metadata and retrieval dates.

### Milestone 2 --- Build a clean knowledge corpus

Create normalized records containing:

-   `source_id`
-   `source_title`
-   `source_url`
-   `content_type`
-   `language`
-   `retrieved_at`
-   `source_version` or content hash
-   `start_time` and `end_time` for video segments
-   `text`
-   `review_status`

### Milestone 3 --- Chunking and embeddings

-   Chunk by topic, step, document section or meaningful transcript
    segment.
-   Keep each chunk understandable without excessive dependence on
    neighboring text.
-   Preserve video title and timestamps on every video chunk.
-   Use a locally downloaded sentence-transformer embedding model.
-   Candidate model: `all-MiniLM-L6-v2` as an initial lightweight
    baseline.
-   Evaluate alternatives for retrieval quality and Canadian English
    terminology.
-   Store embeddings locally.

### Milestone 4 --- Vector database

Choose one for the initial implementation:

-   FAISS: simple local index, low operational overhead.
-   Chroma: convenient local persistence and metadata handling.

Do not deploy both initially. Keep an abstraction layer so the vector
database can be changed later.

### Milestone 5 --- RAG service

Implement:

1.  Query normalization.
2.  Local query embedding.
3.  Top-k retrieval.
4.  Similarity threshold and optional reranking.
5.  Context construction with source references.
6.  Grounded Phi-4-mini prompt.
7.  Answer generation.
8.  Citation formatting.
9.  Refusal/abstention when evidence is insufficient.

### Milestone 6 --- Evaluation

Build a human-reviewed golden question set from official public TSX
Trust content.

Measure:

-   Retrieval recall@k.
-   Citation correctness.
-   Groundedness / unsupported-claim rate.
-   Answer completeness.
-   Correct handling of contradictory or outdated sources.
-   Abstention when the corpus lacks an answer.
-   Latency and memory under concurrent use.

Do not use model-generated answers as the only evaluation ground truth.

### Milestone 7 --- User interface and security

-   Internal web chat UI.
-   Corporate SSO / authentication.
-   Role-based access if required.
-   Audit logs with approved retention.
-   HTTPS and private network access.
-   No direct public exposure of Ollama or vector DB.
-   Clear informational-only disclaimer.
-   Source links and video timestamp references in answers.

### Milestone 8 --- Production readiness

-   Pin dependencies and model versions.
-   Build reproducible installation scripts.
-   Add health checks and monitoring.
-   Add backup/restore procedures for corpus and vector index.
-   Test disaster recovery.
-   Establish source refresh and review cadence.
-   Conduct security, privacy and model governance review.

------------------------------------------------------------------------

## 11. Azure cost-conscious deployment direction

The preferred low-cost Azure architecture discussed:

-   Azure Container Apps for FastAPI and web UI.
-   One Azure NC8as T4 v3 GPU VM for local Ollama inference and RAG.
-   NVIDIA T4 16 GB GPU.
-   8 vCPU and 56 GB RAM.
-   Azure Blob Storage for source documents, videos, transcripts and
    backups.
-   FAISS or Chroma initially co-located with the inference VM.
-   Canada Central / Canada East subject to SKU availability,
    organizational approval and data-residency review.

An indicative reference estimate discussed for NC8as T4 v3 running 24/7
was approximately **US\$549/month for compute only**. This is not a
current binding quote. Storage, network egress, backups, taxes and other
services are additional. Verify current regional pricing and quota
before provisioning.

For development, use a lower-cost CPU VM or local developer machine; use
GPU capacity only when needed. Spot VMs may be suitable for
interruptible development/batch workloads, not as the sole production
inference host.

------------------------------------------------------------------------

## 12. Hardware sizing direction

### Development workstation (if locally provisioned)

-   Modern Ryzen 9 / Intel Core Ultra 9 class CPU.
-   64 GB RAM recommended.
-   NVIDIA GPU with at least 16 GB VRAM for larger model experiments.
-   2 TB NVMe SSD.
-   Windows 11 Pro or Ubuntu LTS.

### Production (Azure-first cost-conscious plan)

-   NC8as T4 v3 GPU VM.
-   8 vCPU, 56 GB RAM, NVIDIA T4 16 GB.
-   24/7 reference compute estimate approximately US\$549/month, subject
    to region and pricing verification.
-   Separate application layer using Container Apps.
-   Azure Blob Storage for durable source and backup storage.

These are sizing recommendations, not guaranteed concurrency or latency
commitments. Benchmark with real questions and actual context lengths
before procurement.

------------------------------------------------------------------------

## 13. Important operating instructions for the next developer session

-   Work from the project root: `C:\WORKING FOLDER\TSX-TRUST-AI`.
-   Activate `conda activate tsxtrust-ai`.
-   Use PowerShell commands and provide one step at a time.
-   Assume a step succeeded unless the user reports an error or
    unexpected output.
-   Do not ask for routine success output.
-   When creating Python scripts, save them using a PowerShell
    here-string piped to `Set-Content`, then run with
    `python -m backend.ingestion.<module>`.
-   Do not paste raw Python statements directly into PowerShell.
-   Keep TSX-TRUST-AI on port 8010; port 8000 belongs to SmartMLRO.
-   Ollama is on port 11434.
-   Do not disable Windows security protections to solve package issues.
    The current machine's Smart App Control was turned off by the user
    after it blocked DLL loading; do not assume the official laptop has
    the same setting.
-   Rebuild the Conda environment cleanly on the official laptop; do not
    copy the old `site-packages` folder.
-   Copy source code, configuration templates, catalogue, transcripts
    and other required data. Large MP4/WAV files can be copied
    selectively or re-downloaded/re-generated if permitted.
-   Never include passwords, tokens, SSH private keys, account IDs or
    other secrets in the handoff.

------------------------------------------------------------------------

## 14. Recommended portability package

For transfer to the official laptop, include:

1.  `backend/` source code.
2.  `config/` templates, with secrets removed.
3.  `tests/`.
4.  `knowledge_base/processed/video_catalogue.json`.
5.  All 13 reviewed/raw transcript files and the batch log.
6.  `knowledge_base/web/` crawler reports and extracted approved public
    content.
7.  `requirements.txt` or a pinned environment specification.
8.  This handoff document.
9.  Architecture diagram image, if retained separately.

MP4 and WAV files are large and can be transferred separately or
regenerated. Preserve transcripts and source mappings because they are
the key knowledge assets.

Before moving the project, create a checksum manifest for the files
being transferred and verify it on the destination machine.

------------------------------------------------------------------------

## 15. Immediate next action

The next best engineering step is **not another model change**. It is to
review and normalize the 13 transcripts, extract the remaining approved
public website/PDF material, and then implement chunking, embeddings and
vector retrieval.

This keeps the project grounded in TSX Trust source material and creates
a reliable foundation for a production-quality RAG assistant.
