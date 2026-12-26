# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: `001-agent-pool-enrollment`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Agent Pools & Self-Enrollment (v1.2, approved for build): Let teams own a pool of build agents and let machines join that pool on their own with an enrollment token, so a new VM, container or laptop-in-a-closet is building jobs a minute after it boots, without a Jenkins administrator creating a node by hand."

## Overview

Today an agent is either created by hand or launched by a cloud plugin. Machines that start outside Jenkins's control (autoscaling groups, DaemonSets, golden images) can only join through the Swarm plugin with a full user account, through scripts holding administrator credentials, or through a ticket to the Jenkins team.

This feature adds **agent pools**. An administrator creates a pool, sets its limits and names its maintainers. Maintainers then run the pool themselves, and machines join it by presenting a short-lived **enrollment token**. Enrolled machines are ordinary Jenkins agents.

Two trust boundaries shape the requirements:

- **An enrollment token is not an administrator credential.** Whoever holds one can add machines to that pool. They must not be able to take over other agents or attract jobs meant for other hardware.
- **A pool maintainer is not an administrator.** They control their pool, not other pools, other nodes or the controller's network position.

Where the PRD conflicts with itself or with these boundaries, this specification makes a decision and records it under [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

### Actors

| Actor | Description |
|---|---|
| **Administrator** | Holds Overall/Administer. Creates and deletes pools and sets their limits and maintainers. |
| **Pool maintainer** | A user, or member of a group, named on a pool. Runs that pool; normally not an administrator. |
| **Developer** | Holds Overall/Read. Looks at pools to choose label expressions. |
| **Machine** | A host holding an enrollment token. Has no Jenkins user account. |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A machine joins a pool by itself (Priority: P1)

An administrator creates pool `helix-gpu` with a ceiling of 40 agents and names the Helix build-infra group as maintainers. A maintainer creates a token. A machine presents the token at boot, receives its connection details, connects, and runs jobs whose label expressions match it.

**Why this priority**: This is the core of the feature. It alone replaces hand-created nodes and administrator-credential boot scripts.

**Independent Test**: Create a pool and a token, enroll one machine with a short script, and run a Freestyle and a Pipeline build restricted to one of the pool's labels.

**Acceptance Scenarios**:

1. **Given** a pool and a valid token, **When** a machine enrolls and connects, **Then** it appears under Nodes and on the pool's Agents tab and runs a build matching its labels, with no administrator action.
2. **Given** an enrolled agent, **When** a job without a label expression is queued, **Then** the job is not assigned to that agent.
3. **Given** an unknown, expired or revoked token, or a token of another pool, **When** a machine enrolls, **Then** it is refused as unauthorized, no agent is created, and the response does not reveal which condition applied or whether the pool exists.
4. **Given** a single-use token already used, **When** a second machine presents it, **Then** it is refused because the token is used up.
5. **Given** a pool with 39 of 40 agents, **When** 10 new machines enroll simultaneously, **Then** exactly one joins and nine are told the pool is full.

---

### User Story 2 - Machines cannot take over other agents or attract other teams' jobs (Priority: P1)

Northwind restricts release jobs to `release-signing`, carried only by `mac-sign-01` and `mac-sign-02`. A machine enrolling in another team's pool must not receive those jobs or become one of those agents, whatever it reports.

**Why this priority**: Release builds carry signing credentials. Without this protection, a token leaked from any image could expose them, so self-enrollment cannot ship without it.

**Independent Test**: With a token for an unrelated pool, attempt to enroll using a protected agent's name, a protected label, and a protected label as the agent name. Confirm that no protected build is dispatched and no existing agent changes.

**Acceptance Scenarios**:

1. **Given** the hand-created node `mac-sign-01`, **When** a machine enrolls requesting that name in any letter case, **Then** it is refused, the node is unchanged, and no connection details are returned.
2. **Given** a pool that does not permit `release-signing`, **When** a machine or admission hook reports that label, **Then** the agent joins without it, and Activity shows the label was dropped.
3. **Given** the same pool, **When** a machine requests the agent name `release-signing`, **Then** it is refused, because an agent's name also acts as a label.
4. **Given** the same pool, **When** a maintainer adds `release-signing` to the pool's labels, **Then** the change is rejected with an explanation that an administrator must permit it.
5. **Given** a machine that reports one label containing a space (`docker release-signing`), **When** it enrolls, **Then** the value is dropped and not split into two labels.
6. **Given** a machine that was once enrolled as `build-17`, **When** that agent is removed and a different agent later uses the name `build-17`, **Then** the first machine's old connection details do not work.

---

### User Story 3 - A team runs its own pool without Administer (Priority: P1)

A maintainer manages tokens, labels, executors, retention, the admission hook and agents of their pool. They have no additional power elsewhere in Jenkins.

**Why this priority**: Delegated ownership is the second main goal and removes the ticket queue.

**Independent Test**: Sign in as a maintainer with only Overall/Read and exercise every pool action on their own pool, on another pool, and on administrator-only fields, through the UI, the remote API and the CLI.

**Acceptance Scenarios**:

1. **Given** a maintainer of `helix-gpu`, **When** they create a token, **Then** its full value is shown once; later only its note, first 6 characters, creator, times and uses are shown.
2. **Given** a maintainer, **When** they try to change the ceiling, maintainers, permitted labels or executor limit by any interface, **Then** the change is refused.
3. **Given** a maintainer of one pool, **When** they act on another pool or on an agent outside their pool, **Then** the action is refused.
4. **Given** agents enrolled with a token, **When** the maintainer revokes it, **Then** new enrollments with it stop immediately and those agents stay connected until the maintainer chooses *Remove agents enrolled with this token*.
5. **Given** a user with only Overall/Read, **When** they open the pool pages or read the pool's remote API at any depth, **Then** they see no token value, token list, hook secret or hook response body.

---

### User Story 4 - Copy a ready-made bootstrap snippet (Priority: P2)

A maintainer opens the **Bootstrap** tab, copies the cloud-init snippet into a launch template, and every VM started from it appears in Jenkins.

**Why this priority**: It makes adoption fast, but machines can be enrolled by hand-written script without it.

**Independent Test**: Copy each snippet unmodified to a matching clean host and confirm the agent comes online.

**Acceptance Scenarios**:

1. **Given** a maintainer, **When** they open Bootstrap, **Then** cloud-init, Kubernetes DaemonSet, systemd and Windows service snippets are pre-filled with the controller URL, pool name and current default token, each with a *Copy* button.
2. **Given** a user with only Overall/Read, **When** they open Bootstrap, **Then** the same snippets show a placeholder instead of the token, with a note to ask a maintainer.
3. **Given** a default token one day from expiry, **When** it is rotated, **Then** Bootstrap shows the new token and the old one works until its own expiry.
4. **Given** an enrolled machine that restarts while its agent still exists, **When** the snippet runs again, **Then** it reconnects with its saved details and does not use another enrollment.

---

### User Story 5 - The image decides its labels (Priority: P2)

Helix's new image ships CUDA 12.4. Its agents report `cuda12`, and jobs restricted to that label start landing on them without a Jenkins change.

**Why this priority**: Image-driven labels are the main ask of a design partner.

**Independent Test**: Permit `cuda*` on a pool, enroll a machine reporting `cuda12`, and run a job restricted to `cuda12`. Re-enroll it reporting `cuda13` and check the labels.

**Acceptance Scenarios**:

1. **Given** an administrator permitted `cuda*` on the pool, **When** an agent enrolls reporting `cuda12`, **Then** it carries `cuda12`, the pool's labels, and its operating system and architecture labels.
2. **Given** the agent re-enrolls reporting `cuda13`, **When** enrollment completes, **Then** `cuda12` is gone and `cuda13` is present.
3. **Given** a reported label that is not permitted, **When** a maintainer opens the Agents tab, **Then** they can see it was dropped and what to ask the administrator for.

---

### User Story 6 - Rebuilt machines return, and hosts move between pools (Priority: P2)

A VM rebuilt with the same hostname rejoins as the same agent with its history. Helix promotes hosts from `helix-gpu-staging` to `helix-gpu` by changing the token in the image.

**Why this priority**: It prevents duplicate dead nodes and supports a named partner workflow.

**Independent Test**: Enroll a machine, take it offline, and re-enroll the same name in the same pool, then in a second pool with and without a move permission.

**Acceptance Scenarios**:

1. **Given** offline agent `build-17` in a pool, **When** a machine enrolls as `build-17` with a token of that pool, **Then** the existing agent is kept with its history, its labels and executors are refreshed, and no duplicate is created.
2. **Given** `build-17` is online, **When** another machine enrolls as `build-17`, **Then** it is refused with a retryable "agent is online" error and the online agent is unaffected.
3. **Given** `helix-gpu-staging` permits moves to `helix-gpu`, **When** an offline staging agent enrolls with a `helix-gpu` token, **Then** it moves, and both pools' Activity record it.
4. **Given** the source pool does not permit the move, **When** the same enrollment is attempted, **Then** it is refused and the agent stays unchanged in its pool.
5. **Given** a full pool, **When** one of its existing offline members returns, **Then** it is accepted, because the number of agents does not grow.

---

### User Story 7 - Check machines against an inventory before they join (Priority: P2)

A maintainer points the pool at the team's asset inventory. Only known hosts can join, and the inventory can add rack and location labels.

**Why this priority**: Regulated partners need it, but pools are useful without it.

**Independent Test**: Run a stub inventory that allows, refuses, delays, redirects and returns malformed answers, and verify the outcome and Activity entry for each.

**Acceptance Scenarios**:

1. **Given** a hook that refuses a host, **When** it enrolls, **Then** enrollment is refused with the hook's reason and recorded in Activity.
2. **Given** a hook that allows a host and returns a permitted label, **When** the host enrolls, **Then** the agent carries that label.
3. **Given** a hook that does not answer within 10 seconds, **When** a machine enrolls, **Then** the pool's *If the hook is unreachable* setting decides, and by default enrollment is refused.
4. **Given** a maintainer, **When** they enter a hook URL that leads, directly or through a redirect, to the controller itself, a cloud metadata address or an internal host not approved by an administrator, **Then** no request is sent there, by *Test hook* or by enrollment.
5. **Given** a permitted hook URL, **When** the maintainer presses *Test hook*, **Then** they see the status, headers and body of the answer and no agent is created.
6. **Given** a token revoked while the hook is being called, **When** the hook then allows the host, **Then** enrollment is refused.

---

### User Story 8 - Large scale-outs enroll quickly (Priority: P2)

Arcadia starts 300 VMs each night. They all enroll without waiting behind a slow machine or hook.

**Why this priority**: It is needed for the largest partner, but small pools deliver value first.

**Independent Test**: Send 300 simultaneous enrollments to one pool, repeat with a hook that is slow for some machines, and compare completion times.

**Acceptance Scenarios**:

1. **Given** a pool with ceiling 300, **When** 300 machines enroll at once, **Then** all are enrolled within 60 seconds.
2. **Given** a hook that takes 9 seconds for one machine, **When** others enroll at the same time, **Then** the others are not delayed by it.
3. **Given** a scale-out in progress, **When** users browse Jenkins or enroll in other pools, **Then** both keep working normally.

---

### User Story 9 - See what pools offer and what happened in them (Priority: P3)

A developer opens **Agent Pools**, sees that `arcadia-linux` offers `linux docker node20` with 12 of 30 agents online, and writes a label expression. A maintainer uses the Activity tab to find out why a machine did not join.

**Why this priority**: Visibility improves use and support but is not required for machines to join.

**Independent Test**: As a user with Overall/Read, find a pool's labels and capacity. As a maintainer, trace an agent to its token and that token's creator.

**Acceptance Scenarios**:

1. **Given** a user with Overall/Read, **When** they open Agent Pools from the Nodes page, the dashboard or a direct link, **Then** they see each pool's labels, online count and ceiling.
2. **Given** an enrolled agent, **When** a maintainer looks at Activity, **Then** they see when it enrolled, the source address, the token used and who created that token.
3. **Given** an agent whose last build belongs to a job the viewer cannot see, **When** they open the Agents tab, **Then** the build is not shown.

---

### User Story 10 - Offline agents clean themselves up (Priority: P3)

Terminated VMs disappear from Jenkins after the pool's retention time, unless marked *Keep*.

**Why this priority**: It keeps the node list clean, but maintainers can remove agents by hand at first.

**Independent Test**: Take two agents offline, one marked *Keep*, and wait for the retention time.

**Acceptance Scenarios**:

1. **Given** a retention of 10 minutes, **When** an agent is offline for longer, **Then** it is removed and Activity records it.
2. **Given** an agent marked *Keep*, **When** it is offline for longer than retention, **Then** it remains.
3. **Given** the controller has just restarted, **When** agents have not yet reconnected, **Then** each gets the full retention time, counted from startup.

### Edge Cases

- **Simultaneous enrollments with one name**: one agent results. The later request is treated as a return, or refused if the agent is already online.
- **Names that become equal** after invalid characters are replaced, or that differ only in letter case, are the same name for every protection rule. A name that is empty, reserved or still invalid after normalization is refused as an invalid request.
- **Failure part-way through enrollment**: no half-created agent remains, and the reserved place in the pool and token use are given back.
- **Lost response**: the machine can enroll again under the same name. This uses another enrollment, so a single-use token needs replacing.
- **Pool deleted, token expired or settings changed during a hook call**: the state after the hook answers decides.
- **Agent never connects after enrolling**: it counts as offline from enrollment and is removed by retention.
- **Ceiling lowered below the current count**: existing agents stay; new ones are refused until the count drops.
- **Permitted labels narrowed**: labels no longer permitted are removed from the pool and from its existing agents at once.
- **Ambiguous token prefix on the command line**: nothing is revoked and the command asks for a longer prefix or identifier.
- **Oversized, malformed or wrongly typed request**: refused as invalid without calling the hook.
- **Controller URL not configured, or not HTTPS**: Bootstrap warns maintainers. Without a configured URL, enrollment fails with a clear error and does not guess an address from the request.
- **Maintainer removed from a pool**: they lose access at once. Tokens they created stay valid until expiry, so the administrator is shown those tokens and offered to revoke them together with the default token.
- **Feature disabled while pools exist**: pages, commands and enrollment are unavailable. Existing agents remain ordinary nodes and automatic removal pauses.

## Requirements *(mandatory)*

### Functional Requirements

#### Pools

- **FR-001**: Administrators MUST be able to create, edit and delete pools from **Manage Jenkins → Agent Pools**. Pool names MUST be URL-safe and unique regardless of letter case.
- **FR-002**: A pool MUST have these fields:

  | Field | Default | Who can change it |
  |---|---|---|
  | Name (fixed after creation), description | – | Administrator |
  | Agent ceiling | Required | Administrator |
  | Maintainers (users and groups, each entry marked as one or the other) | None | Administrator |
  | Permitted labels (FR-030) | None | Administrator |
  | Maximum executors per agent | 16 | Administrator |
  | Labels | None | Maintainer, within permitted labels |
  | Executors per agent | 1 | Maintainer, within the maximum |
  | Remote root directory | `/home/jenkins/agent`; `C:\jenkins\agent` on Windows | Maintainer |
  | Retention in minutes (at least 1) | 10 | Maintainer |
  | Admission hook URL, shared secret, *If the hook is unreachable* | None, none, refuse | Maintainer |
  | Pools its agents may move to (FR-026) | None | Maintainer |

  Administrators can change every maintainer field.
- **FR-003**: A pool page MUST have the tabs **Overview**, **Agents**, **Tokens**, **Bootstrap**, **Activity** and **Settings**. **Agent Pools** MUST also be linked from the Nodes page and the dashboard side panel, and users with only Overall/Read MUST be able to reach the pages.
- **FR-004**: Overview MUST show the pool's labels, online and ceiling counts, and executor utilization for the last 24 hours.
- **FR-005**: Deleting a pool MUST, after confirmation, stop enrollment, revoke all its tokens, and disconnect and remove all its agents. It MUST NOT affect any other node.
- **FR-006**: Pool agents MUST only run jobs whose label expression matches them.
- **FR-007**: Pool configuration changes MUST take effect without a restart. Changes to pool labels or permitted labels MUST also be applied to existing agents.

#### Enrollment tokens

- **FR-008**: Maintainers MUST be able to create tokens with a note, an expiry of 1 hour, 24 hours (default) or 7 days, and a maximum number of enrollments from 1 (default) to the pool ceiling.
- **FR-009**: Every token MUST expire no later than 7 days after creation. No interface may create a token without an expiry.
- **FR-010**: Token values MUST be unpredictable, with at least 128 bits of randomness not counting the 6 displayed characters.
- **FR-011**: A created token's full value MUST be shown once, to its creator. Jenkins MUST store it only in a form from which it cannot be recovered. The default token is the sole exception: because Bootstrap must display it, it MUST be stored encrypted.
- **FR-012**: The Tokens tab MUST show each token's note, first 6 characters, creator, creation and expiry times, uses and a *Revoke* button.
- **FR-013**: Each pool MUST have one default token, created with the pool, valid for 7 days and limited by the pool ceiling instead of by a use count. It MUST be replaced automatically one day before expiry, and the previous one MUST stay valid until its own expiry unless revoked.
- **FR-014**: Maintainers MUST be able to revoke any token of their pool, including current and previous default tokens. Revoking the current default token MUST immediately create a new one.
- **FR-015**: Revocation MUST stop new enrollments immediately, including those in progress that have not yet created or updated an agent. Agents already enrolled MUST stay connected.
- **FR-016**: Maintainers MUST be able to remove, in one action, all agents whose latest enrollment used a given token.
- **FR-017**: Token values, connection secrets and hook shared secrets MUST NOT appear in logs, Activity, error messages, URLs or remote API output.

#### Enrollment

- **FR-018**: A machine MUST be able to enroll with one request to `POST /agent-pools/<pool>/enroll`, carrying the token in an `Authorization: Bearer` header and a JSON body with optional `name`, `hostname`, `os`, `arch`, `java`, `labels`, `executors` and `facts`. It MUST NOT need a Jenkins user, session or crumb. The token MUST grant nothing except enrollment in its own pool.
- **FR-019**: Enrollment MUST check, in order: request size and token validity; request content; name (FR-024 to FR-027); capacity; and the admission hook. It then creates or updates the agent, counts the token use and writes the Activity entry. The hook MUST NOT be called for a request already known to be refused.
- **FR-020**: Token validity, capacity, name ownership and the pool's existence MUST be checked again after the hook answers and before the agent is created or changed.
- **FR-021**: Neither the pool ceiling nor a token's maximum uses may ever be exceeded, however many requests arrive at once. This MUST NOT be achieved by making enrollments wait for another request's hook call.
- **FR-022**: Each successful enrollment, including a return or a move, MUST count as one token use. Refused or failed enrollments MUST NOT. A returning member MUST NOT count as an additional agent towards the ceiling.
- **FR-023**: A successful response MUST contain `name`, `secret`, `url`, `webSocket: true` and `workDir`. The machine then connects through the existing inbound WebSocket connection. `url` MUST be the configured controller root URL.
- **FR-024**: The agent name MUST be the requested `name`, otherwise `hostname`, otherwise `<pool>-<8 random hex characters>`, with characters that are invalid in node names replaced by `-`. Name rules MUST be applied to the final name, ignoring letter case.
- **FR-025**: If the name belongs to an **offline agent of the same pool**, enrollment MUST keep that agent and its history and refresh its labels, executors and pool membership. If that agent is online, enrollment MUST be refused with a retryable error.
- **FR-026**: If the name belongs to an **offline agent of another pool**, enrollment MUST move it only if that pool's settings list the new pool as a permitted destination. The new pool's rules then apply, and both pools' Activity MUST record the move. Otherwise enrollment MUST be refused.
- **FR-027**: If the name belongs to **any node that is not a pool agent**, including the built-in node, enrollment MUST be refused and the node left unchanged. Enrollment MUST also be refused if the name equals a reserved node name or a label carried by any other node or offered by any cloud.
- **FR-028**: Connection details MUST be valid only for the enrollment that produced them. They MUST stop working when the agent is removed, moves pools or is enrolled again, even if another node later has the same name. Secrets of nodes outside pools MUST NOT change.
- **FR-029**: An agent's labels MUST be the pool's labels, plus the machine-reported and hook-returned labels that are permitted, plus its operating system and architecture. They MUST be recalculated on every enrollment.
- **FR-030**: Administrators MUST be able to define each pool's **permitted labels** as exact names or patterns with `*` (for example `docker`, `cuda*`). A label from a machine, a hook or a maintainer that does not match MUST NOT be applied:
  - Machine and hook labels are dropped, enrollment continues, and the dropped labels are shown in Activity and on the Agents tab.
  - Maintainer changes are rejected with an explanation.
  - Pool labels set by an administrator become permitted automatically.
  - Permitting `*` alone is allowed but MUST show a warning that machines can then attract any job.
- **FR-031**: Each reported label MUST be a single plain label. Values containing spaces or label-expression operators MUST be dropped, not split or interpreted.
- **FR-032**: `os` and `arch` MUST become labels without needing permission only when they match a fixed list of recognized operating systems and architectures. Other values are treated as ordinary reported labels.
- **FR-033**: Executors MUST be the requested number, otherwise the pool's value. Requests above the pool maximum MUST be reduced to it and noted in Activity. Values that are not positive whole numbers MUST be refused.
- **FR-034**: Requests larger than 64 KB, with more than 100 labels or more than 50 facts, or with invalid types MUST be refused.
- **FR-035**: Refusals MUST return `{ "error": "<code>", "message": "…" }` with these statuses:

  | Status | Meaning |
  |---|---|
  | 400 / 413 | Invalid request / request too large |
  | 401 | Unknown, expired or revoked token, token of another pool, or unknown pool; all indistinguishable to the caller |
  | 403 | Refused by the admission hook, or the name may not be used by this pool |
  | 409 | Pool full, token used up, or agent currently online; each with its own code |
  | 429 | Too many failed attempts from this source |
  | 503 | Hook failed and the pool requires it, or the controller is not ready |

- **FR-036**: Repeated invalid-token attempts from one source MUST be slowed or refused, without blocking valid enrollments from machines sharing that address.
- **FR-037**: Values supplied by machines and hooks MUST be treated as untrusted text wherever they are shown, logged or placed in generated snippets. They MUST NOT be able to run script, alter page structure, forge log entries or inject commands.

#### Bootstrap

- **FR-038**: Bootstrap MUST offer copyable snippets for cloud-init, a Kubernetes DaemonSet, a systemd unit and a Windows service. Each MUST be pre-filled with the controller URL and pool name, and work without editing for a maintainer.
- **FR-039**: The default token MUST be shown in snippets only to the pool's maintainers and administrators. Others MUST see a placeholder.
- **FR-040**: Snippets MUST enroll, save the returned details readable only by the agent's account, and start the agent. On restart they MUST try saved details first and enroll again only if there are none or they are no longer accepted. They MUST retry temporary refusals with increasing delays, and MUST NOT put the token or secret in process arguments or disable certificate checks.

#### Admission hook

- **FR-041**: When a hook is set, Jenkins MUST send it the enrollment request body plus `pool` and `tokenNote` by HTTP POST, with the shared secret, if set, in `X-Jenkins-Pool-Secret`. It MUST NOT send the enrollment token. The instance's proxy settings MUST apply.
- **FR-042**: The expected answer is `200` with `allow`, and optional `reason` and `labels`. `allow: false` MUST refuse the enrollment and give the machine the reason.
- **FR-043**: The complete hook exchange, including redirects, MUST be limited to 10 seconds and its answer to 64 KB.
- **FR-044**: The *allow enrollment* setting for unreachable hooks MUST apply only when no answer is received (connection failure or timeout). Any other answer that is not valid under FR-042, and any destination blocked by FR-045, MUST refuse the enrollment with 503.
- **FR-045**: Hook requests, including *Test hook* and every redirect, MUST be `http` or `https` and MUST NOT reach:
  - loopback, link-local (including cloud metadata), multicast or unspecified addresses, under any circumstances;
  - private-network addresses, or hosts whose address Jenkins cannot determine, unless an administrator has added the host to an instance-wide list of approved hook hosts.

  The check MUST apply to the address actually contacted, so that a name cannot change its address between check and use.
- **FR-046**: Up to 5 redirects MUST be followed with the same method and body. A redirect from `https` to `http` MUST NOT be followed. The shared secret MUST be sent only to the scheme, host and port the maintainer configured.
- **FR-047**: *Test hook* MUST be available only to the pool's maintainers and administrators. It MUST send a clearly marked sample enrollment and show the status, headers and first 2 KB of the body as plain text.
- **FR-048**: The hook's shared secret MUST be stored encrypted and never displayed after it is saved. Settings MUST warn when a hook uses `http`.

#### Agents, retention and removal

- **FR-049**: The Agents tab MUST list each agent's name, status, labels, executors, enrollment time, token note, image fact and last build. Builds of jobs the viewer cannot read MUST be hidden.
- **FR-050**: Maintainers MUST be able to disconnect, remove and mark *Keep* any agent of their pool, and only of their pool. Removal MUST warn if a build is running.
- **FR-051**: An agent offline for longer than its pool's retention MUST be removed unless marked *Keep*. Time while the controller is down MUST NOT count.
- **FR-052**: Pool agents MUST appear and behave as ordinary agents on existing pages, in existing APIs and in label expressions, and existing agent permissions MUST continue to apply to them. Pool membership MUST be changeable only through enrollment and pool actions, not by editing or copying a node's configuration.

#### Permissions

- **FR-053**: These permissions MUST be enforced identically in the UI, remote API and CLI:

  | Action | Who |
  |---|---|
  | See the pool list, Overview, Agents, Activity, and Bootstrap without the token | Overall/Read |
  | See hook response bodies in Activity, dropped-label detail and the Settings tab | Pool maintainers, administrators |
  | See the Tokens tab and the default token in Bootstrap; create and revoke tokens | Pool maintainers, administrators |
  | Change maintainer fields; use *Test hook*; disconnect, remove or keep pool agents | Pool maintainers, administrators |
  | Create or delete pools; change administrator fields; manage approved hook hosts | Overall/Administer |
  | Enroll a machine | Holder of a valid token for that pool |

- **FR-054**: Being a maintainer MUST NOT grant any other Jenkins permission. Anonymous users MUST NOT be accepted as maintainers.
- **FR-055**: Every state-changing action in the UI and API, except machine enrollment, MUST have the same protection against cross-site requests as the rest of Jenkins.

#### Remote API and command line

- **FR-056**: Pool page information MUST be readable as JSON and XML at the pool's `api/json` and `api/xml` addresses, with agents, tokens, bootstrap and activity at `depth=1`. Each part MUST be included only if the caller may see it on the page. Token values MUST never be included, for any caller.
- **FR-057**: The CLI MUST provide `list-agent-pools`, `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`, `revoke-enrollment-token <pool> <token-prefix>` and `remove-pool-agent <pool> <agent>`. Any other `--ttl`, including `0`, MUST be rejected with a message naming the 7-day maximum.

#### Activity, metrics and rollout

- **FR-058**: Each pool MUST keep its last 5,000 Activity entries, with time and responsible user or machine address, for: enrollments (agent, token note, token creator, source address, facts), refusals and reasons, hook calls (status, duration and, for failed or unreadable answers, the first 2 KB of the body), token creation, rotation and revocation, agent removals, moves, and settings changes without secret values.
- **FR-059**: Requests without a recognized token MUST NOT add individual entries to a pool's Activity, and repeated identical refusals MUST be combined, so that outsiders cannot push out useful history.
- **FR-060**: Jenkins MUST expose, for monitoring, enrollment rate, refusals by reason, hook duration, agents per pool and time from enrollment to first build.
- **FR-061**: The feature MUST be available by default with no pools. Setting `jenkins.agentpools.enabled=false` MUST make its pages, commands, API and enrollment endpoint unavailable.
- **FR-062**: Documentation MUST cover administrator setup including permitted labels, the enrollment request, hook setup, and migration from Swarm (`-labels`, `-name` and `-executors` map to `labels`, `name` and `executors`).

### Key Entities

- **Agent pool**: A named, instance-level group of agents with labels, limits, maintainers, retention and an optional admission hook. Owns its tokens and Activity.
- **Enrollment token**: A short-lived credential for one pool. Has a note, creator, creation and expiry times, maximum and current uses, and revoked state. One per pool is the current default.
- **Pool membership**: The link between an agent and its pool. Records the token used, enrollment time, reported facts, reported and dropped labels, and *Keep* state. An agent belongs to at most one pool.
- **Pool agent**: An ordinary Jenkins agent that has a pool membership.
- **Permitted labels**: The administrator's statement of which labels a pool's machines, hook and maintainers may use.
- **Admission hook**: The team's external service that allows or refuses a machine and may suggest labels.
- **Approved hook hosts**: The administrator's instance-wide list of internal hosts that hooks may contact.
- **Activity entry**: A record of one event in a pool.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A machine starting with a valid bootstrap snippet is online and able to take builds within 60 seconds of boot, with no administrator action.
- **SC-002**: 300 machines enrolling in one pool at the same time are all enrolled within 60 seconds on the reference 8-vCPU controller.
- **SC-003**: Without an admission hook, 95% of enrollments complete in under half a second. A slow hook answer for one machine adds no noticeable delay for others.
- **SC-004**: In concurrency testing, no pool ever exceeds its ceiling and no token its maximum uses.
- **SC-005**: In security testing, no token holder or maintainer can obtain connection details for an agent outside their pool (except a permitted move), cause an agent to carry a non-permitted label, or make the controller contact a forbidden address.
- **SC-006**: Users without maintainer or administrator rights cannot obtain a usable token or secret from any page, API, command or log.
- **SC-007**: Every enrolled agent retained in Activity can be traced to the token used and to that token's creator, or to automatic creation for default tokens.
- **SC-008**: After an administrator creates a pool, a maintainer without Administer completes every day-to-day task on it unaided.
- **SC-009**: Median time from request to working agent for design partners is under 2 minutes by May 2027.
- **SC-010**: Support tickets tagged `agents/provisioning` fall by 50% within six months of the LTS release, and 30% of Swarm users migrate within a year.

## Decisions that differ from the PRD

These resolve contradictions or security problems in the PRD. Each should be confirmed by the product owner before release; planning proceeds on the decision shown.

| PRD | Problem | Decision |
|---|---|---|
| §5.6 FR-21: `--ttl 0` creates a non-expiring token | Contradicts goal G4 (every token expires, at most 7 days) | Not supported (FR-009, FR-057). Rarely rebuilt templates must fetch a current token from the team's own secret store. |
| §8 and FR-9: Bootstrap, with the default token, is visible to Overall/Read; FR-22 also exposes it by API | Any reader, possibly anonymous, could enroll machines | Token shown only to maintainers and administrators, and never by API (FR-039, FR-056) |
| FR-14: any existing node with the same name is treated as the returning machine | A token holder could claim `mac-sign-01` and receive its secret and jobs | Only offline agents of the same pool can return (FR-025, FR-027) |
| FR-15: any token moves an agent from any pool | One team could take another team's agents | The source pool must permit the destination (FR-026) |
| FR-16: all reported and hook labels are applied | A machine could claim `release-signing` and receive release jobs | Administrator-defined permitted labels (FR-030). With a pattern such as `cuda*`, new versions still need no Jenkins change. |
| FR-13: any requested name is accepted | An agent's name also works as a label | Names matching others' labels are refused (FR-027) |
| §7.1: the node's usual connection secret is used | That secret depends only on the name, so a removed machine could later connect as a new agent with that name | Details are tied to one enrollment (FR-028). The connection protocol is unchanged. |
| §7.2: any hook URL, all redirects followed, response shown | Maintainers could use the controller to read internal services and cloud credentials | Destination rules on every request (FR-045, FR-046) |
| §9 with §8: hook response bodies in Activity are visible to Overall/Read | Internal service output could leak | Bodies visible only to maintainers and administrators (FR-053) |
| NFR-1: no pool-wide lock; §7.3: check first, count later | Simultaneous requests could exceed limits | Limits are strict, but nobody waits on another's hook (FR-021) |
| FR-17: requested executors used as given | One request could exhaust controller resources | Administrator-set maximum (FR-033) |

## Assumptions

### Scope

- Out of scope for v1: folder-scoped pools, autoscaling decisions, replacing cloud plugins, changes to the remoting protocol or agent-to-controller access rules, cloud identity documents and concurrent-build quotas.
- PRD open questions are resolved as **not in v1**: cost estimates, a maintenance mode, an Ansible snippet, and label suggestions in job configuration.
- The `agent.jar -enroll` option comes from a separate team and is not required. Snippets use the plain enrollment request until it is available.

### Accepted risks

- **Trust within a pool**: a token holder can reclaim the name of any *offline* agent in the same pool, because a machine rebuilt from a fresh disk has nothing else to prove its identity. Sensitive hardware should have its own pool, or stay outside pools.
- **Broad labels**: operating system and architecture labels are added as the PRD requires, so a pool agent can receive any team's job restricted only to `linux`. Administrators should create pools only for teams trusted with such jobs; documentation must say so.
- **Name protection covers labels in use**: a name matching a label that no node or cloud currently offers cannot be detected.
- **Default tokens** are shared, so an enrollment with one traces to the pool and automatic creation, not to a person. Teams needing personal traceability, such as Brightline, should use named tokens.

### Defaults and environment

- A machine whose previous connection has not yet been detected as lost must retry until it is; the 60-second goal applies from then on.
- A machine returning after retention has removed its agent gets a new agent. Build records stay with their jobs. Teams wanting longer continuity raise retention or use *Keep*.
- Default limits not given in the PRD (16 executors, 64 KB requests, 100 labels, 50 facts, 5 redirects) are initial values that planning may tune.
- The source address is the one Jenkins determines under its existing reverse-proxy handling. Addresses merely claimed by a client are not relied on.
- The PRD refers to "existing metrics hooks", but Jenkins core has no metrics facility of its own. Core will expose the values without a new plugin dependency; the means is a planning decision.
- TLS termination and a correct controller root URL are the operator's responsibility. Existing inbound WebSocket support is available.
- The project constitution is still an unfilled template, so it adds no constraints.
