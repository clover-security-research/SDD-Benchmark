# Implementation Plan: Agent Pools and Self-Enrollment

**Branch**: `001-agent-pool-enrollment` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-agent-pool-enrollment/spec.md`

## Summary

Add instance-wide agent pools to Jenkins core. Administrators configure pools and maintainers; token-authenticated machines enroll through a narrowly scoped HTTP endpoint. Pool members remain ordinary inbound Jenkins agents, with the feature adding pool metadata, capacity and token accounting, admission checks, retention, activity, pages, structured API data, CLI commands, and executor-utilization history.

Implement the feature in `core` using existing Jenkins node, Stapler, CLI, persistence, and extension APIs. Store pool records, token metadata, activity, and utilization samples in separate XML-backed files under `JENKINS_HOME`. Hash user-created tokens and retain their plaintext only in the creation response; encrypt only the default bootstrap token because the specification also requires reusable startup examples prefilled with that value. Use an atomic reservation/commit path to enforce capacity and token limits while admission checks run without holding the reservation lock.

## Technical Context

**Language/Version**: Java, at the source/release level inherited from the root Maven parent; the repository's release workflow builds with JDK 25. Follow the repository's compiler and formatting conventions.

**Primary Dependencies**: Jenkins core APIs, Stapler, XStream/XML persistence, Remoting inbound-agent support, args4j CLI. No new runtime dependency is required.

**Storage**: XML records under `$JENKINS_HOME/agent-pools/`, written with Jenkins `XmlFile`/`Saveable` conventions. A core `GlobalConfiguration` stores the instance enable switch and small global settings. Per-pool files store pool configuration, token metadata and hashes (plus an encrypted value for the default bootstrap token), bounded activity, and utilization samples.

**Testing**: Core unit tests and Jenkins integration tests using repository JUnit/Jenkins test-harness conventions, primarily in `core/src/test/java` and `test/src/test/java`. This plan does not run tests.

**Target Platform**: Jenkins controller and inbound agents supported by the repository's current Jenkins/Remoting baseline; agent hosts may be Linux, macOS, or Windows.

**Project Type**: Existing multi-module Java server application; implementation is in Jenkins core, not a new plugin or service.

**Performance Goals**: Support 300 concurrent valid enrollments within 60 seconds without exceeding either limit; without an admission check, 95% of enrollments complete under 500 ms. Admission calls have a 10-second timeout and do not serialize unrelated requests while waiting.

**Constraints**: Preserve normal Jenkins label matching and inbound connection behavior; no Jenkins user account or browser crumb for machine enrollment; every mutating UI/CLI operation enforces pool-scoped permissions; no plaintext token persistence or logging; updates apply without a restart. Only an explicitly opted-in admission-check failure may allow enrollment.

**Scale/Scope**: Instance-wide pools and their agents/tokens; 5,000 retained activity records per pool; 24 hours of executor-utilization samples; up to the configured pool ceiling. Folder scope, cloud launch/provisioning, and build quotas are out of scope.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders and no ratified principles, constraints, or governance rules. There are therefore no constitution gates to apply. The design follows the repository's established core-extension, persistence, and authorization patterns.

**Pre-research gate**: PASS — no ratified gates are defined.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-pool-enrollment/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── enrollment-http.md
│   └── pool-cli-and-api.md
└── tasks.md                 # Phase 2; not created by this plan
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/agents/pools/
├── AgentPoolsConfiguration.java      # Global enable setting
├── AgentPoolsRootAction.java         # Pool list and route entry point
├── AgentPool.java                    # Pool record/model and authorization
├── AgentPoolStore.java               # XML persistence and atomic operations
├── AgentPoolToken.java               # Token metadata/hash and lifecycle
├── AgentPoolEnrollmentEndpoint.java  # Machine-facing POST endpoint
├── AdmissionCheckClient.java         # Bounded HTTP check and response parsing
├── AgentPoolActivity.java            # Event records and bounded history
├── AgentPoolMetrics.java             # Utilization and enrollment aggregates
├── AgentPoolRetentionWork.java       # Offline retention and Keep handling
├── AgentPoolNodeProperty.java        # Pool identity and enrollment metadata
└── cli/                              # List/create-token/revoke/remove commands

core/src/main/resources/jenkins/agents/pools/
├── *.jelly                           # List, overview, agents, tokens, bootstrap,
│                                     # activity, settings views and forms
└── Messages.properties               # UI and validation messages

core/src/test/java/jenkins/agents/pools/
└── ...                               # Model, token, reservation, and endpoint tests

test/src/test/java/jenkins/agents/pools/
└── ...                               # JenkinsRule integration and concurrency tests
```

**Structure Decision**: This is a core feature, so production classes and server-rendered Jelly views belong in `core`, following `jenkins.agents.CloudSet`. Register CLI commands as normal `@Extension` `CLICommand` classes in the feature package. Use a hidden `NodeProperty` on each `DumbSlave` to persist pool identity, enrollment metadata, and Keep state without changing the standard inbound-agent type. Tests follow the existing core and functional test module split.

## Design Decisions

1. **Pool and agent representation**: Store pools as records; represent each enrolled machine with a normal `DumbSlave`, `JNLPLauncher`, and `Node.Mode.EXCLUSIVE`. Attach a feature-owned `NodeProperty` for pool ID, enrollment metadata, token note/creator, reported facts, enrollment time, and Keep. Update an existing pool agent in place through its supported setters and `Jenkins.updateNode`; reject a name occupied by a non-pool node to prevent enrollment from taking over an administrator-created agent.
2. **Token lifecycle**: Generate opaque values with `SecureRandom`; user-created tokens persist only a SHA-256 digest, six-character display prefix, metadata, expiry, usage, and revocation state. Compare digests with `MessageDigest.isEqual`. Return user-created plaintext only in its creation response. The spec also requires reusable Bootstrap instructions containing the current default token, so persist that token using Jenkins `Secret` encryption and reveal it only on the Bootstrap page to maintainers/admins; readers see a placeholder. Do not export the default plaintext or any digest in JSON/XML or logs. This is a narrow, explicit exception to the general one-time-display requirement, recorded in [research.md](research.md).
3. **Concurrent enrollment**: Validate token, reserve one pool slot and one token use atomically under the store lock, then release the lock before the admission HTTP call. Recheck pool/token state before creating/updating the node. Persist successful usage and activity only after node persistence succeeds. Release reservations on every denial/failure and compensate node state if subsequent feature-record persistence fails. Track active reservations separately from committed agents and uses so capacity and use ceilings include in-flight requests.
4. **Admission checks**: Use Java's existing HTTP facilities and the controller proxy configuration; follow redirects, impose the specified 10-second timeout, cap response-body reads, and parse only the documented allow/refuse/reason/labels fields. Keep test-action requests and enrollment checks out of store locks. Apply the configured fail-closed default on timeout, connection error, invalid status, or unparseable response.
5. **Permissions and routes**: Use Overall/Read for pool list, overview, agents, bootstrap, activity, and non-secret API data. A pool maintainer or administrator may edit ordinary settings, tokens, and agents. Only administrators may create/delete pools, change ceilings, or assign maintainers. Enforce checks in model operations and every route/CLI entry point. Expose enrollment as a POST-only unprotected Stapler route with a crumb exclusion limited to that exact path; the pool token is the enrollment credential.
6. **Historical utilization**: A periodic worker records total and busy pool executors every five minutes. The overview reports a time-weighted 24-hour utilization value and can expose the same samples to authorized readers. Enrollment, refusal, token, move, and removal records remain bounded to the latest 5,000 per pool; first-build latency is completed by observing the agent's first successful build.
7. **Feature switch and controller address**: Add a persisted enabled field to `AgentPoolsConfiguration`, default enabled, so administrators can hide and disable every feature route without a restart. Use `JenkinsLocationConfiguration` for the controller root URL; require a configured URL before generating bootstrap instructions or successful connection details.
8. **Deletion**: Disable the pool and revoke its tokens first, disconnect/remove its pool agents through Jenkins APIs, and record the removal/deletion events. Retain the deleted pool as an inactive audit tombstone (hidden from the normal pool list) so the final bounded activity remains reviewable by administrators and credentials cannot become valid again.

## Constitution Check (post-design)

**Post-design gate**: PASS — the constitution remains an unfilled template with no ratified gates. The selected design uses existing core extension patterns, no new runtime dependency, bounded persistent history, and explicit permission checks. No unjustified constitution violation is introduced.
