# Changelog

All notable changes to this project are documented in this file. The format is
based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and releases
follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- Stream Host chat events through bounded in-process subscriptions with
  paged replay for reconnects, slow readers and other workers. Batch
  delta writes in order and clean up transient events in one statement.

### Fixed

- Update frontend lockfiles to patched `cross-spawn` and `react-router`
  versions, addressing critical and high-severity advisories.

## [2.0.0] - 2026-11-30

[English](#200-release-highlights) · [中文](#200-版本亮点)

### 2.0.0 release highlights

- **Coordinated 2.0.0 packages:** All seven Python distributions ship together
  at 2.0.0, including DataBridge CM 1.0, reviewed custom skill updates,
  multi-agent collaboration, Host application contracts, and the standalone
  Console.

### Changed

- Release all seven Python packages together at 2.0.0.

### 2.0.0 版本亮点

- **协同发布 2.0.0：** 七个 Python 发行包统一为 2.0.0，包含 DataBridge CM
  1.0、经审核的自定义技能更新、多智能体协作、Host 应用契约和独立控制台。

**PyPI packages / 发布包 (2.0.0):** `qwenpaw-data-cli`, `qwenpaw-data-host-core`, `qwenpaw-data-context`, `qwenpaw-data-skills`, `qwenpaw-data-console`, `qwenpaw-data-auth`, `qwenpaw-data-tracing`.

## [0.4.1] - 2026-11-23

### Added

- Add versioned Host application contracts for deployment-installed extensions,
  including lifecycle hooks, tool contributions, Skills/MCP discovery, and
  namespaced presentation and session summary payloads.
- Package an embeddable Console with hash routing, relative assets, host identity
  configuration, and separate Host and DataBridge API prefixes.
- Add authenticated Console identity discovery, opt-in gateway extension routes,
  and Agent-scoped Skills/MCP configuration.

### Fixed

- Preserve binary font and image assets during embed URL rewriting.
- Revalidate domain clarification answers when consumed through the native
  durable command lifecycle, including cancellation and timeout handling.

### Changed

- Release all seven Python packages together at 0.4.1. Domain applications can
  consume the installed platform packages without copying platform source or
  maintaining a Console fork. Domain frontends and reports remain downstream.

**升级说明：** Host 应用扩展与官方 Console 嵌入构建从 0.4.1 开始提供；
下游应用请同步升级 Host 和 Console，并使用正式发行的 wheel。
本次发布不执行历史数据库自动迁移，也不包含领域地图或报告实现。

## [0.4.0] - 2026-11-20

[English](#040-release-highlights) · [中文](#040-版本亮点)

### 0.4.0 release highlights

- **DataBridge CM 1.0:** Connect tables and columns to metric definitions and business knowledge. The agent can look up how a metric is defined before it queries the data.
- **Custom skill updates:** Turn a reusable analysis method into a proposal you can review before applying it to a custom skill. Built-in skills still update with the package.
- **Multi-agent analysis:** The main agent can delegate work such as data retrieval or report writing. Follow each subtask’s progress, results, and trace in the same session.
- **Standalone local Console:** Manage models, sessions, artifacts, and scheduled jobs without a user account. Confirmed findings can be saved to local DataBridge for future analyses.

**Upgrading:** Replace calls to the retired `execute_sql` tool with the appropriate native SQL tool (`execute_read` for read-only queries). Python integrations should call the Host API; the old in-process entry point is no longer supported.

[Start the standalone Console](https://github.com/agentscope-ai/QwenPaw-Data/blob/v0.4.0/README.md#browser-console).

### 0.4.0 版本亮点

- **DataBridge 升级至 CM 1.0**：把表、字段、指标口径和业务知识关联起来，分析时可以先查图谱确认口径，再执行 SQL 取数。
- **技能演进**：将可复用的分析方法整理为技能提案，审核后更新自定义技能；内置技能随版本升级。
- **多智能体协作**：主智能体可将取数、报告等任务委派给专门角色，在同一会话里查看子任务进度、结果和业务轨迹。
- **开源本机模式**：无需登录即可在 Portal 管理模型、会话、分析产物和定时任务；确认后的分析结论可写回本机 DataBridge。

**升级提示：** 使用旧 `execute_sql` 工具的集成需切换到对应的原生 SQL 工具（只读查询用 `execute_read`）；Python 集成请通过 Host API 调用，不再支持旧的进程内嵌入入口。

[启动独立浏览器控制台](https://github.com/agentscope-ai/QwenPaw-Data/blob/v0.4.0/README_ZH.md#独立浏览器控制台)。

**PyPI packages / 发布包 (0.4.0):** `qwenpaw-data-cli`, `qwenpaw-data-host-core`, `qwenpaw-data-context`, `qwenpaw-data-skills`, `qwenpaw-data-console`, `qwenpaw-data-auth`, `qwenpaw-data-tracing`. [Release PR #126](https://github.com/agentscope-ai/QwenPaw-Data/pull/126).

## [0.3.4] - 2026-11-05

### Added

- Add PostgreSQL/MySQL statement limits with separate database and client-read
  timeout errors, and bound SQL cache renewal to prevent indefinitely stale results.
- Add opt-in dataset-scoped SQL validation before execution and cache lookup,
  using physical table mappings from the selected datasource's semantic catalog.
- Bound complete Host tool calls with a configurable timeout and cooperative
  cancellation on main and child agents.
- Persist session-local SQL result references so downstream tools can load query
  metadata and verify CSV integrity without copying preview rows through the model.

### Fixed

- Retain the graph completed during a reply in Agent/CLI execution metadata,
  without leaking its completion into subsequent graph-free replies.
- Propagate main-agent cancellation to the Host so stopped runs finish as canceled
  and the same session can accept a follow-up request.
- Apply tool deadlines to spawned agents and drain their event tasks and streams
  on cancellation, timeout, or early stream closure before releasing the spawn slot.
- Isolate SQL result cache entries by datasource to prevent identical queries on
  different databases from sharing results.
- Resolve logical dataset tables through SQL syntax trees before scoped execution;
  preserve literals, CTEs and column bindings and scope legacy fallback by datasource.
- Restore Ant Design static dialogs and notifications on React 19, and normalize
  null SQL content in the dataset editor instead of crashing.

### Changed

- Release CLI, Host, Context, Skills and Console together at 0.3.4; require
  the matching 0.3.4 minimum for CLI → Host and Host → Skills dependencies.
- Read the Host runtime version from installed package metadata.
- Include metric-scoped dimension column bindings in schema prompts, preserving
  multiple mappings and leaving unresolved/composite physical columns unasserted.
- Upgrade the Context frontend build toolchain to Vite 8 and React plugin 6
  together, including the Rolldown configuration migration.
- Schedule grouped Dependabot minor/patch updates for directly declared
  dependencies monthly with one open version PR per ecosystem. Plan major upgrades
  manually while keeping security updates eligible independently of the routine
  version-update filter.

## [Console 0.3.3] - 2026-11-05

### Added

- Add `qwenpaw-data-console`: a reusable loopback portal with prebuilt chat and
  DataBridge UIs, runtime branding, server-side API credentials and replayable
  Host event streams. Domain applications can install the wheel and supply
  configuration instead of copying frontend source.
- Support a Console deployment mode in the DataBridge frontend, with subpath
  routing and portal authentication configured without source rewriting.
- Publish Console independently with a `console-vX.Y.Z` tag; existing engine
  package versions and coordinated release tags remain unchanged.

### Security

- Serve Console assets through Starlette's root-confined static file handler,
  with encoded traversal and symlink-escape regression tests.
- Audit both packaged frontend dependency inventories and refresh vulnerable
  frontend dependencies.

## [0.3.3] - 2026-10-16

### Fixed

- Keep chat event streams open until their terminal response is available, even
  when the completed or failed chat status has already been saved.

### Changed

- Support Neo4j Python driver 6.x and OpenAI Python SDK 3.x while retaining
  dependency ranges compatible with supported earlier driver/SDK versions.
- Refresh Python and Context frontend dependencies, including i18next 26,
  TypeScript 5.9, and the compatible ESLint 9 tooling.
- Reduce Dependabot noise with weekly grouped updates, two open version PRs
  per ecosystem, and targeted deferrals for incompatible major upgrades.
- Update GitHub Actions checkout to v7.

## [0.3.2] - 2026-10-16

### Added

- Native console capability discovery and ephemeral per-turn model bindings for
  the standalone QwenPaw Data app 1.0.3 on stable QwenPaw 2.2.2.
- Dataset discovery filtered by datasource, with selected datasets persisted
  in chats and included in agent input.
- Readable session display codes and names.

### Fixed

- Include SQLAlchemy in the standalone Context requirements, matching the
  package dependencies used by database adapters.
- Workspace MCP defaults are available to native analysis sessions.
- Later turns pick up model changes while retaining conversation memory.
- Linux sandbox artifact paths retain POSIX separators on Windows hosts in
  agent/subagent prompts and SQL artifact responses. Native Windows host paths
  retain drive and UNC semantics.

### Security

- Refresh Python and frontend dependency locks to address the release audit
  findings, and raise affected direct dependency floors where compatible with
  the stable Host. Audit the standalone Context lock in CI and remove obsolete
  sqlparse audit exceptions now that both locks resolve its patched release.
- Session reads, mutations, streams, attachments, and scheduled runs enforce
  the trusted caller's user identity. The embedding Host binds this identity
  to its authenticated user, workspace, and app.
- Per-turn model credentials are excluded from persisted chat/request data.

Host vNext delegation, durable submissions, capability execution, and artifact
contracts remain on the separate vNext branch.

## [0.3.1] - 2026-09-10

### Added

- `qwenpaw-data-host-core` exposes clarification and cron scheduling as agent
  tools, letting a running analysis request user input and schedule follow-up
  jobs directly.

### Changed

- Reverted the experimental chat timeline artifact cards, which rendered broken
  deliverable previews.

### Fixed

- The chat timeline now references generated deliverables instead of dangling
  placeholders.
- Chat state persists before the terminal event is emitted, preventing a lost
  final message.
- Scheduled (cron) runs wait for an idle session before firing, avoiding
  overlapping executions.
- SQL artifact materialization failures are contained instead of aborting the
  whole turn.
- Silent successful commands return a real observation rather than an empty
  result.
- Sandbox artifact handling is aligned across execution backends.
- `qwenpaw-data-skills` guides reference the corrected tool name.

## [0.3.0] - 2026-09-07

### Added

- A headless engine service with HTTP and replayable SSE APIs for sessions,
  chats, attachments, artifacts, files, scheduled runs, steering, feedback,
  trace views, snapshots, forks, and signed share links.
- End-of-turn follow-up recommendations with model generation, deterministic
  rule fallback, entity grounding, relevance ranking, and prior-question
  deduplication.
- Pluggable graph backends, universal datasource connectors, a datasource type
  registry, and MySQL-compatible, DuckDB, and SQLite integrations.
- BizTrace segments, SQL-result artifacts, and confirmed semantic-knowledge
  settlement for analytical runs.

### Changed

- **Breaking:** renamed the public `datapaw-*` distributions, Python namespaces,
  and CLI to the `qwenpaw-data-*` package line and `qwenpaw-data` command.
- **Breaking:** removed engine-owned IM channel delivery. Hosts now own delivery
  and consume the engine through its HTTP/SSE boundary.
- The four Python distributions now follow one coordinated `0.3.x` minor line;
  internal package dependencies require `>=0.3,<0.4`.

### Fixed

- Follow-up timeout fallback now emits deterministic recommendations before the
  terminal SSE response instead of attempting an unobservable late event.
- Semantic-config writes commit before returning, and renamed CORS allow-header
  configuration is honored.

### Security

- Hardened explorer subgraph search and global snapshot caching.
- Raised `pypdf`, `dbt-core`, and `sqlparse` constraints past published
  advisories.

## [0.2.4] - 2026-08-20

### Added

- `datapaw-context` now ships bundled GAAP demo assets (`demo_semantic_config.xlsx`
  and `seed-postgres.sql`) so the docker-compose one-shot demo works without a
  local source checkout.

### Changed

- Relaxed `anyio` lower bound to `>=4.0` and raised `openai` upper bound to
  `<2.34` for compatibility with the QwenPaw main application, which pins
  `anyio<4.13.0` (QwenPaw#2632) and requires `openai>=2.0.0,<=2.33.0`.

### Fixed

- Aligned workspace package versions; `0.2.1`–`0.2.3` were published without
  matching workspace bumps and have been yanked on PyPI.

## [0.2.0] - 2026-08-12

### Added

- `datapaw datasource` now covers the full lifecycle: `get`, `create`
  (with optional pre-save connection test), `update`, `delete`, and `test`,
  all with masked credential output.
- New `datapaw semantic` command group: table-driven CRUD for business
  domains, datasets, columns, dimensions, dataset-dimension bindings,
  metrics, and metric formulas; Excel workbook import; and weave-task
  management (`submit` with `--wait`, `list`, `kill`).
- `SemanticConfigClient` in `datapaw-host-core` for the authenticated
  `/api/semantic-config` REST surface with pagination validation and the
  unified error protocol.
- Deterministic semantic-CLI smoke test (`examples/semantic_smoke_test.py`)
  covering datasource lifecycle, workbook import, semantic CRUD with partial
  updates, batch deletion, and a real weave publish, wired into the CI smoke
  job.

### Fixed

- Semantic-config partial updates no longer erase omitted fields: the
  repository UPDATE statements previously overwrote every column, so a
  partial payload hit NOT NULL constraints (HTTP 500) or silently nulled
  stored values. All seven resource repositories now preserve fields that
  are not part of the request.
- `datapaw semantic weave submit --wait` now recognizes the upper-case
  terminal states reported by DataBridge (`SUCCESS`/`FAILED`/`KILLED`)
  instead of polling until timeout.
- Added the missing `get_dataset_columns` MCP tool and corrected the tool
  names advertised by the `bi-semantic-layer-guide` skill
  (`get_metric`, `get_dimension`, `list_dimensions_of_metric`,
  `get_dataset`), which previously led agents to call non-existent tools;
  a new alignment test keeps the skill guide and the MCP registry in sync
  (#19).
- The publish workflow's pinned twine is now 7.0.0 so metadata checks accept
  the Metadata-Version 2.5 wheels produced by current hatchling.

## [0.1.2] - 2026-08-10

### Added

- Dependabot configuration covering the Python (uv) workspace, the frontend
  npm workspace, and GitHub Actions.
- Persistent SQLite job storage with idempotency keys, leases, retries, expiry,
  and restart recovery.
- Request-level resource budgets and stable machine-readable API error codes.
- Docker-first workspace isolation, path containment, and process-group cleanup.
- Release, compatibility, public-history, SBOM, and integration-test tooling.
- Public package metadata, community templates, support policy, and a PyPI
  Trusted Publishing workflow.
- Executable SQLite/PostgreSQL demo data, expanded `datapaw doctor` diagnostics,
  and a deterministic real-CLI/DataBridge/SQL smoke test.
- Native Windows lifecycle and deterministic demo entry points, PowerShell
  workspace execution, cross-process session locking, and a Windows CI gate
  that exercises real initialization and DataBridge startup.

### Changed

- Locked development and CI validation to AgentScope 2.0.6, which the
  published `>=2.0.5,<2.1` range already resolves for end users.
- Services bind to loopback by default and use real scoped bearer-key checks.
- CORS and outbound callbacks require explicit allowlists.
- Import contracts now live in a transport-neutral application layer.
- Frontend routes are split into lazy chunks and hook lint is warning-free.
- The frontend baseline is now Node.js 22.22+, React 19, React Router 8, and
  Vite 7.

### Fixed

- Windows console-safe liveness probes, forced UTF-8 I/O on the native
  Windows CI job, and the ten test failures unmasked by the console fix.
- Synced the `datapaw-context` requirements lockfile with its `pyproject.toml`
  and made it universal.

### Security

- Raised the pypdf minimum to 6.15.0 to address CVE-2026-71852 and
  CVE-2026-71870.
- Removed unsafe development forwarding/process endpoints and internal assets.
- Added upload, query, response, callback, authentication, and rate limits.
- Added dependency, secret, license, CodeQL, and SBOM CI gates.
- Upgraded PostCSS to 8.5.26 to address GHSA-r28c-9q8g-f849 and
  GHSA-fxqj-rqcc-2cmp, upgraded pytest to 9.1.1 to address
  GHSA-6w46-j5rx-g56g, and extended CI auditing to development dependencies.
- Raised the MCP Python SDK minimum to 1.28.1 across all install paths to
  address CVE-2026-52869, CVE-2026-52870, and CVE-2026-59950.
- Raised the python-dotenv, Requests, and Vite minimums to the locked patched
  releases to address CVE-2026-28684, CVE-2026-25645, CVE-2025-58751, and
  CVE-2025-58752.
- Added PyPI Package URLs and PEP 639 SPDX license expressions to Python SBOM
  components so scanners cannot confuse ecosystems or miss modern license
  metadata.
- Upgraded to React Router 8.3.0, the patched release for
  GHSA-qwww-vcr4-c8h2, and removed the temporary SPA-only audit exception.

## [0.1.1] - 2026-08-09

### Changed

- Rewrote the `datapaw-context` package README in English for PyPI.
- Corrected repository URLs in package metadata and documentation to the
  `agentscope-ai/QwenPaw-Data` GitHub organization.

## [0.1.0] - 2026-08-05

### Added

- Initial local-first open-source baseline.

[Unreleased]: https://github.com/agentscope-ai/QwenPaw-Data/compare/v2.0.0...HEAD
[2.0.0]: https://github.com/agentscope-ai/QwenPaw-Data/compare/v0.4.1...v2.0.0
[0.4.1]: https://github.com/agentscope-ai/QwenPaw-Data/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/agentscope-ai/QwenPaw-Data/releases/tag/v0.4.0
[0.3.4]: https://github.com/agentscope-ai/QwenPaw-Data/compare/v0.3.3...v0.3.4
[0.3.3]: https://github.com/agentscope-ai/QwenPaw-Data/compare/v0.3.2...v0.3.3
[0.3.2]: https://github.com/agentscope-ai/QwenPaw-Data/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/agentscope-ai/QwenPaw-Data/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/agentscope-ai/QwenPaw-Data/compare/v0.2.4...v0.3.0
[0.2.4]: https://github.com/agentscope-ai/QwenPaw-Data/compare/v0.2.0...v0.2.4
[0.2.0]: https://github.com/agentscope-ai/QwenPaw-Data/compare/v0.1.2...v0.2.0
[0.1.2]: https://github.com/agentscope-ai/QwenPaw-Data/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/agentscope-ai/QwenPaw-Data/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/agentscope-ai/QwenPaw-Data/releases/tag/v0.1.0
