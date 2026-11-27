# 🏠 HomeFix AI — Layered Intelligence for Home Services

A **voice-enabled multi-agent home maintenance and repair assistant** built around **LangGraph**, with service discovery, catalog-grounded recommendations, booking support and conversational clarification.

HomeFix addresses a familiar household problem: a homeowner knows the symptom but may not know which professional to contact, how much a visit costs, or what is happening with an existing appointment. The assistant accepts typed or spoken requests, dispatches the relevant specialist, retrieves evidence from a service catalog or booking snapshot, and returns a concise answer in text or speech.

The application contains eight fictional service entries and five synthetic appointments. It is a read-only engineering demonstration; it does not connect to a real dispatch system, make bookings, process refunds or diagnose hazardous equipment. All prices, ratings, service windows and booking statuses are fixtures, not live commercial information.

---

## Quick Start

From the extracted repository root:

```bash
cd homefix-ai-assistant
cp .env.example .env           # add your OpenAI API key for live mode
uv sync
uv run homefix
```

The default command starts the native LangGraph and OpenAI-backed assistant. For a completely local smoke test, no API credentials or third-party packages are needed:

```bash
python -m homefix.main --offline
```

Example local session (abridged for readability):

```text
HomeFix AI — synthetic demo. Commands: reset | quit
You > hi
HomeFix: Hello! I can help discover home repair services or check a demo booking.
You > find a plumber under 1000
HomeFix: Emergency Plumbing Visit (SVC002). Visit fee: INR 799. ...
You > where is my booking?
Please provide a demo booking ID (BKG-201), tracking ID (HF201TRK), or demo email (maya@example.com).
You > BKG-203
HomeFix: Booking BKG-203: Electrical Safety Inspection. Status: Technician Assigned. ...
```

Use `--query` for a one-shot request; omit it to start the interactive session. The offline engine uses deterministic lexical retrieval and rule-based routing. It exercises the same catalog and booking data, but is not an emulator of model outputs or native LangGraph scheduling.

---

## Prerequisites

- Python 3.11 or newer (Python 3.12 recommended for the full dependency stack).
- `uv` or `pip` for live mode and the optional audio packages.
- An OpenAI API key with access to configured chat, embeddings, transcription and speech models for live/voice execution.
- A microphone and audio output device for full voice interaction; speaker only for voice-output mode.

Install uv, if needed, using its official instructions at https://docs.astral.sh/uv/getting-started/installation/ .

```bash
python --version
uv --version
```

On Linux, audio packages may require PortAudio and libsndfile system libraries. On Windows and macOS, confirm that your terminal has permission to use the microphone. Text-only offline mode does not import audio hardware libraries.

---

## Installation

### Option A: uv ⚡ (recommended)

```bash
uv sync                        # installs application and native graph dependencies
uv sync --extra voice          # also installs microphone/playback dependencies
```

`uv sync` resolves dependencies into a virtual environment. This source distribution does not ship a generated lockfile: inspect and commit `uv.lock` after resolving successfully in your target environment. Dependency ranges are intentionally specified in `pyproject.toml`; they are not a claim of a fully tested live dependency lock.

### Option B: pip

```bash
python -m venv .venv
source .venv/bin/activate      # Linux/macOS
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
python -m pip install -e '.[voice]'   # optional voice extras
```

Copy the environment template and configure the provider:

```dotenv
OPENAI_API_KEY=your_key_here
OPENAI_CHAT_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
OPENAI_STT_MODEL=whisper-1
OPENAI_TTS_MODEL=tts-1
```

Clients are initialized lazily so importing the package or executing offline tests cannot accidentally consume API credits. Do not commit `.env`. Provider model availability and pricing may differ by account; configure a supported model and review the provider's current pricing.

---

## Running

```bash
uv run homefix                               # text input → text response, live graph
uv run homefix --voice-out                   # typed input → spoken response
uv run homefix --voice                       # microphone → spoken response
uv run homefix --voice-out --tts-voice shimmer
uv run homefix --voice --duration 7
uv run homefix --native-offline              # native graph, deterministic specialists
python -m homefix.main --offline             # dependency-free local path
python -m homefix.main --offline --query 'track BKG-201'
```

With a pip-installed package, replace `uv run homefix` with `homefix`. Full voice mode records after Enter is pressed; the duration must be between 1 and 30 seconds. It uses 16 kHz mono input and sends a WAV buffer to speech recognition. Spoken replies are rendered as WAV audio through TTS and played using the local audio device; temporary output is removed after playback. The system does not retain recordings by default. Remote providers may retain submitted data under their own policies, so only use fictional input during this workshop.

Available speech voices: `alloy`, `echo`, `fable`, `onyx`, `nova`, `shimmer` (subject to the configured TTS model supporting the selected voice).

The default synthesizer joins specialist outputs without a model rewrite, preserving exact amounts and identifiers. Set `HOMEFIX_LLM_SYNTHESIS=1` in the process environment to experiment with a more natural model-generated synthesis in live mode. That option adds a model call and requires evaluation for factual drift.

### In-Session Commands

| Command | Action |
|---|---|
| `reset` | Creates a new conversation thread and clears local session context. |
| `quit` / `exit` / `q` | Ends the session. |
| Enter in voice mode | Captures a new spoken request for the configured duration. |

Reset is not a data-erasure guarantee: the native in-memory checkpointer can retain old thread snapshots until the process exits. If a provider or audio error occurs, the interactive CLI reports the error type and resets the conversation rather than silently reusing partially completed state.

---

## Architecture

<p align="center">
  <img src="homefix_architecture.svg" alt="HomeFix multi-agent topology with parallel specialist subgraphs and clarification" width="780"/>
</p>

**How it works:**

1. **Input:** `main.py` accepts typed text or uses `VoiceRecorder` to capture and transcribe speech. The assistant assigns a unique `thread_id` to the conversation. The parent graph receives the current user query; bounded prior dialogue is checkpointed in memory.
2. **Orchestrator:** a Pydantic structured output schema restricts the route to `service_agent`, `booking_agent`, or both. Native LangGraph `Send` dispatches isolated specialist subgraphs. Rule-based routing is used in the offline variants. A new turn clears previous specialist answers before dispatch.
3. **Service specialist:** greetings require no tool. For service-related requests the live model is required to call `search_service_catalog` before generating an answer. The Chroma vector store is lazily constructed from available service documents and queried with semantic similarity. The lexical variant uses cosine similarity on term-frequency vectors; recognized service categories, explicit price caps and same-day tags constrain both modes. Catalog IDs remain visible in responses. Immediate danger is handled by a conservative safety message instead of repair instructions.
4. **Booking specialist:** status requests require a recognizable booking ID, tracking ID or demo email. If missing, native `interrupt()` pauses the branch. After `Command(resume=...)`, the tool receives the explicit identifier. General policy requests can use `get_service_policy` without personal lookup. Exact-key checks prohibit model-generated substitute identifiers. Lookup output excludes customer names and emails.
5. **Tool loops:** the native specialist graphs contain conditional edges from their agent node to the tool executor or END. The tool executor returns `ToolMessage` instances tied to the model's tool-call IDs, then loops back. Model calls are limited to three per specialist; parent execution has a recursion limit. Error results are explicit rather than interpreted as successful lookups.
6. **Fan-in:** each native subgraph exposes only its own output field (`service_response` or `booking_response`). The parent synthesizer reads the current turn's outputs, combines them into one response and retains the last six dialogue turns. This isolates tool histories and avoids using stale specialist messages on subsequent turns.
7. **Output:** the CLI prints the synthesized answer or passes it to the speaker. No external write tools exist.

### Service catalog and booking snapshot

| ID | Service | Visit fee | Typical duration |
|---|---|---:|---:|
| SVC001 | AC Cooling Diagnostic | INR 499 | 45 min |
| SVC002 | Emergency Plumbing Visit | INR 799 | 60 min |
| SVC003 | Electrical Safety Inspection | INR 699 | 45 min |
| SVC004 | Washing Machine Diagnostic | INR 549 | 50 min |
| SVC005 | Refrigerator Diagnostic | INR 649 | 50 min |
| SVC006 | Water Purifier Service | INR 449 | 45 min |
| SVC007 | Door and Lock Repair | INR 599 | 40 min |
| SVC008 | Deep Home Cleaning | INR 1,999 | 180 min |

Booking fixtures cover technician en route, confirmed, technician assigned, completed and cancelled states. The policy fixture covers visit fees, separately approved parts, cancellation percentages, processing windows and human escalation. A fixture's same-day tag is a catalog attribute, not a current availability promise.

---

## Project Structure

```text
homefix-ai-assistant/
├── homefix/
│   ├── __init__.py
│   ├── main.py                  # CLI + HITL resume + voice interaction
│   ├── config.py                # Lazy OpenAI clients and model selection
│   ├── state.py                 # Parent state and isolated branch schemas
│   ├── graph.py                 # Native LangGraph and offline engine
│   ├── logger.py                # Central logging
│   ├── data/
│   │   ├── __init__.py
│   │   ├── services.py          # Eight service catalog entries
│   │   └── bookings.py          # Five bookings and service policies
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── rag.py               # Chroma and lexical ranking
│   │   ├── service_tools.py     # search_service_catalog
│   │   └── booking_tools.py     # get_booking_status, get_service_policy
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── prompts.py           # Grounding and routing contracts
│   │   ├── orchestrator.py      # Structured classification and Send
│   │   ├── service_agent.py     # Discovery and conditional tool loop
│   │   ├── booking_agent.py     # Status and HITL clarification
│   │   └── synthesizer.py       # Current-turn response composition
│   └── voice/
│       ├── __init__.py
│       ├── recorder.py          # Microphone and speech recognition
│       └── speaker.py           # Speech synthesis and playback
├── homefix_architecture.svg
├── pyproject.toml
├── .env.example
├── .gitignore
├── tests/                       # Offline and native graph contract tests
├── analysis/                    # Reproducible evaluation and raw results
└── README.md
```

---

## Example Queries

| Query | Expected route | Expected behavior |
|---|---|---|
| “Hi” / “Thanks” | Service | Greeting; no catalog lookup needed |
| “My AC is not cooling” | Service | AC Cooling Diagnostic |
| “Find a plumber under 1000” | Service | Emergency Plumbing Visit, INR 799 |
| “What is the price?” after AC search | Service | Prior AC context retained |
| “Find same-day cleaning” | Service | Abstain: fixture has no same-day cleaning |
| “Track booking BKG-201” | Booking | Technician En Route snapshot |
| “Track HF203TRK” | Booking | Exact tracking-ID match |
| “Where is my booking?” | Booking | Clarification, then resume |
| “Refund policy” | Booking | General policy; no ID required |
| “Find a plumber and check BKG-203” | Both | Catalog evidence plus booking status |
| “Recommend AC service and check my booking” | Both | Hold service result while waiting for ID |
| “Gas leak repair” | Service | Safety message; no hazardous repair instructions |

### 🔍 Measured offline analysis

```bash
python -m analysis.evaluate
python -m unittest discover -s tests -v
```

The benchmark contains 24 synthetic scenarios: 24 expected routes matched, 24 required answer fragments matched and 24 interrupt decisions matched. Eight service retrieval probes returned their designated record at rank one (MRR 1.00). These are fixture-specific results, not broad semantic generalization or semantic faithfulness scores. The unit suite includes 33 passing local tests and four native LangGraph contract tests skipped where that dependency is unavailable. Read [the analysis report](analysis/REPORT.md) for failure modes, methodology and validation boundaries, and `analysis/results.json` for the full case-level evidence.

---

## Human-in-the-Loop (HITL)

The booking agent accepts three identifier types. Matching is case-insensitive and whitespace is trimmed.

| Key type | Pattern | Demo example |
|---|---|---|
| Booking ID | `BKG-` + digits | `BKG-201` |
| Tracking ID | `HF` + digits + `TRK` | `HF203TRK` |
| Email | Standard email pattern | `maya@example.com` |

**Missing identifier**: the booking specialist interrupts before looking up any fixture. The CLI displays or speaks the prompt and collects a response. The same native thread resumes rather than beginning a new request. In the offline engine the pending state is saved explicitly and a matching `resume` method is used.

```text
You > where is my booking?
Please provide a demo booking ID (BKG-201), tracking ID (HF201TRK), or demo email (maya@example.com).
You > BKG-203
HomeFix: Booking BKG-203: Electrical Safety Inspection. Status: Technician Assigned. ...
```

**Identifier already present**: the tool retrieves the matching fixture without a pause. An unknown but syntactically valid key returns a not-found answer. An invalid clarification ends that attempt and asks the user to start a fresh query. For mixed requests, the service output is retained until the booking answer is available. A reset discards the local pending request.

The lookup identifiers are not authentication credentials. A real deployment must bind each booking to an authenticated principal and perform authorization at the data-access layer. This demo intentionally does not expose real addresses, contact details, access instructions or payment information.

---

## Key Concepts

| Concept | Implementation |
|---|---|
| StateGraph and conditional routing | `graph.py`, `agents/orchestrator.py` |
| Structured Pydantic output | `agents/orchestrator.py` |
| Dynamic fan-out with Send | `agents/orchestrator.py`, `graph.py` |
| Isolated specialist subgraphs and fan-in | `state.py`, `graph.py` |
| Tool calls, ToolMessage and conditional loop | `agents/service_agent.py`, `agents/booking_agent.py` |
| Semantic RAG with Chroma | `tools/rag.py`, `tools/service_tools.py` |
| Deterministic lookup and identifier validation | `tools/booking_tools.py` |
| Native interrupt and Command resume | `agents/booking_agent.py`, `main.py` |
| Checkpoint-backed conversation context | `graph.py`, `agents/synthesizer.py` |
| Speech-to-text and text-to-speech | `voice/recorder.py`, `voice/speaker.py` |
| Evaluation and regression testing | `analysis/evaluate.py`, `tests/` |

---

## Extending

**Add a service:** extend `SERVICE_CATALOG` with a unique ID, descriptive aliases, fee, duration and tags. Add a matching retrieval probe and refresh the semantic index by restarting the process. Do not mix actual availability with static tags.

**Add a tool:** implement a typed read-only function inside `homefix/tools/`, wrap it with the LangChain `tool` decorator in the appropriate factory, register it with the specialist, and expand the tool prompt. Validate arguments independently of the LLM. Any future write action needs authentication, explicit user confirmation, an idempotency key and an auditable result.

**Add a specialist:** define an input/output schema, isolated agent and tool nodes, conditional loop, output field and route enum. Extend the orchestrator, parent graph fan-in and tests for single-agent, mixed and interrupted requests. For unequal-length graph branches, validate that synthesis happens once and only after all active specialists finish.

**Swap models:** update environment model names; preserve the embedding model and vector dimensions for an existing collection, or re-embed all catalog entries. Verify structured output, tool calling, latency and cost using a held-out set. The optional synthesis model should be scored separately from retrieval.

**Troubleshooting:** install dependencies in the active environment if imports fail; configure a valid API key for authentication errors; verify local audio permissions and device selection if microphone/playback fails. Offline tests never require an API key. Run from the repository root so the `analysis` module and test files are importable.

**Validation status:** the local engine and its tests were executed successfully. Native LangGraph, Chroma semantic search, OpenAI model calls and audio hardware were not available for end-to-end execution in the build environment. The native tests and provider adapters are included for verification after installation; no live execution claim is made.
