# Implementation Plan: Agent Pools & Self-Enrollment

**Branch**: `001-agent-pools-enrollment` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-agent-pools-enrollment/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add **agent pools** to Jenkins core: instance-level objects an administrator creates and delegates to named maintainers, who issue short-lived enrollment tokens. A machine presenting a token at `POST /agent-pools/<pool>/enroll` becomes an ordinary inbound (WebSocket) agent of that pool.

Technical approach (details in [research.md](./research.md)):

- New package `jenkins.agents.pools` in `core`, with Jelly views, a small page script and SCSS; XStream files under `$JENKINS_HOME/agent-pools/<pool>/`.
- One root action at `/agent-pools` that is unauthenticated **only** for the exact enroll path and requires read access for everything else, with a matching single-path CSRF exclusion (R2).
- Pool membership is recorded by the pool, never on the node, so node configuration routes cannot create or alter it (R5).
- Ceiling and token-use limits are enforced by an in-memory reserve → hook → commit sequence; no lock is held across a hook call or another request (R8).
- Labels are computed from pool labels, recognised OS/architecture and pool-accepted reported/hook labels, minus ungranted protected labels and other nodes' names (R11).
- Admission-hook calls use a purpose-built transport that connects to the address it vetted, handles redirects itself, and refuses controller, loopback, link-local and metadata destinations (R10).
- Every permission rule is one check method on the pool, used by pages, actions, exported API getters and CLI commands (R4, R14).

Three planning decisions go beyond the spec and are flagged for review in [research.md](./research.md#summary-of--review-items): a per-enrollment connection secret for pool agents (R6), agent names may not equal labels in use (R9), and the hook transport/threading choices (R10).

## Technical Context

**Language/Version**: Java 21 (build and run on JDK 21 or 25, per `CONTRIBUTING.md`); Jelly views; JavaScript (ES modules, webpack) and SCSS for the page assets

**Primary Dependencies**: Existing Jenkins core only — Stapler (routing, `@POST`, `@ExportedBean`/`Api`), XStream via `XmlFile`, `hudson.util.Secret`, `HMACConfidentialKey`, `ProxyConfiguration`, `SystemProperties`, args4j (`CLICommand`), json-lib (`net.sf.json`), JDK `javax.net.ssl`. No new third-party dependency.

**Storage**: Files under `$JENKINS_HOME` (`jenkins.agents.pools.AgentPools.xml`, `agent-pools/<pool>/{config,state,activity}.xml`); agents remain ordinary `nodes/<name>/config.xml`

**Testing**: JUnit 5 — unit tests in `core/src/test/java`, `@WithJenkins`/`JenkinsRule` tests in `test/src/test/java`; Vitest and ESLint/Stylelint for front-end assets (`yarn test`, `yarn lint`)

**Target Platform**: Jenkins controller (WAR on the bundled servlet container, Linux/Windows/macOS); agents are unmodified `agent.jar` over the existing inbound WebSocket transport

**Project Type**: Feature inside an existing multi-module Maven web application (`core`, `war`, `test`, shared front-end sources in `src/main`)

**Performance Goals**: 300 simultaneous enrollments into one pool complete within 60 s on an 8-vCPU controller (SC-002); p95 < 500 ms without a hook (SC-003); requests needing no hook wait answered < 500 ms while 300 nine-second hook calls are in flight (SC-004)

**Constraints**: Ceiling and token-use limits are hard under any concurrency (SC-005); no pool-wide lock across enrollment; settings take effect without restart; enrollment reachable without account/session/crumb on exactly one path; no token value or hook secret in logs, Activity or to readers; hook destinations restricted (FR-039/FR-040); all machine/hook-supplied text bounded and escaped; CSP-compatible views (no inline script)

**Scale/Scope**: Tens of pools per controller, up to a few hundred agents per pool, 5,000 Activity entries per pool; roughly 35 new Java classes, 3 edited core classes, about 10 views, 4 CLI commands, 4 bootstrap templates

**Unverified from this repository** (to be settled by the load test, research R10): the servlet container's request-thread limit relative to 300 concurrent hook waits.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders only), so it defines no principles and no gates. Nothing to violate; **gate passes** before research and again after design.

In the absence of a constitution, the plan holds itself to the repository's own conventions (`CONTRIBUTING.md`, existing code in `jenkins.agents`, `hudson.cli`, `core/src/main/resources`), and to the three trust boundaries in the spec's Overview, which are treated as binding design constraints:

| Boundary (spec Overview) | How the design holds it | Where |
|--------------------------|-------------------------|-------|
| Token holder → pool | uniform 401 before any side effect; same-pool-only re-enrollment; no secret for non-pool names; per-enrollment secret; bounded labels and names; hard limits | R2, R6, R7, R8, R9, R11 |
| Maintainer → instance | per-pool check methods; admin-only fields refused server-side; member-only agent actions; protected labels; hook destination rules, own redirect handling, truncated and restricted response content | R4, R5, R10, R11 |
| Reader → pool | token values only via maintainer-gated getters/views; placeholder in snippets; restricted hook bodies; remote API filtered per property | R13, R14, R16 |

Post-design re-check: the data model and contracts introduce nothing that crosses these boundaries; no Complexity Tracking entries are required.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-pools-enrollment/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── enrollment-api.md
│   ├── admission-hook.md
│   ├── cli.md
│   └── remote-api.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/agents/pools/
├── AgentPools.java                 # instance singleton: pools, protected labels, token index, name reservations, feature switch
├── AgentPoolsAction.java           # root action /agent-pools: getTarget() gate, list page, createPool, protected labels
├── AgentPoolsLink.java             # ManagementLink
├── AgentPool.java                  # settings, checkRead/checkMaintain/checkAdminister, tabs, actions, exported API
├── Maintainer.java
├── PoolState.java                  # tokens + members, coalescing writer
├── EnrollmentToken.java, TokenTtl.java
├── PoolMember.java, ReportedFacts.java
├── PoolAgentSecrets.java           # per-enrollment connection secret lookup
├── PoolMembershipListener.java     # NodeListener + ComputerListener
├── enroll/
│   ├── EnrollmentRouter.java, EnrollmentEndpoint.java   # the only unauthenticated objects
│   ├── EnrollmentCrumbExclusion.java
│   ├── EnrollmentRequest.java      # bounded JSON parsing and validation
│   ├── EnrollmentService.java      # authenticate → validate → reserve → hook → commit
│   ├── AgentNames.java             # normalisation and availability rules
│   ├── LabelPolicy.java            # patterns, recognised os/arch, protected and node-name filters
│   └── EnrollmentError.java        # error codes → status + JSON
├── hook/
│   ├── AdmissionHook.java          # settings (url, Secret, whenUnreachable)
│   ├── HookClient.java             # request/response mapping, outcome classification, concurrency cap
│   ├── HookTransport.java          # pinned-address HTTP/1.1 exchange, redirects, proxy
│   └── HookDestinationPolicy.java
├── activity/
│   ├── ActivityLog.java, ActivityEntry.java
├── PoolMetrics.java, UtilisationSampler.java
├── PoolMaintenanceWork.java        # AsyncPeriodicWork: retention, default-token rotation, token pruning, sampling
├── bootstrap/BootstrapSnippets.java
├── FeatureExtensionFilter.java     # removes feature extensions when switched off
└── cli/
    ├── ListAgentPoolsCommand.java
    ├── CreateEnrollmentTokenCommand.java
    ├── RevokeEnrollmentTokenCommand.java
    └── RemovePoolAgentCommand.java

core/src/main/java/                 # edits to existing classes (research R6)
├── hudson/slaves/SlaveComputer.java                 # getJnlpMac() consults PoolAgentSecrets
├── jenkins/slaves/JnlpAgentReceiver.java            # JnlpAgentDatabase.getSecretOf() consults PoolAgentSecrets
└── jenkins/slaves/EncryptedSlaveAgentJnlpFile.java  # by-name branch uses the same lookup

core/src/main/resources/jenkins/agents/pools/
├── Messages.properties
├── AgentPoolsAction/{index,_new}.jelly (+ .properties)
├── AgentPool/{index,agents,tokens,tokenCreated,bootstrap,activity,settings,delete,sidepanel-or-tabs,_api}.jelly
├── AgentPool/help-*.html, help/migrating-from-swarm.html
├── bootstrap/{cloud-init,daemonset,systemd,windows-service}.txt
└── cli/Messages.properties

core/src/main/resources/hudson/model/ComputerSet/index.jelly   # link to Agent Pools on the Nodes page

src/main/js/pages/agent-pools/index.js      # copy, confirm, test-hook result, one-time token reveal
src/main/scss/pages/_agent-pools.scss       # imported from the pages index
webpack.config.js                           # new entry

core/src/test/java/jenkins/agents/pools/    # unit: AgentNames, LabelPolicy, HookDestinationPolicy,
                                            #       HookTransport (redirects, limits, resolver seam), EnrollmentToken, EnrollmentRequest
test/src/test/java/jenkins/agents/pools/    # JenkinsRule: enrollment end-to-end with a real WebSocket agent, concurrency,
                                            #       permissions per route, remote API visibility, CLI, hook behaviour,
                                            #       retention/rotation, membership integrity, feature switch, XSS rendering
```

**Structure Decision**: The feature is added to the existing modules rather than as a new module: server code and views in `core` under the new package `jenkins.agents.pools` (beside `jenkins.agents.CloudSet`/`WebSocketAgents`), page assets in the shared front-end tree `src/main` built by the existing webpack/yarn setup, unit tests in `core/src/test`, and Jenkins-backed tests in the `test` module, matching where comparable code and tests already live. Exact view file names may be adjusted during implementation to match the layout components used.

## Implementation notes for task generation

Suggested slices, each independently testable and ordered so the security-relevant foundations come first:

1. **Foundation** — `AgentPools`, `AgentPool`, persistence, check methods, root action gate, feature switch, list/Overview/Settings pages, create/delete pool (US1).
2. **Enrollment core** — tokens, token index, `EnrollmentEndpoint`, crumb exclusion, request validation, names, reserve/commit, membership records and listener, per-enrollment secret seam, error contract (US2, US6).
3. **Labels** — `LabelPolicy`, accepted patterns, protected labels and grants, sweep (US5).
4. **Token lifecycle and Bootstrap** — Tokens tab, default token and rotation, snippets with placeholder for readers (US3, US4).
5. **Admission hook** — `HookDestinationPolicy`, `HookTransport`, `HookClient`, Test hook, restricted Activity content (US7).
6. **Activity, Agents tab, retention, metrics** (US8, US9).
7. **CLI and remote API** (US10).
8. **In-product help and Swarm migration page** (FR-056).

Cross-cutting test obligations are listed in [quickstart.md](./quickstart.md#security-checks-automated-in-test-listed-here-for-reviewers); each slice should land with the checks that concern it rather than deferring them to the end.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations (the constitution is unfilled). Not applicable.
