# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: `001-agent-pool-enrollment`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Agent Pools & Self-Enrollment' (v1.2): let teams own a pool of build agents and let machines join that pool on their own with an enrollment token, so a new VM, container or physical host is building jobs a minute after it boots, without a Jenkins administrator creating a node by hand."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A machine joins a pool with a token and runs builds (Priority: P1)

An administrator creates a pool (for example `helix-gpu`) with labels and an agent ceiling. A machine that has a valid enrollment token for that pool calls the enrollment endpoint once at boot. It gets back what it needs to connect, connects as an ordinary inbound agent, and starts taking builds whose label expressions match it. No administrator creates a node by hand.

**Why this priority**: This is the core value (goal G1). Without it nothing else in the feature matters, and on its own it already replaces Swarm and the admin-token boot scripts for the simplest case.

**Independent Test**: Create a pool and a token, run a shell script that enrolls with the token and starts the agent, then run a Freestyle job and a Pipeline job restricted to a pool label. Both builds run on the enrolled agent.

**Acceptance Scenarios**:

1. **Given** pool `helix-gpu` with labels `gpu linux-gpu`, ceiling 40 and a valid token, **When** a machine enrolls with hostname `ip-10-4-17-22`, os `linux` and arch `amd64`, **Then** an agent named `ip-10-4-17-22` appears on the Nodes page and in the pool's Agents tab, and the response contains its name, connection secret, controller URL, `webSocket: true` and work directory.
2. **Given** the enrolled agent has connected, **When** a job restricted to `gpu && linux` is queued, **Then** it runs on the enrolled agent.
3. **Given** the enrolled agent is online, **When** a job with no label expression is queued, **Then** it never runs on the pool agent.
4. **Given** a machine presents an unknown, expired or revoked token, or a token from another pool, **When** it enrolls, **Then** it receives 401 with a JSON error body and no node is created.
5. **Given** a pool already holds as many agents as its ceiling, **When** another machine enrolls, **Then** it receives 409 (`pool_full`) and no node is created.
6. **Given** a single-use token has been used once, **When** a second machine enrolls with it, **Then** it receives 409 (`token_used_up`).

---

### User Story 2 - Team runs its own pool without Administer (Priority: P1)

An administrator names users and groups as a pool's maintainers. From then on, maintainers who hold only Overall/Read create and revoke tokens, edit the pool's day-to-day settings and remove the pool's agents. They cannot change anything an administrator controls, and they cannot touch other pools or nodes outside their pool.

**Why this priority**: Goal G2. This is the main reason design partners give for wanting the feature in core, and it decides the permission model that every other story relies on.

**Independent Test**: Make a non-admin user maintainer of pool A only. Check that they can create and revoke tokens and edit settings on A. Check that they are refused, in both UI and CLI, when they try to change A's ceiling, maintainers or permitted labels, touch pool B, or remove a node that is not in A.

**Acceptance Scenarios**:

1. **Given** user `lena` is a maintainer of `mobile-mac` and holds only Overall/Read, **When** she creates a 24-hour single-use token, **Then** the full token value is shown to her once, and afterwards the Tokens tab lists only its note, first 6 characters, creator, created/expiry times and use count.
2. **Given** `lena` is a maintainer of `mobile-mac`, **When** she submits a change to the pool's ceiling, maintainers, permitted labels or name, by crafted request or by CLI, **Then** the change is refused and nothing is saved.
3. **Given** `lena` is not a maintainer of `arcadia-linux`, **When** she tries to see its Tokens tab, create or revoke its tokens, or remove its agents, **Then** she is refused.
4. **Given** `lena` maintains `mobile-mac`, **When** she runs `remove-pool-agent mobile-mac mac-sign-01` and `mac-sign-01` is a manually created node that is not in the pool, **Then** the command fails and the node is untouched.
5. **Given** a token is revoked, **When** a machine enrolls with it, **Then** it is refused immediately. Agents enrolled earlier with that token stay connected until a maintainer uses *Remove agents enrolled with this token*.

---

### User Story 3 - Copy a Bootstrap snippet into a launch template (Priority: P2)

A maintainer opens the pool's Bootstrap tab and copies a ready-made snippet (cloud-init, Kubernetes DaemonSet, systemd unit or Windows service). The snippet already contains the controller URL, the pool name and the pool's current default token. Every machine started from the template enrolls itself.

**Why this priority**: Removes the last manual step for autoscaling groups (user story 2 in the PRD). It depends on Story 1.

**Independent Test**: As a maintainer, copy the cloud-init snippet and run it on a clean Linux VM. The VM shows up as a connected agent of the pool. As a non-maintainer reader, open the same tab: no token value is shown.

**Acceptance Scenarios**:

1. **Given** a pool was just created, **When** a maintainer opens Bootstrap, **Then** four snippets are shown, each with a *Copy* button and each pre-filled with the controller URL, pool name and current default token.
2. **Given** a user with only Overall/Read who is not a maintainer, **When** they open Bootstrap, **Then** they see the snippets with a placeholder where the token would be, and nowhere on the page, in its API data or in its source can they find any token value.
3. **Given** the default token expires in less than one day, **When** the automatic rotation runs, **Then** a new default token is created and shown in Bootstrap, and the previous default token keeps working until its own expiry.

---

### User Story 4 - Machine-reported capabilities become labels (Priority: P2)

The machine image reports its capabilities (for example `docker`, `cuda12`, `node20`) when it enrolls. Those labels are added to the agent and refreshed on every enrollment, so a new image version updates the agent's labels without anyone editing Jenkins. Only labels the administrator has permitted for the pool are accepted, so a pool cannot claim scarce labels that belong to other teams, such as `release-signing`.

**Why this priority**: The main ask from Helix Biotech (PRD user story 4). The administrator bound is what makes it safe to give label control to teams and machines.

**Independent Test**: Give pool `helix-gpu` permitted label patterns `cuda* docker node*`. Enroll with reported labels `cuda12 docker release-signing`. The agent gets `cuda12` and `docker` but not `release-signing`, and the Activity entry records the dropped label.

**Acceptance Scenarios**:

1. **Given** pool labels `gpu` and permitted patterns `cuda* docker node*`, **When** a machine reports `docker cuda12 node20`, os `linux` and arch `amd64`, **Then** the agent's labels are exactly `gpu docker cuda12 node20 linux amd64`.
2. **Given** an agent enrolled with `cuda12`, **When** the same machine re-enrolls reporting `cuda124` instead, **Then** its labels contain `cuda124` and no longer contain `cuda12`.
3. **Given** a machine (or the admission hook) reports `release-signing` and the pool's permitted patterns do not match it, **When** it enrolls, **Then** that label is not applied, enrollment still succeeds and the Activity entry lists the dropped label.
4. **Given** a maintainer edits the pool labels, **When** they add a label that the pool's permitted patterns do not match, **Then** the save is refused with a message naming the label.
5. **Given** a machine reports os `release-signing`, **When** it enrolls, **Then** no os label is added, because os and arch labels come only from a fixed list of known values.

---

### User Story 5 - Rebuilt machines rejoin as the same agent; hosts move between pools (Priority: P2)

A VM rebuilt from a fresh disk with the same hostname enrolls again and becomes the same agent, with the same build history, instead of leaving a dead `build-17` behind and creating `build-17-2`. A host moves from `helix-gpu-staging` to `helix-gpu` when its image starts carrying the other pool's token, but only if the source pool allows moves to that destination. No enrollment can take over a node outside the pool or an agent that is currently connected.

**Why this priority**: PRD user story 7 and FR-14/FR-15. Matching on name is also the riskiest part of the feature: connection credentials are derived from the agent name, so handing them out for the wrong name hands over that node.

**Independent Test**: Enroll `build-17`, disconnect it, enroll again with the same name: there is one node and its history is kept. Enroll with name `mac-sign-01` (a manual node): refused. Enroll with the name of a connected pool agent: refused. Configure staging→prod moves and re-enroll a staging host with a prod token: the node moves and both pools log the move.

**Acceptance Scenarios**:

1. **Given** offline pool agent `build-17` in pool `arcadia-linux`, **When** a machine enrolls into `arcadia-linux` with hostname `build-17`, **Then** the existing node is kept with its build history, its labels, executors and membership details are refreshed, and its connection details are returned. No second node is created.
2. **Given** pool agent `build-17` is currently connected, **When** another machine enrolls with the name `build-17`, **Then** it receives 409 (`name_in_use`) and the connected agent is not affected.
3. **Given** a manually created node `mac-sign-01` that is not in any pool, or the built-in node, **When** a machine with any pool token requests that name, **Then** it receives 409 (`name_conflict`), no connection details are returned and the node is unchanged.
4. **Given** `helix-gpu-staging` lists `helix-gpu` as an allowed move destination, and offline agent `gpu-07` is in `helix-gpu-staging`, **When** `gpu-07` enrolls with a `helix-gpu` token, **Then** it becomes a member of `helix-gpu` (its labels and settings are recomputed from that pool) and both pools' Activity record the move.
5. **Given** pool `team-b` is not an allowed move destination of `team-a`, **When** a machine with a `team-b` token enrolls with the name of an agent in `team-a`, **Then** it receives 409 (`name_conflict`) and the agent stays in `team-a`.
6. **Given** two machines enroll with the same new name at the same moment, **When** both requests are processed, **Then** exactly one node exists afterwards and the other request receives 409.

---

### User Story 6 - Admission hook checks machines against an inventory (Priority: P3)

A maintainer points the pool at the team's asset inventory. Before a machine joins, Jenkins asks the hook whether to allow it, and the hook can add labels such as the rack. The maintainer uses *Test hook* to debug the integration without enrolling a machine.

**Why this priority**: Required by Brightline Insurance (CMDB check before joining) and PRD user story 5, but pools work without it.

**Independent Test**: Run a stub hook on an administrator-permitted host. Set it on the pool. Enroll a known host (allowed, gets `rack-b4`) and an unknown host (refused with 403 and the hook's reason). Stop the stub and enroll again (503 under the default policy).

**Acceptance Scenarios**:

1. **Given** a hook that answers `{ "allow": true, "labels": ["rack-b4"] }` and permitted patterns that include `rack-*`, **When** a machine enrolls, **Then** it is admitted and has the label `rack-b4`.
2. **Given** a hook that answers `{ "allow": false, "reason": "not in CMDB" }`, **When** a machine enrolls, **Then** it receives 403 with message `not in CMDB`, no node is created, and the token's use count and the pool's agent count are unchanged.
3. **Given** the hook does not answer within 10 seconds or cannot be reached, and the pool policy is *refuse enrollment* (the default), **When** a machine enrolls, **Then** it receives 503. With policy *allow enrollment*, it is admitted without hook labels.
4. **Given** a maintainer sets a hook URL whose host is not on the administrator's list of permitted hook hosts, or which points at a loopback or link-local address (such as a cloud metadata service), **When** they save or press *Test hook*, **Then** the URL is refused, and no request is sent.
5. **Given** a permitted hook host answers with a redirect to a host that is not permitted, **When** the hook is called, **Then** the redirect is not followed and the call counts as unreachable.
6. **Given** a maintainer presses *Test hook*, **When** the hook responds, **Then** the maintainer sees the status code, the latency, the parsed decision and up to the first 2 KB of the response body. Users who are not maintainers or administrators never see hook response bodies, in Settings or in Activity.

---

### User Story 7 - Developers browse pools to write label expressions (Priority: P3)

A developer with Overall/Read opens **Agent Pools**, sees that `arcadia-linux` offers `linux docker node20` and has 12/30 agents online and how busy they are, and writes a matching label expression.

**Why this priority**: PRD user story 6. It is read-only, adds no risk, and is valuable once pools exist.

**Independent Test**: As a read-only user, open the Agent Pools list and a pool's Overview, Agents and Activity tabs. Labels, online/ceiling counts and 24 h utilization are visible. The Tokens and Settings tabs, token values and hook secrets are not.

**Acceptance Scenarios**:

1. **Given** a user with Overall/Read, **When** they open the Agent Pools page, **Then** every pool is listed with description, labels and online/ceiling counts.
2. **Given** the same user, **When** they open a pool, **Then** they can see Overview (labels, online/ceiling, executor utilization over the last 24 h), Agents, Bootstrap (without token values) and Activity (without hook response bodies), and they cannot see Tokens or Settings.
3. **Given** a user without Overall/Read, **When** they request any pool page or pool API, **Then** they are refused.

---

### User Story 8 - Offline agents are cleaned up automatically (Priority: P3)

Pool agents that stay offline longer than the pool's retention time (default 10 minutes) are removed automatically, unless a maintainer has marked them *Keep*. Maintainers can also disconnect or remove agents themselves.

**Why this priority**: Without cleanup, autoscaling scale-ins leave dead nodes behind and fill the ceiling.

**Independent Test**: Set retention to 1 minute. Enroll two agents and mark one *Keep*. Stop both. After a little more than a minute, only the *Keep* agent remains, and Activity records the removal.

**Acceptance Scenarios**:

1. **Given** retention of 10 minutes, **When** a pool agent has been offline for more than 10 minutes and is not marked *Keep*, **Then** it is removed and the removal appears in Activity.
2. **Given** an agent marked *Keep*, **When** it stays offline beyond retention, **Then** it is not removed.
3. **Given** an agent was removed by retention, **When** its machine enrolls again, **Then** it is enrolled as a new agent with the same name, subject to the ceiling and token checks.

---

### User Story 9 - Automate pools from the CLI and the API (Priority: P3)

Platform teams list pools, create and revoke tokens and remove agents from the CLI. Terraform and dashboards read pool state from the pool's JSON/XML API.

**Why this priority**: Needed by automation-heavy partners. It reuses the permissions and behavior defined above.

**Independent Test**: As a maintainer, run each CLI command against the pool. Then read `api/json` and `api/json?depth=1` as a maintainer and as a reader, and check which fields each one sees.

**Acceptance Scenarios**:

1. **Given** a maintainer, **When** they run `create-enrollment-token helix-gpu --uses 50 --ttl 7d --note asg-2026-48`, **Then** the token is printed once and appears in the Tokens tab with creator, note and the 50-use limit.
2. **Given** any user, **When** they run `create-enrollment-token` with `--ttl 0` or a TTL longer than 7 days, **Then** the command fails with a message stating the 7-day maximum.
3. **Given** a token prefix that matches more than one token of the pool, **When** a maintainer runs `revoke-enrollment-token`, **Then** nothing is revoked and the command lists the matching tokens by note.
4. **Given** a reader, **When** they read `api/json?depth=1`, **Then** pool, agent and activity data is returned, without token metadata, token values, the hook secret, connection secrets or hook response bodies. A maintainer also gets token metadata (never token values).

---

### Edge Cases

- **Burst of 300 concurrent enrollments**: all requests are handled in parallel. The ceiling and each token's use limit are never exceeded, even under concurrency. A slow hook call for one machine does not delay the others.
- **Refused or failed enrollment after a slot was reserved** (hook refusal, hook unreachable, name conflict, save failure): the reserved ceiling slot and token use are released, so failures do not use up the token or the pool.
- **Re-enrollment of an existing pool agent**: counts against the token's use limit, because it issues connection details. It does not count as an additional agent against the ceiling.
- **Token expires or is revoked during an in-flight enrollment**: the request that already passed the token check completes. Any later request is refused.
- **Requested name is empty, too long or only invalid characters**: invalid characters are replaced with `-`. If the result is empty or reserved (such as `built-in`), the name falls back to hostname, and then to `<pool>-<8 random hex>`.
- **Malformed request body**, unknown pool, oversized body, too many labels or facts, or executors outside 1–100: 400 with a JSON error. An unknown pool returns the same 401 as an unknown token, so pool names cannot be discovered through the endpoint.
- **Many failed token attempts from one source**: further attempts from that source are temporarily refused with 429 and logged.
- **Machine-reported values that contain markup** (name, labels, facts, hook reason, token note): shown as plain text everywhere, never interpreted as HTML.
- **Pool deleted while agents are building**: running builds on its agents are aborted as with any node removal, all tokens are revoked and the Activity log is kept for administrators to review until the pool's data is deleted.
- **Ceiling lowered below the current agent count**: existing agents stay; new enrollments are refused until the count drops below the new ceiling.
- **Retention timer and re-enrollment at the same moment**: the agent is either removed and re-enrolled as new, or kept and refreshed. Two nodes with the same name never exist.
- **Feature disabled** with the system property: pool pages, CLI commands, API and the enrollment endpoint all respond as if they do not exist. Existing pool agents stay as ordinary nodes.
- **Maintainer leaves the team**: removing the user or group from the pool's maintainers takes effect immediately for that pool's pages, CLI and API.

## Requirements *(mandatory)*

### Functional Requirements

#### Pools

- **FR-001**: The system MUST provide an **Agent Pools** page under Manage Jenkins that lists all pools. The page is also reachable from the Nodes page and from the dashboard side panel for users with Overall/Read.
- **FR-002**: Administrators MUST be able to create, edit and delete pools. A pool has: name, description, labels (space-separated), executors per agent (default 1), remote root directory (default `/home/jenkins/agent`; `C:\jenkins\agent` for Windows machines), agent ceiling, **permitted label patterns**, **allowed move destinations**, retention minutes (default 10), admission hook URL (optional), hook shared secret (optional), hook-unreachable policy (default *refuse enrollment*), and maintainers (users and groups).
- **FR-003**: Pool names MUST be 1–64 characters of lowercase letters, digits, `-` and `_`, starting with a letter or digit, and unique.
- **FR-004**: Only administrators MUST be able to set or change a pool's name, ceiling, maintainers and permitted label patterns, or create or delete a pool. These rules MUST be enforced on the server for every channel (UI form, crafted request, CLI, API), not only by hiding controls.
- **FR-005**: Maintainers and administrators MUST be able to edit a pool's description, labels, executors per agent, remote root directory, retention, admission hook settings and allowed move destinations.
- **FR-006**: Every pool label, whether set by a maintainer or an administrator, MUST match the pool's permitted label patterns. A save with a non-matching label MUST be refused with a message naming that label. Each label MUST also be a valid single Jenkins label (no whitespace or label-expression operators).
- **FR-007**: Pool agents MUST use the usage mode *Only build jobs with label expressions matching this node*, so they never run jobs without a label expression.
- **FR-008**: Each pool MUST have a page with tabs **Overview**, **Agents**, **Tokens**, **Bootstrap**, **Activity** and **Settings**. Overview shows labels, online/ceiling counts and executor utilization over the last 24 hours.
- **FR-009**: Deleting a pool MUST revoke all of its tokens, disconnect and remove all of its agents, and stop all of its enrollment and hook activity. Confirmation is required.
- **FR-010**: Pool configuration changes MUST take effect without a restart. Changes to labels, executors and remote root apply to agents at their next enrollment. Changes to ceiling, retention, hook and permissions apply immediately.

#### Enrollment tokens

- **FR-011**: Maintainers and administrators MUST be able to create tokens with a note, an expiry of 1 hour, 24 hours (default) or 7 days, and a maximum number of enrollments from 1 up to the pool ceiling.
- **FR-012**: Every token MUST expire, at most 7 days after creation. Requests for non-expiring tokens (including CLI `--ttl 0`) or longer lifetimes MUST be refused.
- **FR-013**: Token values MUST be generated with at least 256 bits of randomness and carry a recognizable prefix so leaked tokens can be found by secret scanners. They MUST be stored in a form from which the value cannot be recovered. The only exception is the pool's current default token (FR-015), which is stored encrypted. Token values MUST be compared in a way that does not leak timing information.
- **FR-014**: A token value MUST be shown in full only once, when it is created. Afterwards the Tokens tab shows note, first 6 characters, creator, created and expiry times, uses / maximum and a *Revoke* button.
- **FR-015**: Each pool MUST have exactly one current **default token**. It is created with the pool, expires after 7 days, allows unlimited enrollments up to the ceiling, and is rotated automatically one day before it expires. The previous default token stays valid until its own expiry. When a maintainer revokes the current default token, a new one MUST be created immediately.
- **FR-016**: Revoking a token MUST stop new enrollments with it immediately. Agents already enrolled with it stay. The Agents tab MUST offer *Remove agents enrolled with this token*, which removes only agents that are currently in this pool and were last enrolled with that token.
- **FR-017**: The Tokens tab and token metadata MUST be visible only to the pool's maintainers and administrators.

#### Bootstrap

- **FR-018**: The Bootstrap tab MUST show snippets for cloud-init, a Kubernetes DaemonSet manifest, a systemd unit and a Windows service (PowerShell), each with a *Copy* button. Each snippet calls the enrollment endpoint and starts the agent with the values it returns.
- **FR-019**: For maintainers and administrators, the snippets MUST be pre-filled with the controller URL, the pool name and the current default token. For every other user, the token MUST be replaced by a placeholder and the token value MUST NOT be anywhere in the response.

#### Enrollment

- **FR-020**: The system MUST provide an enrollment endpoint per pool. It accepts an HTTP POST with the token as a bearer credential and a JSON body containing optional `name`, `hostname`, `os`, `arch`, `java`, `labels`, `executors` and `facts`. It needs no Jenkins user account, session or CSRF crumb. The endpoint MUST act only with the authority the token grants, and MUST ignore any browser session or user credentials sent with the request.
- **FR-021**: Enrollment MUST perform, in order:
  1. Validate the token: it belongs to this pool and is not revoked, expired or used up.
  2. Reserve one token use, and one ceiling slot if the enrollment will add a new agent to the pool.
  3. Call the admission hook if one is configured.
  4. Resolve the agent name.
  5. Create or update the agent.
  6. Record the Activity entry.
  7. Return `name`, `secret`, `url`, `webSocket: true` and `workDir`.

  If any step after the reservation fails, the reservation MUST be released.
- **FR-022**: The ceiling and per-token use limits MUST hold exactly under concurrent enrollments. Concurrent requests MUST still be processed in parallel: no request waits for another request's admission hook call.
- **FR-023**: Agent name: the request's `name` if present, otherwise `hostname`, otherwise `<pool>-<8 random hex>`. The name is normalized to Jenkins node-name rules (invalid characters replaced with `-`) and limited to 64 characters. Reserved names (including the built-in node) are never used.
- **FR-024 (Returning machine)**: If a node with the resolved name exists, is a member of this pool and is not currently connected, the enrollment MUST update that node (keeping build history, workspace paths and statistics), refresh its labels, executors and membership details, and return its connection details. No duplicate node is created.
- **FR-025 (Name protection)**: The enrollment MUST be refused with 409 and MUST NOT return connection details in these cases:
  - the resolved name belongs to a node that is not a pool agent;
  - the name belongs to an agent of another pool that does not list this pool as an allowed move destination;
  - the name belongs to a pool agent that is currently connected.
- **FR-026 (Move between pools)**: If the resolved name belongs to an offline agent of a pool that lists this pool as an allowed move destination, the agent MUST move into this pool. Its labels, executors and settings are recomputed from this pool, and the move is recorded in both pools' Activity. Moves count against the destination's ceiling and the token's uses.
- **FR-027 (Labels)**: An enrolled agent's labels MUST be the union of:
  - the pool's labels;
  - the machine-reported `labels` that match the permitted patterns;
  - hook-returned labels that match the permitted patterns;
  - the `os` and `arch` values, but only when they come from a fixed list of known values (for example `linux`, `windows`, `macos`, `freebsd`, `amd64`, `arm64`, `aarch64`, `x86`, `ppc64le`, `s390x`).

  Labels are recomputed on every enrollment and replace the previous set. Labels that are dropped MUST be listed in the Activity entry.
- **FR-028**: Executors MUST be the request's `executors` if present (an integer from 1 to 100), otherwise the pool's executors per agent.
- **FR-029**: Errors MUST return JSON `{ "error": "<code>", "message": "…" }` with these statuses:

  | Status | Meaning |
  |---|---|
  | 400 | Malformed or oversized request |
  | 401 | Unknown, expired or revoked token, or unknown pool |
  | 403 | Hook refused |
  | 409 | Pool full, token used up, name conflict or name in use |
  | 429 | Too many failed attempts |
  | 503 | Hook unreachable and policy is *refuse* |

  Error messages MUST NOT reveal token values or whether a pool exists.
- **FR-030**: The endpoint MUST limit request size: body at most 64 KB, at most 64 labels of at most 64 characters each, at most 32 facts with keys of at most 64 and values of at most 256 characters.
- **FR-031**: The endpoint MUST temporarily throttle sources that produce repeated token failures. This MUST NOT throttle successful enrollments from the same source, because a scale-out often comes through one NAT address.
- **FR-032**: Connection details MUST use the controller's configured root URL, so enrollment works behind reverse proxies and TLS termination.

#### Admission hook

- **FR-033**: When a pool has a hook URL, the system MUST send it the enrollment request fields plus `pool` and `tokenNote`, and expect `{ "allow", "reason", "labels" }`. `allow: false` refuses enrollment with 403 and the hook's reason. The call times out after 10 seconds. An unreachable or timed-out hook, or an unparseable answer, is handled according to the pool's policy: *refuse* (503, the default) or *allow* (admit without hook labels).
- **FR-034**: Hook URLs MUST use `http` or `https`, and their host MUST be on the list of permitted admission hook hosts. Only administrators manage this list, globally. Addresses that resolve to loopback, link-local (including cloud metadata services) or unspecified addresses MUST always be refused. These checks MUST apply when the URL is saved, when it is tested and on every call, including after DNS resolution.
- **FR-035**: The system MUST follow at most 5 redirects, and only to targets that pass the same checks as FR-034. A redirect that fails the checks counts as unreachable.
- **FR-036**: The hook shared secret MUST be stored encrypted and sent in the `X-Jenkins-Pool-Secret` header only over `https`. It MUST never be shown again in the UI or in any API output; the form shows only whether a secret is set.
- **FR-037**: *Test hook* MUST be available only to maintainers and administrators, only as a POST with CSRF protection. It sends a clearly marked sample enrollment and shows the status code, latency, the parsed decision and at most the first 2 KB of the response body. Hook response headers are not shown.
- **FR-038**: Hook response bodies recorded in Activity (non-2xx or unparseable answers, first 2 KB) MUST be visible only to maintainers and administrators.

#### Agents, retention and removal

- **FR-039**: The Agents tab MUST list each pool agent with name, status, labels, executors, enrolled-at time, token note, the `image` fact and last build. Maintainers and administrators MUST be able to disconnect, remove and mark/unmark *Keep* on agents of that pool only.
- **FR-040**: The system MUST remove a pool agent after it has been offline for longer than the pool's retention time, unless the agent is marked *Keep*.
- **FR-041**: Pool agents MUST remain ordinary agents. They appear on the Nodes page and in existing APIs, run Freestyle and Pipeline builds, and the existing Computer permissions (Configure, Connect, Disconnect, Delete) apply to them as to any agent. Being a pool maintainer MUST NOT grant any permission on nodes outside the maintainer's pools.

#### Activity, metrics, CLI and API

- **FR-042**: Each pool MUST keep an Activity log of the last 5,000 entries. It records:
  - enrollments: agent, token note, token creator, source address, reported facts, dropped labels;
  - refusals with reason;
  - hook calls: status, latency and, for maintainers only, the body excerpt;
  - token creation, rotation and revocation, with the acting user;
  - agent removals, with the acting user or "retention";
  - pool moves;
  - setting changes, with the acting user.

  Token values and secrets MUST never be written to Activity.
- **FR-043**: The system MUST publish, through the existing metrics mechanisms: enrollments per minute, refusals by reason, hook latency, agents per pool and time from enrollment to first build.
- **FR-044**: The system MUST provide these CLI commands, with the same permissions as the UI:
  - `list-agent-pools`
  - `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`
  - `revoke-enrollment-token <pool> <token-prefix>` (refused when the prefix is ambiguous)
  - `remove-pool-agent <pool> <agent>` (refused when the agent is not in that pool)
- **FR-045**: Each pool MUST expose its page data as JSON and XML API. Depth 1 includes Agents, Bootstrap (with the token placeholder) and Activity data; maintainers and administrators additionally get token metadata and hook body excerpts. Token values, hook secrets and agent connection secrets MUST never appear in API output.
- **FR-046**: Every state-changing UI action (create, edit or delete a pool; create or revoke a token; test the hook; disconnect, remove or *Keep* an agent) MUST require POST and the usual CSRF protection. The only exemption is the enrollment endpoint (FR-020).
- **FR-047**: Setting the system property `jenkins.agentpools.enabled=false` MUST hide the feature entirely: pages, links, CLI commands, API and enrollment endpoint. With the feature hidden, the enrollment endpoint MUST answer 404.

### Key Entities

- **Agent Pool**: An instance-level group of self-enrolling agents owned by a team.
  - Settings maintainers may edit: description, labels, executors per agent, remote root, retention, admission hook settings, allowed move destinations.
  - Settings only administrators may change: name, ceiling, permitted label patterns, maintainers.
  - It has its own tokens, member agents and Activity log.
- **Enrollment Token**: A short-lived credential that lets machines join one pool. Attributes: pool, prefix, note, creator, created and expiry times, maximum uses, current uses, revoked flag, default-token flag. Its value is never recoverable, except for the pool's current default token, which is stored encrypted.
- **Pool Membership** (on an agent): Marks an ordinary agent as belonging to a pool. Records the pool, the token last used, the enrolled-at time, the last reported facts, the *Keep* flag, and the labels the machine and hook contributed.
- **Admission Hook**: A pool's optional external decision service: URL, encrypted shared secret, unreachable-policy. It is restricted to administrator-permitted hosts.
- **Permitted Admission Hook Hosts**: A global, administrator-managed list of hosts that hook URLs may target.
- **Activity Entry**: A timestamped record of an enrollment, refusal, hook call, token event, removal, move or settings change, with the acting user or token and the details listed in FR-042.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A machine with a valid token is connected and able to start a matching build within 60 seconds of beginning enrollment, with no administrator action.
- **SC-002**: 300 concurrent enrollment requests against one pool all complete within 60 seconds on a reference controller with 8 vCPUs. The number of agents never exceeds the ceiling, and no token is used more times than its maximum.
- **SC-003**: Without an admission hook, 95% of enrollment requests complete in under 500 ms.
- **SC-004**: One admission hook call taking the full 10 seconds adds no more than 1 second to concurrent enrollments for other machines.
- **SC-005**: A pool maintainer without Overall/Administer can do every day-to-day task (tokens, labels, hook, retention, agent removal) on their pool. In permission tests, 100% of attempts to change administrator-only settings, other pools or non-pool nodes are refused.
- **SC-006**: In security tests, 0 enrollments obtain connection details for a node that is not in the pool or is currently connected, 0 token values are exposed to non-maintainers (pages, API, Activity, error messages), and 0 hook calls reach hosts outside the permitted list or loopback/link-local addresses.
- **SC-007**: A rebuilt machine that re-enrolls with the same name keeps 100% of its prior build history, and creates no duplicate node.
- **SC-008**: Median time-to-agent for design partners is under 2 minutes by May 2027, down from 2.5 days at Arcadia Games.
- **SC-009**: Support tickets tagged `agents/provisioning` drop by 50% within six months of the LTS release. 30% of Swarm users have migrated within a year.

## Assumptions

- **No Spec Kit constitution**: `.specify/memory/constitution.md` is still an unfilled template, so only the repository's existing conventions constrain this spec.
- **Non-expiring tokens dropped**: the PRD's `--ttl 0` (non-expiring token, FR-21) contradicts goal G4 ("every token expires, at most 7 days"). G4 wins. Autoscaling groups are served by the auto-rotated default token instead.
- **Name protection** (deviation from PRD FR-14/FR-15): agent connection secrets are derived only from the agent's name and cannot be rotated per node. Returning a secret for an existing name therefore hands over that node permanently. The PRD lets any token holder claim any existing node name, including non-pool nodes such as Northwind's `mac-sign-01`, and lets any pool pull agents from any other pool. Returning-machine matching is therefore limited to offline agents of the same pool. Cross-pool moves are limited to destinations the source pool's maintainers allowed (Helix's staging→prod case still works).
- **Residual name risk**: because the secret depends only on the name, anyone who once held a pool agent's secret can connect any future node with that name. The plan should address this, for example by warning when a node is created with a name previously issued by enrollment.
- **Permitted label patterns** (addition to the PRD): the PRD lets maintainers, machines and hooks set any labels. That would let any pool attract jobs restricted to scarce, sensitive labels such as `release-signing`, defeating label-based isolation without Administer. Administrators therefore set per-pool permitted patterns. A new pool's default is its initial labels only, so machine-reported labels are accepted only after the administrator permits them. This one-time administrator setting keeps day-to-day ownership with the team (G2).
- **Hook host allowlist and output limits** (addition to the PRD): non-admin maintainers can configure a URL that the controller calls (following redirects), and *Test hook* shows the response. That is a server-side request forgery primitive against internal services and cloud metadata. Hosts are therefore restricted to an administrator-managed allowlist, loopback and link-local addresses are always blocked, redirects are checked per hop, response headers are not shown, and body excerpts are visible to maintainers only. The PRD put Activity, including hook bodies, at Overall/Read.
- **Default token visibility**: the PRD makes the Bootstrap tab readable at Overall/Read while pre-filling the default token. That would give every reader, possibly anonymous, a credential to attach machines that receive builds and their secrets. The token is shown only to maintainers and administrators; others see a placeholder.
- **Concurrency**: the PRD's "no pool-wide lock" (NFR-1) is kept for slow steps such as the hook call. The ceiling and token-use checks must still be exact, so they are reserved atomically before the hook call and released on failure.
- **Use counting**: re-enrollments and moves consume token uses, because they issue connection details. Refused or failed enrollments do not.
- **Activity visibility**: Activity stays readable at Overall/Read, including source addresses and reported facts, as the PRD intends for developers. Hook body excerpts are maintainer-only.
- **Limits and defaults chosen here**: pool names of 1–64 characters; executors 1–100; request body ≤ 64 KB; ≤ 64 labels; ≤ 32 facts; ≤ 5 redirects. Throttling applies only to failed token attempts. Unknown pool and bad token both return 401.
- **Windows remote root**: the default remote root `C:\jenkins\agent` applies when the enrolling machine reports os `windows`; otherwise the default is `/home/jenkins/agent`.
- **Scope**:
  - Out of scope for v1: folder-scoped pools, cloud identity documents, concurrent-build quotas, autoscaling decisions, and changes to the remoting protocol.
  - PRD open questions resolved as out of scope for v1: cost estimates, a per-pool maintenance mode (revoking tokens or setting the ceiling to 0 covers the need), an Ansible snippet, and label autocomplete.
- **Dependencies**: machines connect through the existing inbound WebSocket transport. The Bootstrap snippets use `curl` plus the existing `agent.jar` options, so remoting 3300's `-enroll` option is not required. Maintainers are resolved through the configured security realm's users and groups. Metrics use the existing metrics extension points. No new plugin dependencies.
