# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: `001-agent-pools-enrollment`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Agent Pools & Self-Enrollment (v1.2): let teams own a pool of build agents and let machines join that pool on their own with a short-lived enrollment token, without a Jenkins administrator creating a node by hand."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A machine joins a pool on its own (Priority: P1)

A VM, container or bare-metal host that has a pool name and an enrollment token contacts the controller once at boot, is accepted, and connects as an ordinary inbound agent that starts taking builds. No administrator touches Jenkins.

**Why this priority**: This is the core value (goals G1, G3, G5). Without it nothing else matters.

**Independent Test**: Create one pool and one token, send an enrollment request from a script, connect with the returned details, and run a job whose label expression matches the pool.

**Acceptance Scenarios**:

1. **Given** a pool with a valid token and free capacity, **When** a machine enrolls with its hostname, OS, architecture, labels and executors, **Then** it receives its agent name, connection secret, controller URL, transport type and work directory, and appears under Nodes as a normal agent that can run Freestyle and Pipeline builds.
2. **Given** an enrolled agent, **When** a job's label expression matches the pool's labels, the machine's reported labels, its OS or its architecture, **Then** the job can run on it; **When** a job has no label expression, **Then** it never runs on it.
3. **Given** a machine that reports no `name` and no `hostname`, **When** it enrolls, **Then** it gets the name `<pool>-<8 random hex>`.
4. **Given** a requested name containing characters that are invalid in agent names, **When** it enrolls, **Then** those characters are replaced with `-`.
5. **Given** an enrollment request without `executors`, **When** it succeeds, **Then** the agent has the pool's executors-per-agent; with `executors`, it has that value (within the pool's cap, see FR-016).
6. **Given** a token that is expired, revoked, unknown or belongs to another pool, **When** a machine enrolls, **Then** it is refused with 401 and a JSON error body.
7. **Given** a token whose maximum uses are reached, or a pool at its agent ceiling, **When** a machine enrolls, **Then** it is refused with 409.

---

### User Story 2 - Administrator creates a pool and hands it to a team (Priority: P1)

An administrator creates a pool, sets its agent ceiling and names its maintainers (users and groups). From then on the team runs the pool without Administer.

**Why this priority**: Pools and ownership are prerequisites for enrollment and for goal G2.

**Independent Test**: As an administrator create a pool with maintainers; sign in as a maintainer who is not an administrator and confirm that day-to-day actions work and administrator-only actions are refused.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they create a pool with name, description, labels, executors per agent, remote root, ceiling, retention, optional hook and maintainers, **Then** the pool appears in Manage Jenkins → Agent Pools and has a default token (User Story 4).
2. **Given** a maintainer without Administer, **When** they edit labels, executors, remote root, retention or hook, or create/revoke tokens, or remove agents, **Then** it succeeds; **When** they try to create or delete a pool, change the ceiling or change maintainers, **Then** it is refused.
3. **Given** a user who is neither maintainer nor administrator, **When** they try any maintainer action, **Then** it is refused.
4. **Given** a pool with agents and tokens, **When** an administrator deletes it, **Then** all its agents are disconnected and removed and all its tokens stop working.
5. **Given** a pool name that is not URL-safe, a duplicate name, or a name that collides with a reserved path, **When** an administrator creates it, **Then** creation is rejected with a clear message.

---

### User Story 3 - Maintainer manages enrollment tokens (Priority: P1)

A maintainer creates tokens (single-use for one machine, or multi-use for an autoscaling group), sees them listed afterwards without the full value, and revokes them.

**Why this priority**: Tokens are the only credential machines use; their lifecycle is the security core (goal G4).

**Independent Test**: Create a single-use token, enroll once successfully, observe the second enrollment refused; revoke a multi-use token and observe new enrollments refused while existing agents stay connected.

**Acceptance Scenarios**:

1. **Given** a maintainer, **When** they create a token with a note, an expiry of 1 h, 24 h (default) or 7 days, and a maximum number of enrollments (up to the pool ceiling), **Then** the full value is shown exactly once.
2. **Given** an existing token, **When** the Tokens tab is viewed, **Then** it shows note, first 6 characters, creator, created and expiry times, uses, and a Revoke action — never the full value.
3. **Given** a revoked token, **When** a machine enrolls with it, **Then** enrollment is refused immediately; **And** agents already enrolled with it stay connected.
4. **Given** a revoked token, **When** a maintainer chooses "Remove agents enrolled with this token", **Then** those agents are disconnected and removed.
5. **Given** a request for an expiry longer than 7 days, a non-expiring token, or a maximum above the pool ceiling, **When** it is submitted (UI or CLI), **Then** it is rejected.

---

### User Story 4 - Bootstrap snippets and default token (Priority: P2)

A maintainer opens the Bootstrap tab, copies a ready-made snippet (cloud-init, Kubernetes DaemonSet, systemd unit, Windows service) into a launch template, and every machine it starts enrolls itself.

**Why this priority**: It turns the endpoint into a zero-step onboarding; important but the endpoint works without it.

**Independent Test**: Copy a snippet unmodified, run it on a fresh machine, and see the agent appear.

**Acceptance Scenarios**:

1. **Given** a pool, **When** a maintainer opens Bootstrap, **Then** each snippet is pre-filled with the controller URL, pool name and current default token, and has a Copy button.
2. **Given** a new pool, **Then** it has exactly one current default token with 7-day expiry and no use limit other than the ceiling.
3. **Given** a default token one day from expiry, **Then** a new default token is created automatically, Bootstrap shows the new one, and the previous one stays valid until its own expiry.
4. **Given** a user who is not a maintainer or administrator, **When** they view the pool, **Then** no token value (default or otherwise) is visible to them in the page or the API (see Assumptions on the permission conflict).

---

### User Story 5 - Returning machines, rebuilds and moves between pools (Priority: P2)

A rebuilt VM with the same name rejoins as the same agent with its history. A host can be promoted from one pool to another by changing its token.

**Why this priority**: Prevents dead duplicate nodes and supports staging→production promotion.

**Independent Test**: Enroll a machine, enroll again with the same name and different labels, confirm one node with refreshed labels; enroll with a token of another pool and confirm the move.

**Acceptance Scenarios**:

1. **Given** an existing pool agent, **When** a machine enrolls again resolving to the same name, **Then** the same node is kept (history, workspace, statistics), its labels, executors and pool membership are refreshed, its connection details are returned, and no duplicate is created.
2. **Given** a machine enrolling with a token of a different pool than its current one, **When** the destination pool accepts moves from the source pool, **Then** the agent moves, and the move appears in both pools' Activity.
3. **Given** a machine whose resolved name matches a node that is not a pool agent (including the built-in node and manually created agents such as `mac-sign-01`), **When** it enrolls, **Then** it is refused with 409 and the node is untouched.
4. **Given** a destination pool that has not been configured to accept moves from the source pool, **When** a machine tries to move, **Then** it is refused with 409.

---

### User Story 6 - Labels from the image, with protection for scarce labels (Priority: P2)

Capabilities baked into an image become labels automatically on every enrollment. Scarce labels cannot be claimed by self-reporting.

**Why this priority**: Labels are how jobs are routed (stories 4 and 6); unprotected self-reported labels would let any token holder attract sensitive jobs.

**Independent Test**: Enroll a machine reporting `cuda12`, run a `cuda12` job on it; then enroll one reporting a reserved label and confirm it is not granted.

**Acceptance Scenarios**:

1. **Given** a machine reporting labels `docker cuda12`, **When** it enrolls, **Then** its labels are pool labels + reported labels + hook-returned labels + OS + architecture.
2. **Given** a new image reports `cuda12.4`, **When** the machine re-enrolls, **Then** its labels are recomputed from scratch (stale reported labels disappear).
3. **Given** an administrator has marked a label (e.g. `release-signing`) as reserved, **When** a machine reports it, or a hook returns it, **Then** it is not applied and the omission is recorded in Activity; **And** a maintainer cannot add a reserved label to a pool's labels unless an administrator has allowed that pool to use it.
4. **Given** a reported label containing whitespace, expression operators or other characters invalid in labels, **When** a machine enrolls, **Then** that label is ignored (not applied) and recorded.

---

### User Story 7 - Admission hook (Priority: P3)

A maintainer points a pool at a team-run HTTP service (CMDB, approval bot) that can allow or refuse each enrollment and add labels.

**Why this priority**: Required by regulated partners but optional per pool.

**Independent Test**: Configure a hook that refuses; enroll; see 403 with the hook's reason. Make it unreachable; see 503 or allowed per setting.

**Acceptance Scenarios**:

1. **Given** a hook answering `allow: true` with labels, **When** a machine enrolls, **Then** it is admitted and gets those labels.
2. **Given** a hook answering `allow: false` with a reason, **Then** enrollment is refused with 403 and that reason, and the token's use is not consumed.
3. **Given** a hook that times out (10 s), errors, or returns an unparseable answer and the pool is set to *refuse* (default), **Then** enrollment is refused with 503; with *allow*, the machine is admitted without hook labels.
4. **Given** the hook URL or a redirect target points at a loopback, link-local, cloud-metadata or other non-routable internal address, **When** the hook is called or tested, **Then** the call is blocked unless an administrator has explicitly allowed that destination.
5. **Given** the maintainer clicks **Test hook**, **Then** a sample enrollment is sent and the status code, headers and body (truncated) are shown, with the shared secret never displayed.
6. **Given** a shared secret is configured, **Then** it is sent only to the configured host (not to a different host reached via redirect) and is never shown in pages, API output or Activity after saving.

---

### User Story 8 - Developers see what pools offer (Priority: P3)

A developer with Overall/Read opens Agent Pools to see each pool's labels, online/ceiling counts and recent utilization.

**Why this priority**: Read-only discovery; valuable but not blocking.

**Independent Test**: As a read-only user, open the list and a pool Overview.

**Acceptance Scenarios**:

1. **Given** a read-only user, **When** they open Agent Pools, **Then** they see each pool with labels and online/ceiling counts, and in Overview the executor utilization for the last 24 h.
2. **Given** a read-only user, **Then** Overview, Agents, Bootstrap (without token values) and Activity (without sensitive detail) are viewable, and Tokens and Settings are not.
3. **Given** `jenkins.agentpools.enabled=false`, **Then** the page, links, CLI commands, API and enrollment endpoint are all absent (enrollment returns not-found) and existing nodes remain ordinary nodes.

---

### User Story 9 - Agents tab, retention and removal (Priority: P3)

Maintainers see the pool's agents, disconnect or remove them, mark some as *Keep*, and offline agents are cleaned up automatically after the retention time.

**Independent Test**: Take an agent offline longer than retention and confirm removal; mark another *Keep* and confirm it stays.

**Acceptance Scenarios**:

1. **Given** a pool, **When** the Agents tab is viewed, **Then** each agent shows name, status, labels, executors, enrolled-at, token note, image fact and last build.
2. **Given** an agent offline longer than the pool's retention time (default 10 min) and not marked *Keep*, **Then** it is removed automatically; a *Keep* agent is never removed automatically.
3. **Given** a newly enrolled agent that has not yet connected, **Then** it is not removed by retention before it has had a reasonable chance to connect (see Assumptions).
4. **Given** a maintainer, **When** they disconnect or remove any agent in their pool, **Then** it happens without Computer permissions; they cannot act on other pools' or non-pool agents this way.

---

### User Story 10 - CLI and API (Priority: P3)

Automation lists pools, manages tokens and removes agents from the CLI, and reads pool data as JSON/XML.

**Acceptance Scenarios**:

1. **Given** the CLI, **Then** `list-agent-pools`, `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]` (prints the token), `revoke-enrollment-token <pool> <token-prefix>` and `remove-pool-agent <pool> <agent>` exist with the same permissions as the UI.
2. **Given** a prefix that matches more than one token, **When** revoke is run, **Then** nothing is revoked and the user is asked for a longer prefix.
3. **Given** the pool's JSON/XML API, **Then** it exposes what the pool pages expose to that user; `?depth=1` adds Agents, Tokens, Bootstrap and Activity data only to users allowed to see each of them.

---

### Edge Cases

- **Concurrent scale-out**: 300 machines enroll at once; neither the pool ceiling nor a token's maximum uses may ever be exceeded, even by a few, and a slow hook for one machine must not delay the others.
- A refused or failed enrollment (hook refusal, hook failure, save failure) consumes neither a token use nor an agent slot.
- Two simultaneous enrollments resolving to the same agent name produce one node, not two.
- Brute-force guessing of tokens: repeated failed attempts from one source are throttled, and token values have enough entropy to make guessing infeasible.
- Oversized or malformed request bodies, wrong content type, missing/invalid `Authorization` header, too many labels or oversized facts are rejected with a JSON error without side effects.
- `executors` that is zero, negative, non-numeric or above the pool's cap.
- Controller root URL is not configured: enrollment fails with a clear error rather than returning a wrong URL.
- A machine re-enrolls while its previous connection is still up: the existing agent is kept and normal connection rules apply.
- Ceiling lowered below the current agent count: no agents are removed; new enrollments are refused until count drops. A returning machine (existing pool agent) is not blocked by the ceiling.
- Pool deleted while its agents are running builds: builds are interrupted as for any node removal; this is stated in the delete confirmation.
- Pool deleted while enrollment is in progress: the enrollment fails cleanly and leaves no orphan node.
- A maintainer is removed from the maintainers list or their group membership changes: access ends immediately.
- A token creator's account is later deleted: Activity and Tokens still show who created it.
- Activity grows past 5,000 entries: the oldest are dropped.
- Controller restarts: pools, tokens (including use counts and revocation), agents and activity survive.

## Requirements *(mandatory)*

### Functional Requirements

**Pools**

- **FR-001**: Administrators MUST be able to create, edit and delete pools from Manage Jenkins → Agent Pools, which lists all pools. A pool has: URL-safe unique name, description, labels (space-separated), executors per agent (default 1), remote root directory (default `/home/jenkins/agent`; `C:\jenkins\agent` for Windows machines), agent ceiling (administrators only), retention minutes (default 10), optional admission hook (URL, optional shared secret, behavior when unreachable: refuse (default) or allow), and maintainers (users and groups).
- **FR-002**: Pool agents MUST use the node usage mode "Only build jobs with label expressions matching this node" and this MUST NOT be changeable by enrollment.
- **FR-003**: Each pool MUST have a page with tabs Overview, Agents, Tokens, Bootstrap, Activity, Settings; Overview shows labels, online/ceiling counts and executor utilization for the last 24 h. The Agent Pools list MUST be linked from the Nodes page and the dashboard side panel.
- **FR-004**: Deleting a pool MUST disconnect and remove all its agents and revoke all its tokens.
- **FR-005**: Pool configuration changes MUST take effect without a restart, including for the next enrollment.

**Tokens**

- **FR-006**: Maintainers and administrators MUST be able to create tokens with a note, expiry of 1 h, 24 h (default) or 7 days, and a maximum number of enrollments between 1 and the pool ceiling. No token may be non-expiring or last longer than 7 days.
- **FR-007**: A token's full value MUST be shown only once, at creation. It MUST NOT be stored or recoverable in readable form afterwards; the system keeps only the first 6 characters for identification. The one exception is the pool's current default token, which the Bootstrap tab must be able to render, and which is shown only to maintainers and administrators.
- **FR-008**: Each pool MUST have one current default token (7-day expiry, uses limited only by the ceiling), created with the pool and rotated automatically one day before expiry; the previous default token stays valid until its own expiry.
- **FR-009**: Revoking a token MUST stop new enrollments with it immediately and leave existing agents connected; maintainers MUST be able to remove all agents enrolled with it.
- **FR-010**: Every token MUST record its creator, creation time, expiry, note and use count; every enrollment MUST be traceable to the token used and its creator.

**Bootstrap**

- **FR-011**: The Bootstrap tab MUST offer copyable snippets for cloud-init, Kubernetes DaemonSet, systemd unit and Windows service (PowerShell), pre-filled with the controller URL, pool name and current default token, that call the enrollment endpoint and start the agent with the returned values.

**Enrollment**

- **FR-012**: The system MUST expose a machine-facing enrollment endpoint per pool, authenticated only by a bearer token, accepting a JSON body (optional `name`, `hostname`, `os`, `arch`, `java`, `labels`, `executors`, `facts`) and requiring no Jenkins user, session or CSRF token. It MUST work behind reverse proxies/TLS termination using the configured root URL.
- **FR-013**: Enrollment MUST (1) validate the token (belongs to the pool, not revoked, not expired, uses below maximum), (2) validate pool capacity against the ceiling, (3) consult the admission hook if configured, (4) resolve the name, (5) create or update the agent, (6) record the token use and Activity, (7) return `name`, `secret`, `url`, `webSocket: true`, `workDir`.
- **FR-014**: The agent name MUST be the requested `name`, else `hostname`, else `<pool>-<8 random hex>`, normalised by replacing invalid characters with `-`. Names that are empty after normalisation or reserved (built-in node) MUST be refused.
- **FR-015**: An enrollment that resolves to an existing pool agent MUST keep that node (history, workspace, statistics) and refresh labels, executors, pool membership, token reference and reported facts. An enrollment resolving to an existing node that is not a pool agent MUST be refused (409). A move from another pool MUST be accepted only if the destination pool has been configured by an administrator to accept moves from that source pool; moves are recorded in both pools' Activity and subject to the destination's ceiling and label rules.
- **FR-016**: Labels MUST be computed on every enrollment as: pool labels + valid reported labels + hook labels + OS + architecture; reserved labels (administrator-defined, instance-wide) MUST only be applied if an administrator has allowed them for that pool; invalid labels are dropped and recorded. Executors MUST be the requested value, else the pool default, and MUST NOT exceed a per-pool maximum (default 8, administrator-adjustable); requests above the cap are clamped and recorded.
- **FR-017**: Ceiling and token maximum-use limits MUST be enforced exactly under concurrency: simultaneous requests can never produce more agents than the ceiling or more uses than the token's maximum. This MUST be achieved without serialising whole enrollments, so a slow hook or slow machine does not delay other enrollments.
- **FR-018**: Errors MUST be JSON `{ "error": "<code>", "message": "…" }` with 401 (unknown/expired/revoked token), 403 (hook refused), 409 (pool full, token used up, name conflict), 503 (hook unreachable and pool set to refuse). Malformed requests return 400 (413 for oversized). Error messages MUST NOT reveal whether a pool exists to a caller without a valid token beyond what is needed (an invalid token for any pool gives the same 401).
- **FR-019**: Failed attempts MUST be throttled per source so tokens cannot be brute-forced.

**Agents, retention, removal**

- **FR-020**: The Agents tab MUST list name, status, labels, executors, enrolled-at, token note, image fact and last build; maintainers can disconnect, remove, or mark an agent *Keep*.
- **FR-021**: Offline pool agents MUST be removed automatically after the pool's retention time unless marked *Keep*, with a grace period for agents that have never connected.
- **FR-022**: Existing node permissions (Configure, Connect, Disconnect, Delete) MUST continue to apply to pool agents; maintainers' pool rights are additional and scoped to their own pool.

**Admission hook**

- **FR-023**: The hook is called with the enrollment body plus `pool` and `tokenNote` (never the token), 10 s timeout, using the instance's proxy settings; redirects are followed up to a small fixed limit, with every hop validated against FR-024. Expected answer is HTTP 200 with `allow`, `reason`, `labels`.
- **FR-024**: Hook destinations MUST be limited to `http`/`https` and MUST NOT resolve to loopback, link-local, cloud-metadata or otherwise internal addresses unless an administrator allows them; this applies to the first call, every redirect and Test hook.
- **FR-025**: The shared secret MUST be stored protected, never displayed, and sent only to the originally configured host. **Test hook** MUST show status, headers and a truncated body.

**Permissions**

- **FR-026**: Permissions are as follows. Overall/Read: list, Overview, Agents, Bootstrap (without token), Activity (without sensitive detail), pool API. Maintainers and administrators: Tokens, Settings, Bootstrap with token, sensitive Activity detail, token and agent actions. Administrators only: create/delete pools, ceiling, maintainers, executor cap, reserved-label allowances, hook destination allowances, move sources. Maintainer rights apply only to pools naming them, directly or by group.

**CLI/API**

- **FR-027**: CLI commands `list-agent-pools`, `create-enrollment-token`, `revoke-enrollment-token`, `remove-pool-agent` MUST exist with permissions per FR-026. `--ttl 0` and any TTL beyond 7 days MUST be rejected.
- **FR-028**: Pool data MUST be available as JSON and XML at the pool's API address; `depth=1` adds Agents, Tokens, Bootstrap and Activity sections, each only if the caller may see it, and full token values never appear.

**Activity, metrics, rollout**

- **FR-029**: Each pool MUST keep the last 5,000 Activity entries covering enrollments (agent, token note, token creator, source address, reported facts), refusals with reason, hook calls (status, latency; for non-2xx or unparseable answers the first 2 KB of the body), token creation/revocation, agent removal, pool moves, and label/executor adjustments. Hook body excerpts, source addresses and facts are visible only to maintainers and administrators. Hook shared secrets and token values MUST never be written to Activity.
- **FR-030**: Metrics MUST be published for enrollments per minute, refusals by reason, hook latency, agents per pool and time from enrollment to first build.
- **FR-031**: The feature MUST be on by default with an empty list until a pool is created, and MUST be fully hidden when disabled by system property `jenkins.agentpools.enabled=false`.
- **FR-032**: Pools, tokens (hashed), use counts and Activity MUST persist across restarts.

### Key Entities

- **Agent Pool**: named, team-owned group of agents: description, labels, executors per agent, executor cap, remote root, ceiling, retention, hook settings, maintainers, accepted move sources, allowed reserved labels.
- **Enrollment Token**: credential bound to one pool: note, prefix, creator, created/expiry, maximum and current uses, revoked state, default-token flag.
- **Pool Agent**: ordinary agent carrying pool membership: pool, token reference, enrolled-at, reported facts, *Keep* flag.
- **Enrollment Request / Result**: what a machine reports and what it receives back.
- **Admission Hook**: per-pool external decision service and its settings.
- **Activity Entry**: time-stamped event record with detail visibility level.
- **Reserved Label**: administrator-defined label that cannot be self-assigned.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A machine with a valid token is online and accepting builds within 60 seconds of boot with no administrator action.
- **SC-002**: 300 simultaneous enrollments into one pool all complete within 60 s on an 8-vCPU controller, with zero ceiling or token-limit overruns.
- **SC-003**: 95% of enrollments without a hook complete in under 500 ms; one enrollment waiting on a slow hook does not measurably delay others.
- **SC-004**: A team lead who is not an administrator can create a token and bring a machine online in under 5 minutes, without any administrator involvement.
- **SC-005**: 100% of enrollments are traceable to a token and its creator; no token longer than 7 days exists; no token value can be retrieved after creation by anyone other than the default-token exception.
- **SC-006**: Rebuilt machines with the same name never produce duplicate agents (0 duplicates in 100 repeated re-enrollments).
- **SC-007**: No label marked reserved is ever granted via self-report or hook response (0 of 100 attempts).
- **SC-008**: Median time-to-agent for design partners is under 2 minutes by May 2027; "agents/provisioning" support tickets fall 50% six months after the LTS release; 30% of Swarm users migrate within a year.

## Assumptions

- **Unresolved PRD open questions** (decided for v1): no cost estimates on Overview; no per-pool maintenance mode (revoking tokens is the way to stop enrollment); no Ansible snippet; no label autocomplete on job configuration pages.
- **Non-expiring tokens**: the PRD's `--ttl 0` conflicts with goal G4 (every token expires, at most 7 days). Goal G4 wins; `--ttl 0` is rejected.
- **Token visibility**: the PRD lets all Overall/Read users see the Bootstrap tab, which contains the default token, effectively publishing a working credential. Resolved: Read users see Bootstrap snippets with the token redacted; maintainers/administrators see it. Token values elsewhere are stored hashed; the default token is the only one retrievable, because Bootstrap must render it.
- **Self-reported labels**: the PRD lets machines claim any label, which would let any token holder attract scarce-hardware jobs (e.g. `release-signing`). Resolved with administrator-defined reserved labels (FR-016). Maintainers can still set arbitrary non-reserved pool labels.
- **Hook SSRF**: because non-administrators configure hooks, follow redirects, and see responses via Test hook and Activity, destinations are restricted (FR-024) and response detail is limited to maintainers.
- **Name takeover**: returning-machine reuse (FR-015) is limited to pool agents, and cross-pool moves need an administrator-configured allowance. Any holder of a valid token for a pool can re-enroll under the name of an existing agent in that same pool; this is accepted as inside the trust boundary of that pool's token holders.
- **Concurrency**: the PRD's "no pool-wide lock" is read as a performance goal (slow hook must not block others), not permission to over-admit; limits are enforced exactly (FR-017).
- **Failed enrollments** do not consume token uses or agent slots; a use is counted when the agent is saved.
- **Never-connected grace period**: a freshly enrolled agent is protected from retention removal for at least the larger of the pool's retention time and 10 minutes after enrollment.
- **Ceiling counts all pool agents**, online or offline, and re-enrollment of an existing pool agent does not need a free slot.
- **Executor cap** defaults to 8 per agent, since the PRD does not bound the machine-requested value.
- **Default token rotation** keeps at most two valid default tokens per pool at a time.
- **Platform**: enrolled agents use the existing inbound WebSocket connection model and existing remoting; the remoting-side `-enroll` shortcut is a separate, later dependency and not required (curl-based snippets suffice).
- **Disabled feature**: with the system property off, previously created pool agents remain ordinary nodes; pool data is retained on disk but inactive.
- **Out of scope**: replacing cloud plugins, folder-scoped pools, cloud identity documents, concurrent-build quotas, autoscaling decisions, changes to the remoting protocol.
