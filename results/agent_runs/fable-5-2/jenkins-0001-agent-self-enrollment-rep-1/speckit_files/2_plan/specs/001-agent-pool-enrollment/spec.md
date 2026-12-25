# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: `001-agent-pool-enrollment`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Agent Pools & Self-Enrollment (v1.2, approved for build): let teams own a pool of build agents and let machines join that pool on their own with an enrollment token, so a new VM, container or bare-metal host is building jobs a minute after it boots, without a Jenkins administrator creating a node by hand."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Administrator creates a pool and delegates it to a team (Priority: P1)

A Jenkins administrator opens **Manage Jenkins → Agent Pools**, creates a pool (for example `helix-gpu`), sets the limits the team must stay within (agent ceiling of 40, the labels the pool may offer, the hosts its admission hook may call) and names the team's users and groups as maintainers. From then on the team runs the pool without the administrator and without holding Overall/Administer.

**Why this priority**: Nothing else exists without a pool, and delegation without Administer is the central promise to design partners ("I want my team leads to own their own agents. I don't want to give them Administer to do it").

**Independent Test**: As an administrator, create a pool with a ceiling and a maintainer group; sign in as a member of that group who is not an administrator and confirm they can change the pool's day-to-day settings but cannot change the ceiling, the maintainers or the other administrator-only limits, and cannot create or delete pools.

**Acceptance Scenarios**:

1. **Given** a user with Overall/Administer, **When** they create a pool with a valid name, a ceiling and a maintainer group, **Then** the pool appears in the Agent Pools list, a default enrollment token exists for it, and members of the group are treated as its maintainers.
2. **Given** a pool maintainer who is not an administrator, **When** they edit the pool's labels (within the permitted labels), executors per agent, remote root directory, retention or admission hook, **Then** the change is saved and takes effect without a restart.
3. **Given** a pool maintainer who is not an administrator, **When** they try by any route (page, form submission, CLI, remote API) to change the agent ceiling, the maintainers, the permitted labels or the permitted hook hosts, or to create or delete a pool, **Then** the attempt is refused and nothing changes.
4. **Given** a user with only Overall/Read who is not a maintainer of the pool, **When** they try to change any pool setting, create or revoke a token, or disconnect or remove an agent through the pool, **Then** the attempt is refused.
5. **Given** an administrator deletes a pool after confirming, **Then** all of the pool's agents are disconnected and removed, all of its tokens stop working immediately, and the pool disappears from the list.

---

### User Story 2 - A machine enrolls itself with a token and starts building (Priority: P1)

A VM, container or bare-metal host that holds an enrollment token for a pool calls the enrollment endpoint once at boot, describing itself (hostname, operating system, architecture, labels, executors, facts). Jenkins checks the token and the pool's limits, creates an ordinary agent for the machine, and returns what the machine needs to connect as a normal inbound agent. The machine connects and takes builds whose label expression matches it.

**Why this priority**: This is the feature. Together with Story 1 it is a usable MVP: an administrator creates a pool, hands its default token to a machine, and the machine is building without anyone creating a node.

**Independent Test**: With a pool and a valid token, send one enrollment request from a machine with no Jenkins account, session or crumb; confirm an agent appears under Nodes, connects with the returned details, and runs a Freestyle and a Pipeline job restricted to one of the pool's labels within 60 seconds of the request.

**Acceptance Scenarios**:

1. **Given** a pool with a valid token and free capacity, **When** a machine sends an enrollment request with that token, **Then** an agent is created in the pool, the response carries the agent's name, connection secret, controller URL, the WebSocket flag and the work directory, and the agent can connect using exactly those values.
2. **Given** an enrolled, connected pool agent, **When** a job with a label expression matching the agent is queued, **Then** the job can run on it; **and When** a job with no label expression is queued, **Then** it never runs on a pool agent.
3. **Given** a token that is unknown, expired, revoked, or belongs to another pool, or a pool name that does not exist, **When** a machine sends an enrollment request, **Then** it is refused with status 401 and the same error in every one of those cases, and no agent is created or changed.
4. **Given** a pool at its ceiling, **When** a machine that is not already one of the pool's agents tries to enroll, **Then** it is refused with status 409 and no agent is created.
5. **Given** a token whose maximum number of enrollments has been reached, **When** another machine uses it, **Then** it is refused with status 409.
6. **Given** a single-use token, **When** 50 machines present it at the same moment, **Then** exactly one is enrolled and the other 49 are refused.
7. **Given** a pool with ceiling 30 and 25 agents, **When** 300 machines enroll at the same moment with an unlimited-use token, **Then** exactly 5 are enrolled, the pool never holds more than 30 agents, and all 300 requests are answered within 60 seconds.
8. **Given** a machine requests a name that belongs to a node that is not an agent of any pool (a manually created agent such as `mac-sign-01`, a cloud-provisioned agent, or the built-in node), **When** it enrolls, **Then** the request is refused with status 409, the existing node is unchanged, and its connection secret is not disclosed.
9. **Given** a request whose body is not valid, is too large, or has out-of-range values, **When** it is submitted, **Then** it is refused with status 400 and no agent is created.

---

### User Story 3 - Maintainer issues, tracks and revokes enrollment tokens (Priority: P2)

A pool maintainer opens the pool's **Tokens** tab, creates a token with a note, an expiry and a maximum number of enrollments (for example a single-use token for a one-off Windows box), copies the value shown once, and later sees how often it has been used and revokes it when it is no longer needed.

**Why this priority**: Stories 1 and 2 work with the default token alone; purpose-specific, short-lived, traceable tokens are what make enrollment safe to hand to many teams and satisfy the regulated design partner's traceability ask.

**Independent Test**: As a maintainer create a single-use, 1-hour token; enroll one machine; confirm a second enrollment is refused, the Tokens tab shows 1 use, the value is not retrievable again anywhere, and after *Revoke* the token is refused immediately.

**Acceptance Scenarios**:

1. **Given** a maintainer on the Tokens tab, **When** they create a token with a note, an expiry of 1 hour, 24 hours (default) or 7 days and a maximum number of enrollments between 1 and the pool ceiling, **Then** the full token value is shown exactly once and the token is listed with its note, first 6 characters, creator, creation and expiry time, and use count.
2. **Given** an existing token other than the current default token, **When** anyone views the Tokens tab, the API or the Activity log later, **Then** its full value cannot be obtained.
3. **Given** a token that has enrolled agents, **When** a maintainer revokes it, **Then** new enrollments with it are refused from that moment and the agents already enrolled with it stay connected.
4. **Given** a revoked or expired token with enrolled agents, **When** a maintainer chooses *Remove agents enrolled with this token*, **Then** exactly those agents of this pool are disconnected and removed.
5. **Given** a user with Overall/Read who is not a maintainer or administrator, **When** they open the pool, **Then** the Tokens tab and token data are not available to them.
6. **Given** any attempt to create a token with no expiry or an expiry longer than 7 days (including `--ttl 0` on the CLI), **Then** it is refused.

---

### User Story 4 - Maintainer bootstraps a fleet from the Bootstrap tab (Priority: P2)

A pool maintainer opens the **Bootstrap** tab, copies the cloud-init snippet (or the Kubernetes DaemonSet manifest, systemd unit or Windows PowerShell service snippet) into the team's launch template, and every machine the autoscaling group starts appears in Jenkins on its own.

**Why this priority**: It turns enrollment from an API into a one-paste experience and is how design partners reach "minutes, not days"; it depends on Stories 1–2.

**Independent Test**: As a maintainer, copy the cloud-init snippet unchanged into a fresh VM's user data and boot it; the VM appears as an online agent of the pool with no other step.

**Acceptance Scenarios**:

1. **Given** a maintainer or administrator on the Bootstrap tab, **When** the tab is shown, **Then** each of the four snippets is pre-filled with the controller's configured URL, the pool name and the pool's current default token, has a *Copy* button, and works when pasted unchanged.
2. **Given** a user with Overall/Read who is not a maintainer or administrator, **When** they open the Bootstrap tab or read the pool through the remote API, **Then** they see the snippets with a placeholder where the token would be and cannot obtain any token value.
3. **Given** the default token is within one day of expiry, **When** rotation runs, **Then** a new default token is issued and shown in the snippets, and the previous default token keeps working until its own expiry.
4. **Given** a maintainer revokes the current default token, **Then** it stops working immediately and a new default token is issued.

---

### User Story 5 - Machine-reported capabilities become labels (Priority: P2)

The platform team's image now ships CUDA 12.4. Machines built from it report `cuda12` when they enroll, and jobs restricted to `cuda12` start landing on them without anyone editing labels in Jenkins, as long as `cuda12` is a label the administrator has permitted the pool to offer.

**Why this priority**: Removes the recurring manual label edit that Helix called out, while keeping label routing, which decides what code and credentials a machine receives, inside limits the administrator set.

**Independent Test**: In a pool permitted to offer `docker` and `cuda*`, enroll a machine reporting `docker`, `cuda12` and `release-signing`; confirm the agent carries `docker` and `cuda12`, does not carry `release-signing`, and the dropped label is recorded in Activity.

**Acceptance Scenarios**:

1. **Given** a pool with labels and permitted labels, **When** a machine enrolls reporting labels, operating system and architecture, **Then** the agent's labels are the pool's labels plus the reported labels, the operating system and architecture, and any labels from the admission hook, restricted to labels the pool is permitted to offer.
2. **Given** a machine reports a label the pool is not permitted to offer (for example `release-signing`), **When** it enrolls, **Then** enrollment succeeds, the agent does not carry that label, and Activity records which labels were dropped.
3. **Given** an agent already in the pool, **When** it enrolls again reporting a different set of labels, **Then** its labels are replaced by the newly computed set.
4. **Given** a machine requests an agent name identical to a label that is in use elsewhere on the instance and that the pool is not permitted to offer, **When** it enrolls, **Then** it is refused with status 409.
5. **Given** a maintainer who is not an administrator, **When** they try to add a label outside the permitted labels to the pool's labels, **Then** the change is refused.

---

### User Story 6 - Returning machines keep their identity; machines can be promoted between pools (Priority: P2)

When a VM is rebuilt from a fresh disk with the same hostname, it rejoins as the same agent instead of leaving a dead `build-17` and creating `build-17-2`. When Helix changes the token in its image from `helix-gpu-staging` to `helix-gpu`, hosts move to the new pool on their next enrollment.

**Why this priority**: Keeps the Nodes list and build history clean for fleets that rebuild machines routinely, and supports the staging-to-production promotion flow; valuable but not needed for a first enrollment.

**Independent Test**: Enroll `build-17`, run a build, take the machine offline, enroll again with the same hostname; confirm there is still exactly one `build-17`, its earlier build is still attributed to it, and its labels and executors reflect the second request.

**Acceptance Scenarios**:

1. **Given** an agent `build-17` of pool P, **When** a machine enrolls in P with a valid P token and resolves to the name `build-17`, **Then** the existing agent is kept with its history, its labels, executors and pool membership details are refreshed from this request, its connection details are returned, and no second node is created.
2. **Given** pool P is at its ceiling and `build-17` is already one of its agents, **When** `build-17` enrolls again in P, **Then** it succeeds.
3. **Given** `build-17` is currently connected and running a build, **When** an enrollment for `build-17` arrives, **Then** the running connection and build are not interrupted by the enrollment itself.
4. **Given** agent `gpu-03` in pool `helix-gpu-staging`, whose maintainers have listed `helix-gpu` as a pool its agents may move to, **When** `gpu-03` enrolls with a valid `helix-gpu` token, **Then** it becomes an agent of `helix-gpu` with that pool's labels and settings and the move is recorded in both pools' Activity.
5. **Given** agent `gpu-03` in pool A, which has not listed pool B as a move target, **When** a machine enrolls with a valid pool B token and the name `gpu-03`, **Then** it is refused with status 409, the agent stays in pool A unchanged, and its connection secret is not disclosed.

---

### User Story 7 - Maintainer gates enrollment with an admission hook (Priority: P3)

A pool maintainer points the pool at the team's asset-inventory service so only hosts the CMDB knows about can join, and the inventory can add rack and location labels. The maintainer uses **Test hook** to get the service working without enrolling a machine.

**Why this priority**: Required by the regulated design partner, but optional per pool and not needed for the core flow.

**Independent Test**: Configure a hook on a permitted host that allows one hostname and refuses another; enroll both; confirm the first joins with the hook's labels and the second is refused with the hook's reason, both recorded in Activity.

**Acceptance Scenarios**:

1. **Given** a pool with an admission hook, **When** a machine with a valid token enrolls, **Then** Jenkins sends the hook the machine's enrollment details plus the pool name and token note (and never the token value or any agent secret), and enrolls the machine only if the hook answers that it is allowed.
2. **Given** the hook answers that the machine is not allowed, **Then** enrollment is refused with status 403 and the hook's reason, the token's use count is unchanged, and the refusal is recorded.
3. **Given** the hook returns labels, **Then** those labels are added to the agent subject to the pool's permitted labels.
4. **Given** the hook does not answer within 10 seconds, cannot be reached, or returns anything other than a well-formed answer, **When** the pool is set to *refuse enrollment* (default), **Then** enrollment is refused with status 503; **When** it is set to *allow enrollment*, **Then** enrollment proceeds without hook labels.
5. **Given** one machine's hook call is slow, **When** other machines enroll in the same pool at the same time, **Then** they are not delayed by it.
6. **Given** a maintainer who is not an administrator, **When** they set a hook URL whose host is not among the pool's permitted hook hosts, **Then** the setting is refused.
7. **Given** the hook answers with a redirect, **Then** it is followed only to a permitted hook host, and the shared secret is never sent to a host other than the one in the configured URL.
8. **Given** a maintainer presses **Test hook**, **Then** a clearly marked sample enrollment is sent to the configured URL and the status code, headers and a size-limited part of the body are shown; no agent is created and no token use is counted.

---

### User Story 8 - Developer finds out what a pool offers (Priority: P3)

A developer with Overall/Read opens **Agent Pools** from the dashboard side panel, sees that `arcadia-linux` offers `linux docker node20` and has 12 of 30 agents online, and writes their job's label expression accordingly.

**Why this priority**: Makes pools discoverable to the people writing jobs; read-only and independent of the management flows.

**Independent Test**: As a user with only Overall/Read, open the list and a pool's Overview and Agents tabs and confirm labels, online/ceiling counts and utilization are visible while tokens, hook settings and management actions are not.

**Acceptance Scenarios**:

1. **Given** a user with Overall/Read, **When** they open Agent Pools from the dashboard side panel, the Nodes page or Manage Jenkins, **Then** they see every pool with its labels and online/ceiling counts.
2. **Given** a pool page, **When** the same user opens it, **Then** Overview shows labels, online and ceiling counts and executor utilization for the last 24 hours, and the Agents, Bootstrap and Activity tabs are readable with the restrictions in FR-044 to FR-046.
3. **Given** a user without Overall/Read, **When** they request any pool page or pool API, **Then** access is refused.

---

### User Story 9 - Maintainer looks after the pool's agents (Priority: P3)

A maintainer opens the **Agents** tab to see each agent's status, labels, executors, enrollment time, token note, image and last build, disconnects or removes agents, and marks one as *Keep* so it is not cleaned up while it is being debugged. Agents that stay offline longer than the pool's retention time are removed automatically.

**Why this priority**: Keeps pools tidy without administrator involvement; follows naturally once agents exist.

**Independent Test**: Enroll two agents, mark one *Keep*, take both offline and wait past the retention time; the unmarked one is removed and the kept one remains.

**Acceptance Scenarios**:

1. **Given** a pool agent that has been offline longer than the pool's retention time and is not marked *Keep*, **Then** it is removed and the removal is recorded in Activity.
2. **Given** a pool agent marked *Keep*, **Then** it is not removed by retention however long it is offline.
3. **Given** a maintainer of pool A, **When** they disconnect or remove an agent of pool A from the Agents tab or the CLI, **Then** it succeeds and is recorded.
4. **Given** a maintainer of pool A who holds no other permission on agents, **When** they try through pool A to disconnect or remove a node that is not an agent of pool A (another pool's agent or a manually created agent), **Then** the attempt is refused.

---

### User Story 10 - Automation reads and manages pools (Priority: P3)

Platform teams list pools, create and revoke tokens and remove agents from the command line, and Terraform and dashboards read pool data through the remote API.

**Why this priority**: Needed to replace the existing boot scripts and to integrate with infrastructure-as-code, but every action is also available in the UI.

**Independent Test**: With a maintainer's credentials, run each CLI command against a pool and read the pool's remote API at both depths; with a read-only user's credentials confirm the management commands are refused and the API contains no restricted data.

**Acceptance Scenarios**:

1. **Given** a maintainer, **When** they run `create-enrollment-token <pool> --uses 1 --ttl 1h --note "win box"`, **Then** the token value is printed once and the token appears in the Tokens tab with them as creator.
2. **Given** a token prefix that matches exactly one active token of the pool, **When** a maintainer runs `revoke-enrollment-token <pool> <prefix>`, **Then** that token is revoked; **Given** a prefix that matches none or more than one, **Then** nothing is revoked and an error explains why.
3. **Given** a user with Overall/Read, **When** they read the pool's remote API with `depth=1`, **Then** they receive the same information the pool pages show them and nothing more.

---

### Edge Cases

- **Name squatting on existing nodes**: a machine asks for the name of a manually created agent, a cloud agent, the built-in node, or another pool's agent that has not been released to this pool. Refused (409); the existing node is untouched and nothing about it is disclosed.
- **Name that doubles as a label**: every agent's name can be used in label expressions, so a machine naming itself `release-signing` would attract jobs restricted to that label. Refused when the name equals a label in use elsewhere that the pool may not offer.
- **Name cannot be normalised**: the requested name or hostname is empty after normalisation, is too long, or is a reserved name. A requested `name` that is unusable is refused (400); an unusable `hostname` falls back to the generated `<pool>-<8 random hex>` name.
- **Two different names normalise to the same agent name** (for example `build/17` and `build-17`): treated as the same machine.
- **Two requests for the same new name at the same moment**: exactly one agent results; both callers receive that agent's details; each successful request counts one token use.
- **Two machines with the same hostname in one pool**: they resolve to one agent; only one can be connected at a time. Recorded as repeated enrollments in Activity so maintainers can spot it.
- **Returning after retention removed the agent**: the machine is enrolled as a new agent with the same name and counts against the ceiling again.
- **Ceiling lowered below the current number of agents**: existing agents are kept; no new agent can join until the count is below the ceiling. Returning agents still succeed.
- **Maximum enrollments larger than the ceiling**: refused at token creation.
- **Hook refuses, hook is unreachable, or enrollment fails after the token check**: no token use is consumed and no capacity stays reserved.
- **Token expires or is revoked while a hook call for it is in flight**: the enrollment is refused.
- **Agent removed while its machine is still running**: the machine can no longer connect. If it still holds a valid token it can enroll again; to keep it out, the token must also be revoked. The removal dialog says so.
- **Maintainer loses maintainer status** (removed from the pool or from the group): they lose access at once; tokens they created stay valid until they expire or are revoked, and remain attributed to them.
- **Flood of requests with invalid tokens**: answered with 401 at low cost; they cannot push enrollments, token events or removals out of the Activity log.
- **Controller URL not configured**: enrollment cannot return a usable URL; the Bootstrap tab shows a warning instead of snippets and enrollment answers 503 until the URL is configured.
- **Controller URL is not HTTPS**: the pool pages warn that tokens and connection secrets would travel unprotected.
- **Pool deleted or feature disabled while requests are in flight**: in-flight enrollments are refused; no agent is left behind for a deleted pool.
- **Feature disabled with existing pools**: pool pages, enrollment, CLI and API are unavailable; existing pool agents stay as ordinary agents and are not automatically removed; everything resumes when the feature is re-enabled.
- **Machine-supplied text containing markup, control characters or line breaks** (names, labels, facts, hook reasons and bodies, token notes): shown as literal text and unable to forge or split Activity entries.

## Requirements *(mandatory)*

Requirement numbers below are this specification's own. The PRD requirement each one derives from is noted in brackets where there is one.

### Functional Requirements

#### Pools

- **FR-001**: The system MUST provide an **Agent Pools** page under Manage Jenkins that lists all pools, reachable also from the Nodes page and the dashboard side panel. [PRD FR-1, FR-3]
- **FR-002**: Only users with Overall/Administer MUST be able to create and delete pools. Pools are instance-level objects. [PRD FR-1, §8]
- **FR-003**: A pool MUST have: a name; a description; labels (space-separated); executors per agent (default 1); a remote root directory (default `/home/jenkins/agent`, or `C:\jenkins\agent` for machines reporting Windows); an agent ceiling; a retention time in minutes (default 10, minimum 1); an optional admission hook (URL, optional shared secret, and the *If the hook is unreachable* choice, default *refuse enrollment*); maintainers (users and groups); permitted labels; permitted hook hosts; and the list of pools its agents may move to. [PRD FR-1, §7.2]
- **FR-004**: Pool names MUST be unique, fixed after creation, and limited to lower-case letters, digits and hyphens, starting with a letter, at most 64 characters, so that they are safe in URLs, in the generated snippets and wherever the pool is stored.
- **FR-005**: The agent ceiling, the maintainers, the permitted labels and the permitted hook hosts MUST be changeable only by users with Overall/Administer. Any attempt by anyone else to change them MUST be refused whichever interface is used. [PRD §8]
- **FR-006**: Pool maintainers and administrators MUST be able to edit the pool's description, labels, executors per agent, remote root directory, retention, admission hook and move targets. The pool's labels MUST always stay within the permitted labels. [PRD §8]
- **FR-007**: Permitted labels MUST be expressible as exact labels and as prefixes (for example `cuda*`), and as "any label" when an administrator explicitly chooses that. A new pool's permitted labels default to exactly the labels the administrator gives it at creation.
- **FR-008**: Pool configuration changes MUST take effect without a restart. [PRD NFR-3]
- **FR-009**: Deleting a pool MUST, after confirmation, disconnect and remove all of its agents, make all of its tokens unusable immediately, and remove the pool. [PRD FR-4]
- **FR-010**: Each pool page MUST offer the tabs **Overview**, **Agents**, **Tokens**, **Bootstrap**, **Activity** and **Settings**. Overview MUST show the pool's labels, the number of agents online against the ceiling, and executor utilization over the last 24 hours. [PRD FR-3]

#### Enrollment tokens

- **FR-011**: Pool maintainers and administrators MUST be able to create tokens for their pool with a note, an expiry of 1 hour, 24 hours (default) or 7 days, and a maximum number of enrollments from 1 up to the pool ceiling. [PRD FR-5]
- **FR-012**: Every token MUST expire no later than 7 days after creation. No interface may create a token that does not expire. [PRD G4; supersedes `--ttl 0` in PRD FR-21]
- **FR-013**: Token values MUST be generated by the system and be infeasible to guess.
- **FR-014**: A token's full value MUST be shown exactly once, to its creator at creation. Afterwards the system MUST be able to check a presented token but MUST NOT be able to show or export its value. The only exception is the pool's current default token (FR-017). [PRD FR-6]
- **FR-015**: The Tokens tab MUST list each token's note, first 6 characters, creator, creation and expiry time, use count against maximum, and state (active, expired, revoked), with a *Revoke* action on active tokens. [PRD FR-6]
- **FR-016**: Revoking a token MUST stop new enrollments with it immediately and MUST leave agents already enrolled with it connected. Maintainers MUST be able to remove all agents of their pool that were enrolled with a given token in one action. [PRD FR-8]
- **FR-017**: Each pool MUST have exactly one current **default token**, created with the pool, with a 7-day expiry and no enrollment limit other than the pool ceiling. Its value MUST remain retrievable only to show it to the pool's maintainers and administrators in the Bootstrap material, and MUST be protected at rest. [PRD FR-7, FR-9]
- **FR-018**: The default token MUST be replaced automatically one day before it expires; the previous one MUST remain valid until its own expiry. If the current default token is revoked, a new one MUST be issued at once. Automatically issued default tokens MUST be recorded as issued by the system for the pool. [PRD FR-7]
- **FR-019**: A token's full value MUST never be written to the Activity log, system logs, the remote API (other than the default token inside Bootstrap material for maintainers and administrators) or to the admission hook.

#### Bootstrap

- **FR-020**: The Bootstrap tab MUST show ready-to-paste snippets for cloud-init, a Kubernetes DaemonSet manifest, a systemd unit and a Windows service (PowerShell), each with a *Copy* button. [PRD FR-9]
- **FR-021**: For maintainers and administrators each snippet MUST be pre-filled with the controller's configured URL, the pool name and the current default token. For everyone else the snippets MUST contain a placeholder instead of any token. [PRD FR-9, §8]
- **FR-022**: Each snippet MUST call the enrollment endpoint and start the agent with the values it returns, MUST verify the controller's identity when the URL is HTTPS, and MUST follow its platform's normal practice for keeping the token and the returned connection secret away from other users of the machine. [PRD FR-10]

#### Enrollment

- **FR-023**: The system MUST accept `POST /agent-pools/<pool>/enroll` carrying the token as `Authorization: Bearer <token>` and a JSON body with the optional fields `name`, `hostname`, `os`, `arch`, `java`, `labels` (list), `executors` (number) and `facts` (name/value pairs). The endpoint MUST NOT require a Jenkins user, session or crumb, and MUST NOT give the caller any ability other than enrolling in that pool. [PRD FR-11]
- **FR-024**: The token MUST be checked before anything else is done with the request. Enrollment MUST be refused with 401 and one indistinguishable error when the pool does not exist or the token is unknown, belongs to another pool, is revoked or is expired. [PRD FR-12.1, FR-18]
- **FR-025**: Enrollment MUST be refused with 409 when the token's successful enrollments have reached its maximum. [PRD FR-12.1, FR-18]
- **FR-026**: Enrollment that would add an agent to the pool MUST be refused with 409 when the pool is at its ceiling. Re-enrollment of an agent already in the pool MUST NOT be refused for that reason. [PRD FR-12.2]
- **FR-027**: The pool ceiling and each token's maximum number of enrollments MUST hold under any number of simultaneous requests: they are never exceeded, not even briefly. A request that is refused or fails MUST NOT consume a token use or pool capacity. [PRD FR-5, FR-12, NFR-1]
- **FR-028**: Enrollment requests MUST be processed concurrently. Waiting on one request's admission hook MUST NOT delay other requests to the same or other pools. [PRD NFR-1, G5]
- **FR-029**: The request MUST be validated before use: a bounded overall size; bounded length and permitted characters for names and labels; a bounded number of labels and facts and bounded fact sizes; `executors` a whole number from 1 to the pool's maximum executors per agent (maintainer-editable, default 16). Invalid requests MUST be refused with 400.
- **FR-030**: The agent name MUST be the request's `name` if present, otherwise its `hostname`, otherwise `<pool>-<8 random hex characters>`, normalised to Jenkins node-name rules with invalid characters replaced by `-`. [PRD FR-13]
- **FR-031**: If the resolved name belongs to an agent of the same pool, enrollment MUST be treated as that machine returning: the existing agent and its history are kept; its labels, executors and membership details (token, enrollment time, reported facts) are refreshed from this request; its connection details are returned; no second node is created. [PRD FR-14]
- **FR-032**: If the resolved name belongs to a node that is not a pool agent, or is reserved for the built-in node, enrollment MUST be refused with 409. The existing node MUST NOT be changed and nothing about it, in particular its connection secret, may be disclosed. [narrows PRD FR-14]
- **FR-033**: If the resolved name belongs to an agent of a different pool, the agent MUST move to the token's pool only when the pool it is currently in lists the token's pool as a move target; the destination's ceiling applies. Otherwise enrollment MUST be refused with 409 with the agent unchanged and nothing disclosed. A move MUST be recorded in both pools' Activity. [PRD FR-15, narrowed]
- **FR-034**: Enrollment MUST be refused with 409 when the resolved name is identical to a label that is in use elsewhere on the instance (carried by another node or offered by a cloud) and that the pool is not permitted to offer.
- **FR-035**: An enrolled agent's labels MUST be the union of the pool's labels, the labels the machine reports, its reported operating system and architecture, and labels returned by the admission hook, with every label outside the pool's permitted labels dropped. Dropped labels MUST be recorded in Activity. Labels MUST be recomputed on every enrollment. [PRD FR-16]
- **FR-036**: The agent's executors MUST be the request's `executors` if present, otherwise the pool's executors per agent. [PRD FR-17]
- **FR-037**: Pool agents MUST only build jobs whose label expression matches them and MUST never pick up jobs without a label expression. [PRD FR-2]
- **FR-038**: Enrolled agents MUST be ordinary agents: listed under Nodes, able to run Freestyle and Pipeline builds, matched by the same label expressions as any other agent, connecting over the existing inbound WebSocket transport with the same access rules as a manually created inbound agent. The existing Computer permissions apply to them as to any other agent. [PRD G3, §8]
- **FR-039**: A successful response MUST be JSON with `name`, `secret`, `url`, `webSocket` (true) and `workDir`. `url` MUST be the controller's configured root URL, never derived from the request. The secret MUST give access to that one agent only. [PRD FR-12.7, NFR-4]
- **FR-040**: Errors MUST be JSON `{ "error": "<code>", "message": "…" }` with status 400 (invalid request), 401 (token not accepted), 403 (hook refused), 409 (pool full, token used up, name not available) and 503 (hook unavailable when the pool refuses in that case, or controller URL not configured). Messages MUST NOT reveal information about other pools, tokens or nodes. [PRD FR-18]
- **FR-041**: Every successful enrollment MUST increase the token's use count by exactly one and MUST be recorded in Activity. [PRD FR-12.6]
- **FR-042**: A node's pool membership MUST be established and changed only by enrollment, removal and pool deletion; it MUST NOT be editable through the ordinary node configuration.

#### Access and visibility

- **FR-043**: Maintainer status MUST be evaluated at the time of each action from the pool's current maintainer list and the user's current group membership. Being a maintainer of one pool MUST NOT grant anything on other pools, on nodes outside the pool, or elsewhere in Jenkins.
- **FR-044**: Users with Overall/Read MUST be able to see the pool list and each pool's Overview, Agents, Bootstrap and Activity tabs, subject to FR-021 and FR-045. Users without Overall/Read MUST NOT see any of it. [PRD §8]
- **FR-045**: The following MUST be available only to the pool's maintainers and administrators: the Tokens tab and all token data; the Settings tab, including the hook URL; token values inside Bootstrap material; and, in Activity, source addresses and admission hook response excerpts. The hook's shared secret MUST never be shown again to anyone after it is saved and MUST be protected at rest. [PRD §8]
- **FR-046**: The pool's remote API (`/manage/agent-pools/<pool>/api/json` and `/api/xml`; `depth=1` adds Agents, Tokens, Bootstrap and Activity data) MUST give each caller exactly what the pool pages would show that caller under FR-044 and FR-045, and nothing more. [PRD FR-22]
- **FR-047**: All text that originates from machines, hooks or users (agent names, hostnames, labels, facts, hook reasons and response excerpts, token notes, descriptions) MUST be displayed as literal text and MUST NOT be able to alter the structure of pages, snippets or Activity entries.

#### Admission hook

- **FR-048**: Maintainers and administrators MUST be able to configure one admission hook per pool: an `http://` or `https://` URL, an optional shared secret sent as `X-Jenkins-Pool-Secret`, and the *If the hook is unreachable* choice. A shared secret MAY only be set when the URL is `https://`. [PRD §7.2]
- **FR-049**: A hook URL set by a non-administrator MUST point to a host on the pool's permitted hook hosts. The permitted list is empty by default, so an administrator must approve a destination before a maintainer can use it. Every outbound hook request, including each redirect, MUST be made only to a permitted host.
- **FR-050**: When a pool has a hook, the system MUST send it a `POST` with the enrollment request's fields plus `pool` and `tokenNote` after the token and capacity checks and before any agent is created or changed, honouring the instance's outbound proxy settings. [PRD §7.2, FR-12.3]
- **FR-051**: Only a `200` answer containing a well-formed `allow` value counts as a decision. `allow: true` permits enrollment and may add `labels`; `allow: false` refuses it with 403 and the hook's `reason`. [PRD §7.2]
- **FR-052**: Any other outcome (no answer within 10 seconds in total, connection failure, another status code, an oversized, unparseable or incomplete answer, a redirect to a host that is not permitted, or too many redirects) MUST be treated as the hook being unreachable and handled according to the pool's choice: refuse with 503 (default) or allow without hook labels. It MUST never be treated as `allow: true` from the hook. [PRD §7.2]
- **FR-053**: Redirects MUST be followed, up to a small fixed number, only to permitted hosts; the shared secret MUST NOT be sent to any host other than the one in the configured URL. [PRD §7.2]
- **FR-054**: **Test hook** MUST be available only to the pool's maintainers and administrators, MUST send a clearly marked sample enrollment under the same destination rules as real calls, and MUST show the status code, headers and a size-limited part of the body. It MUST NOT create agents or consume token uses, and each use MUST be recorded in Activity. [PRD §7.2]

#### Agents, retention and removal

- **FR-055**: The Agents tab MUST list the pool's agents with name, status, labels, executors, enrollment time, token note, image fact and last build. [PRD FR-19]
- **FR-056**: Maintainers and administrators MUST be able to disconnect, remove, and mark or unmark as *Keep* any agent of their pool. These actions MUST be refused for any node that is not an agent of that pool. [PRD FR-19]
- **FR-057**: A pool agent that has been continuously offline (including never having connected since enrollment) for longer than the pool's retention time MUST be removed automatically unless it is marked *Keep*. [PRD FR-20]

#### CLI

- **FR-058**: The CLI MUST provide `list-agent-pools` (Overall/Read); `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`, which prints the token once; `revoke-enrollment-token <pool> <token-prefix>`; and `remove-pool-agent <pool> <agent>` (the last three for the pool's maintainers and administrators), with the same rules, limits and Activity records as the corresponding UI actions. [PRD FR-21]
- **FR-059**: `revoke-enrollment-token` MUST act only when the prefix identifies exactly one token of the named pool; `remove-pool-agent` MUST act only when the named agent belongs to the named pool.

#### Activity and metrics

- **FR-060**: Each pool MUST keep an Activity log of its most recent 5,000 entries recording: enrollments (agent, token note and prefix, token creator, source address, reported facts, dropped labels); refusals with reason; hook calls (status code, latency and, for answers that are not a well-formed `200`, at most the first 2 KB of the body); test-hook uses; token creation, rotation and revocation with the acting user; agent disconnection and removal (by whom, or by retention); pool moves; and changes to pool settings with the acting user. [PRD §9]
- **FR-061**: Refusals caused by unaccepted tokens MUST be recorded in aggregated or rate-limited form so that unauthenticated requests cannot displace other Activity entries or consume unbounded storage.
- **FR-062**: The system MUST make available per pool: enrollments per minute, refusals by reason, hook latency, number of agents, and time from enrollment to first build. [PRD §9]

#### Rollout

- **FR-063**: The feature MUST be available without a feature flag; the Agent Pools page is empty until an administrator creates a pool. [PRD §10]
- **FR-064**: Setting the system property `jenkins.agentpools.enabled=false` MUST turn the feature off entirely: no pages or links, no enrollment endpoint, no CLI commands, no pool API, no default-token rotation and no automatic retention removal. [PRD §10]
- **FR-065**: The Bootstrap snippets MUST work with the currently shipped agent (an enrollment request followed by starting the agent with the returned URL, name, secret and WebSocket option) and MUST NOT depend on the future `-enroll` agent option. [PRD §10, §12]

### Key Entities

- **Agent pool**: A named, instance-level group of self-enrolled agents owned by a team. Holds the team-managed settings (description, labels, executors per agent, maximum executors per agent, remote root directory, retention, admission hook, move targets) and the administrator-managed limits (agent ceiling, maintainers, permitted labels, permitted hook hosts). Has many tokens, many agents and one Activity log.
- **Enrollment token**: A short-lived credential for one pool. Has a note, creator, creation and expiry time, maximum number of enrollments, use count, state (active, expired, revoked) and a visible 6-character prefix. One token per pool is the current default token.
- **Pool agent**: An ordinary Jenkins agent that belongs to exactly one pool. Carries its membership details: pool, the token it last enrolled with, enrollment time, last reported facts and the *Keep* mark.
- **Enrollment request**: What a machine says about itself when it enrolls: requested name, hostname, operating system, architecture, Java version, labels, executors and free-form facts. Untrusted input.
- **Admission hook**: A team-run service a pool consults before admitting a machine. Has a URL, an optional shared secret and an unreachable-behaviour choice; answers allow or refuse with an optional reason and labels.
- **Activity entry**: A timestamped record of something that happened in a pool (enrollment, refusal, hook call, token event, agent removal, move, settings change) with who or what caused it.
- **Pool maintainer**: A user or group named on a pool by an administrator; may run that pool day to day but holds no additional rights elsewhere.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A machine holding a valid token is online and able to take builds within 60 seconds of starting its enrollment, with no administrator action.
- **SC-002**: 300 machines enrolling into one pool at the same moment are all answered within 60 seconds on the reference controller (8 vCPU), and one machine whose admission check takes the full 10 seconds does not lengthen the others' wait.
- **SC-003**: Without an admission hook, 95% of enrollment requests are answered in under 500 ms.
- **SC-004**: In concurrency tests of at least 300 simultaneous requests, the number of agents in a pool never exceeds its ceiling and no token enrolls more machines than its maximum, in 100% of runs.
- **SC-005**: A pool maintainer without Overall/Administer can complete every day-to-day task (create and revoke tokens, edit labels within the permitted set, set retention and hook, remove agents) without administrator help, and 0 administrator-only settings can be changed by a non-administrator through any interface.
- **SC-006**: 100% of enrollments can be traced in the pool's Activity to the token used and the person (or automatic rotation) that issued it.
- **SC-007**: No token is usable more than 7 days after it was issued, and a revoked token is refused on the very next request.
- **SC-008**: No enrollment request, with any valid or invalid token, can change or obtain connection details for a node that is not an agent of the token's pool or of a pool that has released agents to it, and no pool agent ever carries a label outside its pool's permitted labels.
- **SC-009**: A user with only Overall/Read cannot obtain any token value, hook secret or hook response content through any page or API.
- **SC-010**: A rebuilt machine with an unchanged hostname rejoins as the same agent in 100% of cases while its agent still exists; no duplicate nodes are created.
- **SC-011**: Median time from "team needs an agent" to "agent online" for design partners falls from 2.5 days to under 2 minutes by May 2027.
- **SC-012**: Support tickets tagged `agents/provisioning` fall by 50% within six months of the LTS release, and 30% of Swarm plugin users have migrated within a year.

## Assumptions

### Decisions that narrow or change what the PRD says

Nobody was available for clarification, so the following were decided here. Each one resolves a contradiction inside the PRD or a gap that would otherwise let a token holder or a non-administrator do more than the PRD's own goals and permission table intend. They should be confirmed with the product manager and engineering lead before planning is finalised.

- **Returning machines are matched only within pools (FR-031 to FR-033).** PRD FR-14 treats *any* existing node with the resolved name as the machine coming back and returns its connection details. Taken literally, anyone holding any pool's token could ask for `mac-sign-01` and receive the signing Mac's connection secret and rewrite its labels. The specification limits "returning" to agents of the same pool and refuses names held by other nodes.
- **Moves between pools need the losing pool's consent (FR-033).** PRD FR-15 moves an agent whenever a token of another pool is presented. That would let a token holder of one pool take agents from any other. The source pool's maintainers list which pools its agents may move to (empty by default). Helix's staging-to-production promotion works once `helix-gpu-staging` lists `helix-gpu`.
- **Administrators bound the labels a pool may offer (FR-007, FR-034, FR-035).** PRD FR-16 gives agents whatever labels the machine, the maintainers or the hook supply. Labels decide which jobs, source code and credentials a machine receives, so an unbounded pool could claim `release-signing` or any other team's label. Labels outside the administrator-set permitted labels are dropped (not a refusal, so an image bump never breaks a fleet) and recorded. An administrator who wants the PRD's open behaviour can permit any label for a pool. Story 4 (`cuda12` appearing automatically) works when the administrator permits `cuda*`.
- **No non-expiring tokens (FR-012).** PRD FR-21's `--ttl 0` contradicts goal G4 ("every token expires … at most 7 days"). G4 wins. The need behind `--ttl 0` (launch templates that are rebuilt rarely) is not met in v1 and should be taken back to product; cloud-instance identity (PRD §13) is the natural answer.
- **Token values are not visible to Overall/Read (FR-021, FR-045, FR-046).** The PRD shows the Bootstrap tab, pre-filled with the default token, and `depth=1` API data including Tokens and Bootstrap, to everyone with Overall/Read, while reserving the Tokens tab for maintainers. Read-only users (and anonymous users where anonymous read is enabled) could then enroll machines. Read-only users see the snippets with a placeholder; token data in the API follows the same rule as the pages.
- **The default token is the only retrievable token (FR-014, FR-017).** PRD FR-6 ("shown once") and FR-9 (snippets pre-filled with the current default token) cannot both hold for the default token. It is kept retrievable for maintainers and administrators only.
- **Hook destinations are approved by an administrator (FR-049, FR-053).** The PRD lets non-administrator maintainers point the controller at any URL, follow redirects anywhere, and read back status, headers and body through Test hook and the Activity log. That would let them read internal services reachable from the controller (cloud metadata, loopback admin endpoints). Hook requests and redirects go only to administrator-permitted hosts; hook response excerpts are visible only to maintainers and administrators.
- **A shared secret requires an HTTPS hook (FR-048).** The PRD allows `http://` hooks; they remain allowed, but without a shared secret, so the secret is never sent unprotected.
- **Malformed hook answers count as "unreachable" (FR-052).** The PRD defines only the well-formed answer. Anything else follows the pool's unreachable choice and is never read as approval.
- **Limits hold exactly under concurrency (FR-027).** The PRD lists the checks and the use-count increment as separate steps with no pool-wide lock. The specification keeps "no request waits on another's hook" (FR-028) and adds that the ceiling and maximum enrollments are never exceeded and refused requests cost nothing.
- **The ceiling applies to new agents only (FR-026).** PRD FR-12.2 read literally would stop a rebuilt machine returning to a full pool, contradicting user story 7.
- **Additional error cases (FR-024, FR-040).** 400 for invalid requests and 409 for unavailable names are added to the PRD's list; an unknown pool answers 401 like an unknown token so pool names cannot be probed.
- **Activity visibility and flooding (FR-045, FR-061).** Source addresses and hook response excerpts are limited to maintainers and administrators; invalid-token refusals are aggregated so the open endpoint cannot be used to erase the audit trail.
- **Disabling the feature turns off the endpoint too (FR-064).** "Hides the feature entirely" is read as disabling enrollment, CLI and API, not only hiding pages.

### Other assumptions

- Every successful enrollment, including a returning machine, counts as one use of its token. Tokens for fleets that reboot often need a correspondingly high maximum or the default token.
- A machine-reported `executors` value is honoured up to a per-pool maximum (default 16) that maintainers can raise; the PRD sets no bound.
- Pool names cannot be changed after creation; renaming is out of scope for v1.
- All users with Overall/Read can see all pools; there is no per-pool visibility restriction in v1.
- Holders of a pool's token are trusted with respect to that pool: they can enroll under any free or same-pool agent name and report any permitted label. Admission hooks are the means to restrict which machines may join.
- Tokens created by someone who later stops being a maintainer remain valid until expiry or revocation; maximum lifetime is 7 days.
- Launch templates containing a default token must be refreshed at least every 7 days; the overlap after rotation gives a 1-day window. This follows from the PRD and is a known limitation.
- The source address recorded for an enrollment is the client address as the controller already determines it under its existing reverse-proxy configuration.
- The controller's root URL is configured, and production controllers serve it over HTTPS.
- Jenkins core has no built-in metrics facility; "existing metrics hooks" in the PRD is taken to mean that the pool figures in FR-062 are exposed through the pool pages and remote API and can be picked up by metrics tooling, without adding a plugin dependency.
- PRD open questions are resolved for v1 as: no cost estimates on Overview; no per-pool maintenance mode (revoking tokens or lowering the ceiling serves); no Ansible snippet; no label autocompletion on the job configuration page.
- Out of scope, as in the PRD: replacing cloud plugins, changes to the remoting protocol or agent-to-controller access rules, folder-scoped pools, autoscaling decisions, cloud-instance identity documents, and pool-level build quotas.
- The `agent.jar -enroll` option is delivered separately by the remoting team and is not required by this feature. The Swarm migration guide is a documentation deliverable; its mapping (`-labels` → `labels`, `-name` → `name`, `-executors` → `executors`) is supported by FR-023.
- Component names, storage locations and other design notes in PRD §7 are input to the planning step and are intentionally not requirements here; the endpoint path, CLI command names, error codes and system property are kept because they are the feature's external contract.
- The project constitution (`.specify/memory/constitution.md`) is still the unfilled template, so it imposes no additional constraints on this specification.
