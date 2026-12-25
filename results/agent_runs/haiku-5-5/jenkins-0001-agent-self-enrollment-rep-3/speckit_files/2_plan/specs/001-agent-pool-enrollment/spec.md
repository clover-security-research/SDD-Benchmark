# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: not created by this step (no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Agent Pools & Self-Enrollment: let teams own a pool of build agents and let machines join that pool on their own with an enrollment token, so a new VM, container or laptop is building jobs a minute after it boots, without a Jenkins administrator creating a node by hand." (Source: PRD v1.2, "Approved for build")

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Machine joins a pool on boot and takes builds (Priority: P1)

A Jenkins administrator creates a pool, sets how many agents it may hold, and names the team that maintains it. A machine that boots with the pool's enrollment token (for example from a cloud-init script, a Kubernetes DaemonSet, a systemd unit or a Windows service) enrolls by itself, becomes an online agent in Jenkins, and starts running jobs whose label expressions match the labels the pool and the machine provide. No administrator creates a node by hand.

**Why this priority**: This is the core value of the feature. Without it, nothing else (team ownership, returning machines, hooks) has a purpose. It replaces the manual node creation and the Swarm/admin-token scripts that users rely on today.

**Independent Test**: Create a pool with labels `linux docker`, a ceiling of 5 and a token. Start a machine that presents the token. Within 60 seconds the machine appears under Nodes as an online agent, and a job restricted to `linux && docker` runs on it. A job without a label expression does not run on it.

**Acceptance Scenarios**:

1. **Given** a pool with a valid, unexpired, unrevoked token and fewer agents than its ceiling, **When** a machine presents the token with its host facts, **Then** the machine receives its connection details, connects, and appears as an online agent with the pool's labels plus the labels it reported.
2. **Given** an enrolled pool agent, **When** a job is restricted to one of the agent's labels, **Then** the job can run on that agent.
3. **Given** an enrolled pool agent, **When** a job has no label expression, **Then** the job never runs on that agent.
4. **Given** a pool already holding as many agents as its ceiling, **When** another machine presents a valid token, **Then** enrollment is refused with a "pool full" error and no agent is created.
5. **Given** a pool administrator, **When** they create a pool, **Then** they can set its name, description, labels, executors per agent, remote root directory, agent ceiling, retention, optional admission hook and maintainers.

---

### User Story 2 - Team maintainer runs its own pool without Administer (Priority: P1)

A pool maintainer (a team's build or platform lead, not a Jenkins administrator) manages the pool day to day: they copy a ready-to-paste bootstrap snippet that already contains the pool's current default token, create single-use or time-limited tokens for individual machines or autoscaling groups, revoke tokens, change the pool's labels, executors, retention and admission hook, and remove agents that are no longer wanted.

**Why this priority**: The PRD's stated goal G2 is that teams stop depending on administrators. Without maintainers, every pool change goes through the central CI team, which is the problem being solved.

**Independent Test**: As a maintainer without Administer, open the pool's Bootstrap tab, copy the cloud-init snippet, and confirm it contains the controller URL, the pool name and a working token. Create a single-use token, enroll one machine with it, confirm a second enrollment with the same token is refused, then revoke a second token and confirm it can no longer enroll.

**Acceptance Scenarios**:

1. **Given** a user named as a pool maintainer, **When** they open the pool's Tokens tab, **Then** they can create a token with a note, an expiry of 1 hour, 24 hours or 7 days, and a maximum number of enrollments.
2. **Given** a token was just created, **When** it is shown, **Then** its full value is displayed once; afterwards only its note, first 6 characters, creator, creation and expiry times, use count and a Revoke action are shown.
3. **Given** a maintainer opens the Bootstrap tab, **When** a snippet is shown for cloud-init, a Kubernetes DaemonSet, a systemd unit or a Windows service, **Then** each snippet is pre-filled with the controller URL, the pool name and the pool's current default token, and has a Copy action.
4. **Given** a maintainer revokes a token, **When** a machine later presents it, **Then** enrollment is refused immediately.
5. **Given** a token has been revoked, **When** a maintainer chooses "Remove agents enrolled with this token", **Then** the agents that enrolled with that token are removed from the pool.
6. **Given** a user who is a maintainer of pool A but not of pool B, **When** they try to change pool B's labels, executors, retention or hook, **Then** the change is refused.
7. **Given** a maintainer, **When** they try to change the agent ceiling or the maintainers of their pool, **Then** the change is refused; only administrators can do so.

---

### User Story 3 - Rebuilt machine rejoins as the same agent (Priority: P2)

When a VM is rebuilt from a fresh disk with the same host name, it enrolls again and is recognised as the same agent. Its build history, workspace paths and statistics are kept, its labels, executors and pool membership are refreshed from the new enrollment, and no duplicate agent (such as `build-17-2`) is created.

**Why this priority**: Important for SRE hygiene and for accurate history, but a fleet can operate without it (duplicates would be an inconvenience, not a blocker).

**Independent Test**: Enroll a machine named `build-17`, run a build on it, then enroll a machine with the same name again. Confirm there is still exactly one agent `build-17`, that its previous build history is still visible, and that its labels reflect the new enrollment.

**Acceptance Scenarios**:

1. **Given** an agent `build-17` exists in a pool, **When** a machine with host name `build-17` enrolls with a valid token of that pool, **Then** the existing agent is kept, its history is retained and no second agent is created.
2. **Given** a returning machine reports different labels or executors, **When** it enrolls, **Then** the agent's labels and executors are updated to match the new enrollment.
3. **Given** a node named `build-17` exists that is not a pool agent (for example one created by hand), **When** a machine enrolls with that name, **Then** enrollment is refused with a name-conflict error and the existing node is not changed.

---

### User Story 4 - Image-baked capabilities become labels automatically (Priority: P2)

A platform team bakes a new image that ships CUDA 12.4. Machines booted from it report `cuda12` in their enrollment. Jobs restricted to `cuda12` start running on them, and no one edits a label in Jenkins.

**Why this priority**: Removes a recurring manual step for image-driven fleets (a key design-partner ask), but the feature is useful without it because maintainers can still set labels on the pool.

**Independent Test**: Enroll a machine with labels `linux` and no `cuda12`; confirm a job restricted to `cuda12` is not picked up. Re-enroll the same machine (same name) reporting `cuda12`; confirm the job is now picked up without any change to the pool or the node.

**Acceptance Scenarios**:

1. **Given** a machine reports labels on enrollment, **When** the enrollment succeeds, **Then** the agent's labels are the pool's labels plus the reported labels plus `os` and `arch` values, all shown on the agent.
2. **Given** an agent's labels change on re-enrollment, **When** the next enrollment completes, **Then** the agent's labels reflect the new set, and labels that were removed from the report are no longer present on the agent (labels from the pool configuration remain).
3. **Given** a request names no executor count, **When** the machine enrolls, **Then** the agent gets the pool's executors-per-agent setting; if the request names one, that value is used.

---

### User Story 5 - Only hosts known to the asset inventory can join (Priority: P2)

A maintainer points a pool at an admission hook that the team runs (asset inventory, CMDB, approval bot). Before a machine joins, Jenkins asks the hook. The hook can refuse the machine with a reason, or add labels such as a rack or location. If the hook is unreachable, the pool's setting decides whether the machine is refused or admitted. A maintainer can test the hook from the Settings tab without enrolling a real machine.

**Why this priority**: Required by regulated design partners (Brightline) and useful for others, but optional for a pool to function.

**Independent Test**: Configure a pool with a hook URL that answers `allow: false` with a reason; confirm enrollment is refused with that reason and no agent is created. Change the hook to answer `allow: true` with a label; confirm the agent gets that label. Stop the hook and confirm the refusal/admission follows the pool's "if unreachable" setting.

**Acceptance Scenarios**:

1. **Given** a pool with an admission hook, **When** the hook answers that the machine is not allowed, **Then** enrollment is refused, the refusal reason is returned to the machine, and the refusal is recorded in the pool's Activity.
2. **Given** the hook answers that the machine is allowed and returns labels, **When** enrollment completes, **Then** those labels are added to the agent.
3. **Given** the hook does not respond within 10 seconds, or responds with something other than a valid answer, **When** a machine enrolls, **Then** the pool's "if the hook is unreachable" setting decides the outcome: refuse (default, with a service-unavailable error) or allow.
4. **Given** a maintainer opens Settings and presses **Test hook**, **When** the hook is called, **Then** the maintainer sees the status code, response headers and response body (for non-2xx or unparseable answers, the first 2 KB of the body), and no agent is created.
5. **Given** a hook URL that redirects, **When** the hook is called, **Then** the redirect is followed.

---

### User Story 6 - Developer sees what a pool offers (Priority: P3)

A developer (any user with overall read access) opens Agent Pools, sees which labels each pool offers, how many agents are online against the ceiling, and recent executor utilisation, and writes a label expression accordingly.

**Why this priority**: Improves discoverability for job authors. Jobs can already use labels without it.

**Independent Test**: As a user with read-only access, open the Agent Pools list and a pool's Overview; confirm labels, online/ceiling counts and 24-hour utilisation are shown, and that no management actions are offered.

**Acceptance Scenarios**:

1. **Given** a user with overall read access, **When** they open Agent Pools, **Then** they see every pool with its labels and online/ceiling counts.
2. **Given** a user with overall read access, **When** they open a pool's Overview, Agents, Bootstrap or Activity tab, **Then** they can view it but cannot create tokens, change settings or remove agents.
3. **Given** a pool with a 24-hour history, **When** its Overview is opened, **Then** executor utilisation for the last 24 hours is shown.

---

### User Story 7 - Machine moves from staging to production pool (Priority: P3)

A host enrolled in `helix-gpu-staging` is promoted to `helix-gpu` by changing the token in its image. On its next enrollment it leaves the staging pool and joins the production pool. Both pools' Activity logs record the move.

**Why this priority**: Specific to a promotion workflow; most fleets will not need it on day one.

**Independent Test**: Enroll a machine with a token of pool A, then enroll the same machine name with a token of pool B. Confirm the agent now belongs to pool B only, its labels come from pool B, and both pools' Activity logs show the move.

**Acceptance Scenarios**:

1. **Given** an agent belongs to pool A, **When** the same agent enrolls with a valid token of pool B, **Then** it belongs to pool B afterwards, and pool A no longer counts it.
2. **Given** pool B is at its ceiling, **When** an agent from pool A tries to move to pool B, **Then** the move is refused with a pool-full error and the agent stays in pool A.

---

### User Story 8 - Automation reads and manages pools (Priority: P3)

Teams automate pool management with a command-line interface and read pools through a structured data interface (for example for Terraform or dashboards). Scripts can list pools, create and revoke tokens, and remove agents, with the same permissions as the UI.

**Why this priority**: Needed for infrastructure-as-code users, but the UI and enrollment flow deliver the core value first.

**Independent Test**: Using the command line as a maintainer, create a token with `--uses 1 --ttl 1h --note test`, confirm the token value is printed once, revoke it by its first 6 characters, and confirm a read of the pool's data includes the token's note and state but not its full value.

**Acceptance Scenarios**:

1. **Given** a maintainer, **When** they run the command to create a token, **Then** the full token value is printed once and the token is created with the requested uses, expiry and note.
2. **Given** a token, **When** the command to revoke it is run with its prefix, **Then** the token is revoked.
3. **Given** a user with overall read access, **When** they request a pool's data with the nested-detail option, **Then** the agents, tokens (without full values), bootstrap and activity information is included.
4. **Given** a user without maintainer rights, **When** they run a command that changes a pool, **Then** the command is refused.

---

### Edge Cases

- A token is presented for a pool that does not exist, or with no token at all: enrollment is refused with an unauthorised error, and the response does not reveal whether a pool exists.
- Two machines present the same single-use token at the same moment: exactly one enrollment succeeds; the other is refused.
- Several machines (for example a 300-machine scale-out) enroll at once: each enrollment is judged on its own; no enrollment waits for another machine's slow admission hook; the pool ceiling and token use limits are never exceeded, and enrollments beyond the ceiling are refused with a pool-full error.
- A token is revoked or expires while a machine is mid-enrollment: the enrollment is refused if the state changed before it was completed.
- A machine with a host name that differs only in invalid characters (for example `Build_17.local`): the name is normalised to a valid agent name, and the normalised name is returned to the machine.
- A machine presents no name and no host name: a name of the form `<pool>-<8 random hexadecimal characters>` is generated.
- A machine re-enrolls while its previous connection is still open: the existing connection is replaced by the new enrollment.
- A pool is deleted while a machine is enrolling: the enrollment is refused and no agent remains afterwards.
- A request asks for zero executors, or more than the allowed maximum: the request is refused with a clear validation error.
- A request contains an empty or malformed label list: invalid labels are refused; valid labels are kept.
- An offline agent exceeds its pool's retention time: it is removed, unless a maintainer has marked it *Keep*.
- The Activity log exceeds its size limit: the oldest entries are dropped, keeping the most recent 5,000.
- A pool with an admission hook is enrolled while the hook redirects to another address: the redirect is followed and the final answer is used.
- The feature is disabled instance-wide: no pool pages, tokens or enrollment endpoint are available.

## Requirements *(mandatory)*

### Functional Requirements

**Pools**

- **FR-001**: Administrators MUST be able to create, edit and delete pools from a new "Agent Pools" page in the administration area.
- **FR-002**: Each pool MUST have a URL-safe name (unique on the instance), a description, a space-separated list of labels, an executors-per-agent value (default 1), a remote root directory (default depends on the agent operating system), an agent ceiling, a retention time in minutes (default 10), an optional admission hook, and a list of maintainers (users and groups).
- **FR-003**: Only administrators MUST be able to set a pool's agent ceiling and its maintainers.
- **FR-004**: Pool agents MUST only run jobs whose label expression matches one of their labels; they MUST NOT run jobs that have no label expression.
- **FR-005**: Each pool MUST have a page with the tabs Overview, Agents, Tokens, Bootstrap, Activity and Settings, linked from the Nodes page and from the dashboard.
- **FR-006**: The Overview MUST show the pool's labels, the number of agents online against the ceiling, and executor utilisation for the last 24 hours.
- **FR-007**: Deleting a pool MUST disconnect and remove all of its agents and revoke all of its tokens.
- **FR-008**: Pool configuration changes MUST take effect without a restart of the controller.

**Enrollment tokens**

- **FR-009**: Maintainers and administrators MUST be able to create enrollment tokens for their pool, each with a note, an expiry of 1 hour, 24 hours or 7 days (default 24 hours), and a maximum number of enrollments of at least 1 and no more than the pool's agent ceiling.
- **FR-010**: Every token MUST expire; no token may be created without an expiry, and no token may last longer than 7 days.
- **FR-011**: A token's full value MUST be shown once, at creation. Afterwards, the token list MUST show only its note, its first 6 characters, its creator, creation and expiry times, its use count and its state.
- **FR-012**: Maintainers and administrators MUST be able to revoke any token of their pool. A revoked token MUST stop new enrollments immediately.
- **FR-013**: Revoking a token MUST NOT disconnect agents already enrolled with it. Maintainers MUST be able to remove those agents with a single action ("Remove agents enrolled with this token").
- **FR-014**: Each pool MUST have one default token, created with the pool, valid for 7 days with enrollments limited only by the pool's ceiling. The default token MUST be rotated automatically one day before it expires, and the previous default token MUST remain valid until its own expiry.

**Bootstrap**

- **FR-015**: The Bootstrap tab MUST show ready-to-paste snippets for cloud-init, a Kubernetes DaemonSet, a systemd unit and a Windows service (PowerShell).
- **FR-016**: Each snippet MUST be pre-filled with the controller URL, the pool name and the pool's current default token, and MUST have a Copy action.
- **FR-017**: Each snippet MUST enroll the machine through the enrollment interface (FR-018) and start the agent with the connection details that enrollment returns.

**Enrollment**

- **FR-018**: Machines MUST be able to enroll by sending a single HTTPS request to the pool's enrollment address, authenticated only by a bearer enrollment token. The request carries an optional requested agent name, host name, operating system, processor architecture, Java version, labels, executor count and free-form facts. No user account, session or browser step is required.
- **FR-019**: Enrollment MUST check, in order: the token belongs to this pool, is not revoked, is not expired and has uses remaining; the pool has fewer agents than its ceiling; the admission hook (if any) allows the machine; the agent name can be used. Only then is the agent created or updated.
- **FR-020**: On success, enrollment MUST return the agent's name, its connection secret, the controller URL, an indication that the WebSocket connection is to be used, and the working directory.
- **FR-021**: The agent name MUST be the requested name if given, otherwise the host name, otherwise a generated name; names MUST be normalised to valid agent names by replacing invalid characters with `-`.
- **FR-022**: When the resolved name matches an existing agent that belongs to a pool, enrollment MUST treat the machine as returning: the existing agent (with its history and statistics) is kept, its labels, executors and pool membership are refreshed from the enrollment, and no duplicate agent is created.
- **FR-023**: When the resolved name matches an existing node that is not a pool agent, enrollment MUST be refused with a name-conflict error and that node MUST NOT be changed.
- **FR-024**: A returning machine MUST receive a connection secret on each enrollment; the previous secret stops working for new connections at that point.
- **FR-025**: An agent enrolled with a token of a different pool MUST move to the new pool on that enrollment. The move MUST be subject to the new pool's ceiling (FR-019), and MUST be recorded in the Activity of both pools.
- **FR-026**: An agent's labels MUST be the pool's labels, plus the labels reported by the machine, plus the operating system and architecture values, plus any labels returned by the admission hook. Labels MUST be refreshed on every enrollment.
- **FR-027**: The agent's executor count MUST be the value requested by the machine if present; otherwise the pool's executors-per-agent value. Executor counts outside the range 1 to 32 MUST be refused.
- **FR-028**: Every enrollment MUST count against the token's use count, and every successful enrollment MUST be recorded in the pool's Activity.
- **FR-029**: Enrollment failures MUST return a structured error with a machine-readable code and a human-readable message, using these outcomes: unauthorised (unknown, wrong-pool, expired or revoked token), forbidden (hook refused), conflict (pool full, token uses exhausted, or name conflict), and service unavailable (hook unreachable when the pool requires it to be reachable).
- **FR-030**: Enrollment requests MUST be processed concurrently. A slow admission hook for one machine MUST NOT delay enrollments of other machines.

**Admission hook**

- **FR-031**: A pool MAY be configured with an admission hook URL (http or https) and an optional shared secret. The shared secret MUST be accepted and stored by Jenkins but MUST NOT be displayed again after saving.
- **FR-032**: When a hook is configured, Jenkins MUST send the enrollment request content together with the pool name and the token's note to the hook before creating or updating the agent. The enrollment token itself MUST NOT be sent to the hook.
- **FR-033**: The hook MUST answer with a decision (allow or refuse), a reason, and optional labels. Any other answer, or no answer within 10 seconds, MUST be treated as hook unreachable.
- **FR-034**: Redirects from the hook MUST be followed.
- **FR-035**: The pool's setting "If the hook is unreachable" MUST choose between refuse (default) and allow.
- **FR-036**: Maintainers MUST be able to press "Test hook" in Settings, which sends a sample enrollment and shows the status code, response headers and response body received, without creating an agent.

**Agents tab, retention and removal**

- **FR-037**: The Agents tab MUST list each agent of the pool with its name, status, labels, executors, enrolled-at time, token note, reported image fact and last build.
- **FR-038**: Maintainers and administrators MUST be able to disconnect or remove any agent of their pool.
- **FR-039**: An offline pool agent MUST be removed once it has been offline for longer than its pool's retention time, unless a maintainer has marked it *Keep*.

**Permissions**

- **FR-040**: Users with overall read access MUST be able to view the Agent Pools list, each pool's Overview, Agents, Bootstrap and Activity tabs, and the pool's data, without being able to change anything.
- **FR-041**: Pool maintainers MUST be able to create and revoke tokens, and edit the pool's labels, executors per agent, remote root directory, retention and admission hook, and to disconnect or remove the pool's agents. Administrators MUST have the same rights on every pool.
- **FR-042**: A user who is not a maintainer of a pool and not an administrator MUST NOT be able to change that pool or its tokens.
- **FR-043**: Pool agents MUST be governed by the existing agent permissions (configure, connect, disconnect, delete) in the same way as any other agent.

**Activity and audit**

- **FR-044**: Each pool MUST keep an Activity log of its most recent 5,000 entries, recording: enrollments (agent name, token note, token creator, source address and reported facts); refusals with their reason; hook calls (status code, latency, and for non-2xx or unparseable answers the first 2 KB of the response body); token creation and revocation; agent removal; and pool moves.
- **FR-045**: The Activity log MUST be visible to users with overall read access (FR-040). Token values MUST NEVER appear in the Activity log.
- **FR-046**: Jenkins MUST record metrics for enrollments per minute, refusals by reason, hook latency, agents per pool, and time from enrollment to first build.

**Command line and data access**

- **FR-047**: The command line MUST provide: listing pools; creating an enrollment token for a pool with optional uses, expiry and note (the value is printed once); revoking a token by its prefix; and removing a pool agent. These MUST follow the same permissions as the UI.
- **FR-048**: Everything shown on the pool pages MUST be readable as structured data for the pool, and the nested-detail option MUST include the agents, tokens, bootstrap and activity information. Token values MUST NOT be included.

**Rollout**

- **FR-049**: The feature MUST be available in the core product without a separate plugin. The Agent Pools page MUST be empty until an administrator creates a pool.
- **FR-050**: An instance-level switch MUST be able to hide the feature entirely (pages, enrollment interface and command-line commands) for instances that do not want it.

### Key Entities

- **Pool**: A named group of build agents owned by one or more teams. Attributes: name, description, labels, executors per agent, remote root directory, agent ceiling, retention time, optional admission hook (URL, shared secret and unreachable behaviour), maintainers. Relationships: has many enrollment tokens and many pool agents.
- **Enrollment token**: A short-lived credential for one pool. Attributes: note, creator, creation time, expiry (1 hour, 24 hours or 7 days, or the default 7-day token), maximum enrollments, enrollments used, state (active, revoked, expired, exhausted). Relationships: belongs to one pool; enrolled agents keep a reference to the token that enrolled them.
- **Pool agent**: An ordinary build agent that belongs to a pool. Attributes: name, status, labels, executors, remote root directory, enrolled-at time, enrolling token, reported facts (for example operating system, architecture, Java version, image name, cloud and instance type), keep flag. Relationships: belongs to at most one pool; has its build history like any other agent.
- **Enrollment request**: A single machine's request to join a pool. Attributes: requested name, host name, operating system, architecture, Java version, labels, executor count, facts, source address, time. Relationships: presents one enrollment token; results in a created, updated, moved or refused agent.
- **Admission hook**: An external decision service a pool consults before admitting a machine. Attributes: URL, optional shared secret, unreachable behaviour. Answers with allow or refuse, a reason and optional labels.
- **Activity entry**: A record in a pool's Activity log. Attributes: time, event type, agent name, token note, actor, source address, outcome or reason, and hook details where relevant.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A machine that boots with a valid enrollment token is online in Jenkins and able to take a matching build within 60 seconds of boot, without any administrator action, in at least 95% of boots.
- **SC-002**: 300 machines enrolling against one pool at the same time all complete their enrollment within 60 seconds, with no enrollment failing because of another machine's request.
- **SC-003**: Enrollment without an admission hook completes within 500 milliseconds for 95% of requests.
- **SC-004**: Enrollments beyond a pool's agent ceiling or a token's use limit are refused in 100% of tested cases, including when requests arrive at the same moment.
- **SC-005**: After a token is revoked, 0 new enrollments succeed with it.
- **SC-006**: A rebuilt machine with the same name appears as the same agent with its previous history in 100% of tested cases, and no duplicate agent is created.
- **SC-007**: A pool maintainer who is not an administrator can complete the full day-to-day cycle (create a token, copy a bootstrap snippet, revoke a token, edit labels, remove an agent) without any administrator involvement.
- **SC-008**: Every successful enrollment can be traced in the pool's Activity to the token note and creator and to the source address, and no token value appears in any Activity entry or data response.
- **SC-009**: Teams that currently use scripts with an administrator account or a registration plugin can replace those scripts with enrollment tokens, and the median time from a new machine to its first build falls below 2 minutes within six months of the feature's release.
- **SC-010**: Requests for "please add my agent" tickets to central administrators fall by at least half within six months of the feature's stable release.

## Assumptions

Decisions made without further input, where the PRD was silent, ambiguous or in tension with itself:

- **Non-expiring tokens rejected (PRD conflict).** PRD FR-21 says `--ttl 0` creates a token that never expires, but goal G4 and FR-10 of this spec require every token to expire within 7 days. This spec keeps G4. Autoscaling groups are served by the default token (FR-014, rotated automatically) or by a 7-day maintainer token. If the maintainers want non-expiring tokens, that is a deliberate exception to G4 and needs its own decision.
- **Enrollment endpoint is part of the user-facing contract.** The request fields, the response fields and the bearer-token authentication are described here because machines and bootstrap snippets depend on them directly. Internal storage, class and protocol details are left to the plan.
- **Connection uses the existing inbound WebSocket agent connection.** Agents connect exactly as a manually created inbound agent does, with the same connection secret model and the same agent-to-controller access rules. Remoting protocol changes are out of scope.
- **Host name collisions with hand-made nodes are refused (FR-023).** The PRD did not say what happens; refusing protects existing nodes from being taken over.
- **Last enrollment wins for a name.** When a returning machine enrolls, its new connection secret replaces the old one, and any open connection under that name is replaced. This is what lets a rebuilt VM rejoin without an administrator.
- **Ceiling counts all agents of the pool, online or offline**, until they are removed by retention or by a maintainer. A returning agent already in the pool does not need extra capacity; an agent moving in from another pool does (FR-025).
- **Token use counting is strict under concurrency.** A single-use token succeeds for exactly one enrollment even under simultaneous requests. The exact mechanism is left to the plan; the spec requires only the outcome.
- **Default executors range** is 1 to 32 per agent (FR-027). The PRD did not specify a range.
- **Default working directory** is `/home/jenkins/agent` on Linux (as in the PRD). For Windows it is `C:\jenkins\agent`. For macOS, which the PRD does not mention, the same Linux path is used.
- **Activity visibility**: because the Activity log records source addresses and reported facts, it is visible to users with overall read access, as the PRD's Overview/Activity permissions imply. Maintainers who want it restricted should raise this before the design-partner beta.
- **Retention "Keep" flag** is a per-agent setting that only maintainers and administrators can change.
- **Hook redirects** are followed up to the usual limit used by the instance's HTTP client; the 10-second timeout applies to the whole call including redirects.
- **Activity log** keeps the newest 5,000 entries per pool and drops the oldest.
- **Pool visibility** follows the PRD: pools are instance-wide in v1 and are not scoped to folders.
- **Open questions in the PRD are resolved as follows for v1:**
  - Cost estimates on the Overview tab: not included (PRD leaned no).
  - Per-pool maintenance mode that stops enrollments without revoking tokens: not included in v1; revoking tokens or lowering the ceiling achieves most of the same effect. Revisit after the design-partner beta.
  - Ansible bootstrap snippet: not included in v1; the four listed snippets are delivered.
  - Label autocomplete on the job configuration page: not included in v1 (PRD marked it nice-to-have for a later release).
- **Out of scope for v1:** folder-scoped pools, cloud-instance identity as an alternative to tokens, pool-level build quotas, cloud-provider agent provisioning (EC2, Kubernetes, Azure), autoscaling decisions, and the Swarm plugin migration tooling beyond the field mapping in the PRD (Swarm `-labels` to `labels`, `-name` to `name`, `-executors` to `executors`).
- **Remote agent launcher command** (`agent.jar -enroll`) is a separate workstream in another repository. Until it exists, bootstrap snippets use a `curl` call to the enrollment interface followed by starting the agent with the returned connection details.
- **Dependencies:** no new plugin dependencies; the feature ships in core.
