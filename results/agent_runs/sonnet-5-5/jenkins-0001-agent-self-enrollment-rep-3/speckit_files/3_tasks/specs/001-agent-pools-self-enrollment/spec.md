# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: `001-agent-pools-self-enrollment`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Agent Pools & Self-Enrollment (v1.2): let teams own a pool of build agents and let machines join that pool on their own with a short-lived enrollment token, without a Jenkins administrator creating a node by hand."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A machine enrolls itself with a token and starts building (Priority: P1)

An administrator has created a pool. A machine (VM, container, bare-metal host) boots holding the pool name and an enrollment token. It makes one plain HTTPS+JSON request, receives its connection details, connects as an ordinary inbound agent, and is taking builds within 60 seconds of boot. No Jenkins user, session or administrator action is involved.

**Why this priority**: This is the core value of the feature. Without self-enrollment nothing else matters.

**Independent Test**: Create a pool with labels and a token, send an enrollment request from a script, connect the returned agent, and run a job whose label expression matches the pool's labels.

**Acceptance Scenarios**:

1. **Given** a pool with a valid, unexpired, unrevoked token with uses remaining and room under the ceiling, **When** a machine enrolls with a name, hostname, os, arch, labels, executors and facts, **Then** an agent appears under Nodes, the response contains the agent name, connection secret, controller URL, WebSocket indicator and work directory, and the agent can connect and run builds.
2. **Given** an enrolled pool agent, **When** a Freestyle or Pipeline job restricted to a label the agent carries is queued, **Then** the job runs on that agent.
3. **Given** an enrolled pool agent, **When** a job without a label expression is queued, **Then** the job is never scheduled on that agent.
4. **Given** a request with no name, **When** enrollment succeeds, **Then** the agent is named after the hostname, or, if there is no hostname, `<pool>-<8 random hex>`; invalid characters in the name are replaced with `-`.
5. **Given** a request reporting `executors`, **When** enrollment succeeds, **Then** the agent has that many executors; otherwise it has the pool's executors-per-agent value.
6. **Given** a request whose token is unknown, expired, or revoked, **When** it is sent, **Then** it is refused with HTTP 401 and a JSON `error`/`message` body, and nothing is created. A token that is used up, or a pool that is full, is refused with 409.

---

### User Story 2 - An administrator creates a pool and delegates it to a team (Priority: P1)

An administrator creates a pool (name, description, labels, executors per agent, remote root, agent ceiling, retention, optional admission hook, maintainers who may be users or groups). The pool gets a default token. From then on the maintainers run the pool without Administer.

**Why this priority**: Pools and delegation are the container for everything else, and team ownership without Administer is a headline goal.

**Independent Test**: As an administrator create pool `helix-gpu` with ceiling 40 and a maintainers group; sign in as a member of that group (Overall/Read only) and confirm they can manage tokens, labels, hook, retention and agents but cannot change the ceiling, maintainers, or delete the pool.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they create a pool with valid fields, **Then** it appears in Manage Jenkins → Agent Pools, with a default token (7-day expiry, uses bounded only by the ceiling).
2. **Given** a pool maintainer who is not an administrator, **When** they open the pool, **Then** they can create/revoke tokens, edit labels, executors per agent, remote root, retention and admission hook, and disconnect/remove the pool's agents, but cannot set the ceiling or maintainers or delete the pool.
3. **Given** a user with only Overall/Read, **When** they open Agent Pools, **Then** they see each pool's labels, online/ceiling counts, executor utilization over the last 24 h, and the Agents list, but not tokens (see FR-029 and FR-030).
4. **Given** an administrator deletes a pool, **When** deletion completes, **Then** all its agents are disconnected and removed and all its tokens are revoked.
5. **Given** a pool configuration change, **When** it is saved, **Then** it applies to the next enrollment without a Jenkins restart.

---

### User Story 3 - Maintainers create and revoke tokens, and bootstrap a fleet (Priority: P1)

A maintainer creates a token (note, expiry of 1 h / 24 h / 7 days, maximum enrollments), sees the full value exactly once, and can later revoke it. For autoscaling groups, the maintainer opens the Bootstrap tab and copies a snippet (cloud-init, Kubernetes DaemonSet, systemd unit, Windows PowerShell service) that is pre-filled with the controller URL, pool name and the pool's current default token.

**Why this priority**: Tokens are the only credential; bootstrap snippets make onboarding a fleet one copy-paste.

**Independent Test**: Create a single-use token, enroll once successfully, confirm a second enrollment gets 409; revoke another token and confirm the next enrollment gets 401 while already-enrolled agents stay connected.

**Acceptance Scenarios**:

1. **Given** a maintainer on the Tokens tab, **When** they create a token, **Then** its full value is displayed once; afterwards only note, first 6 characters, creator, created/expiry, uses and a Revoke button are shown.
2. **Given** a token with a maximum of 1, **When** two machines enroll with it, **Then** exactly one succeeds.
3. **Given** a revoked token, **When** a machine enrolls with it, **Then** enrollment is refused immediately; agents already enrolled with it stay connected, and a maintainer can use *Remove agents enrolled with this token*.
4. **Given** the default token is one day from expiry, **When** the rotation point is reached, **Then** a new default token is created and the Bootstrap snippets use it, while the previous one stays valid until its own expiry.
5. **Given** the Bootstrap tab, **When** a maintainer views it, **Then** each of the four snippets is present with a Copy button, pre-filled with the controller URL, pool name and current default token, calling the enrollment endpoint and starting the agent with the returned values.

---

### User Story 4 - Image-reported capabilities become labels (Priority: P2)

Machines report labels, os and arch at enrollment. The agent's labels are the pool's labels, plus reported labels, plus labels returned by the admission hook, plus os and arch. Labels are recomputed at every enrollment, so a new image updates its agents' labels with no Jenkins edit.

**Why this priority**: Delivers the "no label edits when the image changes" benefit, but enrollment works without it.

**Independent Test**: Enroll with labels `docker cuda12`; re-enroll the same machine with `docker cuda124`; confirm the agent's labels changed and a job restricted to `cuda124` now lands on it.

**Acceptance Scenarios**:

1. **Given** pool labels `gpu`, reported labels `docker cuda12` and os/arch `linux`/`amd64`, **When** the machine enrolls, **Then** the agent carries `gpu docker cuda12 linux amd64`.
2. **Given** an agent already enrolled, **When** it enrolls again with different reported labels, **Then** its labels are replaced by the newly computed set.
3. **Given** a reported label that is *protected* (see FR-017), **When** the machine enrolls, **Then** that label is not granted and the omission is recorded in Activity.

---

### User Story 5 - Returning machines keep their identity (Priority: P2)

A VM rebuilt from a fresh disk with the same hostname rejoins as the same agent, keeping build history, workspace paths and statistics, instead of creating `build-17-2`. A host can also be promoted from one pool to another by enrolling with the other pool's token.

**Why this priority**: Removes dead nodes and duplicates, which is critical at fleet scale but not for first enrollment.

**Independent Test**: Enroll `build-17`, enroll again with the same name, confirm one node exists with preserved history; then enroll `build-17` with another pool's token while it is offline and confirm it moved and both pools' Activity record it.

**Acceptance Scenarios**:

1. **Given** a pool agent `build-17` exists in the pool, **When** a machine enrolls resolving to `build-17` with a token of the same pool, **Then** the existing node is kept and updated (labels, executors, membership) and its connection details are returned; no second node is created and no new ceiling slot is consumed.
2. **Given** pool agent `build-17` is offline in pool A, **When** it enrolls with a valid token of pool B, **Then** it moves to pool B and the move is recorded in both pools' Activity.
3. **Given** a node named `x` that is **not** a pool agent (manually created, cloud-provisioned, or the built-in node), **When** a machine enrolls resolving to `x`, **Then** enrollment is refused with 409 and the existing node is untouched.
4. **Given** pool agent `y` in pool A is currently connected, **When** a machine presents pool B's token for the name `y`, **Then** enrollment is refused with 409 (see FR-014).

---

### User Story 6 - Admission hook gates and enriches enrollment (Priority: P2)

A maintainer configures an HTTP(S) admission hook (e.g. CMDB check) with an optional shared secret. Before each enrollment succeeds, Jenkins calls it with the enrollment details; the hook may refuse (with a reason) or add labels. A *Test hook* button lets maintainers try the hook without enrolling a machine.

**Why this priority**: Required by regulated design partners but optional for the basic flow.

**Independent Test**: Point a pool at a stub hook that denies a given hostname; confirm 403 with the hook's reason for that host, success for others, and 503 or allow behaviour when the hook is down depending on the pool setting.

**Acceptance Scenarios**:

1. **Given** a hook answering `{"allow": true, "labels": ["rack-b4"]}`, **When** a machine enrolls, **Then** it joins carrying `rack-b4`.
2. **Given** a hook answering `{"allow": false, "reason": "unknown host"}`, **When** a machine enrolls, **Then** it is refused with 403 and that reason.
3. **Given** an unreachable or timed-out (10 s) hook, **When** the pool is set to *refuse*, **Then** enrollment gets 503; when set to *allow*, enrollment proceeds. Default is *refuse*.
4. **Given** a hook URL that targets a loopback, link-local, cloud-metadata or other non-routable internal address (directly or via redirect), **When** it is configured by a maintainer, tested or called, **Then** it is refused (see FR-025).
5. **Given** the Test hook button, **When** a maintainer presses it, **Then** a sample enrollment is sent and the status code and a bounded, secret-free view of the response are shown.

---

### User Story 7 - Scale-out of hundreds of machines (Priority: P2)

300 machines enroll against one pool at once (e.g. a nightly scale-out). One slow machine or slow hook does not delay the others, and ceiling and token-use limits are still never exceeded.

**Why this priority**: Explicit goal (G5) from the largest design partner.

**Independent Test**: Fire 300 concurrent enrollments (with and without a hook that is slow for some hosts) at a pool whose ceiling is 250; confirm total time, that exactly 250 succeed and 50 get 409, and no duplicates.

**Acceptance Scenarios**:

1. **Given** 300 concurrent valid enrollments, **When** they run, **Then** all complete within 60 s on a reference controller (8 vCPU).
2. **Given** one request stuck on a slow hook for 10 s, **When** others arrive, **Then** they are not delayed by it.
3. **Given** ceiling N and token maximum M, **When** more than min(N, M) enrollments race, **Then** no more than min(N, M) new agents/uses are ever recorded.

---

### User Story 8 - Developers discover pools; operators automate via CLI and API (Priority: P3)

Anyone with Overall/Read can list pools and see offered labels and capacity to write label expressions. Operators use CLI commands (`list-agent-pools`, `create-enrollment-token`, `revoke-enrollment-token`, `remove-pool-agent`) and a JSON/XML API of the pool pages for automation and dashboards.

**Why this priority**: Valuable convenience and automation; the feature works without it.

**Independent Test**: Run each CLI command with the appropriate and an inappropriate permission; fetch the pool API with and without `depth=1`.

**Acceptance Scenarios**:

1. **Given** a maintainer, **When** they run `create-enrollment-token <pool> --uses 5 --ttl 7d --note "asg"`, **Then** the token is printed once and recorded with them as creator.
2. **Given** a user without maintainer rights, **When** they run `create-enrollment-token`, `revoke-enrollment-token` or `remove-pool-agent`, **Then** the command is refused.
3. **Given** `.../api/json?depth=1`, **When** fetched by a caller, **Then** it includes Agents, Tokens, Bootstrap and Activity data only to the extent that caller is permitted to see each (FR-029).
4. **Given** the property `jenkins.agentpools.enabled=false`, **When** Jenkins starts, **Then** the Agent Pools page, links, CLI commands and enrollment endpoint are all absent.

---

### User Story 9 - Auditability and retention (Priority: P3)

Every enrollment, refusal, hook call, token creation/revocation, removal and pool move is recorded in a per-pool Activity log, traceable to the token and the person who created it. Offline pool agents are removed after the pool's retention time unless marked *Keep*.

**Why this priority**: Required for regulated users and to keep the node list clean, but built on top of the earlier stories.

**Independent Test**: Enroll, refuse and revoke, then read Activity; take an agent offline longer than retention and confirm removal (and that a *Keep* agent remains).

**Acceptance Scenarios**:

1. **Given** a successful enrollment, **When** Activity is read, **Then** it shows agent, token note, token creator, source IP and reported facts.
2. **Given** an agent offline for longer than the pool's retention time, **When** the time elapses, **Then** it is removed unless a maintainer marked it Keep.
3. **Given** more than 5,000 entries, **When** a new one is added, **Then** the oldest is dropped.

---

### Edge Cases

- Enrollment request body is not valid JSON, is oversized, or has wrongly typed fields: refused with a JSON 4xx error, nothing created.
- Pool name does not exist: the response is indistinguishable from an invalid token (401) so pool names cannot be probed.
- Token belongs to a different pool than the URL: 401.
- Missing or malformed `Authorization` header: 401.
- Many repeated enrollments with bad tokens from one source: throttled so tokens cannot be guessed and the Activity log cannot be flushed of real entries; refused attempts are aggregated rather than each stored indefinitely.
- Requested `executors` is zero, negative, or absurdly large: clamped or refused within documented bounds (see Assumptions).
- Resolved name is empty after normalisation, or collides with the reserved built-in node name: a generated name is used / refused with 409.
- Two simultaneous enrollments resolve to the same name: exactly one node results; the other is treated as a returning machine, not a duplicate.
- Pool is full but the machine is a returning member of that same pool: allowed (it does not add an agent).
- Pool ceiling is lowered below the current agent count: existing agents stay; new enrollments get 409 until the count falls below the ceiling.
- Token maximum exceeds the pool ceiling at creation: refused.
- Hook returns non-200, invalid JSON, or a label list with invalid labels: treated as hook failure per the unreachable setting only for transport failure; non-200/unparseable answers are refused with 503 and recorded; invalid labels are dropped.
- Hook response bodies and shared secrets never reach unprivileged readers.
- Pool deleted while enrollments are in flight: in-flight requests fail cleanly with no orphaned nodes.
- Maintainer removed from the maintainers list: loses pool rights at the next request.
- Revoking a token while a machine is mid-enrollment: either the enrollment completes before the revoke takes effect or it is refused; never a half-created agent.
- Controller restart between node creation and token-use recording: no state in which a use is lost while an agent exists, or the reverse.
- Machine behind a reverse proxy/TLS terminator: returned URL is the controller's configured root URL.

## Requirements *(mandatory)*

### Functional Requirements

**Pools**

- **FR-001**: The system MUST provide an Agent Pools page under Manage Jenkins listing all pools, and link it from the Nodes page and the dashboard side panel.
- **FR-002**: Administrators MUST be able to create, edit and delete pools with these fields: URL-safe name, description, labels (space-separated), executors per agent (default 1), remote root (default `/home/jenkins/agent`, `C:\jenkins\agent` for Windows machines), agent ceiling, retention minutes (default 10), optional admission hook URL (with optional secret and unreachable-behaviour setting), and maintainers (users and groups).
- **FR-003**: The agent ceiling and the maintainers list MUST be changeable by administrators only. Pool names MUST be unique and immutable after creation.
- **FR-004**: Each pool page MUST offer the tabs Overview, Agents, Tokens, Bootstrap, Activity and Settings. Overview MUST show labels, online/ceiling counts and executor utilization for the last 24 hours.
- **FR-005**: Pool agents MUST use the usage mode "only build jobs with label expressions matching this node" so they never run jobs lacking a label expression.
- **FR-006**: Deleting a pool MUST disconnect and remove all its agents and revoke all its tokens.
- **FR-007**: Pool configuration changes MUST take effect without a restart.
- **FR-008**: Setting `jenkins.agentpools.enabled=false` MUST hide the feature entirely (UI, CLI, API and enrollment endpoint). With the feature enabled and no pools defined, the page is empty.

**Enrollment tokens**

- **FR-009**: Maintainers and administrators MUST be able to create tokens with a note, an expiry of 1 hour, 24 hours (default) or 7 days, and a maximum number of enrollments between 1 and the pool ceiling. **Tokens that never expire MUST NOT be creatable**; the CLI `--ttl 0` option from the PRD is rejected (see Assumptions).
- **FR-010**: A token's full value MUST be shown only once at creation. Thereafter the Tokens tab shows note, first 6 characters, creator, created and expiry time, use count and a Revoke action. Token values MUST NOT be stored or logged in recoverable plain form anywhere other than where FR-012 requires.
- **FR-011**: Revoking a token MUST stop new enrollments with it immediately; agents already enrolled stay connected, and maintainers MUST be able to remove "agents enrolled with this token" in one action.
- **FR-012**: Each pool MUST have exactly one current default token, created with the pool (7-day expiry, uses bounded only by the ceiling), rotated automatically one day before expiry, with the previous default valid until its own expiry. The default token is the only token whose value is retrievable after creation, and only by users allowed to see the Bootstrap tab (FR-029).

**Bootstrap**

- **FR-013**: The Bootstrap tab MUST provide copyable snippets for cloud-init, Kubernetes DaemonSet, systemd unit and Windows service (PowerShell), pre-filled with the controller root URL, the pool name and the current default token, which call the enrollment endpoint and start the agent with the returned values (using the current agent launch parameters until the remoting `-enroll` option exists).

**Enrollment**

- **FR-014**: Enrollment MUST be a `POST` of JSON to `/agent-pools/<pool>/enroll` with `Authorization: Bearer <token>`, requiring no Jenkins user, session or CSRF crumb. Request fields: optional `name`, `hostname`, `os`, `arch`, `java`, `labels`, `executors`, `facts`. The checks run in this order: (1) token belongs to pool, is unexpired, unrevoked and has uses left; (2) the pool is under its ceiling (not applied to a returning member of the same pool); (3) admission hook, if configured; (4) name resolution; (5) agent create-or-update; (6) token use increment and Activity entry; (7) response `{name, secret, url, webSocket: true, workDir}`.
- **FR-015**: Agent name MUST be the requested `name`, else `hostname`, else `<pool>-<8 random hex>`, normalised by replacing characters invalid in node names with `-`.
- **FR-016**: **Returning machines.** If the resolved name belongs to an existing agent *of a pool*, enrollment MUST keep that node (history, workspace paths, statistics), refresh its labels, executors and pool membership, return its connection details, and create no duplicate. If the resolved name belongs to any node that is **not** a pool agent (including the built-in node), enrollment MUST be refused with 409 and the node MUST NOT be modified. A cross-pool move is permitted only when the existing agent is offline; if it is connected the enrollment is refused with 409. A move MUST be recorded in the Activity of both pools. Each successful enrollment, including a returning one, consumes one token use.
- **FR-017**: **Labels.** An agent's labels MUST be pool labels + reported labels + hook labels + `os` and `arch`, recomputed on every enrollment. A label held by any node outside pools is *protected*: it MUST NOT be granted to an enrolled agent through reported labels or hook labels (dropped and recorded in Activity), and a maintainer MUST NOT be able to add a protected label to a pool's labels (only an administrator can). Label names are validated; invalid ones are dropped.
- **FR-018**: Executors MUST be the requested `executors` if present and within bounds, else the pool's executors per agent.
- **FR-019**: Pool ceiling, token maximum uses and name uniqueness MUST hold under concurrent enrollments: they can never be exceeded or duplicated, regardless of request timing. Slow admission-hook calls MUST NOT block other enrollments (no waiting on a pool-wide lock while the hook runs).
- **FR-020**: Failures MUST return JSON `{"error": "<code>", "message": "…"}` with 401 (unknown/expired/revoked token or unknown pool), 403 (hook refused, with the hook's reason), 409 (pool full, token used up, name conflict, move of a connected agent) and 503 (hook failed/unreachable under *refuse*). Responses MUST NOT reveal whether a pool exists or any token content.
- **FR-021**: The enrollment endpoint MUST throttle repeated failed attempts per source and MUST cap request body size.
- **FR-022**: A failed or refused enrollment MUST leave no agent and no token-use change; a successful one MUST persist both together or neither.

**Agents and retention**

- **FR-023**: The Agents tab MUST list each pool agent's name, status, labels, executors, enrolled-at, token note, image fact and last build; maintainers MUST be able to disconnect, remove, or mark *Keep* any agent of their pool. Existing per-node permissions (Configure, Connect, Disconnect, Delete) continue to apply.
- **FR-024**: Pool agents MUST be removed after being offline for the pool's retention time unless marked *Keep*.

**Admission hook**

- **FR-025**: A hook is an `http://` or `https://` URL plus optional shared secret sent as `X-Jenkins-Pool-Secret`. Jenkins MUST send the enrollment body plus `pool` and `tokenNote`, expect `200` with `{allow, reason, labels}`, apply a 10-second timeout, use the instance's proxy settings, and follow redirects. Because hooks are configured by non-administrators, Jenkins MUST refuse hook destinations (initial URL and every redirect hop, after name resolution) that are loopback, link-local, cloud-metadata or otherwise non-routable internal addresses unless an administrator has explicitly allowed them, MUST NOT forward the shared secret to a different host on redirect, and MUST store the secret so it is never displayed again.
- **FR-026**: The setting *If the hook is unreachable* MUST offer *refuse enrollment* (503, default) and *allow enrollment*. A non-200 or unparseable answer is treated as failure per that same setting's *refuse* behaviour only; it never counts as allow.
- **FR-027**: *Test hook* MUST send a sample enrollment and show the status code, and a size-bounded, text-only view of the response; it is subject to the same destination restrictions and to maintainer/administrator permission.

**Activity, permissions, CLI, API, metrics**

- **FR-028**: Each pool MUST keep an Activity log of its last 5,000 entries: enrollments (agent, token note, token creator, source IP, reported facts), refusals with reason, hook calls (status, latency, and for non-2xx/unparseable answers the first 2 KB of the body), token creation and revocation, agent removal, pool moves and dropped protected labels. Entries MUST be retained across restarts.
- **FR-029**: Visibility MUST be: Overall/Read — pool list, Overview, Agents, labels and counts; maintainers and administrators — additionally Tokens, Bootstrap (because it embeds the default token), Activity (because it contains source IPs, facts and hook response bodies) and Settings. The pool API MUST apply the same per-section filtering at every depth.
- **FR-030**: Create/delete pools, ceiling and maintainers: administrators only. Token management, pool settings and agent removal: maintainers and administrators. Enrolling: anyone with a valid token for that pool.
- **FR-031**: CLI commands `list-agent-pools`, `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`, `revoke-enrollment-token <pool> <token-prefix>` and `remove-pool-agent <pool> <agent>` MUST exist, with the permissions of FR-030. A prefix matching more than one token MUST be refused as ambiguous.
- **FR-032**: Every page's data MUST be available at `/manage/agent-pools/<pool>/api/json` and `/api/xml`, with `?depth=1` adding Agents, Tokens, Bootstrap and Activity subject to FR-029.
- **FR-033**: The system MUST emit metrics for enrollments per minute, refusals by reason, hook latency, agents per pool, and time from enrollment to first build.

### Key Entities

- **Agent Pool**: named, instance-level group of agents; has description, labels, executors per agent, remote root, ceiling, retention, hook configuration, maintainers, default token, activity log.
- **Enrollment Token**: credential bound to one pool; has note, creator, created/expiry time, maximum and current uses, revoked state, and a visible 6-character prefix.
- **Pool Agent**: an ordinary permanent agent carrying pool membership (pool, token used, enrolled-at, last reported facts, Keep flag).
- **Enrollment Request / Response**: machine-supplied details and the connection details returned.
- **Admission Hook**: per-pool external check with URL, secret, unreachable behaviour.
- **Activity Entry**: audit record of an event within a pool.
- **Pool Maintainer**: user or group granted day-to-day rights on one pool.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A machine holding a valid token is online and accepting builds within 60 seconds of boot, with no administrator action.
- **SC-002**: 300 concurrent enrollments against one pool complete within 60 seconds on an 8-vCPU controller, and a hook stalled for 10 s delays none of the other requests.
- **SC-003**: Enrollment latency is under 500 ms at the 95th percentile when no hook is configured.
- **SC-004**: Under any concurrency, the number of agents never exceeds the ceiling and a token is never used more times than its maximum (verified by a race test with at least 2× oversubscription).
- **SC-005**: 100% of enrollments are traceable in Activity to the token note and the person who created the token.
- **SC-006**: No token lives longer than 7 days; 100% of tokens present an expiry.
- **SC-007**: A maintainer without Administer can complete the full lifecycle (create token, enroll, edit labels, remove an agent) with zero administrator involvement; the same user cannot change the ceiling, maintainers, or delete the pool.
- **SC-008**: An unprivileged reader (Overall/Read only) can never obtain a token value, hook secret, hook response body or source IP through the UI, API or CLI.
- **SC-009**: A rebuilt machine with an existing pool agent's name rejoins with its history intact in 100% of cases, and never overwrites a non-pool node.
- **SC-010**: Business targets (tracked after release): median time-to-agent under 2 minutes for design partners by May 2027; 50% fewer `agents/provisioning` support tickets six months after LTS; 30% of Swarm users migrated within a year.

## Assumptions

- **Scope exclusions for v1** (PRD open questions resolved): no cost estimates on Overview; no per-pool maintenance mode (revoke tokens or set the ceiling to stop enrollment); no Ansible snippet; no label autocomplete in job configuration. Folder-scoped pools, cloud identity documents and build-concurrency quotas are future work.
- **Non-expiring tokens rejected.** The PRD's `--ttl 0` conflicts with the goal that every token expires within 7 days; the goal wins. Autoscaling groups use the auto-rotating default token (previous token stays valid until expiry).
- **Bootstrap and Activity are restricted to maintainers/administrators.** The PRD lists them as visible to all readers, but Bootstrap embeds a multi-use default token and Activity holds source IPs, facts and hook response bodies. Developers still see everything they need to write label expressions.
- **Name takeover protection.** The PRD lets any token holder claim an existing node name. This is narrowed so only pool agents can be re-enrolled, and moves between pools require the agent to be offline. Without this, a token holder could capture the connection secret of any node, including scarce labelled hardware such as signing machines.
- **Protected labels.** The PRD lets machines self-assign any label; labels held by non-pool nodes (e.g. `release-signing`) are protected from self-assignment, hooks and maintainer pool edits.
- **Hook destination restrictions** are added because maintainers are not administrators; administrators may allow specific internal ranges for legitimate internal CMDBs. Non-200 hook answers are refused rather than allowed.
- **Ceiling vs returning machines.** The ceiling check applies only to machines that would add a new agent.
- **Token use counting.** Every successful enrollment, including a returning one, consumes a use; revoked-token or failed attempts do not.
- **Executor bounds.** Requested executors must be an integer from 1 to 256; out-of-range values are refused.
- **Throttling and body limits** use conservative defaults chosen at planning time (body limit around 64 KB).
- **Maintainers** are resolved through the instance's existing security realm; group membership is evaluated at request time.
- **Windows remote root default** applies when the reported `os` is Windows.
- **Agents connect over the existing inbound WebSocket transport** and the remoting/agent-access rules are unchanged; the `-enroll` agent option is a separate dependency and the `curl`-based snippets work without it.
- **Hook calls** use the controller's configured proxy settings; the shared secret is a credential and is never shown after saving.
