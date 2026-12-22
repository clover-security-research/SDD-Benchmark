# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: `001-agent-pools-self-enrollment`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Agent Pools & Self-Enrollment' (v1.2, approved for build): let teams own a pool of build agents and let machines join that pool on their own with an enrollment token, so a new VM, container or laptop-in-a-closet is building jobs a minute after it boots, without a Jenkins administrator creating a node by hand."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A machine enrolls itself with a token and starts building (Priority: P1)

A pool maintainer has a pool with a valid enrollment token. A machine (VM, container, bare-metal host) boots, presents the token to the controller's enrollment address together with a description of itself (hostname, operating system, architecture, labels it offers, executors, free-form facts), receives its agent name and connection details, connects as an ordinary inbound agent and starts running builds whose label expression matches it. No administrator acts at any point.

**Why this priority**: This is the core value of the feature (PRD goal G1, "minutes, not days"). Without it, pools are only a grouping of manually created nodes.

**Independent Test**: With one pool and one token created by an administrator, run a short script on a fresh machine that enrolls and connects; a Freestyle job and a Pipeline job restricted to one of the pool's labels both run on the new agent.

**Acceptance Scenarios**:

1. **Given** a pool `helix-gpu` with labels `gpu` and a valid token, **When** a machine posts an enrollment request with hostname `ip-10-4-17-22`, os `linux`, arch `amd64`, labels `docker cuda12`, **Then** it receives a name `ip-10-4-17-22`, a connection secret, the controller URL, the work directory and an indication that it must connect over WebSocket, and the agent appears under Nodes with labels `gpu docker cuda12 linux amd64`.
2. **Given** the agent from scenario 1 is connected, **When** a job restricted to `gpu && cuda12` is queued, **Then** it runs on that agent; **When** a job with no label expression is queued, **Then** it never runs on that agent.
3. **Given** a token that is expired, revoked, unknown or belongs to another pool, **When** a machine tries to enroll with it, **Then** enrollment is refused with an "unauthorized" error and no node is created or changed.
4. **Given** a pool at its agent ceiling, **When** another new machine tries to enroll, **Then** it is refused with a "pool full" conflict error.
5. **Given** a single-use token already used once, **When** a second machine uses it, **Then** it is refused with a "token used up" conflict error.
6. **Given** 300 machines enroll concurrently against a pool whose ceiling is 300 with a token allowing 300 uses, **Then** all 300 succeed within 60 seconds, and with a ceiling of 250 exactly 250 succeed and 50 are refused — the ceiling and token use limit are never exceeded.

---

### User Story 2 - Administrator creates a pool and delegates it to a team (Priority: P1)

A Jenkins administrator creates a pool (name, description, labels, executors per agent, remote root directory, agent ceiling, retention, maintainers). From then on, the named maintainers — who are not administrators — manage the pool day to day.

**Why this priority**: Pools and tokens must exist before any machine can enroll; delegation without Administer is goal G2.

**Independent Test**: As an administrator, create pool `arcadia-linux` with ceiling 30 and maintainer group `arcadia-build-leads`; log in as a member of that group (Overall/Read only) and confirm they can create a token and change the pool's labels, but cannot change the ceiling, the maintainers or delete the pool.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they create pool `helix-gpu` with ceiling 40 and maintainers group `helix-build-infra`, **Then** the pool appears on the Agent Pools page with a default token and empty agent list.
2. **Given** a pool maintainer without Overall/Administer, **When** they open the pool's Settings, **Then** they can edit labels, executors per agent, remote root directory, retention and admission hook, but the ceiling and maintainers fields are read-only for them.
3. **Given** a user who is not a maintainer of the pool and not an administrator, **When** they try to create or revoke a token, edit settings or remove an agent of the pool (via UI, CLI or HTTP), **Then** the action is denied.
4. **Given** a pool with agents and tokens, **When** an administrator deletes it, **Then** all its agents are disconnected and removed, all its tokens stop working, and its configuration is gone.

---

### User Story 3 - Maintainer manages enrollment tokens (Priority: P1)

A pool maintainer creates tokens for specific purposes (a single-use token for a one-off Windows box, a multi-use token for an autoscaling group), sees each token's note, prefix, creator, times and use count, and revokes tokens.

**Why this priority**: Tokens are the credential the whole feature rests on (goal G4).

**Independent Test**: Create a single-use 1-hour token from the Tokens tab, copy its value, enroll one machine with it; confirm a second use fails and that revoking another token immediately prevents enrollment with it.

**Acceptance Scenarios**:

1. **Given** a maintainer on the Tokens tab, **When** they create a token with note "win-build-04", expiry 1 h, max enrollments 1, **Then** the full token value is displayed exactly once and afterwards only its first 6 characters, note, creator, creation/expiry time and uses are shown.
2. **Given** a token with 3 agents enrolled, **When** the maintainer revokes it, **Then** new enrollments with it are refused immediately and the 3 agents stay connected; **When** the maintainer chooses *Remove agents enrolled with this token*, **Then** exactly those 3 agents of this pool are removed.
3. **Given** a maintainer creating a token via the CLI with a lifetime of `0` or more than 7 days, **Then** the request is rejected with a message stating the allowed lifetimes.
4. **Given** a pool's default token that expires in less than one day, **When** the rotation check runs, **Then** a new default token is created, Bootstrap snippets show the new token, and the previous default token keeps working until its own expiry.

---

### User Story 4 - Maintainer bootstraps machines from ready-made snippets (Priority: P2)

A pool maintainer opens the Bootstrap tab and copies a ready-to-paste snippet (cloud-init, Kubernetes DaemonSet, systemd unit, Windows service) pre-filled with the controller URL, pool name and the pool's current default token into their launch template. Every machine started from that template joins the pool on its own.

**Why this priority**: Removes the last manual step for the most common fleet setups, but enrollment works without it (a hand-written script suffices).

**Independent Test**: Copy the cloud-init snippet into a VM's user data, boot the VM, and see it appear as an online agent in the pool.

**Acceptance Scenarios**:

1. **Given** a maintainer on the Bootstrap tab, **When** they click *Copy* on the systemd snippet, **Then** the clipboard holds a snippet containing the configured controller root URL, the pool name and the current default token, which enrolls and starts the agent when run.
2. **Given** a user with only Overall/Read who is not a maintainer, **When** they open the Bootstrap tab or read the pool through the API, **Then** they see the snippets with a placeholder instead of the token value.

---

### User Story 5 - Returning and rebuilt machines keep their identity (Priority: P2)

When a machine is rebuilt from a fresh disk with the same hostname, or simply restarts and enrolls again, it comes back as the same agent with its build history, rather than leaving a dead agent and creating a duplicate. Labels and executors are refreshed from the new enrollment, so a new image version (e.g. now shipping CUDA 12.4) updates the agent's labels automatically.

**Why this priority**: Prevents node sprawl and makes image-driven labels work (stories 4 and 7 of the PRD).

**Independent Test**: Enroll `build-17` with labels `docker node18`; enroll again with the same hostname and labels `docker node20`; confirm there is one node `build-17`, its build history is intact and its labels now include `node20` and not `node18`.

**Acceptance Scenarios**:

1. **Given** pool agent `build-17` exists in pool `arcadia-linux`, **When** a machine enrolls into `arcadia-linux` resolving to name `build-17`, **Then** the existing node is kept (history, statistics), its labels, executors and membership are refreshed, and no `build-17-2` is created.
2. **Given** a node `mac-sign-01` that was created manually (not a pool agent), **When** a machine enrolls into any pool requesting name `mac-sign-01`, **Then** the existing node is not modified and its connection secret is not returned; the new machine is given a generated `<pool>-<8 hex>` name instead (FR-028).
3. **Given** a pool agent `build-17` that is currently online, **When** another machine enrolls requesting the same name, **Then** the enrollment is refused with a conflict error and the online agent is not affected.
4. **Given** agent `gpu-07` in pool `helix-gpu-staging`, and pool `helix-gpu` has been configured by an administrator to accept agents from `helix-gpu-staging`, **When** the machine enrolls with a `helix-gpu` token, **Then** it moves to `helix-gpu` and the move is recorded in both pools' Activity; **When** the destination pool does not accept agents from the source pool, **Then** the enrollment is refused with a conflict error.

---

### User Story 6 - Admission hook checks machines against an inventory (Priority: P3)

A pool maintainer points the pool at the team's asset-inventory service so only hosts the inventory knows about can join, and the inventory can add labels (rack/location). They can test the hook from Settings without enrolling a machine.

**Why this priority**: Important for regulated partners (Brightline) but optional for most pools.

**Independent Test**: Configure a hook on an allowed host that allows hostnames starting with `ok-` and adds label `rack-b4`; enroll `ok-1` (succeeds with label `rack-b4`) and `bad-1` (refused with the hook's reason).

**Acceptance Scenarios**:

1. **Given** a hook that answers allow with labels `rack-b4`, **When** a machine enrolls, **Then** the agent's labels include `rack-b4`.
2. **Given** a hook that answers deny with reason "not in CMDB", **When** a machine enrolls, **Then** it is refused with a "forbidden" error carrying that reason, and the refusal appears in Activity.
3. **Given** a hook that does not answer within 10 seconds, **When** the pool is set to *refuse enrollment* if unreachable, **Then** the machine gets a "service unavailable" error; **When** set to *allow enrollment*, **Then** enrollment proceeds without hook labels.
4. **Given** a maintainer who is not an administrator, **When** they enter a hook URL whose host is not on the administrator-maintained list of allowed hook destinations, **Then** the setting is rejected with an explanation; **When** an allowed hook redirects to a host not on the list, **Then** the redirect is not followed and the call is treated as unreachable.
5. **Given** a maintainer on Settings, **When** they press *Test hook*, **Then** they see the status code, response headers and (size-limited) body of the hook's answer to a sample enrollment.
6. **Given** a slow hook (8 s per call), **When** 300 machines enroll concurrently, **Then** enrollments are not serialized behind each other's hook calls.

---

### User Story 7 - Developers discover what pools offer (Priority: P3)

A developer with Overall/Read opens Agent Pools, sees that `arcadia-linux` offers `linux docker node20` and has 12/30 agents online with its utilization, and writes their job's label expression accordingly.

**Why this priority**: Read-only visibility; useful but not required for machines to build.

**Independent Test**: As an Overall/Read user, open the Agent Pools list and a pool's Overview, Agents and Activity tabs and its `api/json`; confirm labels, counts and utilization are shown and no token values, hook secrets or hook response bodies are exposed.

**Acceptance Scenarios**:

1. **Given** an Overall/Read user, **When** they open Agent Pools, **Then** each pool shows its labels and online/ceiling count.
2. **Given** an Overall/Read user, **When** they request a pool's API with `depth=1`, **Then** they receive the Overview, Agents, Bootstrap (with token placeholder) and Activity data (without hook response bodies), and no Tokens data.

---

### User Story 8 - Offline agents are cleaned up automatically (Priority: P3)

Agents that go offline (machine terminated by the autoscaler) are removed after the pool's retention time, unless a maintainer has marked them *Keep*. Maintainers can also disconnect or remove any agent of their pool and run the same operations from the CLI.

**Why this priority**: Hygiene; scale-in otherwise leaves dead nodes, but builds work without it.

**Independent Test**: Set retention to 1 minute, enroll and connect an agent, kill the machine; after ~1 minute the node is gone and Activity records the removal. Repeat with *Keep* set; the node stays.

**Acceptance Scenarios**:

1. **Given** an agent offline longer than the pool retention, not marked *Keep* and not running a build, **Then** it is removed and the removal is recorded in Activity.
2. **Given** a maintainer of pool A, **When** they use `remove-pool-agent A some-node` where `some-node` is not a member of pool A, **Then** the command fails and nothing is removed.

---

### Edge Cases

- **Name clashes with non-pool nodes**: a requested name or hostname equal to an existing manually created or cloud-provisioned node (e.g. `mac-sign-01`), or to the built-in node, never takes over that node; a generated `<pool>-<8 hex>` name is used instead.
- **Invalid names**: names with characters not allowed in node names are normalised (invalid characters → `-`); names that are empty after normalisation fall back to the next source (hostname, then generated name); names longer than 64 characters are truncated.
- **Concurrent enrollments for the same name**: two machines enrolling with the same resolved name at the same time result in exactly one node; the loser either becomes the same returning agent (if the first is still offline) or is refused with a conflict.
- **Ceiling/use limits under concurrency**: many concurrent enrollments never push the pool above its ceiling or a token above its maximum uses; a slot reserved by an enrollment that later fails (hook denial, error) is released.
- **Returning agents and the ceiling**: a returning agent (already in the pool) does not count as an additional agent against the ceiling but does consume a token use.
- **Token use counting on failure**: refused or failed enrollments do not consume a token use.
- **Reserved labels**: a machine, admission hook or maintainer tries to give pool agents a label that is protected (e.g. `release-signing`); the label is dropped (machine/hook) or the setting is rejected (maintainer), and Activity records dropped labels.
- **Malformed requests**: missing/invalid JSON, oversize bodies (> 64 KB), more than 50 labels, labels/facts with invalid characters, non-numeric or out-of-range executors → "bad request" error; no node created, no token use consumed.
- **Executors out of range**: requested executors above the pool's maximum executors per agent are capped/refused (see FR-031).
- **Brute force**: repeated invalid-token requests from one source are throttled.
- **Pool deleted mid-enrollment**: enrollment in progress fails cleanly and leaves no orphan node.
- **Hook answers non-200 or invalid JSON**: treated as unreachable (refuse or allow per pool setting); recorded in Activity.
- **Retention while busy**: an offline-timed-out agent is never removed while a build is still assigned to it.
- **Feature disabled**: with `jenkins.agentpools.enabled=false`, pool pages, the enrollment address and the CLI commands are unavailable; existing pool agents remain ordinary nodes.
- **Controller restart**: pools, tokens (with use counts), memberships, and the Activity log survive a restart; no enrollment can be counted twice or lost.
- **Behind a reverse proxy**: snippets and enrollment responses use the configured controller root URL; if no root URL is configured, the Bootstrap tab shows a warning asking the administrator to set it.

## Requirements *(mandatory)*

### Functional Requirements

#### Pools

- **FR-001**: The system MUST provide an **Agent Pools** management page listing all pools, reachable from Manage Jenkins, from the Nodes page and from the dashboard side panel.
- **FR-002**: Administrators MUST be able to create, edit and delete pools. A pool has: name (unique, URL-safe: letters, digits, `-`, `_`, `.`, not starting with `.`, max 64 characters), description, labels (space-separated), executors per agent (default 1), maximum executors a machine may request (default 8), remote root directory (default `/home/jenkins/agent`, or `C:\jenkins\agent` for Windows machines), agent ceiling, retention in minutes (default 10), optional admission hook (URL, shared secret, behaviour if unreachable — default *refuse*), source pools it accepts moving agents from (default none), and maintainers (users and groups).
- **FR-003**: Pool agents MUST only run builds whose label expression matches them; they MUST never take jobs without a label expression.
- **FR-004**: Each pool MUST have a page with tabs **Overview** (labels, online/ceiling counts, executor utilization over the last 24 h), **Agents**, **Tokens**, **Bootstrap**, **Activity** and **Settings**.
- **FR-005**: Deleting a pool MUST disconnect and remove all of its agents, invalidate all of its tokens, and remove its stored configuration.
- **FR-006**: Pool configuration changes MUST take effect without a restart; label and executor changes apply to existing agents of the pool at the latest on their next enrollment, and pool-label changes apply to existing agents immediately.

#### Permissions

- **FR-007**: Viewing the Agent Pools list, pool Overview, Agents, Bootstrap (without token values) and Activity (without hook response bodies), and the pool's read API, MUST require Overall/Read.
- **FR-008**: Creating and deleting pools, setting the ceiling, the maintainers, the accepted source pools, the list of reserved labels and the list of allowed hook destinations MUST require Overall/Administer.
- **FR-009**: Creating, viewing and revoking tokens; seeing token values in Bootstrap; editing labels, executors, remote root, retention and admission hook; using *Test hook*; seeing hook response details; and disconnecting/removing agents of the pool MUST require being a maintainer of that pool or Overall/Administer — and this MUST be enforced identically in the UI, CLI and HTTP API.
- **FR-010**: Maintainers' powers MUST be limited to their own pool: they cannot act on agents, tokens or settings of other pools, nor on nodes that are not members of their pool.
- **FR-011**: Existing node permissions (Configure, Connect, Disconnect, Delete) MUST continue to apply to pool agents as to any other node. All state-changing UI and API actions other than the enrollment address MUST keep the controller's standard cross-site request forgery protection.

#### Enrollment tokens

- **FR-012**: Maintainers MUST be able to create tokens with a note, an expiry (1 h, 24 h default, or 7 days) and a maximum number of enrollments (1 up to the pool ceiling).
- **FR-013**: Every token MUST expire within at most 7 days; non-expiring tokens MUST NOT be creatable through any interface (UI, CLI, API).
- **FR-014**: A non-default token value MUST be shown in full only once, at creation; afterwards only its first 6 characters, note, creator, creation and expiry time, uses and a *Revoke* action are shown. Stored token values MUST NOT be recoverable from the controller's stored files for non-default tokens.
- **FR-015**: Token values MUST be generated with a cryptographically secure random source and have at least 128 bits of entropy; token checks MUST not leak timing information that helps guess a token.
- **FR-016**: Each pool MUST have exactly one current **default token** (7-day expiry, enrollments up to the ceiling), created with the pool and automatically rotated one day before expiry; the previous default token MUST remain valid until its own expiry unless revoked.
- **FR-017**: Revoking a token MUST stop new enrollments with it immediately; agents already enrolled with it MUST stay connected, and maintainers MUST be able to remove all agents of their pool enrolled with that token in one action.

#### Bootstrap

- **FR-018**: The Bootstrap tab MUST show ready-to-paste snippets for cloud-init, a Kubernetes DaemonSet manifest, a systemd unit and a Windows service, each with a *Copy* button, pre-filled with the configured controller root URL, the pool name and — for maintainers and administrators only — the pool's current default token. Other viewers see a placeholder in place of the token.
- **FR-019**: Each snippet MUST enroll the machine and then start the agent with the returned connection details, without requiring a Jenkins user account on the machine.

#### Enrollment

- **FR-020**: The system MUST offer an enrollment address per pool that accepts a token (as a bearer credential) and a JSON description of the machine: optional name, hostname, os, arch, java version, labels, executors and free-form facts. It MUST NOT require a Jenkins user, a session or a crumb.
- **FR-021**: Enrollment MUST succeed only if the token belongs to the addressed pool, is neither revoked nor expired, and has uses remaining; and the pool is below its ceiling (returning agents of the same pool excepted). Ceiling and token use limits MUST hold exactly even with hundreds of concurrent enrollments.
- **FR-022**: If the pool has an admission hook, enrollment MUST call it before any node is created or modified, and MUST refuse with the hook's reason if the hook denies.
- **FR-023**: On success the system MUST create the agent (or update the returning agent), persist it, increment the token's use count, write an Activity entry, and return the agent name, connection secret, controller URL, an indication to connect over WebSocket, and the work directory. The agent then connects exactly like a manually created inbound agent.
- **FR-024**: Errors MUST be returned as JSON with an error code and message: 400 malformed request; 401 unknown, expired, revoked or wrong-pool token (indistinguishable from each other); 403 hook refused; 409 pool full, token used up, name held by an online agent, or pool move not permitted; 429 throttled; 503 hook unreachable when the pool refuses in that case.
- **FR-025**: Enrollments MUST be processed concurrently; a slow enrollment (e.g. a slow hook) MUST NOT delay others. Only the short steps that reserve ceiling/token capacity and create/update the node may be mutually exclusive.
- **FR-026**: Agent name resolution MUST use the requested name if present, otherwise the hostname, otherwise `<pool>-<8 random hex characters>`, normalised to node-name rules (invalid characters replaced with `-`).
- **FR-027**: **Returning machines**: if the resolved name belongs to an existing agent of the same pool that is offline, the system MUST keep that node (history, workspace paths, statistics), refresh its labels, executors and membership, and return its connection details. No duplicate node is created. If that agent is currently online, enrollment MUST be refused with a conflict and the online agent left untouched.
- **FR-028**: Enrollment MUST NEVER take over, modify or reveal the connection secret of a node that is not a pool agent (manually created nodes, cloud-provisioned nodes, the built-in node). If the requested name or hostname collides with such a node, the system MUST use a generated `<pool>-<8 hex>` name instead and record the collision in Activity.
- **FR-029**: **Moving between pools**: an offline agent of pool A MUST move to pool B on enrollment with a pool B token only if an administrator has configured pool B to accept agents from pool A; otherwise enrollment MUST be refused with a conflict. A move MUST be recorded in both pools' Activity.
- **FR-030**: **Labels**: an agent's labels MUST be the pool's labels plus the machine-reported labels plus hook-provided labels plus `os` and `arch`, refreshed on every enrollment. Labels on the instance-wide **reserved labels** list (maintained by administrators), and any label already carried by a node that is not a pool agent, MUST NOT be assignable to pool agents by machines, hooks or maintainers — unless an administrator explicitly permits that label for that pool. Dropped labels MUST be recorded in Activity.
- **FR-031**: **Executors**: the agent's executors MUST be the requested number if present (1 to the pool's maximum executors per machine; larger values rejected as a bad request), otherwise the pool's executors per agent.
- **FR-032**: The system MUST throttle repeated failed enrollment attempts per source address (default: more than 20 authentication failures per minute from one source are answered with 429).
- **FR-033**: Request size MUST be bounded (body ≤ 64 KB, ≤ 50 labels, ≤ 50 facts, values ≤ 256 characters); facts are stored and shown as plain text, escaped wherever displayed.

#### Admission hook

- **FR-034**: Maintainers MUST be able to configure a hook URL (`http` or `https`), an optional shared secret sent with each call, and the unreachable behaviour (*refuse* default, or *allow*).
- **FR-035**: Hook URLs MUST be restricted to destinations on an administrator-maintained allow list (host or host:port patterns). When a non-administrator saves a hook whose host is not on the list, the save MUST be rejected. Administrators may configure any destination for pools they edit. Hooks are evaluated against the list on every call, including each redirect hop.
- **FR-036**: The hook call MUST send the enrollment description plus the pool name and token note, MUST time out after 10 seconds in total (including redirects), MUST follow at most 3 redirects and only to allowed destinations, MUST NOT send the shared secret to a different host than configured, and MUST honour the controller's proxy settings.
- **FR-037**: The hook answer `{allow, reason, labels}` with status 200 MUST be honoured; any other status, invalid answer or timeout MUST be treated as unreachable.
- **FR-038**: The hook's shared secret MUST be stored encrypted and never displayed back in the UI, API or Activity (only "set/not set").
- **FR-039**: *Test hook* MUST send a sample enrollment to the configured URL (subject to the same destination rules) and show the maintainer the status code, response headers and the first 2 KB of the body.

#### Agents, retention, removal

- **FR-040**: The Agents tab MUST list the pool's agents with name, status, labels, executors, enrolled-at, token note, image fact and last build; maintainers can disconnect, remove, and mark/unmark agents *Keep*.
- **FR-041**: Pool agents MUST be removed automatically after being offline for longer than the pool's retention time, unless marked *Keep* or still assigned a build; removals are recorded in Activity.

#### CLI and API

- **FR-042**: The CLI MUST offer `list-agent-pools`, `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]` (prints the token once), `revoke-enrollment-token <pool> <token-prefix>` (fails if the prefix is ambiguous) and `remove-pool-agent <pool> <agent>`, with the permissions of FR-007–FR-010.
- **FR-043**: Pool data MUST be readable via the controller's standard JSON/XML API at the pool's address; deeper levels include Agents, Bootstrap, Activity and — for maintainers/administrators only — Tokens data. Token values (other than the default token, for maintainers), hook secrets and hook response bodies MUST NOT appear for Overall/Read-only callers.

#### Activity, metrics, rollout

- **FR-044**: Each pool MUST keep an Activity log of the last 5,000 entries: enrollments (agent, token note, token creator, source address, reported facts), refusals with reason, hook calls (status, latency; first 2 KB of non-2xx or unparseable bodies visible to maintainers/administrators only), token creation and revocation, agent removal, pool moves, name collisions and dropped labels. The log survives restarts.
- **FR-045**: The system MUST publish metrics: enrollments per minute, refusals by reason, hook latency, agents per pool, time from enrollment to first build.
- **FR-046**: The feature MUST ship enabled with an empty pool list, and MUST be fully hidden (pages, enrollment address, CLI commands) when the system property `jenkins.agentpools.enabled=false` is set.

### Key Entities *(include if feature involves data)*

- **Agent Pool**: an instance-level, named group of self-enrolling agents; owns labels, executors per agent, max executors per machine, remote root, ceiling, retention, admission hook settings, accepted source pools, maintainers, tokens, Activity log.
- **Enrollment Token**: a short-lived credential of one pool: identifier, prefix (first 6 characters), protected value, note, creator, creation and expiry time, maximum uses, use count, revoked flag, default-token flag.
- **Pool Membership**: the marker that makes an ordinary node a pool agent: pool, enrolling token, enrolled-at, last reported facts, *Keep* flag.
- **Pool Agent**: an ordinary inbound permanent agent carrying a Pool Membership; appears in Nodes and is matched by label expressions like any other agent.
- **Admission Hook**: per-pool external check: URL, encrypted shared secret, unreachable behaviour.
- **Activity Entry**: a timestamped record of a pool event (type, actor or token, source address, details).
- **Instance-wide pool settings**: reserved labels list and allowed hook destinations list, maintained by administrators.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A machine with a valid token is online and able to accept builds within 60 seconds of starting the enrollment snippet, with no administrator action.
- **SC-002**: 300 concurrent enrollments against one pool all complete within 60 seconds on an 8-vCPU reference controller, and enrollment without a hook completes within 500 ms for 95% of requests.
- **SC-003**: Under any number of concurrent enrollments, the number of agents in a pool never exceeds its ceiling and no token is used more times than its maximum (0 violations in a 1,000-request concurrency test).
- **SC-004**: A user without Overall/Administer who is a pool maintainer can complete every day-to-day task (create/revoke token, edit labels/hook/retention, remove agents) for their pool; a non-maintainer can complete none of them (100% of permission tests pass).
- **SC-005**: 0 cases in security tests where enrollment modifies a non-pool node, reveals a non-pool node's secret, assigns a reserved label, or where a non-maintainer obtains a token value or hook response body.
- **SC-006**: Re-enrolling a machine with the same name 10 times leaves exactly one node with intact build history.
- **SC-007**: Median time-to-agent for design partners is under 2 minutes by May 2027; `agents/provisioning` support tickets fall 50% within six months of the LTS release; 30% of Swarm users migrate within a year.

## Assumptions

- **No non-expiring tokens.** The PRD's CLI option `--ttl 0` (non-expiring token) contradicts goal G4 ("every token expires, at most 7 days"). G4 wins: `--ttl 0` is rejected. Autoscaling groups use the automatically rotating default token instead.
- **Returning-machine takeover is limited to the same pool's offline agents.** FR-14 of the PRD as written would let anyone holding any pool's token claim any existing node by name (e.g. the `release-signing` Macs) and receive its connection secret. We restrict reuse to offline agents of the same pool; collisions with non-pool nodes get a generated name; online agents cannot be displaced.
- **Pool moves require administrator opt-in on the destination pool.** Otherwise a maintainer of one pool could pull agents out of another team's pool. Helix's staging→production promotion works by configuring `helix-gpu` to accept agents from `helix-gpu-staging`.
- **Reserved labels.** Since machine-reported and hook-provided labels are unauthenticated claims, and maintainers are not administrators, labels that route sensitive jobs (e.g. `release-signing`) must not be claimable. Labels carried by any non-pool node are protected automatically; administrators can add more and grant exceptions per pool.
- **Default token visibility.** The default token is shown only to maintainers and administrators on the Bootstrap tab and API; Overall/Read users see a placeholder. Because it must be re-displayable, it is stored encrypted rather than one-way hashed; other tokens are stored only in non-recoverable form.
- **Hook destinations are allow-listed by administrators.** Because maintainers are not administrators and the hook (plus *Test hook*, which shows the full response) would otherwise let them make the controller fetch arbitrary internal addresses, hook URLs must match an administrator-maintained allow list, enforced on every redirect hop. Hook response bodies are shown only to maintainers/administrators.
- **Activity visibility.** Overall/Read users see Activity entries (including source addresses and facts, which are operational, not secret) but not hook response bodies.
- **Throttling and limits** (20 auth failures/min/source, 64 KB body, 50 labels/facts, max 8 executors per machine by default, 64-character names) are reasonable defaults chosen for this spec and configurable where noted.
- **Token use counting**: only successful enrollments consume a use; returning agents consume a use but not ceiling capacity.
- Open questions from the PRD are resolved as out of scope for v1: no cost estimates, no per-pool maintenance mode (revoking tokens or lowering the ceiling serves that purpose), no Ansible snippet, no label autocompletion in job configuration.
- Out of scope (PRD non-goals): replacing cloud plugins, changes to the agent connection protocol or agent→controller access rules, folder-scoped pools, autoscaling decisions.
- Enrolled agents connect over the existing inbound WebSocket transport; until remoting 3300 ships `-enroll`, snippets use a plain HTTP client plus the existing agent launch options.
- Controller root URL is configured; enrollment responses and snippets use it, which makes the feature work behind reverse proxies and TLS termination.
- No new plugin dependencies; the feature ships in Jenkins core.
