# Automotive Virtual Loop

Test framework for CQuence Loop, HARMAN's browser-based automotive toolchain. One test suite
is meant to run unchanged on virtual targets and on real devices in a farm.

**Status:** the foundation works against a simulated target only. The virtual and real
targets need HARMAN's API details first. See [docs/PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md).

## Set up

You need Git and Python 3.12 or newer. Node.js 20 or newer is needed only for the Playwright
MCP server.

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pre-commit install
```

Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pre-commit install
```

## Run tests

```text
pytest tests -m smoke --target=fake --image=latest
```

| Option | Meaning | Default |
| --- | --- | --- |
| `--target` | `fake`, `virtual` or `real`. Only `fake` works today. | `fake` |
| `--image` | A version, `latest`, or `latest:<channel>` | `latest` |
| `--feature` | Run one feature only; repeat for more | all |
| `-m` | A layer (`api`, `ui`, ...) or `smoke` | all |
| `-n 4` | Run in four parallel processes | off |

Settings can also come from `CQTF_*` environment variables or a local `.env` file, for example
`CQTF_API_TOKEN`. Command-line options win over both.

Tests that do not apply to the chosen image and target are left out, and the summary says why.
When a test fails, target logs and a screenshot are saved in `reports/evidence/`.

## Add a test

1. Write the spec in `specs/<feature>/<id>.yaml` and run `python -m cqtf.specs`.
2. Have the spec approved.
3. Write the test in `tests/<layer>/` with `@pytest.mark.spec("<id>")`.

The rules are in [CLAUDE.md](CLAUDE.md), the full plan in [docs/BLUEPRINT.md](docs/BLUEPRINT.md).

## AI agents

`.claude/agents/` has six role agents, from story analyst to failure triager. `.mcp.json`
connects the GitHub and Playwright MCP servers. The GitHub server needs a token limited to this
repository in the `GITHUB_PAT` environment variable.

## Test Cockpit

The [cockpit/](cockpit/) folder holds a separate Streamlit app, the CQuence Loop Test Cockpit. It covers automation planning, a value stream map, continuous improvement, open points and KPIs. It is not part of the `cqtf` package and has its own requirements, tests and CI job; see [cockpit/README.md](cockpit/README.md).
