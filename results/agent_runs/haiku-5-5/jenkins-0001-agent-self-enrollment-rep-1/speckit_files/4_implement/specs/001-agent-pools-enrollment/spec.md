# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: `001-agent-pools-enrollment` (directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Agent Pools & Self-Enrollment: let teams own a pool of build agents and let machines join that pool on their own with an enrollment token, so a new VM, container or laptop is building jobs a minute after it boots, without a Jenkins administrator creating a node by hand." (Source: PRD v1.2, Approved for build)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A machine joins a pool on its own at boot (Priority: P1)

A machine (a cloud VM from an autoscaling group, a container, a bare-metal host) starts up with an enrollment token baked into its launch configuration. It contacts Jenkins once, receives what it needs to connect, and comes online as a build agent. No Jenkins administrator creates a node or copies a secret by hand.

**Why this priority**: This is the core value of the feature. Without self-enrollment, none of the other stories matter. It replaces the manual node-creation step and the admin-token boot scripts that teams use today.

**Independent Test**: Create a pool with a label set and a default token, then have a machine with no existing Jenkins node call the enrollment endpoint with that token and connect. The machine appears in the node list as an online agent, and a job restricted to one of the pool's labels runs on it.

**Acceptance Scenarios**:

1. **Given** a pool with a valid, unexpired token and free capacity, **When** a new machine enrolls with that token and connects, **Then** it appears as an online agent in the pool within 60 seconds of starting and accepts a matching build.
2. **Given** a machine presents a token that is unknown, expired or revoked, **When** it tries to enroll, **Then** enrollment is refused with an "unauthorized" error and no agent is created.
3. **Given** a machine enrolls without a requested name or hostname, **When** enrollment succeeds, **Then** the agent gets a generated name made of the pool name and a random suffix, and the response includes everything the machine needs to connect.
4. **Given** a machine calls the enrollment endpoint with no Jenkins user account, session or browser-style credentials other than the token, **When** the token is valid, **Then** enrollment succeeds.

---

### User Story 2 - Team ownership without administrator rights (Priority: P1)

A Jenkins administrator creates a pool, sets its agent ceiling, and names the team's maintainers. From then on, the maintainers manage the pool on their own: they create and revoke enrollment tokens, edit labels, executors, retention and the admission hook, and remove agents. They do not need the administrator permission.

**Why this priority**: Team ownership is the second stated goal. It removes the central "please add my agent" ticket queue, which currently takes a median of 2.5 days.

**Independent Test**: As an administrator, create a pool and name a non-administrator user as its maintainer. Log in as that user and create a token, change the pool's labels, and revoke the token. Confirm the user cannot change the agent ceiling or the maintainer list.

**Acceptance Scenarios**:

1. **Given** a non-administrator who is a maintainer of a pool, **When** they create an enrollment token, **Then** the token is created and shown once in full.
2. **Given** a non-administrator who is a maintainer of a pool, **When** they try to change the pool's agent ceiling or its maintainer list, **Then** the change is refused.
3. **Given** a user who is not a maintainer and does not hold administrator rights, **When** they try to create a token or remove a pool agent, **Then** the action is refused.
4. **Given** a maintainer revokes a token, **When** a machine then tries to enroll with it, **Then** enrollment is refused immediately.

---

### User Story 3 - Pool agents behave like any other agent and match existing label expressions (Priority: P1)

Enrolled agents appear under the normal node list, run Freestyle and Pipeline builds, and are matched by the same label expressions jobs already use (for example `linux && docker`, `gpu`, `windows && msvc2022`). Labels come from three places: the pool, the machine's own report of what it has (for example `cuda12`), and the admission hook. Labels are refreshed on every enrollment, so a new image version updates the agents' labels without anyone editing Jenkins.

**Why this priority**: Jobs already route by label. If pool agents do not fit that model, teams will not adopt the feature. Image-driven labels remove the "edit a label every time we bump the toolchain" chore.

**Independent Test**: Enroll a machine that reports `cuda12` and `docker` alongside a pool with label `linux`. Confirm a job restricted to `linux && cuda12` runs on it. Re-enroll the same machine reporting `cuda12` removed and `cuda13` added, and confirm the job restricted to `cuda12` no longer matches it and a `cuda13` job does.

**Acceptance Scenarios**:

1. **Given** a pool labelled `linux`, **When** a machine enrolls reporting `docker` and `cuda12`, **Then** the agent carries `linux`, `docker`, `cuda12`, plus its operating system and architecture as labels.
2. **Given** an enrolled agent, **When** a job's label expression is `docker && cuda12`, **Then** the agent is eligible for the job.
3. **Given** a pool agent, **When** a job has no label expression, **Then** the agent never takes that job.
4. **Given** an agent enrolled with labels `cuda12`, **When** the same machine re-enrolls reporting `cuda13`, **Then** the agent's labels are updated to reflect the new report and `cuda12` is no longer on it.
5. **Given** an enrollment request asks for two executors and the pool default is one, **When** enrollment succeeds, **Then** the agent has two executors.

---

### User Story 4 - A returning machine keeps its identity and history (Priority: P2)

When a VM is rebuilt from a fresh disk with the same hostname, it rejoins as the same agent. Its build history, workspace paths and statistics are kept, and no duplicate agent is created. A machine that moves from one pool to another (for example promoted from staging to production by changing its token in the image) moves to the new pool and the move is recorded in both pools' activity logs.

**Why this priority**: Without this, every rebuilt VM leaves a dead agent behind and creates a numbered duplicate, which clutters the node list and breaks history. It matters for long-lived fleets but the core flow works without it.

**Independent Test**: Enroll a machine named `build-17`, run a build on it, then enroll a second machine using the same name. Confirm there is still one `build-17` agent with its history, and that it now carries the new machine's labels.

**Acceptance Scenarios**:

1. **Given** an existing pool agent named `build-17`, **When** a machine with hostname `build-17` enrolls with a valid token for the same pool, **Then** the existing agent is kept, its labels, executors and pool membership are refreshed, and no second agent is created.
2. **Given** an agent that belongs to pool A, **When** a machine enrolls with a valid token for pool B using the same agent name, **Then** the agent moves to pool B and both pools' activity logs record the move.
3. **Given** a name that belongs to a node that is not a pool agent (for example a hand-made signing Mac), **When** a machine enrolls with that name, **Then** enrollment is refused and the existing node is not changed or disclosed.
4. **Given** an agent that is currently connected, **When** another machine enrolls with the same name, **Then** enrollment is refused with a conflict error until the first agent goes offline.

---

### User Story 5 - Admission check before a machine joins (Priority: P2)

A maintainer points a pool at their own service (asset inventory, CMDB, approval bot). Before a machine joins, Jenkins asks that service whether to allow it. The service can refuse the machine with a reason, and can add labels such as the rack or location. The maintainer can test the hook from the Settings tab without enrolling a real machine.

**Why this priority**: Regulated organisations (for example Brightline Insurance) need enrollment traceable to a known host. It is important for those users but not needed for the basic flow.

**Independent Test**: Configure a pool with a hook URL and a shared secret pointing at a test service that allows only host `allowed-01` and returns `rack-b4`. Enroll `allowed-01` (accepted, with `rack-b4` label) and `other-02` (refused with the service's reason). Confirm the Test hook button shows the status code, headers and body received.

**Acceptance Scenarios**:

1. **Given** a pool with a hook that answers "allow" with labels, **When** a machine enrolls, **Then** it joins and carries the labels the hook returned.
2. **Given** a pool with a hook that answers "deny" with a reason, **When** a machine enrolls, **Then** enrollment is refused with the reason in the response and the refusal is recorded in the activity log.
3. **Given** a pool whose hook does not respond within 10 seconds and whose setting is "refuse when unreachable", **When** a machine enrolls, **Then** enrollment is refused with a "service unavailable" error.
4. **Given** the same pool with the setting "allow when unreachable", **When** a machine enrolls, **Then** enrollment succeeds without hook labels.
5. **Given** a maintainer clicks Test hook, **When** the hook responds, **Then** the status code, response headers and response body are displayed, and no agent is created.

---

### User Story 6 - Ready-to-paste bootstrap snippets (Priority: P2)

The Bootstrap tab of a pool shows copy-ready snippets for cloud-init, a Kubernetes DaemonSet, a systemd unit and a Windows service (PowerShell). Each snippet already contains the Jenkins URL, the pool name and the pool's current default token, so a maintainer can paste it into a launch template with no extra steps.

**Why this priority**: It turns the feature into something a maintainer can use in minutes. It is a convenience layer on top of the enrollment endpoint, so it can ship after US1.

**Independent Test**: Open the Bootstrap tab of a pool, copy the cloud-init snippet, and run it on a clean machine. Confirm the machine enrolls and connects without any other edits.

**Acceptance Scenarios**:

1. **Given** a pool with a default token, **When** a maintainer opens the Bootstrap tab, **Then** each snippet contains the correct controller URL, pool name and current default token.
2. **Given** a maintainer clicks Copy on a snippet, **When** they paste it elsewhere, **Then** the full snippet text is on the clipboard.
3. **Given** the default token was rotated one day before its expiry, **When** the maintainer opens the Bootstrap tab, **Then** the snippets show the new default token, and the old one still works until its own expiry.

---

### User Story 7 - Developers see what a pool offers (Priority: P3)

Any user with read access to Jenkins can open the Agent Pools page and see each pool's labels, how many agents are online against the ceiling, and how busy the executors have been over the last 24 hours. This lets them write correct label expressions.

**Why this priority**: It is a read-only convenience that helps developers self-serve. It does not change how builds run.

**Independent Test**: Create a pool with labels `linux docker node20` and a ceiling of 30 with 12 agents online. Log in as a user with read-only access and confirm the page shows those labels and the 12/30 count.

**Acceptance Scenarios**:

1. **Given** a user with read access, **When** they open the Agent Pools page, **Then** they see every pool with its labels and its online-to-ceiling count.
2. **Given** a user with read access, **When** they open a pool's Overview, Agents, Bootstrap or Activity tab, **Then** they can view it but cannot change anything.
3. **Given** a user without read access to Jenkins, **When** they request a pool page or its data, **Then** access is refused.

---

### User Story 8 - Automation and scripts can manage pools (Priority: P3)

Terraform, dashboards and maintainers' scripts can read pool data and perform the common token and agent actions through the command line and the pool's data interface, using the same permissions as the UI.

**Why this priority**: Teams already script against the remote API. A supported, permission-scoped path replaces the admin-token scripts, but the UI covers the core needs.

**Independent Test**: From a shell, create a single-use token for a pool, read the pool's data with depth 1, revoke the token, and confirm each action is reflected in the UI and the activity log.

**Acceptance Scenarios**:

1. **Given** a maintainer's credentials, **When** they run the create-token command with a pool name, a use count and a time-to-live, **Then** the full token value is printed once and the token appears in the Tokens tab.
2. **Given** a non-maintainer's credentials, **When** they run a token command for a pool they do not maintain, **Then** the command is refused.
3. **Given** a request for a pool's data with depth 1, **Then** the response includes agents, tokens, bootstrap information and activity.

---

### Edge Cases

- **Scale-out of 300 machines at once**: Enrollments are handled concurrently. One slow machine or slow hook does not delay other enrollments, and the pool's ceiling and each token's use limit are never exceeded, even under concurrent requests.
- **Default token reused on every reboot**: A machine that re-enrolls with the same token it already holds does not consume an additional use of that token. Only a machine joining for the first time, or moving in from another pool, consumes a use.
- **Single-use token used again by the same machine after a reboot**: The machine is recognised as already enrolled with that token and is allowed to reconnect. A different machine presenting the same single-use token is refused with a "used up" conflict.
- **Pool at ceiling with a returning machine**: A returning machine whose agent already exists does not add an agent, so it is accepted even when the pool is full. A new machine with a new name is refused with a "pool full" conflict.
- **Token expires during a long boot**: Enrollment is refused with "unauthorized"; the machine must be booted again or receive a new token.
- **Name normalisation collision**: Two hostnames that normalise to the same agent name (for example differing only by unsupported characters) are treated as the same agent.
- **No name and no hostname**: Each enrollment creates a new agent with a generated name, since there is no stable identity to return to.
- **Invalid label in the request**: Labels that are not valid node labels (for example containing spaces or Jenkins label operators) are rejected for that enrollment with a clear message; other valid values are not partially applied.
- **Hook redirects to a different host**: The redirect is followed, but the shared secret header is not sent to any host other than the one configured for the hook.
- **Hook returns an unparseable answer or a non-2xx status**: Enrollment is refused (or allowed, per the pool's unreachable setting) and the first 2 KB of the response body are recorded in the activity log.
- **Pool deleted while agents are building**: Running builds on its agents are stopped, the agents are disconnected and removed, and all tokens are revoked.
- **Agent is offline longer than the retention time**: It is removed, unless a maintainer has marked it *Keep*.
- **Feature disabled by the instance operator**: The pool pages, the pool data and the enrollment endpoint are unavailable, and no pool agents are created.
- **Ingress or reverse proxy**: Enrollment and the snippets use the controller's configured root URL, so they work behind TLS termination.

## Requirements *(mandatory)*

### Functional Requirements

**Pools**

- **FR-001**: Administrators MUST be able to create, edit and delete pools from a new "Agent Pools" page under the Manage Jenkins area.
- **FR-002**: Each pool MUST have: a URL-safe name, a description, a space-separated list of labels, executors per agent (default 1), a remote working directory (default depends on the agent's operating system), an agent ceiling, a retention time in minutes for offline agents (default 10), an optional admission hook URL, and a list of maintainers (users and groups).
- **FR-003**: Only administrators MUST be able to set a pool's agent ceiling and its maintainer list.
- **FR-004**: Pool agents MUST be restricted to jobs whose label expression matches them; they MUST NOT take jobs without a label expression.
- **FR-005**: Each pool MUST have a page with tabs Overview, Agents, Tokens, Bootstrap, Activity and Settings, reachable from the Nodes page and the dashboard side panel. Overview MUST show labels, online count against ceiling, and executor utilisation over the last 24 hours.
- **FR-006**: Deleting a pool MUST disconnect and remove all its agents and revoke all its tokens.

**Enrollment tokens**

- **FR-007**: Pool maintainers and administrators MUST be able to create enrollment tokens with a note, an expiry of 1 hour, 24 hours or 7 days (default 24 hours), and a maximum number of enrollments from 1 up to the pool's agent ceiling.
- **FR-008**: A token's full value MUST be shown exactly once, at creation. Afterwards the token list MUST show its note, its first 6 characters, its creator, creation and expiry times, its use count, and a Revoke action.
- **FR-009**: Every token MUST expire. Tokens that never expire are NOT supported. *(Resolves PRD conflict: FR-21 `--ttl 0` vs goal G4; see Assumptions.)*
- **FR-010**: Each pool MUST have one default token, created with the pool, valid for 7 days, and automatically replaced one day before it expires. The previous default token MUST remain valid until its own expiry.
- **FR-011**: Revoking a token MUST stop new enrollments with it immediately. Agents already enrolled with it MUST stay connected until a maintainer removes them.
- **FR-012**: Maintainers MUST be able to remove all agents enrolled with a given token in one action.
- **FR-013**: Token values MUST NOT be recoverable after creation; the system MUST store only what is needed to verify them.

**Bootstrap**

- **FR-014**: The Bootstrap tab MUST show copy-ready snippets for cloud-init, a Kubernetes DaemonSet, a systemd unit and a Windows service (PowerShell). Each snippet MUST be pre-filled with the Jenkins root URL, the pool name and the pool's current default token. Each snippet MUST have a Copy action.
- **FR-015**: Each snippet MUST enroll the machine through the enrollment endpoint (FR-016) and start the standard agent with the values returned.

**Enrollment**

- **FR-016**: The system MUST provide an enrollment endpoint for each pool. It MUST accept a token presented as a bearer credential and a JSON request body containing: an optional requested name, a hostname, operating system, architecture, Java version, a list of labels, an executor count, and a free-form set of facts.
- **FR-017**: Enrollment MUST NOT require a Jenkins user account, a web session, or a web-form anti-forgery token. A short shell script MUST be able to enroll a machine.
- **FR-018**: Enrollment MUST refuse a token that belongs to a different pool, is revoked, is expired, or has reached its maximum number of enrollments.
- **FR-019**: Enrollment MUST refuse when the pool already has as many agents as its ceiling, except for a returning machine whose agent already exists (FR-023), which does not add an agent.
- **FR-020**: Enrollment MUST NOT count a re-enrollment by a machine that already holds that token as an additional use of the token. *(Assumption A-6.)*
- **FR-021**: The agent name MUST be the requested name if present, otherwise the hostname, otherwise a generated name made of the pool name and a random 8-character hexadecimal suffix. Names MUST be normalised to valid node names, with invalid characters replaced by a dash.
- **FR-022**: On success, enrollment MUST return the agent name, its connection secret, the Jenkins URL, an indication that the WebSocket transport is used, and the working directory. The response MUST be returned only to the machine that presented a valid token.
- **FR-023**: A machine that is already known as an agent of the pool MUST be treated as returning: the existing agent is kept with its build history, workspace paths and statistics; its labels, executors and pool membership are refreshed from this enrollment; and the connection details are returned. No duplicate agent is created.
- **FR-024**: Enrollment MUST NOT adopt a name that belongs to a node which is not a pool agent. It MUST be refused with a conflict error, and the existing node MUST NOT be modified or have its secret disclosed. *(Security decision; see Assumption A-4.)*
- **FR-025**: Enrollment MUST refuse with a conflict error when an agent with the resolved name is currently connected to a different machine. *(Assumption A-5.)*
- **FR-026**: A machine presenting a valid token for a different pool than the one its agent belongs to MUST move to the new pool; the move MUST appear in the activity log of both pools.
- **FR-027**: An enrolled agent's labels MUST be the union of the pool's labels, the labels the machine reports, the labels the admission hook returns, and the operating system and architecture as labels. Labels MUST be refreshed on every successful enrollment.
- **FR-028**: Labels MUST be validated against node-label rules. Invalid labels MUST cause the enrollment to be refused with a clear message; they MUST NOT be partially applied.
- **FR-029**: The executor count MUST be the request's value if present, otherwise the pool's executors per agent.
- **FR-030**: Enrollment errors MUST be returned as a structured response with a machine-readable error code and a human-readable message. The codes MUST map as follows: unauthorized (unknown, expired, revoked or wrong-pool token), forbidden (admission hook refused), conflict (pool full, token used up, name in use or owned by a non-pool node), and service unavailable (hook unreachable when the pool requires it).
- **FR-031**: Concurrent enrollments MUST be processed independently. A slow admission hook or a slow machine MUST NOT delay other enrollments for the same pool. The pool ceiling and each token's use limit MUST NOT be exceeded under concurrent enrollment.

**Admission hook**

- **FR-032**: A pool MAY be configured with an admission hook URL (HTTP or HTTPS) and an optional shared secret. The secret MUST be sent with the hook call and MUST NOT be shown again after being saved.
- **FR-033**: Before admitting a machine, the system MUST send the enrollment request body, plus the pool name and the token's note, to the hook. It MUST NOT send the enrollment token or the agent connection secret to the hook.
- **FR-034**: The hook is expected to answer with an allow/deny decision, an optional reason, and an optional list of labels. Deny MUST refuse enrollment with the reason. Allow MUST admit the machine and apply its labels.
- **FR-035**: The hook call MUST time out after 10 seconds. Redirects MUST be followed, but the shared secret MUST NOT be sent to any host other than the configured hook host.
- **FR-036**: Each pool MUST have a setting that chooses, when the hook is unreachable or answers with an error or an unreadable response, between refusing enrollment (default) and allowing it.
- **FR-037**: The Settings tab MUST provide a Test hook action that sends a sample enrollment and displays the status code, response headers and response body. It MUST NOT create an agent or consume a token use.
- **FR-038**: Outbound hook calls MUST honour the instance's configured proxy settings.

**Agents tab, retention and removal**

- **FR-039**: The Agents tab MUST list each pool agent with: name, status, labels, executors, enrollment time, token note, image or facts reported, and last build. Maintainers MUST be able to disconnect or remove any agent of their pool.
- **FR-040**: Pool agents MUST be removed automatically after being offline for longer than the pool's retention time, unless a maintainer has marked them *Keep*.
- **FR-041**: Pool configuration changes MUST take effect without restarting Jenkins.

**Command line and data interface**

- **FR-042**: The command line MUST provide: list pools; create an enrollment token for a pool with optional use count, time-to-live (1h, 24h or 7d only) and note, printing the token value once; revoke a token by its prefix; and remove a pool agent.
- **FR-043**: Every pool page's data MUST be readable through a machine-readable interface in JSON and XML. A depth parameter MUST include the Agents, Tokens, Bootstrap and Activity data when requested.
- **FR-044**: Command-line and data-interface access MUST follow the permissions in the Permissions section below.

**Activity and metrics**

- **FR-045**: Each pool MUST keep an activity log of its last 5,000 entries. It MUST record: enrollments (agent, token note, token creator, source address, reported facts); refusals with their reason; hook calls with status code and latency, and for non-2xx or unparseable answers the first 2 KB of the response body; token creation and revocation; agent removal; and pool moves.
- **FR-046**: The activity log and any API response MUST NOT contain token values or connection secrets.
- **FR-047**: The system MUST expose metrics for: enrollments per minute, refusals by reason, hook latency, agents per pool, and time from enrollment to first build.

**Permissions**

- **FR-048**: Viewing the Agent Pools list and pool pages (Overview, Agents, Bootstrap, Activity) and their data MUST require read access to Jenkins.
- **FR-049**: Creating or deleting a pool, setting its agent ceiling and setting its maintainers MUST require administrator rights.
- **FR-050**: Creating and revoking tokens, viewing the Tokens tab, editing labels, executors, remote directory, retention and admission hook, and disconnecting or removing agents MUST be allowed to administrators and to the pool's maintainers.
- **FR-051**: Enrollment MUST be allowed to any caller presenting a valid token for the pool; no other permission is needed.
- **FR-052**: Enrolled agents MUST be subject to the existing agent permissions (configure, connect, disconnect, delete) like any other agent.

**Rollout**

- **FR-053**: The feature MUST ship in core and be active by default. The Agent Pools page MUST be empty until an administrator creates a pool.
- **FR-054**: An instance operator MUST be able to disable the feature entirely with a system property (`jenkins.agentpools.enabled=false`). When disabled, the pool pages, the pool data interface, the command-line commands and the enrollment endpoint MUST be unavailable, and no pool agents are created.
- **FR-055**: Enrollment and the Bootstrap snippets MUST work behind reverse proxies and TLS-terminating ingress, using the Jenkins root URL as configured by the administrator.

### Key Entities

- **Pool**: A named group of build agents owned by a set of maintainers. Has labels, an executor default, a remote working directory, an agent ceiling, a retention time, an optional admission hook, and a default token.
- **Enrollment Token**: A short-lived credential belonging to one pool. Has a note, a creator, an expiry, a maximum number of uses, a current use count, and a revoked state. Its value is shown only once.
- **Pool Agent**: A build agent that belongs to a pool. Has a name, labels, executors, its enrollment token, enrollment time, reported facts, and a keep flag. It is an ordinary agent in every other respect.
- **Admission Hook**: An external service a pool consults before admitting a machine. Its answer can allow or deny, give a reason, and add labels.
- **Activity Entry**: One record in a pool's activity log, with a time, an event type, the actors involved and the event details, excluding secrets.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A machine holding a valid token is online and accepting a matching build within 60 seconds of starting, with no administrator action.
- **SC-002**: Median time from a machine's first boot to its first build, for design-partner teams, is under 2 minutes by May 2027.
- **SC-003**: 300 machines enrolling at the same time into one pool all complete enrollment within 60 seconds.
- **SC-004**: Enrollment without an admission hook completes in under 500 milliseconds for 95% of requests.
- **SC-005**: A pool's maintainer can create a token, change a pool label and revoke the token without any administrator involvement, in a single session with no administrator permission granted.
- **SC-006**: A rebuilt machine with the same hostname returns as the same agent in 100% of test cases, with its previous build history still attached and no duplicate agent created.
- **SC-007**: No enrollment ever results in a second agent with the same name, the pool exceeding its ceiling, or a token being used beyond its maximum, across concurrent-enrollment tests.
- **SC-008**: In security tests, no enrollment request can obtain the connection secret of a non-pool node, and no token value or connection secret appears in any activity log entry or API response.
- **SC-009**: Agents of a pool are matched by existing job label expressions in 100% of test cases, with no change to job configuration.
- **SC-010**: `agents/provisioning` support tickets fall by 50% within six months of the long-term support release.

## Assumptions

The following decisions were made without further input. Where the PRD had an open question or an internal conflict, the decision is recorded here.

- **A-1 Open question 1 (cost estimates)**: Not included in v1. Overview shows labels, counts and utilisation only, even when a `cloud` fact is present.
- **A-2 Open question 2 (maintenance mode)**: Not included in v1. Revoking tokens and the ceiling are the only ways to stop enrollment.
- **A-3 Open questions 3 and 4 (Ansible snippet, label autocomplete in job configuration)**: Not included in v1. Snippets are cloud-init, DaemonSet, systemd and Windows service only.
- **A-4 Name adoption security**: The PRD's "returning machine" rule (FR-14) would let any token holder take over an existing hand-made node with the same name and obtain its connection secret, including scarce hardware such as signing Macs. This spec refuses that case (FR-024). Only nodes that are already pool agents can be returned to or moved.
- **A-5 Name in use while connected**: If the matching agent is currently connected to another machine, enrollment is refused with a conflict until it goes offline. This prevents two machines from fighting over one identity.
- **A-6 Token uses and re-enrollment**: Each first-time enrollment or cross-pool move consumes one use. A machine re-enrolling with the token it already holds does not consume another use. Without this, a default token with uses capped at the ceiling would run out after a few reboots of the same fleet.
- **A-7 Single-use tokens and reboots**: A single-use token is consumed by the first enrollment. The same machine may still reconnect with it; a different machine is refused.
- **A-8 Non-expiring tokens**: PRD FR-21 offers `--ttl 0` for tokens that never expire, which conflicts with goal G4 (every token expires, at most 7 days). This spec drops `--ttl 0`. Long-lived autoscaling groups use the default token, which rotates, or a token of up to 7 days that is refreshed in the launch template.
- **A-9 Default token maintenance**: Rotation is automatic one day before the default token expires. The previous default token stays valid until its own expiry. Rotation does not revoke anything.
- **A-10 Hook data minimisation**: The hook receives the enrollment body, the pool name and the token note. It never receives the token value or the connection secret. The shared secret is sent only to the configured hook host.
- **A-11 Hook redirects**: Redirects are followed, but the shared secret header is withheld from any host other than the configured one.
- **A-12 Hook failure default**: The default for an unreachable hook is refuse, as the PRD specifies.
- **A-13 Remoting changes**: The `agent.jar -enroll` command lives in another repository and is out of scope. Snippets use the standard agent command with the values returned by enrollment. The existing inbound WebSocket transport and remoting protocol are unchanged.
- **A-14 Folder-scoped pools, cloud-instance identity and pool-level build quotas**: Out of scope (PRD §13).
- **A-15 Autoscaling decisions**: Jenkins does not request machines; it only accepts machines that enroll.
- **A-16 Cloud plugins**: Pools do not replace cloud-provider agent plugins, and pool agents are not launched by Jenkins.
- **A-17 Swarm migration**: Users migrate by mapping Swarm's labels, name and executor options to the enrollment request. Migration documentation is out of scope for this specification and belongs to the documentation workstream.
- **A-18 Default remote directory**: The default is `/home/jenkins/agent` on Linux and `C:\jenkins\agent` on Windows, as in the PRD.
- **A-19 Activity retention**: The activity log is capped at the last 5,000 entries per pool.
- **A-20 Existing permission model**: The permissions in the Permissions section use the instance's existing read and administer rights plus the pool maintainer role; no new plugin or external identity provider is required.
- **A-21 Users of the feature**: The primary users are central CI teams (administrators) and team leads or platform engineers (maintainers), at organisations running 20 or more agents, as the usage survey indicated.

## Permissions

| Action | Who |
|---|---|
| View the Agent Pools list, pool pages (Overview, Agents, Bootstrap, Activity) and pool data | Read access to Jenkins |
| Create or delete a pool; set its agent ceiling and maintainers | Administrators |
| Create and revoke tokens; view the Tokens tab; edit labels, executors, remote directory, retention and admission hook; disconnect or remove agents | Pool maintainers and administrators |
| Enroll a machine | Any caller presenting a valid token for the pool |
| Existing per-agent actions (configure, connect, disconnect, delete) on pool agents | Existing agent permissions, unchanged |
