# Feature Specification: Agent Pools and Self-Enrollment

**Feature Branch**: `001-agent-pool-enrollment`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: “Agent Pools & Self-Enrollment” (approved v1.2).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and delegate an agent pool (Priority: P1)

A Jenkins administrator creates a named pool, sets its capacity and operating defaults, and assigns the team members who will maintain it. The pool appears in the shared Agent Pools area, where users with read access can see what kinds of agents it offers.

**Why this priority**: A pool and its ownership are prerequisites for safe, delegated machine enrollment. This replaces administrator-created agents and provisioning tickets with team ownership.

**Independent Test**: An administrator creates a pool with a capacity, labels, and maintainers. A maintainer can manage that pool without administrator privileges, while a regular reader can view its summary but cannot change it.

**Acceptance Scenarios**:

1. **Given** an administrator with permission to manage pools, **When** they create a pool with a valid name and settings, **Then** the pool is saved and appears in the Agent Pools list.
2. **Given** a pool with assigned maintainers, **When** an assigned maintainer opens its settings, **Then** they can manage the pool without Overall/Administer permission.
3. **Given** a user with read access but no maintainer role, **When** they open the pool, **Then** they can view its summary and agent availability but cannot alter settings or tokens.
4. **Given** a pool whose agent ceiling has been reached, **When** an administrator changes the ceiling, **Then** the new ceiling governs subsequent enrollment attempts.

---

### User Story 2 - Enroll a machine using a pool token (Priority: P1)

A pool maintainer creates an enrollment token and uses a ready-to-copy startup instruction for a VM, container, or host. The machine presents the token and its capabilities, receives the information needed to connect, and becomes an ordinary Jenkins agent that can run jobs matching its labels.

**Why this priority**: Self-enrollment is the central user outcome: machines can join as they start, without a Jenkins administrator creating a node by hand.

**Independent Test**: Create a pool and a valid token, start a machine with that token and reported capabilities, and verify that it appears as a pool agent, connects, and can run a job whose label expression matches it.

**Acceptance Scenarios**:

1. **Given** a pool with available capacity and a valid token, **When** a machine enrolls, **Then** it receives connection details and appears as an agent in that pool without a human creating a node.
2. **Given** a machine reports a name, operating system, architecture, and capabilities, **When** it enrolls, **Then** its effective labels include the pool labels and reported labels, and matching jobs can run on it.
3. **Given** a machine has no requested name, **When** it enrolls, **Then** Jenkins uses its hostname, or a unique generated name if the hostname is unavailable, normalized to a valid agent name.
4. **Given** a valid token and remaining capacity, **When** 300 machines enroll concurrently, **Then** all permitted enrollments can complete within 60 seconds and a slow enrollment does not prevent other machines from proceeding.
5. **Given** a pool agent, **When** Jenkins considers it for a job without a label expression, **Then** that job is not assigned to the pool agent.

---

### User Story 3 - Control, audit, and recover pool agents (Priority: P2)

A pool maintainer can limit and revoke enrollment credentials, review enrollment activity, remove agents, and configure an optional admission check against the team's inventory or approval service. Machines rebuilt with the same name can return with their prior agent identity and history.

**Why this priority**: Teams need secure, traceable control over who may join, while routine rebuilds and policy checks must not require an administrator.

**Independent Test**: Exercise token creation, expiry, use limits, revocation, hook allow/refuse outcomes, same-name re-enrollment, pool moves, agent removal, and activity review using a pool maintainer account.

**Acceptance Scenarios**:

1. **Given** a maintainer creates a token, **When** creation completes, **Then** its full value is shown only once and its configured expiry and enrollment limit are enforced.
2. **Given** a token is expired, revoked, exhausted, or belongs to another pool, **When** it is presented for enrollment, **Then** the request is refused with a clear reason and no agent or token use is recorded as successful.
3. **Given** the pool is at its ceiling, **When** another machine attempts to enroll, **Then** the request is refused and the pool remains within its configured limit.
4. **Given** the admission check refuses a machine, **When** that machine enrolls, **Then** enrollment is refused with the check's reason; when the check is unreachable, the configured failure policy is applied.
5. **Given** a machine enrolls again under the same resolved name, **When** Jenkins processes the enrollment, **Then** the existing agent is retained with its build history and workspaces while its labels, executors, and pool membership are refreshed.
6. **Given** an existing agent enrolls using a token from a different pool, **When** enrollment succeeds, **Then** it belongs to the new pool and the move is recorded in both pools' activity.
7. **Given** an agent has been offline for the pool's retention period, **When** it is not marked to be kept, **Then** it is removed; a kept agent remains.
8. **Given** a maintainer revokes a token, **When** it is used for a later enrollment, **Then** the enrollment is refused while agents already enrolled with it remain connected until removed separately.

---

### User Story 4 - Discover and automate pool operations (Priority: P3)

Developers can see available pool labels and current capacity before writing job label expressions. Maintainers and automation can inspect pool data and perform supported token and agent operations through command-line and structured interfaces.

**Why this priority**: Discoverability and automation reduce repeated manual coordination and help teams integrate pools into their existing infrastructure workflows.

**Independent Test**: A reader finds a pool's labels and online/ceiling counts. A maintainer uses supported command-line operations to list pools, create and revoke a token, and remove an agent; an authorized client can read pool details in supported structured formats.

**Acceptance Scenarios**:

1. **Given** a reader opens the Agent Pools list or a pool overview, **When** they inspect it, **Then** they can see pool labels, online agents relative to the ceiling, and executor utilization over the previous 24 hours.
2. **Given** a maintainer opens Bootstrap, **When** they select a supported startup example, **Then** it is pre-filled with the configured controller address, pool, and current default token and can be copied for use.
3. **Given** a pool's default token is nearing expiry, **When** it reaches one day before expiry, **Then** a replacement is created automatically and the previous token remains usable until it expires.
4. **Given** a user has the required permission, **When** they use a supported command-line or structured pool interface, **Then** they can perform or read the same pool operations and data available to them in the pool pages.
5. **Given** a maintainer removes an agent, **When** they review the pool activity, **Then** the removal and relevant enrollment history are visible to authorized readers.

### Edge Cases

- A token is valid but another concurrent enrollment consumes the final available token use or pool slot. Only enrollments within both limits succeed; the pool ceiling and token-use maximum are never exceeded.
- A token is malformed, unknown, expired, revoked, exhausted, or scoped to another pool. Enrollment is refused with a clear, machine-readable and human-readable error.
- A machine submits an invalid or duplicate name. The name is normalized; if another machine resolves to that same name, enrollment treats it as the returning agent as specified, rather than silently creating a suffixed duplicate.
- The admission service refuses a host, returns an invalid response, or cannot be reached. The configured unreachable-service policy is respected, and a refusal is recorded.
- The admission service responds slowly. Its configured timeout bounds the wait, and other enrollment attempts continue independently.
- A returning agent reports changed labels, executor count, facts, or a token from another pool. The current enrollment refreshes those attributes and records any pool move while retaining the existing agent history.
- An offline agent reaches its retention period while marked Keep. It remains until the keep mark is removed or a maintainer removes it.
- A pool is deleted while it has agents or active tokens. Its agents are disconnected and removed, and its tokens can no longer enroll machines.
- The feature is disabled for an instance. Pool management and enrollment are unavailable and hidden from users.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Administrators MUST be able to create, edit, and delete instance-wide agent pools. Each pool MUST have a URL-safe name, description, labels, default executors per agent, remote work directory, maximum agent count, offline retention period, optional admission check, and named maintainers. Defaults MUST include one executor per agent, a 10-minute retention period, and the standard agent work directory for the host operating system.
- **FR-002**: Only administrators MUST be able to create or delete pools, set their agent ceiling, and assign maintainers. Pool maintainers and administrators MUST be able to edit other pool settings, manage tokens, and manage agents in their pool.
- **FR-003**: Users with Overall/Read MUST be able to view the pool list and pool Overview, Agents, Bootstrap, and Activity pages and their corresponding readable data. Only maintainers and administrators MUST be able to view and manage enrollment tokens.
- **FR-004**: A pool MUST have Overview, Agents, Tokens, Bootstrap, Activity, and Settings views. Overview MUST show pool labels, online count against the ceiling, and executor utilization over the preceding 24 hours.
- **FR-005**: Pool agents MUST be standard Jenkins agents and MUST only accept jobs whose label expressions match the agent. Existing label-expression behavior MUST apply.
- **FR-006**: Pool maintainers MUST be able to create enrollment tokens with a note, expiry, and maximum enrollment count. Supported expiry choices MUST be one hour, 24 hours (default), and seven days. The maximum enrollment count MUST support a single use or a configured number up to the pool ceiling.
- **FR-007**: The full token value MUST be displayed only once at creation. Later token listings MUST show its note, a six-character prefix, creator, creation and expiry times, use count and limit, and revocation control.
- **FR-008**: Each pool MUST have a default token for startup instructions. It MUST be created with a seven-day expiry and a use allowance bounded by the pool ceiling. A replacement MUST be created one day before expiry, while the previous default token remains valid until its own expiry.
- **FR-009**: Revocation MUST immediately prevent new enrollments using that token. Revocation MUST NOT disconnect agents already enrolled with it; maintainers MUST be able to remove those agents separately.
- **FR-010**: Bootstrap MUST provide copyable startup examples for cloud-init, a Kubernetes DaemonSet, a systemd service, and a Windows service. Examples MUST be pre-filled with the configured controller address, pool name, and current default token, and MUST start an agent using the returned connection details.
- **FR-011**: A machine MUST be able to enroll using a pool token and a request that can include a requested name, hostname, operating system, architecture, Java version, labels, executor count, and descriptive machine facts. Enrollment MUST NOT require a Jenkins user account, interactive session, or browser security crumb.
- **FR-012**: Successful enrollment MUST return the resolved agent name, the information needed to connect the agent to its controller, and its work directory.
- **FR-013**: Enrollment MUST reject unknown, expired, revoked, exhausted, or wrong-pool tokens; pools at their agent ceiling; and admission-check refusals. Errors MUST identify the reason in both a machine-readable and understandable form.
- **FR-014**: Each successful enrollment MUST consume one token use and record its activity only after the agent has been created or updated successfully. Concurrent enrollments MUST NOT exceed the pool ceiling or a token's maximum use count.
- **FR-015**: The resolved agent name MUST use the requested name when supplied, otherwise the hostname, otherwise a unique generated name. Invalid name characters MUST be normalized to valid Jenkins node-name characters.
- **FR-016**: When an agent with the resolved name already exists, enrollment MUST retain that agent's identity, build history, workspace paths, and statistics while refreshing its labels, executor count, and pool membership.
- **FR-017**: When a machine enrolls using a token for a different pool, successful enrollment MUST move the existing agent to the new pool and record the move in both pools' activity.
- **FR-018**: An enrolled agent's labels MUST include the pool's labels, machine-reported labels, labels supplied by an allowed admission check, and its reported operating system and architecture. Each successful enrollment MUST refresh these labels. The reported executor count MUST be used when present; otherwise the pool default MUST apply.
- **FR-019**: The optional admission check MUST receive the enrollment information, pool name, and token note. Its response MUST be able to allow or refuse enrollment, provide a refusal reason, and add labels. The timeout MUST be 10 seconds. Maintainers MUST be able to choose whether an unreachable check refuses or allows enrollment; refusal MUST be the default. Redirects MUST be followed.
- **FR-020**: Pool Settings MUST provide a test action that sends a sample enrollment to the configured admission check and displays the response status, headers, and body.
- **FR-021**: The Agents view MUST show each pool agent's name, status, labels, executors, enrollment time, token note, reported image fact when present, and last build. Maintainers MUST be able to disconnect or remove agents in their pool and mark agents Keep.
- **FR-022**: An agent that remains offline for the configured pool retention period MUST be removed unless it is marked Keep. The default retention period MUST be 10 minutes.
- **FR-023**: Pool activity MUST include successful enrollments, refusals, admission-check calls, token creation and revocation, agent removals, and pool moves. Enrollment records MUST identify the agent, token note and creator, source address, and reported facts. Admission-check records MUST include status and latency and, for non-successful or unparseable responses, up to the first 2 KB of the response body. The activity history MUST retain the most recent 5,000 entries per pool.
- **FR-024**: The command-line interface MUST support listing pools, creating a token with use limit, expiry, and note options, revoking a token by prefix, and removing a pool agent. Command-line permissions MUST match the equivalent UI permissions. Tokens MUST expire within seven days.
- **FR-025**: Pool pages MUST expose their readable information in JSON and XML forms. A deeper response MUST include agent, token, bootstrap, and activity information, subject to the same read permissions as the pages.
- **FR-026**: Pool configuration changes MUST take effect without requiring a Jenkins restart. The feature MUST be disableable through the specified instance setting; when disabled, the feature MUST be hidden and unavailable.
- **FR-027**: Pool activity and metrics MUST allow administrators to review enrollment and refusal rates by reason, admission-check latency, agents per pool, and time from enrollment to first build.
- **FR-028**: Pool deletion MUST disconnect and remove all agents belonging to the pool and revoke all its tokens.

### Key Entities

- **Agent pool**: An instance-wide grouping of enrolled agents with a name, capacity, labels, agent defaults, retention policy, admission policy, and maintainers.
- **Enrollment token**: A credential associated with one pool, creator, note, expiry, maximum use count, current use count, and revocation state.
- **Pool agent**: A Jenkins agent associated with a pool, including its enrollment identity, token reference, connection and scheduling attributes, enrollment time, reported facts, and keep status.
- **Enrollment attempt**: A machine's request to join a pool and its outcome, including reported identity and capabilities and any admission-check result.
- **Activity record**: A timestamped, reviewable account of pool changes and enrollment events, refusals, token actions, agent removals, and moves.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A correctly configured machine can become online and eligible for matching jobs within 60 seconds of startup without an administrator creating an agent.
- **SC-002**: A pool can process 300 concurrent valid machine enrollments within 60 seconds without exceeding the pool's ceiling or any token's use limit.
- **SC-003**: Without an admission check, 95% of enrollment requests complete in under 500 milliseconds.
- **SC-004**: Pool maintainers can create a pool token, use it to enroll a machine, and identify that enrollment and its token creator in the activity history without administrator assistance.
- **SC-005**: For design partners, median time from machine startup to an available pool agent is under two minutes by May 2027.
- **SC-006**: Support tickets tagged for agent provisioning decrease by 50% within six months after the LTS release.
- **SC-007**: At least 30% of surveyed Swarm users migrate to core agent pools within one year of availability.

## Assumptions

- Pools are instance-wide in this release; folder-scoped ownership, cloud-instance identity enrollment, autoscaling decisions, and concurrent-build quotas are outside v1 scope.
- Pools accept machines that Jenkins does not launch. They use the same agent connection behavior already available to inbound agents; changing that behavior is outside this feature.
- The token security goal takes precedence over the conflicting CLI note: every token expires, with seven days as the maximum lifetime. A non-expiring `--ttl 0` token is not part of v1.
- Cost estimates, a per-pool maintenance mode, Ansible startup examples, and job-configuration label autocomplete are deferred from v1.
- When an admission check is unreachable, the default is to refuse enrollment; a maintainer may explicitly choose to allow enrollment in that case.
- Re-enrollment under the same resolved name identifies a returning machine, as specified by the PRD. Teams are responsible for using stable, unique names for distinct machines.
- The configured controller root address is available and accurate behind reverse proxies and TLS termination.
- The core startup examples use the enrollment endpoint and existing agent startup capabilities; a dedicated agent enrollment command is not required for v1.
