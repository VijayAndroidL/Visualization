# CQuence Loop test framework

Python framework (`cqtf`) that runs one test suite unchanged on virtual and real CQuence
targets. [docs/BLUEPRINT.md](docs/BLUEPRINT.md) is the full plan;
[docs/PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md) says what is built and what is blocked.

## Commands

Activate the virtual environment first (see README.md).

| Task | Command |
| --- | --- |
| Smoke run | `pytest tests -m smoke --target=fake --image=latest` |
| Framework unit tests | `pytest unit -n 4` |
| Validate specs, refresh `specs/schema.json` | `python -m cqtf.specs` |
| Lint and format | `ruff check .` and `ruff format .` |
| Types | `mypy` |

## Layout

- `specs/<feature>/<id>.yaml`: test specs. The model is `src/cqtf/specs.py`.
- `tests/<layer>/`: product tests (`api`, `ui`, `performance`, `security`, `feature`).
  The folder sets the layer marker.
- `src/cqtf/targets/`: the `Target` interface and its adapters.
- `src/cqtf/clients/`: the only code that talks to CQuence.
- `src/cqtf/core/plugins.py`: pytest options, fixtures and test selection.
- `unit/`: tests of the framework itself.
- `cockpit/`: a separate Streamlit app (Test Cockpit), not part of `cqtf`. Its own README and checks apply.

## Rules

1. Never skip, disable, delete or weaken a test or an assertion to get a green run.
   Report the failure instead.
2. Every test in `tests/` carries `@pytest.mark.spec("<id>")`. Write the spec first. A human
   approves it before the test is written.
3. What a test needs (`requires`, `targets`, `image_min`) goes in its spec. Do not add
   skips to test code.
4. Tests use framework fixtures and clients only, never `httpx` or Playwright directly.
5. Every wait has a timeout. Use `wait_until`; `time.sleep` is banned by lint.
6. Each test creates and cleans up its own data, so that tests can run in parallel.
7. Locate UI elements by role, label or `data-testid`.
8. Retry only infrastructure errors. Never retry to hide a product failure.
9. Do not invent HARMAN endpoints, fields or names. Mark an assumption as a placeholder
   and list it in `docs/PROJECT_CONTEXT.md`.
10. A pass on `--target=fake` is not evidence about the product. Say so when reporting it.
11. Secrets never go in the repository, logs or evidence. Use `.env` locally.
12. New framework code has type hints and unit tests.
