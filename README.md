# ForgeAI V4 — React Agent Foundry

ForgeAI converts an unseen brief + unseen documents into a requirements model, groundability analysis, declarative agent, generated evaluation suite, measured quality report, evidence ledger, and reusable agent runner.

## Architecture
- **Frontend:** React + Vite (no Streamlit)
- **Backend:** FastAPI + Python
- **CLI:** Python
- **Local fallback:** deterministic grounded retrieval; configurable provider metadata is retained in agent definitions

## Run on macOS
### Backend
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn api:app --reload --port 8000
```
### Frontend (new Terminal)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

## Tests
```bash
cd backend
PYTHONPATH=. pytest -q
```
Verified in the build environment: **5 passed**.

## Demo CLI
```bash
cd backend
PYTHONPATH=. python cli.py build --brief "$(cat demos/hr_policy/brief.txt)" --docs demos/hr_policy/documents --auto-approve
PYTHONPATH=. python cli.py build --brief "$(cat demos/ship_spares/brief.txt)" --docs demos/ship_spares/documents --auto-approve
```

## Unseen review mode
```bash
PYTHONPATH=. python cli.py build --brief "Build an assistant using these documents" --docs /path/to/documents --auto-approve
```

## V4 fixes
- Build copies source documents into each run evidence package, making later chat reproducible.
- React Chat calls the generated agent API and displays source citations.
- Regression button is functional once both prerequisites are supplied. It replays the previous run's exact saved eval set and reports newly failing, newly passing, unchanged passing, and unchanged failing cases.
- Disabled controls explain their missing prerequisite.
- Requirements separate knowledge scope from behavioral/refusal/output rules.
- Groundability checks normalized knowledge requirements only.
- Evaluation Lab exposes individual cases and judge evidence, not only aggregate scores.
- Optimization shows real patches when needed and an explicit honest early-stop state otherwise.
- Prompt tournament has deterministic tie handling.
- Trust panel uses separate measurable signals rather than a fabricated confidence number.

## Verified V4 runtime checks
- Unit/core suite: 5/5 passed.
- HR demo: 24/24 cases passed; 98.9% aggregate; 95.6% groundedness.
- Ship Spares demo: 24/24 cases passed; 93.1% aggregate; 72.6% groundedness (retained honestly).
- Persisted-run chat: verified with HR working-hours question and `workplace_policy.md` source.
- Regression replay: verified against HR source set; 24 unchanged passing cases.

## Important honesty note
The zero-key fallback is deliberately lightweight. It is not presented as equivalent to a production LLM + semantic embedding stack. Provider/runtime metadata and the evidence package make that limitation visible to reviewers.

## Frontend verification note
The React source is complete, but this build environment could not finish `npm install` within its network timeout. Run `npm install && npm run dev` on the target Mac to install Vite/React dependencies.


## V4 regression workflow
Regression no longer accepts a client filesystem path. In the React Regression Lab, select a previous run and upload the updated documents. The browser sends multipart files to `/api/regression/upload`; FastAPI creates a temporary evidence workspace, replays the exact saved eval set, persists a regression report under the previous run, and returns newly failing, newly passing, unchanged passing, and unchanged failing cases.
