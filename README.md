# AgentEval Nexus
**Adaptive orchestration and reliability evaluation of autonomous AI agents**

Development release 0.1.0 | AI-assisted engineering prototype for Lateef Oluwatobi Olatunji.

This is executable source, not a completed research study. The 120 tasks are synthetic; the 22 passing local tests use scripted model responses where needed. No live LLM experiment has been run, no provider is verified, and no cloud URL exists yet. Live mode is off by default. No results are invented.

## Quick start (macOS ARM64 or Linux)

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
uvicorn nexus.api:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000. With no configured provider the benchmark catalog and methodology are available, but live execution is disabled.

## Real provider setup
Copy .env.example to .env, populate the model identifier and OpenAI-compatible API base URL (including /v1 if required), set the API key locally or as a cloud secret, and set NEXUS_ENABLE_LIVE=1 only after checking the provider quota. Never commit .env. Load variables with `set -a; source .env; set +a` before running. Local Ollama or MLX-LM OpenAI-compatible endpoints are candidate adapters; neither has been tested. Consult the provider's model list; set NEXUS_JSON_MODE=0 only if structured JSON mode is unsupported. The model must still emit a JSON object. Hosted inference is required for a public cloud service.

## Run a real pilot
The following limits the pilot to at most 36 model calls. It does NOT guarantee a monetary cost cap. Confirm provider-side limits, context prices and terms first. The CLI refuses to overwrite results.

```sh
python -m nexus.experiment --split development --limit 2 --architectures direct single verifier --max-calls 6 --confirm-call-limit 36 --out results/pilot.jsonl
```
Pilot selects the first tasks in a split; for a representative study, stratify by family before collecting the final sample. For a full development run use --limit 60; for validation/heldout use --limit 30. Set --repeat and explicit call cap. Use --training-file results/development.jsonl for the learned router; currently raw probabilities are not calibrated. For a public historical explorer, curate and verify actual experiment JSONL, then publish a copy to results/published.jsonl. Do not include held-out answers in the public demo.

## Architecture
tasks.py builds synthetic task families and scores outputs; tools.py defines bounded arithmetic and task-local tools; provider.py handles HTTP inference; runtime.py orchestrates six fixed approaches and an adaptive wrapper; routing.py implements fixed, heuristic and experimental logistic policies; experiment.py runs experiments and aggregates observations; api.py hosts the UI and enforces development-grade quotas. The browser renders actual API responses and does not fake inference.

```mermaid
flowchart TD
 A[Curated task] --> B[Router or fixed choice]
 B --> C[Bounded agent runtime]
 C --> D[Model adapter]
 C --> E[Allowlisted tool registry]
 E --> C
 D --> C
 C --> F[Deterministic scorer]
 F --> G[JSONL observations]
 G --> H[Historical explorer]
 G --> I[Offline router training on development only]
 I --> B
```

## Deploy only after acceptance
See docs/DEPLOYMENT.md and docs/AUDIT.md. The Dockerfile and Render configuration are provided but have not been deployed. Render free services can sleep; persistent results are packaged static artifacts, not a production database. Public inference must remain disabled until provider spending caps, durable quotas, external testing and security review are complete. No services have been purchased.
