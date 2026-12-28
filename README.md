# QwenPaw-Data 2.0: An Agentic Data System for Reliable and Adaptive Enterprise Analytics

[中文 README](./README_ZH.md)

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](./LICENSE)
[![PyPI](https://img.shields.io/pypi/v/qwenpaw-data-cli?label=PyPI)](https://pypi.org/project/qwenpaw-data-cli/)
[![CI](https://github.com/agentscope-ai/QwenPaw-Data/actions/workflows/ci.yml/badge.svg)](https://github.com/agentscope-ai/QwenPaw-Data/actions/workflows/ci.yml)
[![Contact](https://img.shields.io/badge/Contact-qwenpawdata%40alibabacloud.com-blue)](mailto:qwenpawdata@alibabacloud.com)

<p align="center">
  <img src="assets/brand.png" alt="QwenPaw-Data" width="480" />
</p>

**QwenPaw-Data is an agentic data system built for enterprise data analysis.**

Use the [standalone browser Console](#browser-console) to ask questions about your data, follow the analysis, and open the resulting reports. No QwenPaw App installation or user account is required.

Enterprise data analysis is moving from agents completing individual requests toward sustained collaboration among users, systems, and enterprise environments. This shift raises three system problems: enterprise data and business information change continuously; users are diverse and their intent is often ambiguous; and a fixed analytical harness must keep up with both.

QwenPaw-Data 2.0 is organized around three design principles: the **data-native** principle treats the dataset as the basic unit of analysis and keeps the evidence behind every conclusion; **semantic grounding** connects user questions to business meaning, computational definitions, and physical data; and **human-system co-evolution** turns interactions among users, the system, and the enterprise environment into analytical iteration within a task and into revisions of knowledge, methods, and the harness across tasks. **DataBridge** organizes enterprise semantics, data mappings, and the user graph; **Host** and **Skill-Hub** execute reusable analytical methods and preserve intermediate artifacts; **Self-Judge** reviews requirements, process, and evidence in a separate context; and **RSI** turns task records and user feedback into candidate revisions that are validated before they take effect.

For a complete system-level overview, see the [Technical Report 2.0](./docs/Technical_Report_2.0.pdf). The [1.0 report](https://arxiv.org/pdf/2607.11019) describes the earlier architecture in detail.

## News

- **[2026-12]** 🎉 QwenPaw-Data (open-source release) ranks #1 on the [KDD Cup 2026 DataSpace Bench](https://dataspace-bench.github.io), scoring 93.90 with Qwen4-Max. See the [Technical Report 2.0](./docs/Technical_Report_2.0.pdf) for details.
- **[2026-12]** 📝 QwenPaw-Data Technical Report 2.0 is released. See the [Technical Report 2.0](./docs/Technical_Report_2.0.pdf).
- **[2026-12]** 🎉 QwenPaw-Data ranks #1 on [DataAgentBench (DAB)](https://ucbepic.github.io/DataAgentBench/) (general track), scoring 90.33% with Claude Opus 5.5, 85.62% with Qwen4-Max, and 82.01% with Qwen3.8-Max.
- **[2026-12]** 🎉 QwenPaw-Data ranks #1 on [BIRD-INTERACT](https://bird-interact.github.io/) (a-Interact), achieving 48.83% on Full (Qwen4-Max) and 41.33% on Lite (Qwen3.8-Max).
- **[2026-11]** 🎉 Through automatic skill evolution, QwenPaw-Data reaches 76.82% on [KramaBench](https://arxiv.org/abs/2506.06541), surpassing human experts (76.75%).
- **[2026-07]** 🎉 QwenPaw-Data ranks first on [KramaBench](https://arxiv.org/abs/2506.06541) (68.32%) and [DAComp-DA](https://arxiv.org/abs/2512.04324) (62.38%). See the [Technical Report](https://arxiv.org/pdf/2607.11019).

## QwenPaw-Data 2.0.0

**2.0.0 is available on PyPI.** This coordinated release includes DataBridge CM 1.0, reviewed custom skill updates, and multi-agent collaboration. Read the release notes in [English](./CHANGELOG.md#200-release-highlights) or [中文](./CHANGELOG.md#200-版本亮点). The [GitHub release](https://github.com/agentscope-ai/QwenPaw-Data/releases/tag/v2.0.0) includes all seven packages and their checksums.

The OSS local installation runs without a login or user accounts. Sessions,
settlement items and scheduled jobs belong to the local identity. Use the
initialization/start commands below; for shared-stack development, see
[scripts/README.md](scripts/README.md).

To use the Console inside QwenPaw's workspace or channels, see the [optional App integration](docs/QWENPAW_APP.md).

**Standalone Console.** In this GAAP SQLite session, the agent lists the seven columns of `main.dws_gaap_di`. The same conversation shows the CSV artifact and earlier turns.

[![GAAP session with a column list, a downloadable CSV, and turn history](assets/standalone/gaap-session.webp)](assets/standalone/gaap-session.webp)

<details>
<summary>View the same sample in the DataBridge Graph Center</summary>

The metadata graph connects the SQLite data source to its table and the table to its seven columns: nine nodes and eight relationships.

[![DataBridge metadata graph centered on main.dws_gaap_di](assets/standalone/gaap-metadata-graph.webp)](assets/standalone/gaap-metadata-graph.webp)

</details>

## Core Idea

Three system problems shape the design: enterprise data and business information change continuously; users are diverse and their intent is often ambiguous; and a fixed analytical harness must keep up with both. QwenPaw-Data 2.0 answers them with three design principles.

- **Data-native**: the dataset is the basic unit of analysis. Exploration proceeds through successive dataset transformations, and the evidence behind each conclusion is preserved.
- **Semantic grounding**: user questions are progressively connected to business meaning, computational definitions, and physical data, so a request becomes an executable operation rather than a best-guess query.
- **Human-system co-evolution**: interactions among users, the system, and the enterprise environment drive analytical iteration within a task, and revision of knowledge, methods, and the harness across tasks.

QwenPaw-Data implements these principles through five collaborating components:

| Component | Role | What it manages |
| --- | --- | --- |
| **DataBridge** | Semantic substrate | Ontology and graph assets for enterprise semantics, metric definitions, data lineage, data mappings, and the user graph. |
| **Skill-Hub** | Method reuse | Routing, planning, workflow, and atomic analytical skills, together with references, scripts, and quality expectations. |
| **Host** | Execution control | Task planning and state, agent orchestration, tool invocation, human-in-the-loop control, configurable workspace execution, artifact registry, and recovery. |
| **Self-Judge** | Independent review | Requirements, process, and evidence reviewed in a separate context, within the session and afterwards. |
| **RSI** | Controlled improvement | Task records and user feedback turned into candidate revisions, separated into repair, upgrade, and reuse, and validated before they take effect. |

Together these components keep analysis grounded in enterprise evidence, reusable across tasks, and improvable under version control, reproducible environments, and benchmark comparison.

## Architecture Overview

<p align="center">
  <img src="assets/architecture_2.0.png" alt="QwenPaw-Data 2.0 architecture: task execution and governed cross-task improvement" width="1000" />
</p>

DataBridge turns scattered enterprise sources into a governed semantic substrate, organized through an ontology and its graph assets. Its knowledge graph captures business entities, definitions, events, and rules; its metadata graph separates a logical layer holding metric definitions, dimensions, and calculations from a physical layer holding sources, fields, and joins; and its user graph records user roles, preferences, frequently used metrics, and confirmed interpretations. Shared definitions are maintained by enterprise administrators, while a user-confirmed scoped convention applies only to that user.

Skill-Hub holds the reusable methods. It organizes skills from coarse-grained task routing and planning down to workflow-level procedures and atomic analytical operations such as anomaly detection, dimensional drill-down, attribution, visualization, and evidence summarization, and combines them with business evidence from DataBridge and the data retrieved for the current task.

Host makes the methods executable under control. It reads skill specifications, references, and scripts, materializes them into a DAG execution graph, schedules independent branches in parallel, exposes tools for SQL, Python, file operations, and report construction, keeps workspace state recoverable, and records intermediate and final artifacts together with their provenance.

Self-Judge keeps the review independent. Working in a separate context, it checks the clarified requirements, the execution process, and the evidence behind findings against methodology rubrics from Skill-Hub and semantic constraints from DataBridge, both within the session and afterwards. It raises the chance of catching a deviation early; it is not a guarantee that a conclusion is correct.

RSI carries improvement across tasks. Task records and user feedback are turned into candidate revisions, separated into repairing a capability that did not behave as expected, upgrading one limited by the current architecture, and consolidating a confirmed definition or method worth reusing. Each candidate is tested on comparable data, semantics, and system versions, checking that the original problem is resolved, that completed tasks still complete, and that unrelated capabilities have not regressed, before it is released under version control with a rollback path. Semantic revisions return to DataBridge and method revisions to Skill-Hub.

## End-to-End Walkthrough

The following walkthrough introduces the system through a typical example: **"analyze the average GAAP value of valid users for product X"**.

<p align="center">
  <img src="assets/use_case.png" alt="QwenPaw-Data end-to-end use case" width="900" />
</p>

**Plan.** Host consults Skill-Hub to select the relevant routing and planning skills, then decomposes the request into a DAG-shaped workflow: fetch data, detect anomalies, drill down by user type and region in parallel, conduct causal analysis, and generate the final report. DataBridge can already provide high-level hints that constrain which metrics, entities, and dimensions the plan should consider.

**Data retrieval.** DataBridge resolves business terms such as "valid users" through the Knowledge Graph and locates the GAAP metric through the Metadata Graph, linking the logical definition to physical tables and columns. Host invokes the corresponding data-access tools and registers the resulting dataset as an artifact.

**Analysis.** Host follows reusable Skill-Hub assets for anomaly detection, dimensional drill-down, contribution calculation, and causal analysis. During attribution, DataBridge supplies grounded evidence from knowledge and trace history so observed metric changes can be linked to business events, historical traces, or known rules.

**Report generation.** Host uses report-generation skills to organize findings, charts, methods, and source links into a decision-ready report. DataBridge supplies provenance and references so each headline conclusion remains connected to the metric definition, retrieved data, and analysis path that produced it.

**Self-evolution.** The task does not end when the report is delivered. Self-Judge reviews the result, and RSI turns execution traces, user feedback, new analysis demands, and confirmed metric definitions into candidate revisions for DataBridge and Skill-Hub, turning a completed task into reusable experience for the next similar analysis.

## What QwenPaw-Data Can Support

QwenPaw-Data is designed for serious analytical work that data teams handle day to day, including:

- **Business monitoring and anomaly diagnosis**: track core metrics such as DAU, revenue, or conversion, and locate which region, channel, or segment drives an unexpected change.
- **Trend and growth analysis**: analyze access, retention, or conversion trends, identify turning points, and attribute the changes behind them.
- **User and interaction insight**: mine dialogue and behavior logs to understand user intent, user needs, and how they evolve.
- **Periodic business reporting**: produce monthly or quarterly reports from data retrieval to a decision-ready document.
- **Ad-hoc deep-dive analysis**: answer open business questions with multi-dimensional decomposition and contribution attribution.

## Access Modes

For interactive analysis, start with the standalone Console. For automation or integration, use the CLI or the Host API.

| Mode | Purpose | Typical Users | Runtime Form |
| --- | --- | --- | --- |
| **[Standalone Console](#browser-console)** | Ask questions, inspect the steps, and open session reports and files | Analysts | Local browser UI backed by Host; can also serve the DataBridge management UI. |
| **DataBridge UI** | Manage graph memory, semantic config, and related DataBridge assets | Analysts and platform operators | Local management UI backed by the DataBridge API. |
| **CLI** | Platform integration and local administration | Developers and platform teams | Install `qwenpaw-data-cli`; run `qwenpaw-data` to manage data sources, configure semantics, run diagnostics, or start a session on Host. |
| **Headless Engine** | Integrate analysis into a host or frontend | Application developers | [HTTP + replayable SSE service](packages/qwenpaw-data-host-core/README.md#headless-service-optional-service-extra). |
| **QwenPaw App — QPD 0.3 preview** | Analyze data from the QwenPaw workspace and channels | QwenPaw users | Embedded Data Console and channel bridge; see [integration status and setup](docs/QWENPAW_APP.md). |

## Repository Structure

QwenPaw-Data uses a Python + uv workspace monorepo.

The repository currently includes:

- **DataBridge**: manages metadata, business knowledge, trace history, graph memory, and its management interface.
- **Host Core / CLI**: Host orchestration and CLI administration/diagnostics.
- **Data Analysis Skills**: reusable analytical skills and supporting assets.

```text
packages/                  # Python packages
docs/                      # architecture, release, and graph memory docs
scripts/                   # environment setup, startup, and end-to-end scripts
examples/                  # executable local demo data and deterministic smoke test
assets/                    # branding and documentation assets
```

## Quick Start: Clone to the First Data Task

### Browser Console

With [Host](packages/qwenpaw-data-host-core/README.md#headless-service-optional-service-extra) running at `127.0.0.1:8766` and DataBridge at `127.0.0.1:8765`, set `QWENPAW_DATA_API_TOKEN` in the Console terminal to the Host's service token, then run:

```sh
pip install qwenpaw-data-console
qwenpaw-data-console --host-url http://127.0.0.1:8766 --bridge-url http://127.0.0.1:8765
```

Open [the Console](http://127.0.0.1:8767/console) for analysis or [DataBridge](http://127.0.0.1:8767/databridge/) to manage datasources and semantic configuration. The wheel includes both UIs; it does not require Node.js or start the backend services. Omit `--bridge-url` for the Host-only portal. For a source checkout, build the UIs once with `python scripts/build_console.py`. See [Console setup](packages/qwenpaw-data-console/README.md) for separate DataBridge credentials and branding.

### Installing from PyPI

The Python packages are published on PyPI:

```bash
pip install qwenpaw-data-cli        # `qwenpaw-data` command + host runtime
pip install qwenpaw-data-context    # DataBridge backend as a library
```

`pip install qwenpaw-data-cli` suits platform integrations that already run a
DataBridge service. The full local experience — DataBridge UI, demo data,
and managed services — uses the source checkout below.

### 0. Install local prerequisites

Windows 11, macOS, and Linux are supported. Install the following before continuing:

- Git
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Node.js 22.22 or newer on the Node 22 LTS line, and npm
- Docker Desktop or Docker Engine with Docker Compose

DataBridge uses Python 3.12 by default. If it is not installed, `uv` can provision the interpreter during initialization. Start Docker Desktop/Engine before starting local services.
Windows users need PowerShell 7 and Docker Desktop configured for Linux
containers. Native Windows is covered by CI; WSL2 remains the recommended
fallback when a local Docker or networking setup is incompatible. See
[`docs/WINDOWS.md`](docs/WINDOWS.md).

### 1. Clone the repository and create local configuration

```bash
git clone https://github.com/agentscope-ai/QwenPaw-Data.git
cd QwenPaw-Data
cp .env.example .env
```

```powershell
git clone https://github.com/agentscope-ai/QwenPaw-Data.git
Set-Location QwenPaw-Data
Copy-Item .env.example .env
```

Keep all local settings in the root `.env`. Do not commit an `.env` that contains credentials.
Replace `NEO4J_PASSWORD=YOUR_PASSWORD` with a password for the local Neo4j instance.

### 2. Configure the package mirror and models

For faster downloads in mainland China, add a mirror to `.env`, for example:

```bash
UV_DEFAULT_INDEX=https://mirrors.aliyun.com/pypi/simple/
```

The Tsinghua mirror is also supported:

```bash
UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple
```

Then configure the shared DataBridge and QwenPaw Data CLI model. The CLI uses these
OpenAI-compatible settings by default; the `QWENPAW_DATA_MODEL_*` variables are only
needed when the CLI should use a different model:

```bash
OPENAI_API_KEY=replace-with-your-api-key
OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen3.7-max
EMBED_MODEL=text-embedding-v3
EMBED_DIM=1024

# Optional CLI-specific overrides:
# QWENPAW_DATA_MODEL_PROVIDER=openai
# QWENPAW_DATA_MODEL_NAME=qwen3.7-max
# QWENPAW_DATA_MODEL_API_KEY=replace-with-your-api-key
# QWENPAW_DATA_MODEL_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
```

### 3. Initialize the local environment

```bash
# macOS / Linux
python3 scripts/init_local.py
```

```powershell
.\scripts\init_local.ps1
```

The initializer:

1. Creates `packages/qwenpaw-data-context/.venv`, installs the DataBridge backend, and builds the management UI.
2. Exports pinned versions and hashes from the committed `uv.lock`, installs them into the root `.venv` through the configured `UV_DEFAULT_INDEX`, and installs every workspace package in editable mode.
3. Imports the `databridge` MCP client into `${QWENPAW_DATA_HOME:-~/.qwenpaw-data}/host/workspace/.mcp` using a temporary source file.
4. Publishes the `qwenpaw-data` command without replacing an existing command:
   `${QWENPAW_DATA_CLI_BIN_DIR:-~/.local/bin}` on macOS/Linux, or
   `%LOCALAPPDATA%\QwenPaw Data\bin\qwenpaw_data.cmd` on Windows.

The mirror only controls downloads: initialization neither rewrites nor deletes `uv.lock`, and it does not leave a lockfile diff. Do not pass `--skip-build` on the first run; use `scripts/init_local.py --skip-build` (or the same option with the PowerShell wrapper) only when frontend build artifacts already exist.

If another system manages MCP configuration for the default workspace, pass `--skip-mcp-config` to the initializer.

On Windows, make the generated launcher available in the current PowerShell
terminal:

```powershell
$QwenPawDataBin = Join-Path $env:LOCALAPPDATA "QwenPaw Data\bin"
$env:Path = "$QwenPawDataBin;$env:Path"
Get-Command qwenpaw-data
```

See [the native Windows walkthrough](docs/WINDOWS.md) for the persistent user
`Path` option and a clean-machine checklist.

### 4. Start local services in terminal A

If you plan to use the Console, set the same `QWENPAW_DATA_API_TOKEN` for DataBridge, Host, and the Console **before** starting them. This is a service credential, not a browser login.

```bash
# macOS / Linux
python3 scripts/start_local.py
```

```powershell
.\scripts\start_local.ps1
```

This command starts local Neo4j, the Auth service (required by the DataBridge management UI), the DataBridge API, and the DataBridge management UI, not the chat Host or standalone Console. For chat, activate the repository's Python environment in a separate terminal and start Host:

```sh
python -m uvicorn --factory qwenpaw_data.host.core.api.app:create_app --host 127.0.0.1 --port 8766 --workers 1
```

Leave the backends running and [start the Console](#browser-console) in another terminal with the same token.

Default URLs:

```text
DataBridge UI:   http://localhost:3000
DataBridge API:  http://localhost:8765
DataBridge Docs: http://localhost:8765/docs
```

### 5. Initialize the bundled demo in terminal B

The repository includes a deterministic PostgreSQL dataset, semantic workbook,
and Knowledge Graph document. Seed the data, import the semantic configuration,
and register the demo datasource with:

```bash
# macOS / Linux
examples/init_demo.sh --register
```

```powershell
# Windows PowerShell
.\examples\init_demo.ps1 -Register
```

The command is repeatable and creates or reuses `Demo PG - GAAP use case`,
printing its server-generated datasource ID. The dataset has 475 synthetic rows.
It does not upload the Knowledge Graph document; that step requires a configured
Context model and embedding provider.

### 6. Build the demo graphs

Open `http://localhost:3000`:

1. In **Semantic Weaving**, select `Demo PG - GAAP use case` and submit a
   `FULL` weave.
2. In **KG Docs Management**, upload `examples/demo_kg_doc.docx`.
3. Wait until the document status is `ready`.

For a fast test without a real model API key, skip this graph-building step and
run the deterministic smoke test described below.

### 7. Verify the CLI

```bash
command -v qwenpaw-data
qwenpaw-data datasource list
```

```powershell
Get-Command qwenpaw-data
qwenpaw-data datasource list
```

The command should resolve to the launcher published by the initializer, and
`datasource list` should include `Demo PG - GAAP use case`. The CLI loads the repository root `.env`
automatically; set `QWENPAW_DATA_ENV_FILE` only when a different dotenv file is
required.

### 8. Run a real data task

Start the [browser Console](#browser-console), configure a
model, and select `Demo PG - GAAP use case`. Submit:

> Analyze the average GAAP value of valid users for product X during March 2026;
> show the trend over time and explain any spikes with relevant KG events.

The CLI commands `run`, `chat`, `plan`, and `execute` use the running Host service
via `--host-url` or `QWENPAW_DATA_HOST_URL`. Host owns model preferences, tools,
workspaces and persisted sessions; the old in-process embedding API is retired.

The expected peak is 2026-03-10, with an average GAAP value of approximately
`45.89`. Retrieve generated artifacts through the Console or Host file API;
Host scopes its local paths by tenant, workspace, user and session under
`QWENPAW_DATA_HOME`.

For a deterministic end-to-end test without a model API key:

```bash
# macOS / Linux
examples/init_demo.sh
uv run python examples/smoke_test.py
```

```powershell
# Windows PowerShell
.\examples\init_demo.ps1
uv run python .\examples\smoke_test.py
```

See [the full demo guide](examples/README.md) for direct SQL, reset, and
troubleshooting commands. The smoke starts private Host/Context processes and
temporary SQLite state, calls native MCP `execute_read`, and checks a persisted
SQL chat. A separate `examples/semantic_smoke_test.py` exercises semantic
editing and graph publication using local deterministic embedding responses.
Both use real database services but make no external model calls.

## Common Scripts

```bash
# Reuse existing frontend build artifacts
python3 scripts/init_local.py --skip-build

# Initialize without publishing a qwenpaw-data command link
python3 scripts/init_local.py --skip-cli-link

# Start DataBridge services, including the 3000 UI and 8765 API by default
scripts/init_databridge.sh
scripts/start_databridge.sh

# Start only the DataBridge API
scripts/start_databridge.sh --skip-frontend
```

On Windows, pass the same options to `init_local.ps1` or `start_local.ps1`.
The DataBridge-only `.sh` helpers in this block are macOS/Linux conveniences.

## Workspace Isolation

The Host server selects its workspace backend at startup using
`QWENPAW_DATA_WORKSPACE_BACKEND`. The default is `docker`, which requires a running
Docker daemon. Initialization errors stop startup; there is no fallback to local
execution. The retired CLI `--workspace` flag does not configure
the current server.

| Backend | Isolation | Requirements | When to use |
|---------|-----------|--------------|-------------|
| `docker` (default) | Container-based workspace execution | a running Docker daemon | Tasks requiring separation from the host |
| `local` (explicit opt-in) | Shell commands execute with host-user privileges; not a sandbox | trusted deployment and inputs; `QWENPAW_DATA_WORKSPACE_BACKEND=local` | Trusted development only |

```bash
# Check the environment first (Docker daemon, Neo4j, DataBridge API)
qwenpaw-data doctor

# Set this in the Host process environment before starting the local stack.
export QWENPAW_DATA_WORKSPACE_BACKEND=docker
```

Use Console settings for tool confirmations. A confirmation policy is not an
execution sandbox and does not remove the privileges of local shell commands.

Notes for the `docker` backend:

- The container image is built on first use (`python:3.11-slim` + the
  analysis stack: pandas, numpy, matplotlib, openpyxl). Customize via
  `QWENPAW_DATA_DOCKER_BASE_IMAGE` / `QWENPAW_DATA_DOCKER_EXTRA_PIP`.
- Containers reach host services (DataBridge) through
  `host.docker.internal` (override with `QWENPAW_DATA_DOCKER_HOST_ALIAS`).
  Containers are stopped and removed when the run finishes.
- Docker commands run in dedicated process groups. Timeout and cancellation
  trigger TERM/KILL cleanup; if cleanup itself fails, QwenPaw Data closes the
  workspace container rather than leaving an unknown process running.
- On macOS, [colima](https://github.com/abiosoft/colima) provides an
  unattended, license-free Docker daemon:
  `brew install colima docker && colima start`.
- Current boundary is the container itself: resource limits
  (CPU/memory/pids), egress network policy, and non-root execution are
  not yet applied — they are on the roadmap. Do not treat the `docker`
  backend as a hardened sandbox.

## Security Model and Known Limitations

QwenPaw-Data is designed for **local-first deployments**, with an optional
multi-user mode (`QWENPAW_DATA_AUTH_MODE=multi-user`). Read this section before
exposing any service beyond `127.0.0.1`.

- **Network**: all services bind to `127.0.0.1` by default. Exposing them
  (`--host 0.0.0.0`, `FRONTEND_HOST`, `QWENPAW_DATA_MCP_HOST`) is an explicit
  opt-in; configure `QWENPAW_DATA_API_TOKEN` or scoped `QWENPAW_DATA_API_KEYS` first so
  the DataBridge REST and HTTP MCP endpoints require a `Bearer` token, and
  restrict `QWENPAW_DATA_CORS_ORIGINS` to trusted origins.
- **Execution**: the Host server defaults to a **Docker** workspace and does not
  fall back to local execution when Docker is unavailable. Explicitly selecting
  `QWENPAW_DATA_WORKSPACE_BACKEND=local` gives shell tools host-user privileges even
  after confirmation. Neither path checks nor confirmation prompts are a
  sandbox. Docker's resource and network limits remain as stated above.
- **Authorization**: scoped API keys separate `query`, `write`, `manage`, and
  `credentials:manage`. `QWENPAW_DATA_API_TOKEN` remains a full-scope compatibility
  key. For scoped clients, set `QWENPAW_DATA_CLIENT_API_TOKEN`; every API route is
  fail-closed until explicitly classified. This is API-key authorization, not
  a multi-user identity/RBAC system.
- **Browser and abuse controls**: unsafe browser requests are checked against
  the exact CORS/Origin allowlist and Fetch Metadata. Authentication failures
  enter a per-client penalty box; authenticated requests use per-principal,
  per-scope token buckets. Privileged operations and Host, authentication,
  authorization, CSRF, and rate-limit denials are written as body-free JSON
  records to `security_audit.jsonl`. Forwarded client IPs are trusted only when
  `QWENPAW_DATA_TRUSTED_PROXIES` is explicitly configured.
  The same edge controls apply to standalone HTTP MCP mode.
  Throttle state is process-local; multi-worker or horizontally scaled
  deployments need a shared limiter at the gateway or application layer.
- **Scope**: import task status and preview/confirm plans use a process-safe
  SQLite job store with TTL, idempotency, leases, retry bounds, and restart
  recovery. Interrupted in-process work is marked failed after restart rather
  than silently disappearing; automatic resumption is only implemented for
  embedding rebuild jobs. Native Windows support and its validation boundary
  are documented in `docs/WINDOWS.md`. See `SECURITY.md` for how to report
  vulnerabilities.

To store only a token digest in `QWENPAW_DATA_API_KEYS`, generate it with:

```bash
printf %s 'your-long-random-token' | shasum -a 256
```

Operational and release references:

- [Resource governance](./docs/RESOURCE_GOVERNANCE.md)
- [Compatibility policy](./docs/COMPATIBILITY.md)
- [Internal baseline and OSS adapter decision](./docs/adr/0001-internal-baseline-and-oss-adapters.md)
- [Release process and public-history boundary](./docs/RELEASING.md)
- [Security policy](./SECURITY.md)
- [Support and version policy](./SUPPORT.md)
- [Changelog](./CHANGELOG.md)

## Contact

Developers and researchers are welcome to reach the team at
[qwenpawdata@alibabacloud.com](mailto:qwenpawdata@alibabacloud.com) — for
questions about the system, the technical report, or collaboration.

## License

QwenPaw-Data is licensed under the [Apache License 2.0](./LICENSE).
See [NOTICE](./NOTICE) for third-party attributions and
[CONTRIBUTING.md](./CONTRIBUTING.md) for how to contribute.
