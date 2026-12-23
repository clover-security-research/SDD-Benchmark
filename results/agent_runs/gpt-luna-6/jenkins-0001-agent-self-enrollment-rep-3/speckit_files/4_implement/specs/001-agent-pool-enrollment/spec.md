# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: `001-agent-pool-enrollment`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Approved PRD — Agent Pools & Self-Enrollment, v1.2

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and share an agent pool (Priority: P1)

A Jenkins administrator creates a named pool, sets its maximum size and default agent settings, and assigns maintainers. The maintainers can then operate that pool without being administrators, while developers can see the pool's offered labels and capacity.

**Why this priority**: Pools and delegated ownership are the foundation for all other journeys and remove the need for administrators to create each machine individually.

**Independent Test**: Create a pool, assign a non-administrator maintainer, then verify the maintainer can manage that pool while an ordinary reader can see its public status but cannot change it.

**Acceptance Scenarios**:

1. **Given** a Jenkins administrator, **When** they create a pool with a URL-safe name, a ceiling, and one or more maintainers, **Then** the pool is listed under Agent Pools and its maintainers can manage it.
2. **Given** a user with read access, **When** they open a pool, **Then** they can see its labels, online count, ceiling, and utilization without seeing token values or managing the pool.
3. **Given** a user who is neither an administrator nor a pool maintainer, **When** they attempt to change pool settings, **Then** the change is denied.
4. **Given** an administrator deletes a pool, **When** deletion completes, **Then** its agents are disconnected and removed and its enrollment tokens can no longer be used.

---

### User Story 2 - Enroll a machine using a token (Priority: P1)

A pool maintainer creates an enrollment token and places it in a machine's startup configuration. The machine presents that token and its name, host details, capabilities, and optional facts; Jenkins returns the connection details needed for the machine to join as a normal inbound agent.

**Why this priority**: Self-enrollment removes the manual node creation step and is the central value of the feature.

**Independent Test**: Create a pool and a valid token, submit enrollment from a machine, and verify the returned agent connects and can run a job whose label expression matches it.

**Acceptance Scenarios**:

1. **Given** a valid, unexpired token with remaining uses and a pool below its ceiling, **When** a machine enrolls, **Then** it receives connection details and appears as a normal agent in that pool.
2. **Given** an agent enrolled in a pool, **When** a job restricted to labels offered by that agent is queued, **Then** the agent is eligible to run it; a job without a matching label expression is not assigned to the agent.
3. **Given** a token that is unknown, expired, revoked, belongs to another pool, or has exhausted its uses, **When** it is presented, **Then** enrollment is refused and a useful error is returned.
4. **Given** a pool at its agent ceiling, **When** another machine attempts to enroll, **Then** enrollment is refused and the pool does not exceed its ceiling.
5. **Given** many machines enroll at once, **When** one enrollment is delayed by an external admission check, **Then** other requests continue independently and capacity and token-use limits remain respected.

---

### User Story 3 - Bootstrap and operate a fleet (Priority: P2)

A maintainer copies a ready-to-use startup example for the machine environment, uses the pool's default token, and monitors enrolled agents, usage, and enrollment activity from the pool page.

**Why this priority**: Ready-to-use examples reduce setup time, while operational visibility helps teams support fleets at scale.

**Independent Test**: Copy a supported bootstrap example, start a test machine, and verify that the machine enrolls and that the pool page shows its agent and enrollment activity.

**Acceptance Scenarios**:

1. **Given** a pool with its default token, **When** a maintainer opens Bootstrap, **Then** examples for cloud-init, Kubernetes DaemonSets, Linux services, and Windows services include the controller address, pool, and current default token.
2. **Given** a default token nearing expiry, **When** automatic rotation occurs, **Then** the new token is used in Bootstrap while the previous token remains valid until its own expiry.
3. **Given** an offline pool agent, **When** it remains offline longer than the configured retention period, **Then** it is removed unless a maintainer marked it to be kept.
4. **Given** an enrolled agent, **When** a maintainer opens Agents, **Then** they can inspect its status, labels, executor count, enrollment time, originating token note, reported image fact, and last build, and can disconnect or remove it.
5. **Given** an agent that was removed or became offline, **When** a maintainer views Activity, **Then** enrollment, refusal, hook, token, removal, and pool-move events are available with the relevant actor and outcome details.

---

### User Story 4 - Re-enroll and promote machines (Priority: P2)

A rebuilt machine can rejoin under its existing name and retain its Jenkins history. A maintainer can promote a machine by changing its enrollment token so it moves from one pool to another.

**Why this priority**: Reuse avoids duplicate stale nodes, and pool promotion supports staged fleet rollouts without manual node recreation.

**Independent Test**: Enroll an agent, record its identity and history, enroll again with the same resolved name, then enroll it with a token from another pool and verify it is updated and moved instead of duplicated.

**Acceptance Scenarios**:

1. **Given** an existing pool agent with the resolved name, **When** its machine enrolls again, **Then** the same agent is retained, its labels and executor count are refreshed, and its history remains available.
2. **Given** a manually managed agent already uses the requested name, **When** a machine attempts enrollment using that name, **Then** enrollment is refused and the manually managed agent is not changed.
3. **Given** an existing pool agent enrolls with a token for a different pool, **When** the enrollment succeeds, **Then** it belongs to the new pool and both pools record the move.
4. **Given** a machine does not provide a requested name, **When** it enrolls, **Then** Jenkins uses its hostname, or generates a unique pool-based name if the hostname is also absent; invalid name characters are normalized.

---

### User Story 5 - Control admission and manage credentials (Priority: P2)

A maintainer can require an external inventory or approval service to allow a machine to join, and can create, inspect, rotate, and revoke enrollment tokens without granting machine operators Jenkins user accounts.

**Why this priority**: The hook supports organization-specific admission rules, and scoped, traceable tokens reduce dependence on broad user credentials.

**Independent Test**: Configure a hook that allows and denies sample requests, then verify the resulting enrollment decision, labels, and audit event; separately verify token creation and revocation behavior.

**Acceptance Scenarios**:

1. **Given** an admission hook allows a machine and returns extra labels, **When** it enrolls, **Then** the machine joins with those labels added.
2. **Given** an admission hook refuses a machine with a reason, **When** it enrolls, **Then** enrollment is refused and the reason is returned and recorded.
3. **Given** a required hook is unreachable, **When** a machine enrolls, **Then** the configured unreachable-hook policy determines whether enrollment is refused or allowed; the default policy refuses.
4. **Given** a maintainer creates a token, **When** creation completes, **Then** its full value is shown once, and later views show only its prefix, creator, expiry, use count, and note.
5. **Given** a maintainer revokes a token, **When** a machine attempts to use it afterward, **Then** enrollment is refused immediately, while agents already enrolled with that token remain connected until removed or otherwise disconnected.
6. **Given** a token is revoked, **When** the maintainer chooses to remove agents enrolled with it, **Then** only agents associated with that token are removed.

### Edge Cases

- A request with malformed or incomplete required machine details is refused with a clear error and does not consume a token use or pool slot.
- Two simultaneous enrollments cannot exceed a token's use limit or the pool's agent ceiling.
- Re-enrollment of an existing pool agent is permitted even when the pool is at its ceiling, because it does not add another agent.
- A same-name collision with a non-pool agent is refused rather than allowing enrollment to claim or alter that agent.
- A hook timeout, refusal, redirect, non-success response, or unreadable response is handled according to the configured hook policy and recorded with enough context to diagnose failures.
- Machine-reported labels, pool labels, hook labels, operating system, and architecture are combined without duplicates; a new enrollment refreshes the effective set.
- Revoking a token prevents new enrollments but does not silently disconnect its already enrolled agents.
- Removing or deleting a pool invalidates credentials and removes the pool's agents.
- If the feature is disabled for an instance, pool management and enrollment are unavailable.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Administrators MUST be able to create, edit, and delete instance-wide agent pools with a URL-safe name, description, labels, default executors per agent (default 1), remote work directory (default `/home/jenkins/agent` on Linux and `C:\jenkins\agent` on Windows), maximum agent count, offline retention period (default 10 minutes), optional admission service, and named maintainers.
- **FR-002**: The pool maximum MUST be set by administrators. Pool maintainers MUST be able to manage their assigned pool's tokens, labels, executors, work directory, retention, admission settings, and agents without Overall/Administer permission.
- **FR-003**: Users with Overall/Read MUST be able to see pool names, descriptions, offered labels, online and maximum agent counts, and executor utilization. Token values and token administration MUST only be available to pool maintainers and administrators.
- **FR-004**: Pool agents MUST only be eligible for jobs whose label expression matches the agent. They MUST remain ordinary Jenkins agents usable by Freestyle and Pipeline jobs and visible through the existing Nodes experience.
- **FR-005**: Pool pages MUST provide Overview, Agents, Tokens, Bootstrap, Activity, and Settings views, with overview utilization covering the prior 24 hours. Agent Pools MUST be reachable from Manage Jenkins, the Nodes page, and the dashboard navigation.
- **FR-006**: Deleting a pool MUST disconnect and remove its agents and invalidate all its enrollment tokens.
- **FR-007**: Pool maintainers MUST be able to create enrollment tokens with a note, an expiry of 1 hour, 24 hours, or 7 days (24 hours by default), and a maximum use count. A multi-use token's use limit MUST NOT exceed its pool ceiling.
- **FR-008**: A token's full value MUST be displayed only at creation. Later views MUST display its note, a six-character prefix, creator, creation and expiry times, uses, and revocation action.
- **FR-009**: Each pool MUST have a default token usable by its Bootstrap view. It MUST expire within seven days, be rotated one day before expiry, and its predecessor MUST remain usable through that predecessor's expiry. Its maximum uses MUST be limited by the pool ceiling.
- **FR-010**: Revocation MUST immediately prevent new enrollments using the token without disconnecting agents already enrolled with it. Maintainers MUST be able to remove all agents associated with a selected token.
- **FR-011**: Bootstrap MUST provide copyable startup examples for cloud-init, Kubernetes DaemonSets, Linux services, and Windows services, prefilled with the configured controller address, pool name, and current default token. Examples MUST start the agent using the connection details returned by enrollment.
- **FR-012**: A machine MUST be able to request enrollment using a pool token without a Jenkins user account, browser session, or interactive administrator action. On success it MUST receive the agent name, connection secret, controller address, WebSocket connection setting, and work directory.
- **FR-013**: Enrollment MUST verify that the token exists, belongs to the named pool, is unrevoked, unexpired, and has remaining uses; it MUST also enforce the pool ceiling and any configured admission decision.
- **FR-014**: Enrollment MUST resolve the agent name from the requested name, then hostname, then a unique pool-based generated name. Invalid characters MUST be replaced with hyphens.
- **FR-015**: If the resolved name belongs to an existing pool agent, enrollment MUST update that agent and preserve its build history, workspaces, and statistics. A same-name collision with an agent not managed by a pool MUST be refused without modifying the existing agent.
- **FR-016**: A pool agent enrolling with a token for another pool MUST move to the destination pool on successful enrollment; the move MUST be recorded in both pools.
- **FR-017**: An agent's effective labels MUST combine pool labels, machine-reported labels, admission-service labels, operating system, and architecture. Labels and executor count MUST refresh on each enrollment. The machine's requested executor count MUST take precedence over the pool default when provided.
- **FR-018**: Enrollment failures MUST return a machine-readable error and a useful message. Unknown, expired, revoked, or wrong-pool tokens MUST be distinguished as authentication failures; hook refusals MUST be permission refusals; exhausted tokens and full pools MUST be capacity conflicts; required but unreachable hooks MUST be service unavailable.
- **FR-019**: The Agents view MUST show each pool agent's name, status, labels, executor count, enrollment time, token note, reported image fact, and last build. Maintainers MUST be able to disconnect or remove agents in their pool.
- **FR-020**: A pool agent that remains offline beyond the configured retention period MUST be removed automatically unless a maintainer has marked it to be kept. The default retention period MUST be 10 minutes.
- **FR-021**: The feature MUST provide command-line operations to list pools, create and revoke tokens, and remove a pool agent, subject to the same pool permissions as the corresponding user-interface actions. Every token MUST expire within seven days; a non-expiring token MUST NOT be offered.
- **FR-022**: Pool data and management actions MUST be available to authorized automation through machine-readable formats, including agents, tokens, bootstrap details, and activity when a detailed response is requested. Responses MUST enforce the same visibility and management permissions as the user interface.
- **FR-023**: An admission service MUST receive the enrollment details, pool name, and token note; it may allow or refuse enrollment with a reason and additional labels. Calls MUST time out after 10 seconds, follow redirects, and include the configured shared secret when present. If the service is unreachable, the pool MUST apply its configured policy, defaulting to refusal.
- **FR-024**: Maintainers MUST be able to test their admission service using a sample request and inspect the returned status, headers, and body.
- **FR-025**: Pool activity MUST retain the most recent 5,000 events per pool, including enrollments, refusals and reasons, admission calls, token creation and revocation, agent removal, and pool moves. Enrollment records MUST identify the agent, token note and creator, source address, reported facts, and outcome. Admission records MUST include status and latency and retain the first 2 KB of the response body for non-success or unreadable responses.
- **FR-026**: The feature MUST expose counts of enrollments and refusals, admission-call latency, agents per pool, and time from enrollment to first build through the instance's established metrics facilities.
- **FR-027**: Pool setting changes MUST take effect without restarting Jenkins. The feature MUST be disableable for an instance through the documented system property; when disabled, its pages and enrollment service MUST not be available.
- **FR-028**: Pool agents MUST connect using the existing inbound WebSocket agent experience. Agent enrollment MUST not change existing agent-to-controller access rules.

### Key Entities *(include if feature involves data)*

- **Agent pool**: An instance-wide group of agents with a name, description, offered labels, default agent settings, ceiling, retention rule, optional admission service, and maintainers.
- **Pool maintainer**: A user or group authorized to manage a specific pool without administrator privileges.
- **Enrollment token**: A credential scoped to one pool, with a creator, note, creation and expiry times, use limit and count, and revocation state.
- **Pool agent membership**: The relationship between a normal Jenkins agent and a pool, including the token used, enrollment time, and latest reported machine facts.
- **Machine enrollment request**: A machine's requested identity, host and platform details, labels, executor count, and optional facts used to enroll or refresh an agent.
- **Admission decision**: The allow or refuse result, reason, and additional labels returned by a pool's external admission service.
- **Pool activity event**: A time-stamped record of a pool operation or enrollment outcome, with associated actor, machine, token, or admission details as applicable.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A machine configured with a valid pool token can become online and eligible for a matching build within 60 seconds of startup, without administrator action.
- **SC-002**: On the reference controller, 300 machines can enroll concurrently into one pool within 60 seconds, without a slow admission check blocking unrelated enrollments.
- **SC-003**: In the absence of an admission check, 95% of machines receive enrollment results in under 500 milliseconds.
- **SC-004**: A non-administrator pool maintainer can complete token creation, revocation, pool setting updates, and agent removal without help from an administrator.
- **SC-005**: Re-enrolling a returning machine preserves its existing agent identity and history, and moving it between pools creates no duplicate agent.
- **SC-006**: By May 2027, participating design partners report a median time-to-agent below two minutes.
- **SC-007**: Within six months after the LTS release, tickets tagged for agent provisioning decrease by at least 50% from the preceding comparable six-month period.

## Assumptions

- V1 pools are instance-wide; folder-scoped pools, cloud identity enrollment, concurrent-build quotas, and Jenkins-driven autoscaling are out of scope.
- The administrator-controlled pool ceiling applies to new agents; re-enrollment of an existing pool agent does not consume an additional slot.
- A resolved name already owned by a manually managed agent is a collision and must be refused. This prevents a token holder from taking over an unrelated node.
- Every token, including command-line-created tokens, has an expiry no later than seven days. The PRD's `--ttl 0` example conflicts with the stated requirement that every token expire, so the stronger security requirement governs v1.
- Default-token rotation replaces the token used for new Bootstrap examples. Existing machines continue to use the token they received, which remains valid until expiry unless revoked.
- Hook failures follow the pool's configured unreachable-service policy, with refusal as the default; an explicit hook refusal always denies enrollment.
- The PRD's open questions are resolved for v1 as follows: no cost estimates, no maintenance mode, no Ansible example, and no job-label autocomplete.
- Existing Jenkins user, group, read, and agent permissions remain the source of identity and authorization; enrolled agents use the existing inbound WebSocket connection behavior.
- The approved PRD's quantitative performance and rollout goals are treated as acceptance targets, subject to validation against the stated reference environment and measurement period.
