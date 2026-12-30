---
name: local-ollama-fastapi-electron
description: Reusable guidance for building a Windows local AI application with Ollama, FastAPI, Pydantic settings, Electron, and batch-file startup scripts.
metadata:
  short-description: Local Ollama, FastAPI, Pydantic, and Electron integration
---

# Local Ollama + FastAPI + Electron Skill

Use this guide when starting a local-first AI application that needs a desktop UI, a Python API, and an Ollama model running on the same Windows machine.

## Architecture

Keep the responsibilities separated:

```text
Electron renderer
    -> Electron main/preload IPC
    -> FastAPI on http://127.0.0.1:8000
    -> Ollama HTTP API on http://localhost:11434
    -> local model
```

- The renderer should call Electron IPC, not Ollama directly.
- Electron main sends JSON requests to FastAPI using Node's `http`/`https` modules.
- FastAPI owns prompt construction, model selection, validation, logging, and Ollama errors.
- Ollama remains a local process and is configured through environment variables.
- Keep the Ollama client in one backend service so every route uses the same timeout, error handling, and request format.

## Current Version Baseline

These are the versions used by this repository at the time this skill was written. Treat them as a tested baseline, not as a permanent requirement.

| Tool | Version | Source |
| --- | --- | --- |
| Python | 3.13.0 | Local runtime and `.venv` |
| pip | 26.2.1 | Local `.venv` |
| Node.js | v24.14.1 | Local runtime |
| npm | 11.21.3 | Local runtime |
| Electron | 37.10.3 | `package-lock.json` |
| electron-builder | 26.8.1 | `package-lock.json` |
| FastAPI | 0.135.2 | `requirements.txt` |
| Pydantic | 2.12.5 | `requirements.txt` |
| pydantic-settings | 2.13.1 | `requirements.txt` |
| Requests | 2.33.0 | `requirements.txt` |
| Uvicorn | 0.42.0 | `requirements.txt` |

For a new project, use Python 3.12 or 3.13. Prefer Python 3.12 when a dependency has not yet proved compatible with 3.13; otherwise 3.13 is a good current baseline. Pin the Python dependencies after testing and use the npm lockfile as the JavaScript dependency source of truth.

## How the Ollama Connection Works

The backend uses the `requests` package directly. An Ollama SDK is not required for this integration.

### Configuration

Use environment variables rather than hard-coding the server or model:

```text
OLLAMA_URL=http://localhost:11434
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=fil-catalyst
OLLAMA_TIMEOUT=2000
OLLAMA_TEMPERATURE=0.7
OLLAMA_TOP_P=0.9
```

This repository has two configuration paths:

- `backend/core/config.py` loads `.env` through `pydantic-settings`.
- `backend/services/ollama_services.py` loads generation defaults from `post.env`, including `OLLAMA_BASE_URL`, temperature, top-p, system persona, and timeout.

In a new project, prefer one canonical URL variable. If both `OLLAMA_URL` and `OLLAMA_BASE_URL` are retained for compatibility, document which one wins and normalize the trailing slash once.

### Request format

The current client sends a streaming request to:

```text
POST {OLLAMA_BASE_URL}/api/generate
```

The JSON body is equivalent to:

```json
{
  "model": "fil-catalyst",
  "prompt": "...",
  "system": "...",
  "stream": true,
  "options": {
    "temperature": 0.7,
    "top_p": 0.9
  }
}
```

The service reads each newline-delimited JSON chunk, concatenates the `response` values, and stops at the chunk where `done` is true. If Ollama drops the stream after returning HTTP 200, the service retries once with `stream: false`.

Use separate connection and read timeouts. A short connection timeout catches a stopped service quickly; the read timeout must be long enough for the selected model and prompt. The current project uses `(30, OLLAMA_TIMEOUT)` seconds with a default read timeout of 2000 seconds. For an interactive application, lower this after measuring real generation times.

### Error behavior

Keep errors actionable at the backend boundary:

- `503`: Ollama cannot be reached; start Ollama and verify port `11434`.
- `504`: Ollama exceeded the configured read timeout.
- `502`: Ollama returned an invalid, empty, or otherwise failed response.

The FastAPI `/health` endpoint currently returns `{"status":"ok"}` when FastAPI is running. It does not prove Ollama is reachable. Add a separate dependency check if readiness must include the model server.

## Which Model to Choose

Do not choose a model only by name. Choose it against hardware, response quality, latency, context size, and structured-output behavior.

### Current project choice

The default model alias is `fil-catalyst`. The root `Modelfile` builds it from `llama3.1`:

```text
FROM llama3.1
PARAMETER temperature 0.3
SYSTEM "You are a pragmatic content and IT assistant for Megamind Content Studio."
```

The alias is created by:

```bat
ollama create fil-catalyst -f .\Modelfile
```

The request can override the model per job. Otherwise the backend uses `OLLAMA_MODEL`, then falls back to `fil-catalyst`.

### Selection rules for a new project

1. Start with an instruction/chat-tuned model that handles the target language and task well.
2. Use a smaller model when local RAM/VRAM or latency is the priority.
3. Move to a larger model only when representative prompts show a meaningful quality improvement and the machine can keep it loaded.
4. Check the model's context window, JSON or schema-following behavior, multilingual quality, and license before adoption.
5. Benchmark 10 to 20 real prompts for quality, first-token latency, total latency, and failure rate.
6. Pin the model tag or digest in deployment documentation. Keep the friendly application alias stable, for example `fil-catalyst`.

For content generation, a modest temperature around `0.2` to `0.7` is a reasonable starting range. Use lower values for repeatable formatting and higher values only when variety is useful. Set top-p only after temperature is behaving well; changing both at once makes tuning harder.

## Which Pydantic Version to Choose

Use Pydantic v2 for new projects. This repository uses:

```text
pydantic==2.12.5
pydantic-settings==2.13.1
pydantic_core==2.41.5
```

The main reason is compatibility with the modern FastAPI stack and the current settings API.

Use these v2 patterns:

```python
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class RequestModel(BaseModel):
    title: str = Field(min_length=1)


class Settings(BaseSettings):
    ollama_url: str = "http://localhost:11434"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
```

Guidelines:

- Use `BaseModel` and `Field` for API request/response schemas.
- Use `BaseSettings` from `pydantic-settings` for environment-backed configuration.
- Prefer v2 APIs such as `model_dump()`, `model_validate()`, and `ConfigDict` when needed.
- Do not mix Pydantic v1 configuration examples into a v2 project.
- Treat `pydantic_core` as an implementation dependency. Pin it only when the complete tested environment is being locked, as this repository does.
- If an old dependency requires Pydantic v1, isolate it or verify its compatibility layer instead of downgrading the whole application without testing.

The safe versioning rule is: choose a FastAPI release, then use the Pydantic major version it supports, pin both, and run the application plus validation tests in the same clean virtual environment.

## How the Windows Batch Files Are Linked

All batch files begin by changing to the repository root with `cd /d "%~dp0"`. This makes relative paths such as `.venv`, `requirements.txt`, `Modelfile`, and `frontend` reliable when the script is double-clicked.

### UI startup: `run.bat`

1. Prompts for UI or service mode.
2. Reads optional `OLLAMA_MODEL`, `OLLAMA_URL`, and `BACKEND_URL` values from `.env`.
3. Stops the configured model, checks that `ollama` is in `PATH`, restarts `ollama app`, and polls `/api/tags` until Ollama responds.
4. Creates or refreshes the `fil-catalyst` alias from `Modelfile` with `ollama create`.
5. Frees port `8000` and closes existing Electron processes.
6. Recreates `.venv` with the system `python -m venv` command.
7. Starts `backend.bat` in a new command window using `start ... cmd /k`.
8. Polls `http://127.0.0.1:8000/health`.
9. Starts `frontend.bat` after the backend responds.

`call` is important when one batch file invokes another. Without `call`, control may not return to the parent script as expected.

### Backend startup: `backend.bat`

- Frees port `8000`.
- Creates `.venv` if it does not exist.
- Checks imports for `fastapi`, `uvicorn`, `pydantic_settings`, and `requests`.
- Installs `requirements.txt` only when the import check fails, with a small critical-package fallback.
- Starts `python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000`.

### Frontend startup: `frontend.bat`

- Waits for the backend health endpoint.
- Runs `npm install` if `node_modules` is absent.
- Runs `npm run security-check`.
- Starts Electron with `npm start`.

### Service startup: `folder_service.bat`

- Reads the model and input/output directories from `.env`.
- Creates the service directories and a fallback sample input file.
- Reuses the same `.venv` and dependency check as the backend.
- Starts `backend.worker.service_runner`; pass `--run-once` for one job instead of continuous polling.

For CI or reproducible builds, replace unconditional `npm install` with `npm ci` after committing a valid `package-lock.json`. Keep dependency installation in the script that owns the runtime: Python packages in the backend script and Node packages in the frontend script.

## Electron Integration Rules

- Keep `BACKEND_URL`, `OLLAMA_URL`, and `OLLAMA_MODEL` environment-driven.
- Let Electron main/preload own IPC and backend communication; do not expose Node integration to the renderer.
- Preserve `contextIsolation: true`, `nodeIntegration: false`, and `sandbox: true`.
- Show a clear error when the backend returns `502`, including the Ollama URL and the backend detail.
- Use a startup health poll before creating the main window.
- Stop the backend and unload the Ollama model during application shutdown when practical.

The current Electron main process uses a packaged backend executable when available and the repository `.venv` Python entry point during development. Keep those two paths explicit when packaging.

## Reusable Build Checklist

- [ ] Pick Python 3.12 or 3.13 and verify every binary dependency.
- [ ] Pin FastAPI, Pydantic v2, pydantic-settings, Requests, and Uvicorn.
- [ ] Define one canonical Ollama URL variable and one application model alias.
- [ ] Add a `Modelfile` only when a stable system prompt or generation parameter is needed.
- [ ] Implement one backend Ollama client with streaming, fallback, timeouts, and status mapping.
- [ ] Validate request and response payloads with Pydantic v2 models.
- [ ] Keep the renderer behind Electron IPC and keep Electron hardened.
- [ ] Make startup scripts root-relative and use `call` for nested batch files.
- [ ] Poll both backend readiness and Ollama readiness when startup order matters.
- [ ] Test the selected model with representative prompts before documenting it as the default.
- [ ] Keep secrets out of `.env` files that are committed to source control.

## Troubleshooting

| Symptom | First checks |
| --- | --- |
| `Ollama is not installed` | Install Ollama and ensure `ollama.exe` is in `PATH`. |
| Ollama never becomes ready | Open `{OLLAMA_URL}/api/tags`, confirm the Ollama app is running, and check port `11434`. |
| Model not found | Run `ollama list`; rebuild the alias with `ollama create <alias> -f Modelfile`. |
| Backend returns `503` | Ollama is unreachable from Python; verify URL, process, and firewall settings. |
| Backend returns `504` | Increase the read timeout only after checking model size and prompt length. |
| Backend returns `502` with empty content | Inspect the archived request/response files and validate the model output. |
| `pydantic_settings` import fails | Activate the project `.venv` and install the pinned `requirements.txt`. |
| Frontend does not start | Confirm backend `/health`, `node_modules`, and `npm run security-check`. |
| Port `8000` is busy | Stop the owning process or let `backend.bat` free the port. |

When adapting this skill to another repository, update the version table and all default names/paths after inspecting that repository's actual lockfiles, environment files, client code, and startup scripts.
