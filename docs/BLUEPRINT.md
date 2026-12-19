# CQuence Loop agentic test framework: end-to-end blueprint

Dec 19, 2026 · @Vijayaraj

## Summary and test approach

Build one Python framework (pytest + Playwright + httpx) that runs every test unchanged on the virtual target and on the device farm, driven by a GUI and CI that choose the CQuence image version, the target type and the features to run. AI agents in VS Code turn user stories into reviewed test specs, then into code, then triage failures; humans approve at every gate.

[Ready CQuence Loop](https://car.harman.com/experiences/ready-cquence-loop) is HARMAN’s browser-based toolchain: a cloud IDE, virtual targets built on Ready Upgrade (multi-display, virtual WiFi and Bluetooth, media metadata, location simulation), test management with parallel runs, and connections to local or remote device farms. The public page lists no APIs, so every interface name in this blueprint (endpoints, image registry, farm API) is a placeholder to be confirmed against HARMAN’s internal docs.

### The futuristic approach: a compliance suite modelled on OCTT

The [OCPP Compliance Test Tool](https://openchargealliance.org/test-tool) is the model: one tool, one catalogue of numbered test cases per protocol version and role, a declaration of what the device under test supports, automatic test selection from that declaration, APIs for CI, and a signed conformance report at the end. Apply the same shape to CQuence Loop:

| OCTT concept | CQuence Loop equivalent |
| --- | --- |
| Test case catalogue per OCPP version and role (CS, CSMS) | Catalogue per feature (API, UI, performance, security, feature) and per CQuence image version |
| PICS: the device’s declared capabilities | Capability manifest per image and target (for example `bluetooth: true, displays: 3`) read at session start |
| Automated test case selection from PICS | pytest collection hook that skips or selects tests by manifest, feature and target |
| Starter vs Professional suites | Smoke, regression, full-certification suites |
| SUT and CI/CD APIs | Framework CLI + REST runner API used by GUI and GitHub Actions |
| Vendor Declaration of Conformance | Signed, versioned compliance report per image: pass rate per requirement, evidence links |

### Seven principles

1. **Spec first.** No test code without an approved spec traced to a user story ID.
2. **Write once, run anywhere.** Tests talk to a `Target` interface; the virtual and real adapters hide the difference.
3. **Capability-driven selection.** Tests declare what they need; the manifest decides if they run, never hard-coded skips.
4. **Agents propose, humans approve.** Agents draft specs, code and triage notes as pull requests; reviewers merge.
5. **Shift left and right.** Virtual target on every pull request; device farm nightly and before release; production-like soak tests weekly.
6. **Self-healing, not self-hiding.** Agents may suggest a new UI locator, but never skip, disable or weaken an assertion.
7. **Everything is evidence.** Each run stores logs, traces, video, HAR files and metrics against the image version, so any result can be replayed.

## Architecture

Six layers, each replaceable on its own: entry points start a run, the core selects tests, five test layers act through one `Target` interface, and that interface hides whether the device is virtual or on the farm.

*Diagram: One test suite runs unchanged on virtual and real targets (framework architecture · 6 layers)*

The GUI, CI and agents all call the same core, so a run started from any of them is identical. The image registry feeds the chosen CQuence version to whichever target runs it, and every run ends in the same reports.

## Phase 0: workstation, VS Code and agent setup

A new engineer goes from a blank laptop to a green smoke run in under one hour by following these steps; the dev container makes steps 1 to 4 one click.

### 0.1 Install the toolchain

1. Git 2.4x, Python 3.12, Node.js 20 LTS (needed by the Playwright MCP server), Docker Desktop or Podman.
2. `uv` (or `pip` + `venv`) for Python environments; `pre-commit` for local hooks.
3. VS Code with extensions: Python, Pylance, Ruff, Playwright Test for VS Code, Dev Containers, GitHub Pull Requests, GitHub Actions, YAML, Docker, and your Claude client (either the Claude Code extension, or GitHub Copilot Chat with Claude Sonnet chosen as the model).
4. `python -m playwright install --with-deps chromium firefox webkit`.
5. `gh` CLI, signed in with SSO to the HARMAN GitHub org.

### 0.2 Repository bootstrap

1. Create the repo `cquence-test-framework` (private), protect `main`: 1 review, required checks `lint`, `unit`, `smoke-virtual`.
2. Add `.devcontainer/devcontainer.json` pinning Python, Node, Playwright browsers and the CLI tools, so local, Codespaces and CI share one image.
3. Add `pyproject.toml` (Ruff, mypy, pytest config), `.pre-commit-config.yaml` (ruff, mypy, gitleaks, check-yaml), `CODEOWNERS`, PR template, issue templates for `user-story`, `test-spec`, `defect`.
4. Secrets: never in the repo. Local `.env` (git-ignored) for dev, GitHub environment secrets `virtual` and `device-farm` for CI, optionally a vault (HashiCorp Vault or Azure Key Vault) read at runtime.

### 0.3 Agent context files

Agents behave only as well as the context you give them. Commit these files so every engineer and every CI agent works from the same rules:

| File | Read by | Contents |
| --- | --- | --- |
| `CLAUDE.md` | Claude Code | Framework layout, coding rules, “never skip or weaken a test”, how to run smoke, naming conventions |
| `.github/copilot-instructions.md` | Copilot (any model, incl. Claude Sonnet) | Same rules as `CLAUDE.md`; keep one source and copy at build time |
| `.claude/agents/*.md` or `.github/agents/*.agent.md` | Claude Code subagents / Copilot custom agents | One file per role agent (below) |
| `.mcp.json` (Claude Code) or `.vscode/mcp.json` (Copilot) | MCP clients | GitHub MCP, Playwright MCP, filesystem, optional Jira/Polarion MCP |
| `docs/glossary.md` | All agents | CQuence terms, feature names, image naming scheme |

### 0.4 MCP servers

| Server | Purpose | Launch |
| --- | --- | --- |
| GitHub MCP | Read issues (user stories), open PRs, read CI logs | GitHub’s hosted remote server or the `github-mcp-server` container, token scoped to this repo |
| Playwright MCP | Let the agent drive a real browser against CQuence to explore UI and record locators | `npx -y @playwright/mcp@latest` ([VS Code guide](https://code.visualstudio.com/docs/copilot/customization/mcp-servers)) |
| Requirements MCP (optional) | Pull stories from Jira, Azure DevOps or Polarion if stories live there | Vendor MCP server |
| Framework MCP (build later) | Expose `list_features`, `list_images`, `run_suite`, `get_report` so agents use the framework the same way the GUI does | Small FastMCP server inside this repo |

### 0.5 The agent roster

Each agent is one prompt file with a narrow job, a fixed input and a fixed output. Narrow agents are easier to review and to improve.

| Agent | Input | Output | Human gate |
| --- | --- | --- | --- |
| Story analyst | User story issue | Clarifying questions, acceptance criteria in Gherkin | PO answers questions |
| Spec writer | Approved criteria | `specs/<feature>/<id>.yaml` test spec | QA lead approves PR |
| Test coder | Approved spec | pytest code using framework fixtures and page objects | Code review |
| UI explorer | Feature URL | Page object + stable locators via Playwright MCP | Code review |
| Failure triager | Failed CI run | Root-cause note: product bug, test bug, env issue; draft defect | QA triage |
| Coverage auditor | Specs, tests, results | Gaps: stories with no spec, specs with no test, flaky list | Weekly review |

### 0.6 Verify the setup

- [ ] `pre-commit run --all-files` passes
- [ ] `pytest -m smoke --target=virtual --image=latest` passes locally
- [ ] Agent can list open user stories through GitHub MCP
- [ ] Agent can open the CQuence UI through Playwright MCP and take a snapshot
- [ ] A test PR triggers `lint`, `unit`, `smoke-virtual` in Actions

## Phase 1: user stories to test specs

Every test traces back to a story ID through a machine-readable YAML spec; the spec, not the code, is what reviewers approve first.

### 1.1 Pipeline

1. **Intake.** Product owner files a `user-story` issue (or Jira ticket) with ID, feature tag (`api`, `ui`, `perf`, `security`, `feature`), and acceptance criteria.
2. **Analyse.** Story analyst agent checks for ambiguity (missing limits, error cases, roles, target differences) and posts questions on the issue. Label `needs-clarification` until answered.
3. **Criteria.** Agent rewrites criteria as Gherkin (`Given/When/Then`), one scenario per behaviour, including negative and boundary scenarios.
4. **Design techniques.** Agent applies equivalence partitioning, boundary values, state transitions, pairwise combinations for configuration options, and a risk score (impact x likelihood) that sets priority P1 to P3.
5. **Spec PR.** Spec writer agent opens a PR adding `specs/<feature>/<story-id>.yaml`; the JSON Schema check in CI rejects malformed specs.
6. **Review.** QA lead and developer approve; merge moves the story to `spec-approved`.
7. **Automate.** Test coder agent opens a second PR with the test code; the test carries `@pytest.mark.spec("CQL-123-TC01")`.
8. **Trace.** A nightly job rebuilds the traceability matrix: story, spec, test, last result per image and target.

### 1.2 Spec template

```yaml
id: CQL-123-TC01
story: CQL-123
title: Start a virtual target session with a selected image
feature: feature/session-management
type: [api, ui]
priority: P1
risk: high
targets: [virtual, real]
requires:            # capability manifest keys
  - session.create
image_min: "2026.10"
preconditions:
  - user has role: developer
steps:
  - given: an authenticated developer
  - when: they start a session with image "{image}"
  - then: session status becomes "running" within 300 s
  - and: the target reports image version "{image}"
test_data: data/session/valid_images.yaml
expected_evidence: [api_log, screenshot, target_log]
automation: { status: planned, owner: qa-team }
```

### 1.3 Definition of ready and done

| Gate | Ready when | Done when |
| --- | --- | --- |
| Story | ID, feature tag, testable criteria, no open questions | Spec merged |
| Spec | Schema valid, every criterion mapped to a step, negative cases present | Test merged and green on virtual |
| Test | Spec approved, page objects or API clients exist | Green on virtual and device farm, 10 consecutive runs without flake |

## Phase 2: framework structure and core modules

The framework is a layered Python package: tests never call Playwright, httpx or the farm directly, only the framework’s clients, so swapping a target or a tool touches one module.

### 2.1 Repository layout

```text
cquence-test-framework/
  CLAUDE.md  pyproject.toml  .mcp.json  .devcontainer/  .github/workflows/
  specs/<feature>/*.yaml          # approved test specs
  config/
    environments/{dev,staging,prod}.yaml
    targets/{virtual,real}.yaml   # endpoints, farm pools, timeouts
    suites/{smoke,regression,certification}.yaml
  src/cqtf/
    core/        config.py  logging.py  retry.py  evidence.py  plugins.py
    targets/     base.py (Target ABC)  virtual.py  device_farm.py  manifest.py
    images/      registry.py          # list and resolve CQuence image versions
    clients/     api/ (httpx clients per service)  ui/pages/ (page objects)
                 ws/ (websocket)  ssh_adb/ (device shell, logs)
    perf/        locust_scenarios/  k6/  thresholds.py
    security/    zap.py  auth_checks.py  headers.py  fuzz.py
    data/        factories.py  loaders.py
    reporting/   allure_hooks.py  metrics_push.py  compliance_report.py
    mcp_server/  server.py            # framework tools for agents
    gui/         app.py               # launcher (Phase 4)
  tests/
    api/  ui/  performance/  security/  feature/<feature-name>/
    conftest.py
  unit/          # tests of the framework itself
  reports/       # git-ignored output
```

### 2.2 Core abstractions

| Module | Responsibility | Key interface |
| --- | --- | --- |
| `Target` (ABC) | One device under test, virtual or real | `provision(image)`, `wait_ready()`, `manifest()`, `shell(cmd)`, `logs()`, `screenshot()`, `release()` |
| `VirtualTarget` | Starts a CQuence virtual target from the selected image through the CQuence API | Same as `Target` |
| `DeviceFarmTarget` | Reserves a real device from the farm pool, flashes the image, releases after the run | Same as `Target`, plus `reserve(pool, timeout)` |
| `ImageRegistry` | Lists available images and their metadata (version, branch, date, manifest) | `list(channel)`, \`resolve("latest" |
| `CapabilityManifest` | What this image on this target supports | `supports("bluetooth")` |
| `ApiClient` | httpx wrapper: auth, retries with backoff, request/response logging, schema validation with Pydantic | `get/post/...` returning typed models |
| `BasePage` | Playwright page object: waits, locators by role or test-id, auto screenshot on failure | `goto()`, `expect_loaded()` |
| `Evidence` | Collects logs, traces, HAR, video, target logs and attaches them to the report | `attach(name, path)` |

### 2.3 How one test runs on both targets

The `target` fixture reads `--target` and `--image` options and yields the right adapter. Tests stay identical:

```python
@pytest.mark.feature("session-management")
@pytest.mark.spec("CQL-123-TC01")
@pytest.mark.requires("session.create")
def test_session_starts_with_selected_image(target, image, api):
    session = api.sessions.start(image=image.version)
    target.wait_ready(timeout=300)
    assert api.sessions.get(session.id).status == "running"
    assert target.manifest().image_version == image.version
```

A `pytest_collection_modifyitems` hook reads each test’s `requires` and `targets` markers against the manifest and the selected features, and deselects tests that do not apply, recording the reason in the report (the OCTT-style automatic selection).

### 2.4 Configuration precedence

CLI option > environment variable (`CQTF_*`) > `config/targets/*.yaml` > defaults. One `Settings` object (pydantic-settings) is the only place tests read config from.

### 2.5 Engineering rules

- Ruff + mypy strict on `src/`; unit tests for every framework module, 80% line coverage minimum.
- Locators by role, label or `data-testid` only; no XPath on generated class names.
- Every wait is explicit with a timeout; no `sleep`.
- Tests are independent and parallel-safe (`pytest-xdist`), each creates and cleans its own data.
- Retries only for infrastructure (`pytest-rerunfailures` on `@pytest.mark.infra_flaky`), never to hide product failures; every retry is reported.

## Phase 3: the five test layers

Each layer is a folder under `tests/`, a pytest marker and a set of framework clients; all five share the same target, image and reporting plumbing.

| Layer | Tools | What it covers | Runs on | Pass criteria |
| --- | --- | --- | --- | --- |
| API | httpx, Pydantic, `jsonschema`, `schemathesis` for OpenAPI fuzzing | Contract, status codes, auth, error payloads, pagination, idempotency, versioning | Every PR (virtual), nightly (farm) | 100% of P1 green, schema valid |
| UI | Playwright (pytest-playwright), page objects, `axe-core` for accessibility | Browser IDE, test management, session start/stop, image picker, results views; Chromium, Firefox, WebKit | Every PR (Chromium), nightly (all browsers) | No P1 failures, no critical a11y issues |
| Performance | Locust (Python) or k6, Playwright tracing for page timings, target-side CPU/memory sampling | Session setup time (vendor claims under 5 min), API latency p95, concurrent sessions, parallel test throughput, soak | Nightly baseline, weekly soak | Thresholds in `perf/thresholds.py`; fail on more than 10% regression versus baseline |
| Security | OWASP ZAP (baseline + API scan), Bandit and pip-audit on the framework, custom auth/RBAC tests, Trivy on images | OWASP Top 10, authN/authZ, session expiry, secrets in logs, TLS, headers, dependency CVEs, tenant isolation | ZAP baseline every PR, full scan weekly | No high or critical findings open |
| Feature (compliance) | All of the above, composed into end-to-end scenarios | Multi-display, virtual WiFi and Bluetooth, media metadata, location simulation, device-farm hand-off, CI image pull | Nightly on both targets, full catalogue before release | Requirement pass rate per feature, signed report |

### 3.1 Feature-level compliance catalogue

Model each CQuence feature like an OCTT test profile:

- **Catalogue IDs:** `CQL-<FEATURE>-<NNN>`, for example `CQL-BT-014` (Bluetooth pairing after target reboot).
- **Profiles:** `core` (must pass on every image), `optional` (run only if the manifest declares the capability), `certification` (full catalogue before release).
- **Per-feature conftest:** feature-specific fixtures, such as a simulated GPS route for location simulation or a virtual Bluetooth peer.
- **Cross-target parity check:** the same test ID run on virtual and real; a result that differs between them is flagged as a *parity defect*, which measures how faithful the virtual target is.

### 3.2 Test data and environments

- Factories (`factory_boy` or plain builders) create users, projects and sessions; every test cleans up in a fixture finalizer.
- Static data in `data/` as YAML; secrets never in data files.
- Environments `dev`, `staging`, `prod-readonly`; destructive and load tests blocked on `prod-readonly` by a guard in `core/config.py`.

### 3.3 Where agents help in this phase

- UI explorer agent drives Playwright MCP to propose page objects and `data-testid` requests for developers.
- Test coder agent writes tests only against existing framework clients; a new client needs a human-reviewed framework PR.
- Security agent reviews ZAP output and drafts issues with reproduction steps; humans confirm severity.

## Phase 4: GUI launcher

Build the launcher in Python with Streamlit (or NiceGUI) on top of a small FastAPI runner service; the GUI never runs tests itself, it submits a run request that the runner turns into a GitHub Actions `workflow_dispatch` or a local pytest call.

### 4.1 Controls

| Control | Type | Source of options | Maps to |
| --- | --- | --- | --- |
| CQuence image version | Dropdown + search, with “latest” per channel (nightly, release, LTS) | `ImageRegistry.list()` from the CQuence image store or CI artifacts | `--image=2026.11.2` |
| Target type | Radio: Virtual, Real (device farm), Both | Static | \`--target=virtual |
| Device pool | Dropdown, shown when Real or Both | Farm API: pools, free devices, hardware variant | `--pool=hu-gen5-eu` |
| Features | Multi-select dropdown | Feature folders and `@pytest.mark.feature` values | `-m "feature_bt or feature_media"` |
| Test layers | Checkboxes: API, UI, Performance, Security, Feature | Markers | `-m api ...` |
| Suite | Dropdown: smoke, regression, certification, custom | `config/suites/*.yaml` | Suite file |
| Environment | Dropdown: dev, staging, prod-readonly | `config/environments` | `--env` |
| Parallel workers | Number, 1 to 16 | Farm capacity | `-n 8` |
| Browser | Multi-select: Chromium, Firefox, WebKit | Static | `--browser` |

### 4.2 Screens

1. **New run:** the controls above, an estimate of test count and duration (from collection and history), Start.
2. **Live run:** progress per target, streaming log, pass/fail counters, Stop.
3. **History:** past runs filtered by image, target, feature; compare two runs side by side.
4. **Reports:** links to the Allure report, compliance report and dashboard for the selected run.

### 4.3 Rules

- Sign-in with the company SSO (OIDC); roles `viewer`, `runner`, `admin`; only `admin` runs on `prod-readonly`.
- The dropdowns are generated from the framework, never typed by hand, so a new feature folder appears in the GUI automatically.
- Every GUI run is reproducible: the run page shows the exact CLI command and commit SHA.

## Phase 5: CI/CD and device farm orchestration

GitHub Actions runs everything: hosted runners for lint, unit and virtual-target jobs, self-hosted runners inside the lab network for device-farm jobs.

### 5.1 Workflows

| Workflow | Trigger | Jobs | Target |
| --- | --- | --- | --- |
| `pr.yml` | Pull request | lint, type check, framework unit tests, spec schema check, smoke on virtual, ZAP baseline | Virtual |
| `nightly.yml` | Schedule 01:00, plus new image published | Regression, all layers, matrix over latest 2 images | Virtual and real |
| `on-demand.yml` | `workflow_dispatch` from GUI or `gh` | Inputs: image, target, pool, features, layers, suite | As selected |
| `weekly.yml` | Schedule, Sunday | Full ZAP scan, soak and load tests, flaky-test report | Both |
| `release-cert.yml` | Release candidate tag | Full certification catalogue, compliance report, sign-off | Both |
| `agent-triage.yml` | Failed run | Failure triager agent comments on the run with root-cause guess | n/a |

### 5.2 Matrix for both targets

```yaml
strategy:
  fail-fast: false
  matrix:
    target: [virtual, real]
    image: ${{ fromJSON(needs.resolve.outputs.images) }}
    shard: [1, 2, 3, 4]
runs-on: ${{ matrix.target == 'real' && 'self-hosted-farm' || 'ubuntu-latest' }}
steps:
  - run: pytest --target=${{ matrix.target }} --image=${{ matrix.image }}
      --shard=${{ matrix.shard }}/4 -m "${{ inputs.markers }}"
      --alluredir=reports/allure --junitxml=reports/junit.xml
```

### 5.3 Device farm handling

1. **Reserve** a device from the pool through the farm API with a lease timeout; queue if none free.
2. **Flash** the selected image; verify by reading the version back; health-check (boot, network, ADB/SSH reachability).
3. **Run** the shard; stream target logs to evidence.
4. **Release** in a `finally` block, even on cancel; a janitor job frees leases older than the timeout.
5. **Quarantine** a device after 3 consecutive infra failures and alert the lab owner, so one bad board does not fail the suite.

### 5.4 Pipeline hygiene

- Pin action versions by SHA; Dependabot for actions and Python packages.
- Cache `uv` and Playwright browsers.
- Store reports as artifacts for 30 days and publish the Allure report to GitHub Pages or an internal server.
- Required checks block merge; nightly failures open or update one issue per failing test, never duplicates.

## Phase 6: reports, metrics and dashboards

Every run produces three outputs: an Allure report for engineers, metrics pushed to a time-series store for trends, and, for certification runs, a compliance report per image modelled on OCTT’s declaration of conformance.

### 6.1 Report outputs

| Output | Audience | Contents | Tool |
| --- | --- | --- | --- |
| Allure report | QA, developers | Steps, attachments (screenshots, video, Playwright trace, HAR, target logs), history, retries | `allure-pytest` |
| JUnit XML | CI | Pass/fail for PR checks and GitHub test summary | pytest built-in |
| Compliance report | Release managers, customers | Image version, target, catalogue version, pass rate per feature and requirement, deviations, evidence links, signed hash | Jinja2 to HTML/PDF from results JSON |
| Traceability matrix | QA lead, auditors | Story, spec, test, last result per image and target | Nightly job, CSV + HTML |
| Dashboard | Everyone | Trends below | Grafana on InfluxDB or Prometheus; or ReportPortal |

### 6.2 Metrics to track

| Metric | Definition | Target |
| --- | --- | --- |
| Pass rate | Passed / executed, per image, target, feature | 98% or more on release candidates |
| Requirement coverage | Stories with at least one automated, passing spec / all stories | 90% or more |
| Automation rate | Automated specs / approved specs | 80% or more |
| Flaky rate | Tests that both passed and failed on the same image and commit in 7 days | Under 2% |
| Virtual-real parity | Tests with identical results on both targets / tests run on both | 95% or more |
| Mean time to feedback | PR open to smoke result | Under 15 min |
| Execution time | Suite duration per target, trended | Down release over release |
| Defect detection | Defects found by automation / all defects, and escaped defects | Rising / falling |
| Performance | Session setup time, API p95, throughput versus baseline | Within thresholds |
| Security | Open findings by severity, age | 0 high or critical |
| Device farm health | Utilisation, queue wait, quarantined devices | Wait under 10 min |
| Agent effectiveness | Agent PRs merged without major rework, triage accuracy | Tracked, reviewed monthly |

The targets above are starting proposals; agree them with the team after the first month of baseline data.

## Roadmap, governance and master checklist

A team of 3 to 4 engineers can reach a first certification run in about 12 weeks; each step below ends in something that runs.

### Roadmap

1. **Weeks 1 to 2, foundation:** Phase 0 complete, repo, dev container, agent files, MCP servers, `Target` interface with a fake adapter, one smoke test green in CI.
2. **Weeks 3 to 4, virtual target:** `VirtualTarget`, `ImageRegistry`, API clients for sessions and images, first 20 specs from real stories, PR workflow.
3. **Weeks 5 to 6, UI and device farm:** page objects for the main screens, `DeviceFarmTarget` with reserve/flash/release, self-hosted runner, nightly on both targets.
4. **Weeks 7 to 8, GUI and reporting:** launcher with image, target and feature dropdowns, Allure publishing, dashboard v1.
5. **Weeks 9 to 10, performance and security:** Locust scenarios and baselines, ZAP in CI, RBAC tests.
6. **Weeks 11 to 12, compliance:** feature catalogue with IDs and profiles, capability manifest selection, compliance report, first certification run on a release candidate.
7. **After week 12, agentic depth:** framework MCP server, failure triage and coverage auditor agents in CI, self-healing locator suggestions, risk-based test selection from code changes.

### Governance

- **Owners:** framework core (QA architect), each feature folder (feature QA owner in `CODEOWNERS`), device farm (lab owner), agents and prompts (QA architect).
- **Change control:** framework changes need a framework owner’s review and unit tests; prompt files are versioned and reviewed like code.
- **Agent guardrails:** agents work only through PRs, with scoped tokens, no merge rights, no access to production secrets; any agent output that skips, deletes or weakens a test is rejected.
- **Cadence:** daily nightly-failure triage (15 min), weekly flaky and coverage review, monthly metrics and agent-effectiveness review, catalogue version bump per CQuence release.

### Master activity checklist

- [ ] Confirm CQuence Loop APIs, image store, farm API and auth with HARMAN internal docs
- [ ] Install toolchain and VS Code extensions (0.1)
- [ ] Create repo, branch protection, dev container, pre-commit (0.2)
- [ ] Write `CLAUDE.md` / Copilot instructions and glossary (0.3)
- [ ] Configure GitHub MCP and Playwright MCP (0.4)
- [ ] Write the six role agent files (0.5)
- [ ] Pass the setup verification list (0.6)
- [ ] Create story, spec, defect issue templates and spec JSON Schema (1.1, 1.2)
- [ ] Agree definition of ready and done (1.3)
- [ ] Build `core`, `Target`, `VirtualTarget`, `DeviceFarmTarget`, `ImageRegistry`, manifest (2.2)
- [ ] Write collection hook for capability-based selection (2.3)
- [ ] Build API clients and UI page objects (Phase 3)
- [ ] Add performance scenarios and baselines, security scans (Phase 3)
- [ ] Define feature catalogue IDs and profiles (3.1)
- [ ] Build the GUI launcher and runner service (Phase 4)
- [ ] Create the six workflows and self-hosted farm runners (5.1 to 5.3)
- [ ] Publish Allure, compliance report, traceability matrix, dashboard (6.1)
- [ ] Baseline the metrics and agree targets (6.2)
- [ ] Run the first certification on a release candidate

### Sources

- [HARMAN Ready CQuence Loop](https://car.harman.com/experiences/ready-cquence-loop)
- [OCPP Compliance Test Tool, Open Charge Alliance](https://openchargealliance.org/test-tool)
- [Add and manage MCP servers in VS Code](https://code.visualstudio.com/docs/copilot/customization/mcp-servers)
