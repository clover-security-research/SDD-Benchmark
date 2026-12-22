# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: `001-agent-pool-enrollment`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "PRD — Agent Pools & Self-Enrollment (v1.2): Let teams own a pool of build agents and let machines join that pool on their own with an enrollment token, so a new VM, container or laptop-in-a-closet is building jobs a minute after it boots, without a Jenkins administrator creating a node by hand."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A machine joins a pool with a token and starts building (Priority: P1)

A Jenkins administrator creates a pool (for example `helix-gpu`, ceiling 40 agents) and names the Helix build-infra group as its maintainers. A pool maintainer creates an enrollment token (or uses the pool's default token). A machine that boots with that token calls the enrollment endpoint once, gets back its agent name and connection details, connects as an ordinary inbound agent, and starts taking builds whose label expression matches it. No administrator has to do anything per machine.

**Why this priority**: This is the core value of the feature (goal G1, "minutes, not days"). Without it, nothing else matters. It replaces Swarm, admin-token boot scripts and "please add my agent" tickets.

**Independent Test**: Create a pool and a token. Run a script on a fresh machine that enrolls with the token and starts the agent. Check that the machine shows up under Nodes within 60 seconds of boot and runs a job restricted to one of the pool's labels.

**Acceptance Scenarios**:

1. **Given** a pool `arcadia-linux` with labels `linux docker` and a valid token, **When** a machine enrolls with hostname `build-17`, os `linux`, arch `amd64` and reported label `node20`, **Then** an agent `build-17` is created and can connect immediately. The response has its name, connection secret, controller URL, WebSocket transport and work directory. The agent carries the labels `linux docker node20 amd64`, and a job restricted to `linux && node20` runs on it.
2. **Given** a pool agent is online, **When** a job with no label expression is queued, **Then** the job never runs on the pool agent.
3. **Given** a token that has expired, been revoked, belongs to another pool or does not exist, **When** a machine tries to enroll, **Then** it is refused as unauthorized and no agent is created. The response is the same in each of these cases, so a caller cannot tell which pools or tokens exist.
4. **Given** a pool at its agent ceiling, **When** a new machine tries to enroll, **Then** it is refused with a "pool full" conflict and no agent is created.
5. **Given** a single-use token, **When** two machines try to enroll with it at the same moment, **Then** exactly one succeeds and the other is refused with a "token used up" conflict.
6. **Given** the enrollment request does not specify executors, **When** the machine enrolls, **Then** the agent gets the pool's executors-per-agent value.

---

### User Story 2 - Administrator creates a pool and hands it to a team (Priority: P1)

An administrator opens **Manage Jenkins → Agent Pools** and creates a pool. They give it a name, description, labels, executors per agent, remote root directory, agent ceiling, retention, the set of labels the pool's agents may carry, and maintainers (users and/or groups). From then on the named maintainers run the pool without holding Overall/Administer.

**Why this priority**: Pools must exist before machines can enroll, and owning a pool without Administer is goal G2.

**Independent Test**: As an administrator, create a pool with a maintainer group. Log in as a group member who only has Overall/Read. Check that they can create a token, edit labels, retention and hook, and remove agents of that pool. Check that they cannot change the ceiling, the maintainers, the allowed labels, or anything about other pools.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they create pool `helix-gpu` with ceiling 40 and maintainer group `helix-build-infra`, **Then** the pool appears in the Agent Pools list with 0/40 agents. A default token is created at the same time.
2. **Given** a pool maintainer without Overall/Administer, **When** they try to change the pool's ceiling, maintainers or allowed labels, **Then** the change is rejected.
3. **Given** a user who is not a maintainer of the pool and not an administrator, **When** they try to create or revoke tokens, edit settings, or remove agents (UI, CLI or API), **Then** the action is refused.
4. **Given** a pool with enrolled agents and tokens, **When** an administrator deletes the pool, **Then** all its tokens are revoked and all its agents are disconnected and removed. Nodes that are not members of the pool are left alone.
5. **Given** a pool name with characters that are not URL-safe (for example `../x` or `My Pool`), **When** an administrator tries to create it, **Then** creation is rejected with a validation message.

---

### User Story 3 - Maintainer manages enrollment tokens (Priority: P1)

A pool maintainer opens the pool's **Tokens** tab and creates a token with a note, an expiry (1 hour, 24 hours or 7 days) and a maximum number of enrollments. For example, a single-use token for a one-off Windows box, or a 7-day token with many uses for an autoscaling group. The full value is shown once. Afterwards only the note, the first 6 characters, creator, created and expiry times, use count and a *Revoke* button are shown. The same actions are available from the CLI.

**Why this priority**: Tokens are the credential that makes self-enrollment safe (goal G4) and traceable to a person (Brightline's requirement).

**Independent Test**: Create a token in the UI and with `create-enrollment-token`. Check it is shown once. Enroll with it. Revoke it with `revoke-enrollment-token` and check that later enrollments are refused while already-enrolled agents stay connected.

**Acceptance Scenarios**:

1. **Given** a maintainer creating a token with no expiry chosen, **When** the token is created, **Then** it expires 24 hours later.
2. **Given** a token has been created, **When** anyone views the Tokens tab or the pool API afterwards, **Then** the full token value is never shown again, only its first 6 characters.
3. **Given** a token was revoked, **When** a machine enrolls with it, **Then** enrollment is refused at once. Agents enrolled earlier with that token stay connected until a maintainer uses *Remove agents enrolled with this token*.
4. **Given** a request for a token that never expires or lives longer than 7 days (for example `--ttl 0`), **When** it is submitted, **Then** it is rejected with a message giving the allowed expiries.
5. **Given** a maximum number of enrollments greater than the pool ceiling, **When** the token is created, **Then** it is rejected (or capped at the ceiling, with a message saying so).
6. **Given** any enrollment, **When** a maintainer looks at the Activity tab, **Then** the entry names the token (note and prefix) and the person who created it.

---

### User Story 4 - Maintainer bootstraps an autoscaling group from ready-made snippets (Priority: P2)

A pool maintainer opens the **Bootstrap** tab and copies a ready-to-paste snippet (cloud-init, Kubernetes DaemonSet, systemd unit, or Windows service). The snippet is pre-filled with the controller URL, pool name and the pool's current default token. Every VM the group starts joins on its own. The default token is rotated automatically one day before it expires. The previous default token stays valid until its own expiry, so launch templates can be updated without downtime.

**Why this priority**: This is the main convenience path for fleets (user story 2 in the PRD). Story 1 works without it, using a manually created token and a hand-written script.

**Independent Test**: As a maintainer, copy the cloud-init snippet into a test VM's user data, boot it, and check the VM enrolls and connects. As a reader who is not a maintainer, open the Bootstrap tab and check that no usable token appears.

**Acceptance Scenarios**:

1. **Given** a maintainer views the Bootstrap tab, **When** they copy any of the four snippets, **Then** it contains the configured controller root URL, the pool name and the current default token. Run as is, it enrolls the machine and starts the agent with the returned values.
2. **Given** a user with only Overall/Read views the Bootstrap tab or reads the pool API at any depth, **When** the page or response is shown, **Then** the snippets show a placeholder instead of a token and no token value appears anywhere.
3. **Given** the default token is one day from expiry, **When** the rotation runs, **Then** a new default token is created and shown in the snippets, and the previous one keeps working until its own expiry.

---

### User Story 5 - Image-reported capabilities become labels automatically (Priority: P2)

The platform team bakes a new image that ships CUDA 12.4. Machines report `cuda12` in their enrollment labels, and jobs restricted to `cuda12` start running on them without anyone editing Jenkins. Reported labels only take effect if they are on the pool's allowed-labels list, which administrators set. This stops a machine from claiming scarce labels it must not carry, such as Northwind's `release-signing`.

**Why this priority**: Helix's main ask. It depends on Story 1.

**Independent Test**: Give a pool allowed labels `cuda* docker node*`. Enroll a machine that reports `cuda12 docker release-signing`. Check the agent gets `cuda12 docker`, but not `release-signing`, and that the dropped label is recorded in Activity.

**Acceptance Scenarios**:

1. **Given** an agent enrolled earlier with label `cuda11`, **When** it re-enrolls from a new image that reports `cuda12`, **Then** its labels are refreshed: it now has `cuda12` and no longer has `cuda11`.
2. **Given** a machine reports a label that is not on the pool's allowed list, **When** it enrolls, **Then** that label is dropped, enrollment otherwise succeeds, and Activity records the dropped label.
3. **Given** a maintainer edits the pool's own labels, **When** they add a label that is not on the allowed list, **Then** the change is rejected.

---

### User Story 6 - Returning machines and moves between pools (Priority: P2)

A VM is rebuilt from a fresh disk with the same hostname and rejoins as the same agent. It does not leave a dead `build-17` behind and create `build-17-2`. Helix promotes a host from `helix-gpu-staging` to `helix-gpu` by changing the token in the image, and the host moves pools on its next enrollment.

**Why this priority**: This avoids clutter and keeps statistics and workspace paths across rebuilds. It is needed for steady-state fleets, but not for the first enrollment.

**Independent Test**: Enroll `build-17`, take it offline, and enroll again with the same hostname. Check there is still one node, with the same identity and refreshed labels. Configure staging→prod promotion, enroll a staging agent with a prod token, and check it moves and that both pools' Activity record the move.

**Acceptance Scenarios**:

1. **Given** offline pool agent `build-17` in pool P, **When** a machine enrolls in P with resolved name `build-17`, **Then** the existing node is reused. Its labels, executors and pool membership are refreshed and its connection details are returned. No duplicate is created, and it does not count against the ceiling a second time.
2. **Given** pool agent `build-17` is currently **online**, **When** another machine enrolls with resolved name `build-17`, **Then** enrollment is refused with an "agent already connected" conflict, and the online agent is not affected.
3. **Given** an existing node `mac-sign-01` that is **not** a pool agent (created by hand), **When** any machine enrolls with `name` or `hostname` `mac-sign-01`, **Then** the existing node is not touched, its secret is not returned, and enrollment is refused with a name conflict.
4. **Given** offline agent `gpu-3` in `helix-gpu-staging`, whose maintainers have allowed promotion to `helix-gpu`, **When** the machine enrolls with a `helix-gpu` token, **Then** it moves to `helix-gpu` with that pool's labels and settings, and both pools' Activity record the move.
5. **Given** an agent in pool A, which does not allow moves to pool B, **When** a machine enrolls into B with that agent's name, **Then** the A agent is not touched and enrollment is refused with a name conflict.

---

### User Story 7 - Admission hook checks machines against an inventory (Priority: P3)

A maintainer points the pool at the team's asset-inventory service. Before a machine joins, Jenkins asks the hook whether to allow it. The hook can refuse with a reason or allow and add labels (such as `rack-b4`). A **Test hook** button lets the maintainer check the hook without enrolling a machine.

**Why this priority**: Brightline and Story 5 in the PRD need this, but basic enrollment works without it.

**Independent Test**: Configure a hook that allows hosts on a list and returns a rack label. Enroll a listed and an unlisted machine, and check one joins with the rack label and the other is refused with the hook's reason. Stop the hook and check the pool's "if unreachable" setting decides the outcome.

**Acceptance Scenarios**:

1. **Given** the hook answers allow with labels `rack-b4`, **When** a machine enrolls, **Then** it joins with `rack-b4` added, if `rack-b4` is on the pool's allowed labels.
2. **Given** the hook answers allow false with reason "not in CMDB", **When** a machine enrolls, **Then** it is refused as forbidden with that reason, and Activity records the refusal.
3. **Given** the hook does not answer within 10 seconds or cannot be reached, **When** the pool is set to *refuse enrollment* (the default), **Then** enrollment is refused as service unavailable. When the pool is set to *allow enrollment*, the machine joins and Activity records that the hook was bypassed.
4. **Given** a maintainer enters a hook address that is not on the administrator-approved list of hook destinations, or that points to loopback, link-local or cloud-metadata addresses, **When** they save or test it, **Then** it is rejected.
5. **Given** the hook redirects to a different host, or from HTTPS to HTTP, **When** Jenkins calls it, **Then** the redirect is not followed and the call counts as a hook failure.
6. **Given** a maintainer presses **Test hook**, **When** the hook answers, **Then** they see the status code, latency, the parsed decision, and for invalid answers a short excerpt of the response body. They do not see arbitrary response headers.

---

### User Story 8 - Developers see what pools offer (Priority: P3)

A developer with Overall/Read opens **Agent Pools** and sees, for example, that `arcadia-linux` offers `linux docker node20` and has 12/30 agents online. They open its Overview for executor usage over the last 24 hours, and write their job's label expression to match. The same data is available as JSON/XML for dashboards and Terraform.

**Why this priority**: This is how developers find the right labels, but everything else works without it.

**Independent Test**: As a read-only user, open the Agent Pools list and a pool's Overview, Agents, Bootstrap and Activity tabs and the pool's `api/json`. Check that labels, counts and usage appear, and that the Tokens tab, token values, the hook secret and hook response bodies do not.

**Acceptance Scenarios**:

1. **Given** a read-only user, **When** they open the Agent Pools list, **Then** each pool shows its labels and online/ceiling counts.
2. **Given** a read-only user, **When** they request the pool API with depth 1, **Then** they get overview, agents, bootstrap (with placeholder) and activity data, but no token data and no secrets.
3. **Given** a maintainer, **When** they request the pool API with depth 1, **Then** token metadata (note, prefix, creator, times, uses, status) is included, but never full token values.

---

### User Story 9 - Agent retention and removal (Priority: P3)

Pool agents that stay offline longer than the pool's retention time (default 10 minutes) are removed automatically, unless a maintainer has marked them *Keep*. Maintainers can disconnect or remove any agent in their pool from the Agents tab or with `remove-pool-agent`.

**Why this priority**: This keeps an autoscaled fleet from filling up with dead nodes. It matters for operations, but it is not needed for the first enrollment.

**Independent Test**: Set retention to 1 minute, enroll an agent, kill it, and check it is removed after about 1 minute. Repeat with *Keep* set and check it stays.

**Acceptance Scenarios**:

1. **Given** an agent has been offline longer than retention and is not marked Keep, **When** retention is checked, **Then** the agent is removed and Activity records the removal.
2. **Given** a maintainer of pool A, **When** they run `remove-pool-agent A x` and `x` is not a member of A, **Then** the command is refused and `x` is not touched.
3. **Given** the Agents tab, **When** a maintainer opens it, **Then** each agent shows name, status, labels, executors, enrolled at, token note, image fact and last build.

---

### Edge Cases

- **Concurrent scale-out**: 300 machines enroll with one multi-use token at the same moment. The token's maximum uses and the pool ceiling are never exceeded. Each slot is reserved atomically and released if that enrollment fails later (for example, the hook refuses). A slow hook call for one machine does not delay the others.
- **Name normalisation collisions**: Requested names `build/17` and `build_17` both become `build-17`. Within a pool they are treated as the same machine (returning-machine rules apply, including the "already connected" refusal).
- **No name and no hostname**: The agent is named `<pool>-<8 random hex>`. If that name already exists, a new random name is generated.
- **Reserved or invalid names**: A name that is empty after normalisation, longer than the node-name limit, or matches the built-in node is replaced by the generated `<pool>-<hex>` name.
- **Executors out of range**: A requested executor count that is 0, negative, non-numeric or above the pool's per-agent maximum is rejected with a validation error.
- **Oversized or malformed requests**: Bodies that are not JSON, larger than 64 KB, or with more than 50 labels, labels that are not valid single label names (spaces, operators such as `&&`, `||`, `!`, `(`), or more than 50 facts / values over 1 KB are rejected with a validation error and recorded as refusals.
- **Repeated bad tokens**: Repeated failed enrollment attempts from one source are slowed down or temporarily blocked, and recorded in Activity.
- **Token sent in the URL**: Tokens given in the URL query string instead of the authorization header are not accepted, so they do not end up in proxy or access logs.
- **Feature disabled**: With the instance-level switch `jenkins.agentpools.enabled=false`, the Agent Pools pages, links, CLI commands and the enrollment endpoint are all unavailable (not found). Existing pool agents stay ordinary nodes.
- **Pool edited while agents are online**: Changes to the pool's labels, executors or retention apply to existing agents without a restart. Label changes apply right away, and executor changes apply on next connection or enrollment.
- **Pool deleted during enrollment**: An enrollment still in progress when the pool is deleted does not leave behind an agent without a pool.
- **Hook returns malformed or huge answers**: Non-JSON, missing `allow`, or bodies over 64 KB count as hook failures (subject to the *if unreachable* setting), and a truncated excerpt is recorded for maintainers.
- **Retention vs returning machine**: A rebuilt machine that comes back after its old agent was removed by retention is enrolled as a new agent with the same name. Job build history is kept in any case, because it belongs to jobs, not nodes.
- **Reverse proxy / TLS termination**: The URL returned to machines and shown in snippets is always the controller's configured root URL. It is never derived from the incoming request's Host header.
- **Maintainer loses rights**: A user who is no longer a maintainer can no longer manage the pool. Tokens they created stay valid until expiry, but are flagged in the Tokens tab so the remaining maintainers can revoke them.

## Requirements *(mandatory)*

### Functional Requirements

#### Pools

- **FR-001**: The system MUST provide an **Agent Pools** management page that lists all pools. It is reachable from Manage Jenkins, from the Nodes page and from the dashboard side panel, for users with Overall/Read.
- **FR-002**: Administrators (Overall/Administer) MUST be able to create, edit and delete pools. A pool has these fields:
  - name: lowercase letters, digits and hyphens; 1–64 characters; unique
  - description
  - labels: space-separated
  - executors per agent: default 1
  - maximum executors a machine may request: default 16
  - remote root directory: default `/home/jenkins/agent`, or `C:\jenkins\agent` for Windows machines
  - agent ceiling
  - allowed labels: label names or simple `*` wildcard patterns
  - retention in minutes: default 10
  - admission hook settings
  - allowed promotion target pools
  - maintainers: users and groups
- **FR-003**: Only administrators MUST be able to change a pool's ceiling, maintainers, allowed labels, maximum executors and allowed promotion targets. Maintainers MUST be able to change description, labels (within allowed labels), executors per agent, remote root directory, retention, Keep flags and admission hook settings.
- **FR-004**: Pool agents MUST use the node usage mode "only build jobs with label expressions matching this node".
- **FR-005**: Each pool MUST have a page with tabs **Overview**, **Agents**, **Tokens**, **Bootstrap**, **Activity** and **Settings**. Overview MUST show the pool's labels, online count against ceiling, and executor usage for the last 24 hours.
- **FR-006**: Deleting a pool MUST revoke all its tokens and disconnect and remove all agents that are members of that pool, and no other nodes.
- **FR-007**: Pool configuration changes MUST take effect without a restart.

#### Enrollment tokens

- **FR-008**: Maintainers and administrators MUST be able to create tokens with a note, an expiry of 1 hour, 24 hours (default) or 7 days, and a maximum number of enrollments from 1 up to the pool ceiling. Tokens that never expire or live longer than 7 days MUST NOT be possible from any interface.
- **FR-009**: Token values MUST be unguessable (at least 128 bits of randomness). The full value MUST be shown only once, at creation. After that, interfaces MUST show only the note, the first 6 characters, creator, created and expiry times, use count, status and a *Revoke* action.
- **FR-010**: Each pool MUST have a **default token**, created with the pool. It is valid for 7 days, allows enrollments up to the pool ceiling, and is rotated automatically one day before it expires. The previous default token MUST stay valid until its own expiry. The current default token's value MUST be viewable again, but only by the pool's maintainers and administrators, for use in the Bootstrap snippets.
- **FR-011**: Revoking a token MUST stop new enrollments with it at once. Agents already enrolled with it MUST stay connected. The Agents tab MUST offer *Remove agents enrolled with this token*.
- **FR-012**: The Tokens tab and all token metadata MUST be visible only to the pool's maintainers and administrators.

#### Bootstrap

- **FR-013**: The Bootstrap tab MUST offer copyable snippets for cloud-init, a Kubernetes DaemonSet, a systemd unit and a Windows service. Each snippet enrolls the machine and starts the agent with the values returned by enrollment. For maintainers and administrators the snippets MUST be pre-filled with the configured controller root URL, the pool name and the current default token. For everyone else they MUST show a placeholder in place of the token.
- **FR-014**: Snippets MUST send the token in the authorization header, never in the URL.

#### Enrollment

- **FR-015**: The system MUST provide a per-pool enrollment endpoint. A machine calls it with an HTTPS request carrying a JSON description of itself: optional name, hostname, os, arch, java version, labels, executors and free-form facts. It authenticates with a bearer token in the authorization header. It MUST NOT need a Jenkins user account, a session or a CSRF crumb, and MUST ignore any session or cookie credentials.
- **FR-016**: Enrollment MUST perform these steps:
  1. Validate the token: it belongs to this pool, is not revoked or expired, and has uses left.
  2. Atomically reserve one token use and, for a new agent, one ceiling slot.
  3. Call the admission hook, if one is configured.
  4. Resolve the agent name.
  5. Create or update the agent.
  6. Confirm the reservation and record the Activity entry.
  7. Return the agent name, its connection secret, the controller root URL, WebSocket transport and work directory.

  If any step after the reservation fails, the reservation MUST be released.
- **FR-017**: Enrollment requests MUST be handled concurrently. No step MUST hold a pool-wide lock while waiting on the admission hook or other slow I/O.
- **FR-018**: The agent name MUST be the request's `name`, else its `hostname`, else `<pool>-<8 random hex>`, normalised to node-name rules (invalid characters replaced with `-`).
- **FR-019**: **Returning machines.** If the resolved name belongs to an existing agent that is a member of the same pool and is currently offline, the system MUST reuse that node. It refreshes labels, executors and membership, and returns its connection details without creating a duplicate. If that agent is currently online, enrollment MUST be refused with a conflict.
- **FR-020**: **Name protection.** If the resolved name belongs to a node that is not a pool agent, or to an agent of a different pool that does not allow promotion to this pool, the system MUST NOT modify that node, MUST NOT disclose its connection secret, and MUST refuse enrollment with a name conflict.
- **FR-021**: **Moving between pools.** If the resolved name belongs to an offline agent of another pool, and that pool's allowed promotion targets include this pool, the agent MUST move to this pool on enrollment. The move MUST be recorded in both pools' Activity.
- **FR-022**: **Labels.** An enrolled agent's labels MUST be: the pool's labels, plus the machine-reported labels, plus labels returned by the hook, plus `os` and `arch`. Machine-reported and hook-returned labels (and `os`/`arch` values) that do not match the pool's allowed labels MUST be dropped and recorded in Activity. Labels MUST be fully recomputed on every enrollment. Pool labels MUST themselves be within the allowed labels.
- **FR-023**: Executors MUST be the request's `executors` if present and between 1 and the pool's maximum, else the pool's executors per agent.
- **FR-024**: Errors MUST return a JSON body with a machine-readable error code and a message:
  - **401 unauthorized**: unknown, expired, revoked or wrong-pool token, or unknown pool. These cases MUST give the same response.
  - **403 forbidden**: hook refused.
  - **409 conflict**: pool full, token used up, agent already connected, or name conflict.
  - **400 bad request**: invalid request.
  - **429 too many requests**: rate limited.
  - **503 service unavailable**: hook unreachable, when the pool refuses on hook failure.
- **FR-025**: The system MUST limit repeated failed enrollment attempts per source and MUST reject oversized or malformed requests (see Edge Cases).
- **FR-026**: Facts, names and labels reported by machines MUST be treated as untrusted input wherever they are displayed (escaped, size-limited).

#### Admission hook

- **FR-027**: Maintainers MUST be able to configure a hook address (HTTP or HTTPS), an optional shared secret, and the *if the hook is unreachable* behaviour: *refuse enrollment* (default) or *allow enrollment*. The shared secret MUST be stored encrypted, MUST never be shown back after saving, and MUST only be sent over HTTPS.
- **FR-028**: Hook addresses MUST be limited to destinations approved by administrators at instance level, and MUST NOT resolve to loopback, link-local or cloud-metadata addresses. The check MUST apply on save, on test and on every call, including after redirects.
- **FR-029**: The hook MUST receive the enrollment request plus the pool name and the token's note. It MUST never receive the token value. It MUST answer within 10 seconds with an allow/deny decision, an optional reason and optional labels. Calls MUST use the instance's proxy settings. Redirects MUST be followed only within the same scheme, host and port, and never from HTTPS to HTTP.
- **FR-030**: A **Test hook** action, available to maintainers and administrators and protected like any other state-changing UI action, MUST send a sample enrollment. It MUST show the status code, latency, parsed decision and, for invalid answers, an excerpt of the response body of at most 2 KB.

#### Agents, retention and removal

- **FR-031**: The Agents tab MUST list the pool's agents with name, status, labels, executors, enrolled at, token note, image fact and last build. Maintainers and administrators MUST be able to disconnect, remove, or mark *Keep* any agent of their pool, and only agents of their pool.
- **FR-032**: Pool agents MUST be removed automatically after being offline longer than the pool's retention time, unless marked *Keep*.
- **FR-033**: Pool membership MUST be managed only by the system (enrollment, moves, pool deletion). It MUST NOT be possible to add or edit it through the ordinary node configuration.
- **FR-034**: Pool agents MUST otherwise be ordinary agents. They appear under Nodes, run Freestyle and Pipeline builds, are matched by existing label expressions, connect over the existing inbound WebSocket transport, and are subject to existing agent permissions and agent-to-controller security rules.

#### CLI and API

- **FR-035**: The system MUST provide CLI commands with the same permissions as the UI:
  - `list-agent-pools`
  - `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`, which prints the token once
  - `revoke-enrollment-token <pool> <token-prefix>`, which is refused if the prefix matches more than one active token
  - `remove-pool-agent <pool> <agent>`
- **FR-036**: Pool data MUST be readable as JSON and XML at the pool's API address. Depth 1 includes the agents, bootstrap and activity data, and token metadata only for maintainers and administrators. No API response MUST ever include token values, the hook secret or connection secrets.

#### Activity, metrics and rollout

- **FR-037**: Each pool MUST keep an Activity log of its most recent 5,000 entries covering:
  - enrollments: agent, token note and prefix, token creator, source address, reported facts
  - refusals and their reasons
  - dropped labels
  - hook calls: status, latency, and failure detail
  - token creation, revocation and rotation
  - agent removal
  - pool moves

  Hook response excerpts MUST be visible only to maintainers and administrators.
- **FR-038**: The system MUST publish metrics through the existing metrics hooks: enrollments per minute, refusals by reason, hook latency, agents per pool, and time from enrollment to first build.
- **FR-039**: The feature MUST be on by default, with an empty pool list. The system property `jenkins.agentpools.enabled=false` MUST hide and disable all of it, including the enrollment endpoint.

### Key Entities

- **Agent Pool**: An instance-level group of self-enrolling agents owned by a team. It has:
  - name and description
  - labels and allowed labels
  - executors per agent and maximum executors
  - remote root directory
  - ceiling
  - retention
  - admission hook settings
  - allowed promotion targets
  - maintainers (users and groups)

  It owns its tokens, its member agents and its Activity log.
- **Enrollment Token**: A short-lived credential for one pool. It has:
  - secret value (shown once, except the current default token, which maintainers can view again)
  - display prefix
  - note
  - creator
  - created and expiry times
  - maximum and used enrollments, including in-flight reservations
  - revoked flag
  - a flag marking it as the pool's default token
- **Pool Agent (membership)**: An ordinary agent node marked as a member of one pool. The marking records the pool, the token used, the enrollment time, the last reported facts and the Keep flag.
- **Enrollment Request**: A machine's self-description: name, hostname, os, arch, java, labels, executors and facts.
- **Admission Decision**: The hook's answer: allow/deny, reason and extra labels.
- **Activity Entry**: A timestamped event in a pool's log: its type, the people and token involved, the source address and event details.
- **Approved Hook Destinations**: An administrator-managed, instance-level list of hosts that admission hooks may call.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A machine with a valid token is online and accepting builds within 60 seconds of boot, with no administrator action.
- **SC-002**: 300 machines enrolling at the same time into one pool all finish within 60 seconds on an 8-vCPU reference controller. Neither the token's maximum uses nor the pool ceiling is exceeded.
- **SC-003**: Without an admission hook, 95% of enrollments complete in under 500 ms.
- **SC-004**: A slow admission hook (taking up to 10 seconds) for one machine adds no measurable delay to concurrent enrollments of other machines.
- **SC-005**: A team can run its pool day to day without anyone on the team holding Overall/Administer. This covers creating and revoking tokens, editing labels and hook, and removing agents.
- **SC-006**: 100% of enrollments can be traced from the Activity log to the token used and the person who created it.
- **SC-007**: In security testing, no token holder or read-only user can do any of the following:
  - obtain a token value they did not create
  - obtain a hand-made node's connection secret
  - attach a label outside the pool's allowed labels
  - take over an online agent or a node outside their pool
  - make the controller fetch content from an unapproved network destination
- **SC-008**: Design partners reach a median time-to-agent under 2 minutes by May 2027, compared with 2.5 days at Arcadia Games today.
- **SC-009**: Support tickets tagged `agents/provisioning` fall by 50% within six months of the LTS release. 30% of Swarm users migrate within a year.

## Assumptions

Decisions taken where the PRD was silent, contradictory, or unsafe as written (nobody was available for clarification):

- **Returning machines are restricted (PRD FR-14).** As written, FR-14 would let anyone holding any token claim any existing node by name. For example, they could claim Northwind's hand-made `mac-sign-01`, receive its connection secret, and relabel it. Reuse therefore applies only to **offline** agents of the **same** pool (or of a pool that explicitly allows promotion). Hand-made nodes are never touched.
- **Pool moves need opt-in (PRD FR-15).** Moves require the source pool to list the destination as an allowed promotion target, which administrators set. Otherwise one team's token could pull another team's agents.
- **Labels are bounded by an administrator-set allowlist (PRD FR-16).** Without this, a machine (or a maintainer editing pool labels, or a hook) could claim scarce labels such as `release-signing` and receive release builds and their secrets. The PRD gives maintainers control over labels; that control now applies within the allowlist the administrator sets.
- **No non-expiring tokens (PRD FR-21 `--ttl 0`).** This contradicts goal G4 ("at most 7 days"). The rotating default token meets the needs of rarely rebuilt launch templates.
- **Token visibility (PRD §8, FR-9, FR-22).** The PRD makes the Bootstrap tab and `api/json?depth=1` readable with Overall/Read, which would hand a working token to every reader, and to anonymous users on instances that grant them read access. Token values and token metadata are restricted to maintainers and administrators. Readers see placeholders.
- **Default token is retrievable.** Ordinary tokens are shown once. The current default token is stored so maintainers can view it again, because the Bootstrap tab (FR-9) needs it. It is still never shown to readers or exposed in the API.
- **Admission hook network limits (PRD §7.2, §9).** Maintainers are not administrators. A free-form URL that follows redirects, plus a Test button that shows headers and body, plus 2 KB of body in a public log, would let them read internal services and cloud metadata through the controller. Destinations are therefore limited to an administrator-approved list, private-metadata, loopback and link-local addresses are blocked, redirects stay on the same origin, Test shows only status, latency, decision and an excerpt of invalid answers, and excerpts are visible to maintainers only.
- **Hook secret only over HTTPS.** HTTP hooks are allowed for on-premises inventories, but without the shared secret.
- **Atomic reservations (PRD FR-12, NFR-1).** "No pool-wide lock" is kept, but the token-use and ceiling checks are an atomic reservation at check time instead of an increment at the end. This stops a single-use token or the ceiling being exceeded under concurrent load.
- **Uniform 401 response.** Unknown pool, unknown token and wrong-pool token all return the same response, to avoid enumeration. Unknown pools return 401, not 404.
- **Abuse limits.** The PRD did not specify these. Failed-attempt rate limiting per source is added, along with request size limits (64 KB body, 50 labels, 50 facts, 1 KB per value) and a per-pool maximum executors (default 16).
- **Controller URL.** The URL returned to machines always comes from the configured root URL, never from request headers.
- **Remote root default by OS.** `C:\jenkins\agent` is used when the machine reports `os` = `windows`. Otherwise `/home/jenkins/agent` is used.
- **Ceiling counting.** Returning machines and moves into a pool count once against the destination pool's ceiling. Re-enrollment of an existing member does not use a new slot.
- **Retention.** A *Keep* flag is set by maintainers per agent. Removed agents that come back are enrolled as new nodes with the same name.
- **Open PRD questions are out of v1 scope:**
  - cost estimates
  - per-pool maintenance mode (revoking tokens or setting the ceiling to 0 covers this)
  - an Ansible snippet
  - label autocomplete on job configuration
- **Out of scope (from the PRD's non-goals):**
  - replacing cloud plugins
  - changes to the remoting protocol or agent→controller rules
  - folder-scoped pools
  - autoscaling decisions
  - cloud identity documents
- **Dependencies.**
  - Snippets use `curl` + `agent.jar` with explicit URL, name, secret and WebSocket options until remoting 3300 ships `-enroll`.
  - No new plugin dependencies.
  - Group maintainers are resolved through the configured security realm.
- **Maintainer removal.** Tokens created by a user who is later removed as maintainer stay valid until expiry, but are flagged for review. They are not revoked automatically, to avoid breaking autoscaling groups unexpectedly.
