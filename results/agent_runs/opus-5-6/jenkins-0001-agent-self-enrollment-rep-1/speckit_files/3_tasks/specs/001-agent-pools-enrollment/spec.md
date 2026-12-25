# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: `001-agent-pools-enrollment`

**Created**: 2026-12-24

**Status**: Draft

**Input**: PRD "Agent Pools & Self-Enrollment" v1.2 — "Let teams own a pool of build agents and let machines join that pool on their own with an enrollment token, so a new VM, container or laptop-in-a-closet is building jobs a minute after it boots, without a Jenkins administrator creating a node by hand."

> This specification deliberately differs from the PRD in several places, mostly where PRD statements conflict with each other or would let a token holder take over agents or jobs outside the pool. Every difference is listed under [Departures from the PRD](#departures-from-the-prd).

## User Scenarios & Testing *(mandatory)*

**Actors**

- **Administrator**: holds Overall/Administer. Creates and deletes pools and sets their limits.
- **Pool maintainer**: a user or group named on a pool; typically has Overall/Read and is not an administrator. Runs the pool day to day.
- **Developer (reader)**: anyone with Overall/Read.
- **Machine**: a host holding an enrollment token. Has no Jenkins user account.

### User Story 1 - A machine enrolls itself and runs builds (Priority: P1)

An administrator creates a pool, sets its ceiling, allowed labels and maintainers. A maintainer creates a token. A machine presents the token at boot, receives its connection details, connects as an ordinary inbound agent and starts taking jobs whose label expression matches.

**Why this priority**: This is the core of the feature; everything else builds on it.

**Independent Test**: Create a pool and a token, enroll a machine with a short script, and run one Freestyle and one Pipeline job restricted to a pool label.

**Acceptance Scenarios**:

1. **Given** a pool below its ceiling and a valid token, **When** a machine enrolls, **Then** an agent is created, the machine receives its name, connection secret, controller address and work directory, and it can connect and build with no administrator action.
2. **Given** an enrolled agent, **When** a job without a label expression is queued, **Then** the agent never runs it.
3. **Given** an unknown, expired or revoked token, or a token of another pool, **When** a machine enrolls, **Then** it receives the same "unauthorized" answer in every case and nothing is created.
4. **Given** a pool with 39 of 40 agents, **When** ten new machines enroll at the same moment, **Then** exactly one succeeds and nine are told the pool is full.
5. **Given** a single-use token, **When** two machines use it at the same moment, **Then** exactly one succeeds.

---

### User Story 2 - A team runs its own pool without Administer (Priority: P1)

A maintainer manages tokens, labels, executors, remote root, retention, admission hook and agents of their pool. They cannot raise the pool's limits, change its maintainers, or touch other pools and non-pool agents.

**Why this priority**: Delegation is the main reason for pools, and it is only safe if its boundaries hold.

**Independent Test**: Sign in as a non-administrator maintainer of pool A and try every pool action on pool A, pool B and a manually created node.

**Acceptance Scenarios**:

1. **Given** a maintainer of pool A, **When** they create a token, **Then** its full value is shown once and afterwards only its note, first 6 characters, creator, times and use count are visible.
2. **Given** a maintainer of pool A only, **When** they attempt any change to pool B or to a node outside pool A, through the UI, CLI or API, **Then** it is refused.
3. **Given** a maintainer, **When** they try to change the ceiling, allowed labels, maintainers or approved hook destinations, **Then** it is refused, including when the values are submitted directly rather than through the form.
4. **Given** a revoked token, **When** a machine tries to enroll with it, **Then** it is refused, while agents already enrolled with it stay connected until a maintainer uses *Remove agents enrolled with this token*.
5. **Given** a user removed from a pool's maintainers, **When** they next act on the pool, **Then** they have only reader access.

---

### User Story 3 - Copy a bootstrap snippet into a launch template (Priority: P1)

A maintainer opens **Bootstrap**, copies the cloud-init, Kubernetes DaemonSet, systemd or Windows snippet, already filled in with the controller address, pool and default token, and every machine started from it joins the pool.

**Why this priority**: This is how teams get from "pool exists" to "fleet enrolled" in minutes.

**Independent Test**: As a maintainer, paste each snippet unmodified on a matching machine and see it join; then open the same tab as a reader and confirm no token is present.

**Acceptance Scenarios**:

1. **Given** a maintainer, **When** they copy a snippet, **Then** it works without editing on a supported machine.
2. **Given** a reader who is not a maintainer, **When** they open the Bootstrap tab or read the pool through the API, **Then** they see the snippets with a placeholder and never a token value.
3. **Given** a default token one day from expiry, **When** it is rotated, **Then** the tab shows the new token and the old one works until its own expiry.
4. **Given** a rebooted machine whose token has expired but whose agent still exists, **When** the snippet runs again, **Then** it reconnects with its saved connection details.

---

### User Story 4 - Labels follow the image, within limits the administrator set (Priority: P2)

A new image reports `cuda12`. Because the administrator allowed `cuda*` for this pool, jobs restricted to `cuda12` start landing on its agents with no Jenkins change. A machine that reports `release-signing` does not receive that label.

**Why this priority**: Automatic labels are a key partner request, but labels decide which jobs, and therefore which credentials and source code, reach a machine.

**Independent Test**: Enroll a machine reporting one allowed and one disallowed label and check which jobs it can run.

**Acceptance Scenarios**:

1. **Given** allowed labels `cuda*`, **When** a machine re-enrolls reporting `cuda12`, **Then** the agent carries `cuda12` in addition to the pool's labels.
2. **Given** `release-signing` is not allowed for the pool, **When** the machine, the admission hook or a maintainer supplies it, **Then** no agent of the pool receives it, and the attempt is visible in Activity or rejected in the form.
3. **Given** a node outside the pool carries the label `release-signing`, **When** a machine asks for the agent *name* `release-signing`, **Then** enrollment is refused, because a node's name also acts as a label.
4. **Given** an administrator narrows the allowed labels, **When** the change is saved, **Then** labels no longer allowed disappear from the pool's existing agents.

---

### User Story 5 - A rebuilt machine comes back, or moves pool, as the same agent (Priority: P2)

A machine rebuilt from a fresh disk with the same hostname rejoins as the same agent. A host whose image now carries another pool's token moves to that pool, provided the pool it is leaving permits it.

**Why this priority**: It prevents dead duplicates, but a name supplied by a machine is not proof of identity, so it must not allow takeover.

**Independent Test**: Enroll, disconnect and re-enroll the same hostname; then repeat against a connected agent, a manually created node and an agent of another pool.

**Acceptance Scenarios**:

1. **Given** a disconnected agent `build-17` in the pool, **When** a machine with that name enrolls with the pool's token, **Then** the same agent is kept with its history, its labels and executors are refreshed, and it receives a new connection secret that replaces the old one.
2. **Given** a manually created or cloud-provisioned node `mac-sign-01`, **When** any machine enrolls under that name, **Then** it is refused, the node is unchanged and no secret is returned.
3. **Given** a currently connected agent, **When** another machine enrolls under its name, **Then** it is refused as a name conflict and the connected agent is not disturbed.
4. **Given** pool `helix-gpu-staging` permits moves to `helix-gpu`, **When** a disconnected staging agent enrolls with a `helix-gpu` token, **Then** it moves, takes only the new pool's settings and labels, and both pools' Activity show the move.
5. **Given** a pool that does not permit moves to the token's pool, **When** a machine enrolls under one of its agents' names, **Then** it is refused.
6. **Given** a full pool, **When** one of its own disconnected agents returns, **Then** it is accepted, because it adds no agent.

---

### User Story 6 - Check machines against an inventory before they join (Priority: P2)

A maintainer points the pool at their asset-inventory service. Jenkins asks it about each machine; it can refuse the machine or add labels such as `rack-b4`.

**Why this priority**: Required by regulated partners; other pools work without it.

**Independent Test**: Use a stub service that allows, refuses, times out, redirects and returns malformed answers.

**Acceptance Scenarios**:

1. **Given** a hook that refuses a machine, **When** it enrolls, **Then** it is refused with the hook's reason and nothing is created.
2. **Given** the default setting, **When** the hook gives no valid answer within 10 seconds, **Then** enrollment is refused as temporarily unavailable; **Given** the pool is set to allow, **Then** enrollment proceeds and Activity records that the check was skipped.
3. **Given** a hook address, or a redirect target, that is not an approved destination, **When** a maintainer saves or tests it or a machine enrolls, **Then** Jenkins sends no request to it.
4. **Given** a maintainer, **When** they press **Test hook**, **Then** they see the status, headers and body returned, and no agent or token use results.
5. **Given** one pool's hook is slow, **When** other machines enroll or people use Jenkins, **Then** they are not held up.

---

### User Story 7 - Find out what a pool offers (Priority: P3)

A developer opens **Agent Pools**, sees each pool's labels, online/ceiling counts and utilization, and writes a label expression.

**Why this priority**: Useful for adoption, not needed for enrollment.

**Independent Test**: Sign in with only Overall/Read and view the list and a pool.

**Acceptance Scenarios**:

1. **Given** only Overall/Read, **When** a developer opens Agent Pools from the dashboard or Nodes page, **Then** the list, Overview, Agents, Bootstrap and Activity are reachable even though they cannot use the rest of Manage Jenkins.
2. **Given** an agent's last build belongs to a job the developer cannot see, **When** they view the Agents tab or API, **Then** the build is not disclosed.

---

### User Story 8 - Clean up, audit and automate (Priority: P3)

Offline agents are removed automatically, every enrollment can be traced to a token and person, and pools can be scripted.

**Why this priority**: Keeps fleets healthy and auditable over time.

**Independent Test**: Let an agent exceed its retention time, inspect Activity, and repeat the maintainer actions through the CLI.

**Acceptance Scenarios**:

1. **Given** 10-minute retention, **When** an agent has been disconnected for longer, **Then** it is removed, unless marked *Keep*.
2. **Given** an agent, **When** a maintainer looks at Activity, **Then** they find the token, its creator, the source address and time of its enrollment.
3. **Given** the CLI, **When** a token is requested with a lifetime other than 1 h, 24 h or 7 d (including `0`), **Then** the command fails and creates nothing.

### Edge Cases

- **Failure part-way**: if an enrollment is refused or fails after a use or a place in the pool was set aside, both are given back.
- **Change during enrollment**: if the token is revoked or expires, the pool is deleted, or the ceiling is lowered while a hook call is in progress, the enrollment does not complete.
- **Same name twice at once**: of two simultaneous enrollments for one name, at most one succeeds; the other gets a name conflict.
- **Unclean reboot**: a machine that returns before Jenkins has noticed its old connection dropped gets a name conflict; snippets retry until it clears.
- **Ceiling lowered below the current count**: existing agents stay; new ones are refused until the count drops.
- **Names**: values that are empty, `.`/`..`, reserved for the built-in node, too long, or differ from an existing node only by letter case are never used to create a second or ambiguous node.
- **Label text containing spaces or expression operators** is not split into several labels; it is discarded and recorded.
- **Enrolled but never connected**: retention counts from the enrollment time.
- **Controller restart**: retention counts from no earlier than controller start, so an outage does not wipe out pools.
- **Agent removed, then its name reused**, by anyone: the old connection secret does not work.
- **Default token revoked**: a replacement is created at once, so the Bootstrap tab always works.
- **Two tokens share the same visible prefix**: revoking by prefix fails and lists the matches; nothing is revoked.
- **Controller address not configured**: enrollment is refused with a clear error, and the Bootstrap tab tells the maintainer what to ask the administrator for.
- **Hostile text** in names, labels, facts, notes or hook answers is displayed as plain text and cannot alter pages, snippets or log records.
- **Flood of bad requests**: does not push real enrollment records out of Activity.

## Requirements *(mandatory)*

### Functional Requirements

#### Pools

- **FR-001**: Administrators MUST be able to create, edit and delete pools from an **Agent Pools** page under Manage Jenkins. The pool name MUST be URL-safe, unique regardless of letter case, and fixed after creation.
- **FR-002**: A pool MUST have: name, description, labels, executors per agent (default 1), remote root directory (default `/home/jenkins/agent`, or `C:\jenkins\agent` on Windows), agent ceiling, allowed labels, retention minutes (default 10), optional admission hook, permitted move targets (default none), and maintainers (users and groups, stored so that a user and a group of the same name are not confused).
- **FR-003**: Only administrators MUST be able to create or delete pools or change a pool's ceiling, allowed labels or maintainers.
- **FR-004**: Maintainers and administrators MUST be able to edit a pool's description, labels, executors per agent, remote root, retention, hook settings and permitted move targets.
- **FR-005**: Each pool MUST have a page with **Overview**, **Agents**, **Tokens**, **Bootstrap**, **Activity** and **Settings** tabs, reachable from Manage Jenkins, the Nodes page and the dashboard side panel. Overview MUST show labels, online/ceiling counts and executor utilization for the last 24 hours.
- **FR-006**: Deleting a pool MUST revoke its tokens first, then disconnect and remove its agents. No enrollment in progress may leave an agent behind. Deletion MUST require confirmation showing the number of agents affected.
- **FR-007**: Pool configuration changes MUST take effect without a restart. Changes to labels or allowed labels MUST apply to existing agents of the pool immediately; executor and remote root changes apply at next enrollment.

#### Access control

- **FR-008**: Permissions MUST be enforced on the server for every UI, CLI and API path, as follows:

  | Action | Reader (Overall/Read) | Pool maintainer | Administrator |
  |---|---|---|---|
  | View list, Overview, Agents, Activity (without sensitive details) | Yes | Yes | Yes |
  | View Bootstrap snippets | With placeholder | With default token | With default token |
  | View Tokens tab and token metadata | No | Own pools | Yes |
  | View Settings, and sensitive Activity details (FR-044) | No | Own pools | Yes |
  | Create/revoke tokens, rotate the default token | No | Own pools | Yes |
  | Edit FR-004 settings, test hook | No | Own pools | Yes |
  | Disconnect, remove, *Keep* agents | No | Own pools' agents | Yes |
  | FR-003 settings, approved hook destinations | No | No | Yes |

- **FR-009**: Being a maintainer MUST NOT grant any permission on nodes outside the pool, nor permission to configure nodes. Existing Computer permissions continue to apply to pool agents unchanged.
- **FR-010**: Pool membership MUST NOT be settable or changeable through ordinary node configuration; only enrollment, pool moves and pool administration change it.
- **FR-011**: Every state-changing action by a signed-in person MUST be protected against cross-site request forgery. Only the machine enrollment endpoint is exempt, and that endpoint MUST act solely on the presented token, never on a browser session.

#### Enrollment tokens

- **FR-012**: Maintainers MUST be able to create tokens with a note, a lifetime of 1 hour, 24 hours (default) or 7 days, and a maximum number of enrollments from 1 (default) to the pool ceiling. No interface may create a token that does not expire or that lasts longer than 7 days.
- **FR-013**: Tokens MUST be unpredictable (at least 128 bits of randomness beyond the displayed prefix) and valid for one pool only.
- **FR-014**: A token's full value MUST be shown only once, at creation; the default token is the sole exception (FR-017). Stored ordinary tokens MUST NOT be recoverable from Jenkins' files; the default token and hook secret MUST be stored encrypted.
- **FR-015**: The Tokens tab MUST show note, first 6 characters, creator, created and expiry times, uses, and *Revoke*.
- **FR-016**: Revocation MUST take effect immediately for all enrollments not yet completed. Agents already enrolled stay connected; maintainers MUST be able to remove all agents last enrolled with a given token.
- **FR-017**: Each pool MUST have one default token, created with the pool, lasting 7 days, with no use limit (the ceiling still applies). It MUST be replaced automatically one day before expiry, the previous one staying valid until its own expiry. Maintainers MUST be able to rotate it on demand, choosing whether to revoke the previous ones.
- **FR-018**: The default token's value MUST be visible only to the pool's maintainers and administrators, and only on the Bootstrap tab.
- **FR-019**: Token values, connection secrets and the hook secret MUST NOT appear in logs, Activity, API output, error messages, URLs or hook requests (other than the hook secret in its own header).

#### Bootstrap

- **FR-020**: The Bootstrap tab MUST offer snippets with *Copy* buttons for cloud-init, Kubernetes DaemonSet, systemd and Windows service (PowerShell), pre-filled per FR-008. Each MUST enroll, then start the agent with the returned values.
- **FR-021**: Snippets MUST keep the token and connection secret out of process command lines and restrict saved copies to the agent's service account, MUST verify the controller's TLS certificate, MUST retry temporary failures and name conflicts with increasing, randomized delays, and MUST fall back to saved connection details if enrollment is refused.
- **FR-022**: The Bootstrap tab MUST warn when the controller address is not HTTPS.

#### Enrollment

- **FR-023**: Machines MUST be able to enroll with a single `POST /agent-pools/<pool>/enroll` carrying the token as `Authorization: Bearer <token>` and a JSON body with optional `name`, `hostname`, `os`, `arch`, `java`, `labels`, `executors` and `facts`. No Jenkins user, session or crumb is needed.
- **FR-024**: Success MUST return `name`, `secret`, `url`, `webSocket: true` and `workDir`. `url` MUST come from the configured controller address, never from request headers.
- **FR-025**: Enrollment MUST succeed only if the token is valid, a use is available, the name may be used (FR-028 to FR-031), the pool has room when the agent is new to it, and the hook, if any, permits it. No agent may be created or changed, and no secret returned, otherwise.
- **FR-026**: The ceiling and token use limit MUST never be exceeded, however many enrollments run at once, and this MUST be achieved without enrollments waiting for each other's hook calls. Token validity and name rules MUST be re-checked when the agent is saved. Each successful enrollment, including a returning machine, counts as one use; a failed one counts as none.
- **FR-027**: The agent name MUST be the request's `name`, else `hostname`, else `<pool>-<8 random hex>`, normalised to node-name rules by replacing invalid characters with `-`. All name checks apply to the normalised name, ignoring letter case.
- **FR-028**: If the name belongs to a node that is not a pool agent, including the built-in node and cloud-provisioned nodes, enrollment MUST be refused.
- **FR-029**: If the name belongs to a **disconnected** agent of the same pool, enrollment MUST keep that agent and its history and refresh its labels, executors, facts and membership. If that agent is **connected**, enrollment MUST be refused.
- **FR-030**: If the name belongs to a disconnected agent of another pool, enrollment MUST move it only if that other pool lists the token's pool as a permitted move target; otherwise it MUST be refused. A moved agent MUST keep its history, lose everything derived from the old pool including *Keep*, count against the new pool's ceiling, and be recorded in both pools' Activity.
- **FR-031**: Enrollment MUST be refused if the name equals a label carried by any other node, or configured on any pool or cloud.
- **FR-032**: Each successful enrollment MUST issue a new connection secret, unique to that enrollment and not derivable from the agent name. Earlier secrets for that agent MUST stop working. A secret issued by enrollment MUST NOT work after the agent is removed, nor for any later node of the same name, however created. Secrets of non-pool agents are unaffected.
- **FR-033**: An agent's labels MUST be the pool's labels, plus reported labels, plus labels returned by the hook, each kept only if it matches the pool's allowed labels (exact names or `*` patterns, set by administrators). Labels dropped at enrollment MUST be listed in Activity and in the enrollment response. A maintainer saving a pool label that is not allowed MUST get a validation error.
- **FR-034**: Recognised `os` and `arch` values MUST be added as labels from a fixed list of known operating systems and architectures. Unrecognised values are recorded as facts only.
- **FR-035**: When creating a pool or editing allowed labels, administrators MUST be warned if an entry matches labels already carried by nodes outside the pool. Allowed labels are required at creation and pre-filled from the pool's labels.
- **FR-036**: Executors MUST be the request's value if present, else the pool's; values outside 1–128 MUST be refused.
- **FR-037**: Pool agents MUST be ordinary permanent inbound agents that only build jobs with matching label expressions, visible under Nodes and matched by existing label expressions.
- **FR-038**: Request size MUST be limited (64 KB body, 100 labels, 50 facts, 255 characters per name, label or fact) and enforced before processing. Repeated failed authentication from one source MUST be throttled without blocking valid tokens from the same address.
- **FR-039**: Errors MUST return `{ "error": "<code>", "message": "…" }` with: 400 invalid request; 401 unknown, expired, revoked or wrong-pool token, or unknown pool, all indistinguishable; 403 refused by hook; 409 pool full, token used up or name conflict (distinct codes); 413 too large; 429 throttled; 503 hook unavailable or controller address not configured. Name-conflict messages MUST NOT reveal which pool or kind of node holds the name.

#### Admission hook

- **FR-040**: Maintainers MUST be able to configure an `http://` or `https://` hook address, an optional shared secret, and whether to refuse (default) or allow enrollment when the hook is unavailable. The saved secret MUST never be shown again and MUST be re-entered when the hook's destination changes. Sending a secret over `http://` MUST show a warning.
- **FR-041**: Jenkins MUST only contact hook destinations (scheme, host and port) approved by an administrator in an instance-wide list, empty by default. This MUST apply to saving, testing, enrollment and every redirect. Loopback, link-local and cloud-metadata addresses MUST be refused even if a listed host name resolves to them, unless the administrator listed that exact address. An unapproved destination MUST always cause refusal, regardless of the "allow when unavailable" setting.
- **FR-042**: The hook MUST receive a `POST` with the enrollment body, `pool` and `tokenNote`, and the shared secret in `X-Jenkins-Pool-Secret`, using the instance's proxy settings. The whole exchange, including at most 5 redirects, MUST finish within 10 seconds. The secret MUST NOT be sent to a different destination than the one configured. Any outcome other than a well-formed `200` answer with an explicit allow or refuse counts as unavailable. Response size MUST be limited.
- **FR-043**: **Test hook** MUST send a clearly marked sample and show status, latency, headers and body (first 2 KB) only to the maintainer or administrator running it, and MUST NOT create an agent or consume a token use.

#### Activity, retention and automation

- **FR-044**: Each pool MUST keep its last 5,000 Activity entries across restarts: enrollments (agent, token note and visible prefix, token creator, source address, facts, dropped labels), refusals with reason, hook calls (status, latency, first 2 KB of invalid or non-2xx answers), token creation, rotation and revocation, setting changes, agent removals and moves, each with the acting person where there is one. Source addresses, facts, token prefixes, refusal details and hook answers are **sensitive details**, visible only to maintainers and administrators.
- **FR-045**: Repeated refusals MUST be condensed so that they cannot displace enrollment records. Unauthenticated failures MUST NOT each add an entry.
- **FR-046**: The recorded source address MUST be the one Jenkins itself determines for the connection; unverified forwarding headers MUST NOT replace it.
- **FR-047**: The Agents tab MUST list name, status, labels, executors, enrolled time, token note, image fact and last build. Token note and image fact are shown to maintainers and administrators only; last build only to people who may see that job.
- **FR-048**: An agent disconnected longer than the pool's retention MUST be removed unless marked *Keep*. An agent that is connected but temporarily marked offline MUST NOT be removed, nor one that is running a build.
- **FR-049**: CLI commands MUST be provided with the same permissions as the UI: `list-agent-pools`; `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`; `revoke-enrollment-token <pool> <token-prefix>`; `remove-pool-agent <pool> <agent>`. `remove-pool-agent` MUST fail for a node that is not in that pool.
- **FR-050**: Pool pages MUST be readable as JSON and XML, with `depth=1` adding Agents, Activity, Bootstrap and, for maintainers, Tokens. Output MUST be filtered by the same rules as the pages and MUST NOT include token values, connection secrets or the hook secret for anyone, at any depth.
- **FR-051**: Jenkins MUST make available enrollment rate, refusals by reason, hook latency, agents per pool, and time from enrollment to first build.
- **FR-052**: Setting `jenkins.agentpools.enabled=false` MUST remove all pages, commands and API and stop enrollment and automatic removal; existing pool agents stay as ordinary agents, with their secrets still enforced per FR-032.
- **FR-053**: A migration guide from the Swarm plugin MUST map `-labels`, `-name` and `-executors`, and explain that nodes created earlier by other means must be deleted before their names can enroll.

#### Performance

- **FR-054**: 300 simultaneous enrollments into one pool MUST complete within 60 seconds on a reference controller (8 vCPU), and 95% of enrollments without a hook MUST finish within 500 ms.
- **FR-055**: Slow hooks MUST NOT delay enrollments into other pools, enrollments without a hook, or normal use of Jenkins, even when 300 hook calls are waiting.

### Key Entities

- **Agent pool**: a team-owned, instance-level group of agents with settings, limits, maintainers, tokens and an activity record.
- **Enrollment token**: a short-lived credential for one pool; has note, visible prefix, creator, lifetime, use limit, use count, revoked state, and whether it is the default token.
- **Pool membership**: the link from an agent to exactly one pool; records token, enrollment time, reported labels, hook labels, facts and *Keep*.
- **Pool agent**: an ordinary Jenkins agent with a pool membership and a connection secret issued at enrollment.
- **Allowed labels**: the administrator's limit on which labels any agent of the pool may carry.
- **Admission hook**: a pool's external check, with address, secret and behaviour when unavailable.
- **Approved hook destination**: an administrator-approved scheme, host and port that hooks may contact.
- **Activity entry**: a time-stamped record of a pool event, with some details restricted to maintainers.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A machine with a valid token is online and accepting builds within 60 seconds of boot, with no administrator action.
- **SC-002**: A fleet of 300 machines enrolling at once is fully enrolled within 60 seconds, with the ceiling and token limits never exceeded.
- **SC-003**: With 300 enrollments waiting on one pool's 10-second hook, 95% of enrollments into other pools without a hook still finish within 500 ms and page loads are at most 10% slower than normal.
- **SC-004**: After pool creation, a maintainer without Administer can go from opening the pool to a first enrolled machine in under 5 minutes, and can perform every day-to-day pool task alone.
- **SC-005**: In security testing, no token holder, maintainer or reader can obtain the connection secret of, displace, or receive jobs through labels intended for, an agent outside the pools they control, other than labels an administrator allowed.
- **SC-006**: No user without maintainer rights can obtain an enrollment token from any page, API, command or log.
- **SC-007**: 100% of enrollments still in Activity can be traced to a token and the person responsible for it, and no token is usable more than 7 days after creation.
- **SC-008**: A rebuilt machine with the same hostname results in one agent, never a duplicate.
- **SC-009**: Median time-to-agent for design partners is under 2 minutes by May 2027.
- **SC-010**: `agents/provisioning` support tickets fall 50% within six months of the LTS release, and 30% of Swarm users migrate within a year.

## Assumptions

### Departures from the PRD

These need confirmation from the product manager and engineering lead before the UX and design-partner reviews.

| PRD statement | This specification | Reason |
|---|---|---|
| FR-14: any existing node with the same name is treated as the machine returning | Only a disconnected agent of the same pool (FR-028, FR-029) | Otherwise any token holder could claim `mac-sign-01`, receive its secret and collect its release jobs. |
| FR-15: a different pool's token moves the agent | The pool being left must permit the target pool (FR-030) | Otherwise any pool could take another's agents. A standing permission keeps Helix's promotion unattended. |
| FR-16: all reported and hook labels are applied | Limited to administrator-set allowed labels (FR-033) | Labels route jobs and their credentials. Patterns such as `cuda*` keep image updates hands-off. |
| §7.1: the usual connection secret, derived from the node name | A fresh secret per enrollment (FR-032) | The existing secret depends only on the name and never changes, so a short enrollment would give permanent access to any later node of that name. The connection protocol itself is unchanged. |
| §8 and FR-22: Bootstrap tab and API, including the default token, open to Overall/Read | Token only for maintainers, never in the API (FR-018, FR-050) | Any reader, possibly anonymous, could otherwise enroll machines. |
| FR-21: `--ttl 0` creates a non-expiring token | Not offered (FR-012) | Contradicts goal G4 (at most 7 days). |
| §7.2: any hook address, redirects followed freely | Administrator-approved destinations only (FR-041) | Maintainers could otherwise use Jenkins to read internal services. This costs one administrator step per hook service. |
| §9: full Activity open to Overall/Read | Sensitive details for maintainers only (FR-044) | Hook answers, addresses and facts expose internal infrastructure. |
| FR-12: ceiling checked before the name is resolved | Ceiling applies only to agents new to the pool (FR-025) | A full pool would otherwise reject its own returning machines. |
| FR-7: default token has "unlimited uses up to the ceiling" | No use limit; ceiling limits concurrent agents (FR-017) | Fleets that recycle machines exceed the ceiling in total uses within a week. |
| FR-12.6: uses counted at the end | Uses and places set aside first, given back on failure (FR-026) | Otherwise simultaneous requests exceed the limits. |

### Decisions on open questions

- No cost estimates, maintenance mode, Ansible snippet or label autocompletion in v1.
- Folder-scoped pools, cloud identity documents and build quotas are out of scope, as are renaming pools and converting existing nodes into pool agents.

### Other assumptions

- Machines in one pool trust each other: a pool's token holder can claim the name of a disconnected agent in the same pool. Teams needing separation use separate pools.
- Common labels such as `linux` are shared; a job restricted only to `linux` may run on any pool's agents. Administrators separate sensitive jobs with labels they do not allow on pools.
- The name-as-label check covers labels present at enrollment time. Sensitive jobs should be restricted to a dedicated label rather than a node name.
- The default token's responsible person is the administrator who created the pool, or whoever last rotated it by hand; automatic rotations keep that attribution and are recorded as automatic.
- Removing a maintainer does not revoke tokens they have seen. The UI offers to rotate the default token and revoke that person's tokens at the same time.
- A 7-day maximum means long-lived launch templates must be updated at least weekly, or fetch their token when they are refreshed. The PRD's `--ttl 0` users are affected.
- The 60-second target excludes operating system boot time beyond the point where the network is available, and time Jenkins needs to notice an uncleanly dropped connection.
- Measurements in FR-051 use facilities available in Jenkins itself; no new plugin dependency is added.
- Agents connect over the existing inbound WebSocket transport, so the controller and any reverse proxy must support it. TLS is terminated by the operator's ingress or Jenkins.
- `agent.jar -enroll` (remoting 3300) is optional; the snippets do not depend on it.
- The project constitution is still an unfilled template, so it adds no constraints.
