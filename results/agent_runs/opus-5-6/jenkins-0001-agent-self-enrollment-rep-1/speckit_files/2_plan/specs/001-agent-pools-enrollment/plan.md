# Implementation Plan: Agent Pools & Self-Enrollment

**Branch**: `001-agent-pools-enrollment` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-agent-pools-enrollment/spec.md`

## Summary

Teams get a pool of agents they manage themselves, and machines join it with a short-lived token through one HTTP call.

The feature is built into Jenkins core as a new package, `jenkins.agents.pools`. Pool agents are ordinary permanent inbound agents plus a *membership* record attached to the node object and stored beside its `config.xml`. That record holds a random connection secret, so an enrollment secret dies with the agent and never works for a later node of the same name.

Enrollment has three steps: reserve a use, a name and a place; call the hook with no lock held; re-check everything and save. This keeps limits exact under load without one pool's slow hook delaying anyone else.

## Technical Context

**Language/Version**: Java 21 (CI also runs 25); Jelly views; small amounts of JavaScript and SCSS

**Primary Dependencies**: Existing core only: Stapler, Spring Security, XStream, args4j, Remoting 3395, `java.net.http`. No new dependency.

**Storage**: XML and JSON-lines files under `$JENKINS_HOME/agent-pools/` and `$JENKINS_HOME/nodes/<agent>/agent-pool.xml`

**Testing**: JUnit Jupiter and Mockito in `core/src/test`; `JenkinsRule` (`@WithJenkins`) and `RealJenkinsExtension` in `test/`; Vitest only if scripts gain logic

**Target Platform**: Jenkins controller on Linux and Windows; agents on Linux, Windows, macOS and Kubernetes

**Project Type**: Feature inside an existing multi-module Maven web application

**Performance Goals**: 300 simultaneous enrollments in 60 s; 95% without a hook within 500 ms; unaffected by 300 waiting hooks

**Constraints**: Agent protocol unchanged; secrets of non-pool agents unchanged; no inline scripts (CSP); must be fully removable with a system property

**Scale/Scope**: Hundreds of agents per pool, low thousands of nodes; 55 functional requirements, 6 tabs, 4 CLI commands, 4 snippets

No open clarifications. Four technical assumptions need proving early; see [research.md](research.md#to-prove-first).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The repository's own rules are used instead:

| Rule (source) | Before research | After design |
|---|---|---|
| New public API is minimal and marked `@since TODO` or `@Restricted(NoExternalUse.class)` | Pass | Pass: the whole package is `NoExternalUse`; no new extension point |
| No new core or plugin dependency (spec) | Pass | Pass |
| Existing behaviour of nodes and inbound agents is kept | Pass | Pass: the changed core classes behave as before for nodes without a membership; existing tests must pass unmodified |
| State changes need `POST`, a crumb and a permission check | Pass | Pass: only the enrollment endpoint is exempt, by exact path |
| Spotless, Checkstyle, SpotBugs, ESLint, Stylelint pass (`CONTRIBUTING.md`) | Pass | Pass: to be run by each task |
| Changes come with automated tests | Pass | Pass |

## Design Overview

### Enrollment

```text
POST /agent-pools/<pool>/enroll
  1 authenticate token ── fail → count per address → 401 / 429
  2 controller address, body size, JSON, normalise name
  3 RESERVE  (memory lock)  token use · name · place in pool
  4 HOOK     (no lock, servlet async, 10 s deadline)
  5 COMMIT   (pool read lock)  repeat all checks → save use → membership → node → activity
  6 close any channel that used an older secret → 200
  any failure after 3: undo, release reservation, error response
```

### Components

| Class | Responsibility | Requirements |
|---|---|---|
| `AgentPool`, `PoolMaintainer`, `AdmissionHook` | Settings, validation, `isMaintainer` | FR-001–004, 008 |
| `AgentPoolManager` | Loads and stores pools; reservations; locks; deletion | FR-006, 007, 026 |
| `AgentPoolService` | Every user action, with its permission check; shared by UI and CLI | FR-008–011, 016 |
| `EnrollmentToken`, `TokenStore` | Create, match, count, rotate, revoke; group commit | FR-012–018 |
| `EnrollmentEndpoint`, `EnrollmentCrumbExclusion`, `FailureThrottle` | HTTP side of enrollment | FR-023, 024, 038, 039 |
| `EnrollmentService` | Reserve, hook, commit | FR-025–032, 036, 037 |
| `AgentNames`, `PoolLabels` | Name rules; the only source of a pool agent's labels | FR-027–035 |
| `PoolMembership` | Record attached to a `Slave` | FR-010, 032 |
| `AdmissionHookClient`, `ApprovedHookDestinations` | Outgoing calls, redirects, address checks | FR-040–043 |
| `ActivityLog`, `PoolStatistics` | Record, condense, measure | FR-044–046, 051 |
| `PoolMaintenanceWork`, `PoolExecutorListener`, `PoolChannelGuard` | Retention, rotation, sampling; build tracking; refusing outdated secrets | FR-005, 017, 032, 047, 048 |
| `AgentPoolsRootAction`, `AgentPoolsLink`, `AgentPoolPage` | Pages, form actions, exported API | FR-005, 047, 050 |
| `BootstrapSnippets` | Four templates with context-specific escaping | FR-020–022 |
| `AgentPoolsFeature` | System property and `ExtensionFilter` | FR-052 |
| `StrictJson` | JSON for hostile input | FR-038 |

### Changes to existing core classes

These carry the most risk and should be reviewed separately from the new package.

| File | Change |
|---|---|
| `hudson/model/Slave.java` | Transient membership field, `NoExternalUse` accessors |
| `jenkins/model/Nodes.java` | Load, carry over or drop the membership (research R1); reset labels, mode and launcher in `replaceNode` |
| `jenkins/slaves/JnlpAgentReceiver.java` | `getSecretOf` uses the membership secret when there is one |
| `hudson/slaves/SlaveComputer.java`, `jenkins/slaves/EncryptedSlaveAgentJnlpFile.java` | Read the secret through that method |
| `jenkins/slaves/DefaultJnlpSlaveReceiver.java` | Re-check the secret; tag the channel with the enrollment id |
| `hudson/model/ComputerSet/index.jelly` | Link to Agent Pools |

### Security points for review

1. **Takeover by name**: only a disconnected agent of the same pool, or of a pool that permits the move, can be reused.
2. **Label escalation**: every path to a pool agent's labels goes through `PoolLabels`, including node configuration.
3. **Old secrets**: checked at connect and again when the channel is published, which closes the race with re-enrollment.
4. **Hook as a proxy into the network**: destination approved and address checked before each request. A narrow DNS-timing gap remains and is documented in research R8.
5. **Token disclosure**: the default token is rendered only by the Bootstrap page for maintainers and is never part of the exported model.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-pools-enrollment/
├── spec.md
├── plan.md              # This file
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── enrollment-api.md
│   ├── admission-hook.md
│   ├── cli.md
│   └── web-and-read-api.md
├── checklists/requirements.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/
├── jenkins/agents/pools/                 # New: all components above
├── hudson/cli/                           # New: ListAgentPoolsCommand, CreateEnrollmentTokenCommand,
│                                         #      RevokeEnrollmentTokenCommand, RemovePoolAgentCommand
├── hudson/model/Slave.java               # Changed
├── hudson/slaves/SlaveComputer.java      # Changed
├── jenkins/model/Nodes.java              # Changed
└── jenkins/slaves/                       # Changed: JnlpAgentReceiver, DefaultJnlpSlaveReceiver,
                                          #          EncryptedSlaveAgentJnlpFile
core/src/main/resources/
├── jenkins/agents/pools/                 # New: Messages.properties, Jelly views, help, scripts,
│                                         #      snippet templates
├── hudson/cli/Messages.properties        # Changed: command descriptions
└── hudson/model/ComputerSet/index.jelly  # Changed

core/src/test/java/jenkins/agents/pools/  # Unit: names, labels, tokens, JSON, addresses, snippets, activity
test/src/test/java/jenkins/agents/pools/  # Integration: enrollment, races, permissions, secrets, hook,
                                          #   pages, API, retention, restart, disabled mode, load
test/src/test/java/hudson/cli/            # One test class per command
docs/agent-pools-swarm-migration.adoc     # New: FR-053
```

**Structure Decision**: Everything goes into the existing `core` and `test` modules. The new package sits next to `jenkins.agents` (clouds, WebSocket agents). It has to be in core, not a plugin, because it changes how `Nodes` and `JnlpAgentReceiver` treat agent secrets. CLI commands go in `hudson.cli` with the existing ones.

## Delivery Order

Guidance for `/speckit-tasks`; each step leaves the build working.

1. **Prove assumptions**: servlet async and TCP secret check from research.
2. **Core changes**: membership, secrets, channel guard, with the feature switch and regression tests.
3. **Story 1**: pool, tokens, names, labels, enrollment without a hook, minimal pages. Label filtering and name protection (Stories 4 and 5) belong here, because enrollment is unsafe without them.
4. **Story 2**: maintainers, all form actions, Activity.
5. **Story 3**: Bootstrap and default token rotation.
6. **Stories 4 and 5**: relabelling on change, administrator warnings, moves between pools.
7. **Story 6**: hook and approved destinations.
8. **Stories 7 and 8**: list, statistics, read API, retention, CLI.
9. **Finish**: load test, migration guide, snippet checks on real hosts, accessibility.

Retention (step 8) should ship in the same release as step 3, or pools fill up with dead agents.

## Test Focus

| Risk | Test |
|---|---|
| Limits exceeded | Many threads against ceiling, single-use token and one name, with a hook that is released all at once |
| Change during hook | Revoke, expire, lower ceiling, delete pool, narrow labels while the hook waits |
| Secret outlives agent | Re-enroll, remove, recreate by UI, `create-node`, `config.xml`, restart and reload; connect with each older secret |
| Secret race | Pause between secret check and `setChannel`, re-enroll meanwhile |
| Permission gaps | Table test: every action × reader, maintainer of A, maintainer of B, administrator, same-named user and group |
| Leaks | Search pages, API at depth 0–3, logs, Activity and `$JENKINS_HOME` for known secret values |
| Partial failure | Fail each write in the commit and check that the use, place and node are restored |

## Complexity Tracking

There are no constitution violations. These additions are still worth a reviewer's attention:

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Edits to `Nodes` and `Slave` | Secret must follow the node object (FR-032) | A listener or registry by name is stale exactly when names are reused |
| Servlet async, first use in core | 300 waiting hooks must not use up request threads (FR-055) | Blocking threads fails the requirement; a low cap refuses legitimate machines |
| Own JSON reader/writer | Machine and hook input is hostile and is re-serialised | json-lib changes the meaning of strings that look like JSON; another library is a new core dependency |
| Group commit for tokens | 500 ms target during bursts | One write per enrollment on a shared file queues up 300 writes |
