# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: `001-agent-pools-enrollment`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Agent Pools & Self-Enrollment (v1.2, approved for build). Let teams own a pool of build agents and let machines join that pool on their own with an enrollment token, so a new VM, container or bare-metal host is building jobs a minute after it boots, without a Jenkins administrator creating a node by hand."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A machine joins a pool on its own with a token (Priority: P1)

An administrator has created a pool. A pool maintainer creates an enrollment token and puts it on a machine. At boot the machine presents the token to the controller, describes itself (name, operating system, capabilities), receives its connection details, and connects as an ordinary inbound agent. Jobs whose label expression matches the agent start running on it. No administrator creates a node by hand.

**Why this priority**: This is the core of the feature. Without it nothing else has value; with it alone, teams can already replace admin-account boot scripts and "please add my agent" tickets.

**Independent Test**: Create a pool and a token, send one enrollment request with the token from a machine that has no Jenkins account, start the agent with the returned details, and confirm a job restricted to one of the pool's labels runs on it.

**Acceptance Scenarios**:

1. **Given** a pool with a valid token and free capacity, **When** a machine sends an enrollment request with that token, **Then** an agent appears under Nodes as a member of the pool, and the machine receives the agent name, connection secret, controller URL, transport and working directory.
2. **Given** an enrolled agent that has connected, **When** a job restricted to one of the agent's labels is queued, **Then** the job runs on that agent; a job with no label expression never runs on it.
3. **Given** an unknown, expired or revoked token, **When** a machine tries to enroll, **Then** the request is refused with a "not authorised" error and no agent is created or changed.
4. **Given** a token whose maximum number of enrollments has been reached, or a pool that is at its agent ceiling, **When** a machine tries to enroll, **Then** the request is refused with a "conflict" error and no agent is created.
5. **Given** a valid token for pool A, **When** it is presented to pool B's enrollment address, **Then** the request is refused exactly as an unknown token would be.
6. **Given** a request that names an existing node that is not an agent of the token's pool (for example a hand-made agent such as `mac-sign-01`, or the built-in node), **When** the machine tries to enroll, **Then** the request is refused, that node is left completely unchanged, and its connection secret is not disclosed.

---

### User Story 2 - An administrator creates a pool and hands it to a team (Priority: P1)

An administrator creates a pool, sets how many agents it may hold, decides which labels the pool is permitted to offer and which services its admission hook may call, and names the team's users and groups as maintainers. From then on the maintainers run the pool day to day without holding Administer.

**Why this priority**: Pools must exist before anything can enroll, and the boundary between what administrators decide and what maintainers decide is what makes it safe to delegate ownership.

**Independent Test**: As an administrator, create a pool with a ceiling, permitted labels and a maintainer; sign in as the maintainer and confirm they can change the day-to-day settings and cannot change the administrator-only ones; sign in as a third user and confirm they can only view.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they create a pool with a name, ceiling, permitted labels and maintainers, **Then** the pool appears on the Agent Pools page with a default token ready for use.
2. **Given** a maintainer who is not an administrator, **When** they edit the pool's labels, executors per agent, remote root, retention or admission hook, **Then** the change is saved and applies to subsequent enrollments without a restart.
3. **Given** a maintainer who is not an administrator, **When** they attempt (through the page or by a crafted request) to change the agent ceiling, the maintainers, the permitted labels or the permitted hook destinations, or to create or delete a pool, **Then** the attempt is refused and nothing changes.
4. **Given** a maintainer, **When** they set a pool label that is outside the pool's permitted labels, **Then** the change is rejected with a message naming the offending label.
5. **Given** a user with only read access, **When** they open a pool, **Then** they see the Overview, Agents, Bootstrap and Activity tabs in their read-only form, and do not see the Tokens or Settings tabs.
6. **Given** an administrator deletes a pool after confirming, **Then** all of its agents are disconnected and removed and all of its tokens stop working.

---

### User Story 3 - A maintainer manages enrollment tokens (Priority: P1)

A maintainer creates tokens for their pool: a single-use token for a one-off machine, or a multi-use token for an autoscaling group. Each token has a note, an expiry and a maximum number of enrollments. The value is shown once. The maintainer can see who created each token, how often it was used, and can revoke it at any time.

**Why this priority**: Tokens are the credential that replaces administrator accounts baked into images; their lifetime, revocation and traceability are the security promise of the feature.

**Independent Test**: Create a single-use 1-hour token, enroll one machine, confirm a second enrollment is refused, revoke another token and confirm it stops working at once, and confirm each enrollment in the Activity shows the token and its creator.

**Acceptance Scenarios**:

1. **Given** a maintainer on the Tokens tab, **When** they create a token with a note, an expiry (1 hour, 24 hours or 7 days; 24 hours by default) and a maximum number of enrollments, **Then** the full value is displayed once and afterwards only the note, a short identifying prefix, creator, created and expiry times, use count and a Revoke action are shown.
2. **Given** a token that has been revoked, **When** a machine presents it, **Then** enrollment is refused immediately; agents previously enrolled with it stay connected.
3. **Given** a revoked or expired token, **When** a maintainer chooses *Remove agents enrolled with this token*, **Then** exactly the agents of that pool that last enrolled with that token are disconnected and removed.
4. **Given** a maintainer asks for a maximum number of enrollments above the pool ceiling, or for a lifetime longer than 7 days or with no expiry, **Then** the request is rejected.
5. **Given** a user who is neither a maintainer of the pool nor an administrator, **When** they try to list, create or revoke the pool's tokens by any route (page, command line, remote API), **Then** they are refused.
6. **Given** a single-use token, **When** many machines present it at the same moment, **Then** exactly one enrollment succeeds.

---

### User Story 4 - A maintainer bootstraps a fleet from ready-made snippets (Priority: P2)

A maintainer opens the pool's Bootstrap tab and copies a ready-to-paste snippet (cloud-init, Kubernetes DaemonSet, systemd unit or Windows service) into a launch template. The snippet is already filled in with the controller address, the pool name and the pool's current default token. Every machine the template starts appears in Jenkins on its own.

**Why this priority**: This is what turns "possible" into "a minute after boot" for fleets, but machines can already enroll with a hand-written script once Stories 1–3 exist.

**Independent Test**: As a maintainer, copy the cloud-init snippet unchanged onto a fresh machine and confirm it enrolls and connects; as a read-only user, confirm the same tab shows the snippets with a placeholder instead of a token.

**Acceptance Scenarios**:

1. **Given** a maintainer on the Bootstrap tab, **When** they view a snippet, **Then** it contains the controller's configured address, the pool name and the current default token, and a Copy action copies it in full.
2. **Given** a user who is not a maintainer of the pool or an administrator, **When** they view the Bootstrap tab or read the pool through the remote API, **Then** the snippets contain a clearly marked placeholder where the token would be and no token value appears anywhere.
3. **Given** a default token within one day of expiry, **When** the rotation time is reached, **Then** a new default token is created and shown in the snippets, and the previous one keeps working until its own expiry.
4. **Given** a maintainer revokes the default token, **Then** it stops working immediately and a new default token is created.

---

### User Story 5 - Capabilities baked into an image become labels automatically (Priority: P2)

A team's image knows what it contains. At enrollment the machine reports its capabilities, operating system and architecture, and the agent's labels are refreshed from that report every time it enrolls. When the image is bumped, jobs restricted to the new capability start landing on the agents without anyone editing Jenkins — but only for labels the administrator has permitted the pool to offer.

**Why this priority**: It removes the recurring manual label edits that design partners named, and it is where label routing must stay trustworthy: a machine must not be able to claim a label that routes other teams' sensitive jobs to it.

**Independent Test**: Enroll a machine reporting a permitted label and an unpermitted one (such as another team's scarce-hardware label); confirm the agent carries the permitted label only, the Activity records the ignored label, and a job restricted to the unpermitted label does not run on the agent.

**Acceptance Scenarios**:

1. **Given** a pool permitted to offer `cuda12`, **When** a machine reports `cuda12`, **Then** the agent carries the pool's labels plus `cuda12` plus its permitted operating-system and architecture labels.
2. **Given** a pool not permitted to offer `release-signing`, **When** a machine reports `release-signing` (or requests an agent *name* equal to that label), **Then** the agent never becomes eligible for jobs restricted to `release-signing`, and the Activity records what was ignored or refused.
3. **Given** an enrolled agent, **When** the machine enrolls again reporting a different set of capabilities, **Then** the agent's labels are replaced by the newly computed set.
4. **Given** a machine that asks for more executors than the pool's maximum per agent, **Then** the agent is given the pool's maximum and the Activity records the adjustment.

---

### User Story 6 - A rebuilt machine comes back as the same agent (Priority: P2)

When a machine in a pool is rebuilt and enrolls again under the same name, it rejoins as the same agent, keeping its history and statistics, instead of leaving a dead entry and creating a duplicate. A team that runs a staging pool and a production pool can promote a host by changing the token in its image, provided the pool it is leaving allows agents to move to the pool it is joining.

**Why this priority**: It keeps the Nodes list clean and history intact for fleets that recycle machines, but it is a refinement of Story 1.

**Independent Test**: Enroll a machine, take it offline, enroll again under the same name with a token for the same pool, and confirm there is still exactly one agent with its earlier build history. Repeat with a token for a second pool, with and without the first pool allowing the move.

**Acceptance Scenarios**:

1. **Given** an offline agent of pool A, **When** a machine enrolls under the same name with a valid token for pool A, **Then** the existing agent is kept, its labels, executors and membership details are refreshed, and no second agent is created.
2. **Given** an offline agent of pool A and pool A allows moves to pool B, **When** a machine enrolls under that name with a valid token for pool B, **Then** the agent becomes a member of pool B and the move appears in both pools' Activity.
3. **Given** an agent of pool A and pool A does not allow moves to pool B, **When** a machine enrolls under that name with a valid token for pool B, **Then** enrollment is refused with a "conflict" error and the agent is unchanged.
4. **Given** an agent that is currently connected, **When** another enrollment arrives under the same name, **Then** it is refused with a "conflict" error and the connected agent is not disturbed.

---

### User Story 7 - Only machines the team's inventory knows about can join (Priority: P3)

A maintainer points the pool at a service their team runs (asset inventory, CMDB, approval bot). Before a machine joins, the controller asks that service; the service can refuse the machine with a reason or allow it and add labels such as rack or location. A *Test hook* action lets the maintainer get the service working without enrolling a machine.

**Why this priority**: Required by regulated design partners, but optional per pool and not needed for the basic flow.

**Independent Test**: Configure a hook on a permitted destination that refuses one hostname and allows another with an extra permitted label; enroll both and confirm one is refused with the hook's reason and the other gains the label. Try to configure a hook on a destination that is not permitted and confirm it is rejected.

**Acceptance Scenarios**:

1. **Given** a pool with a hook that answers "allow" with labels, **When** a machine enrolls, **Then** the agent is created and receives those of the hook's labels the pool is permitted to offer.
2. **Given** a hook that answers "do not allow" with a reason, **When** a machine enrolls, **Then** enrollment is refused with a "forbidden" error carrying the reason, and no token use is consumed.
3. **Given** a hook that cannot be reached or does not answer in 10 seconds, **When** a machine enrolls, **Then** the outcome follows the pool's *If the hook is unreachable* setting: refused with a "service unavailable" error (default) or allowed.
4. **Given** a hook that answers with anything other than a well-formed decision, **Then** enrollment is refused regardless of the unreachable setting.
5. **Given** a maintainer enters a hook address whose destination the administrator has not permitted for this pool, **Then** saving and *Test hook* are both rejected and the controller makes no outbound request.
6. **Given** a maintainer uses *Test hook*, **Then** a sample enrollment is sent to the saved hook and the maintainer sees the status, response headers and a size-limited response body; users who are not maintainers cannot trigger it.
7. **Given** one enrollment is waiting on a slow hook, **When** other machines enroll in the same pool, **Then** they are not delayed by it.

---

### User Story 8 - Developers see what a pool offers (Priority: P3)

Any user with read access opens Agent Pools, sees each pool's labels, how many agents are online against its ceiling and how busy they are, and writes their job's label expression accordingly.

**Why this priority**: Discovery helps adoption but does not block enrollment.

**Independent Test**: As a read-only user, open the list and a pool's Overview and Agents tabs and confirm labels, online/ceiling counts and 24-hour utilization are shown and no secrets or management actions are available.

**Acceptance Scenarios**:

1. **Given** a read-only user, **When** they open Agent Pools from the dashboard side panel, the Nodes page or Manage Jenkins, **Then** they see every pool with its labels and online/ceiling counts.
2. **Given** a read-only user on a pool's Agents tab, **Then** they see each agent's name, status, labels, executors, enrollment time, token note, image and last build, with no disconnect, remove or keep actions.
3. **Given** a read-only user on the Activity tab, **Then** they see events without source addresses, hook addresses or hook response excerpts.

---

### User Story 9 - Agents that vanish are cleaned up; maintainers remove agents (Priority: P3)

Pool agents that stay offline longer than the pool's retention time are removed automatically unless a maintainer marked them *Keep*. Maintainers can disconnect or remove any agent of their own pool from the Agents tab or the command line.

**Why this priority**: Keeps the Nodes list tidy for elastic fleets; valuable once fleets are enrolling.

**Independent Test**: Enroll two agents, mark one *Keep*, take both offline past the retention time and confirm only the unmarked one is removed; confirm a maintainer cannot remove an agent that is not in their pool.

**Acceptance Scenarios**:

1. **Given** a pool agent offline for longer than the pool's retention time and not marked *Keep*, **Then** it is removed and the removal appears in the Activity.
2. **Given** an agent marked *Keep*, **When** it stays offline past the retention time, **Then** it is not removed.
3. **Given** a maintainer of pool A, **When** they ask (by page, command line or crafted request) to disconnect or remove a node that is not an agent of pool A, **Then** the request is refused and the node is unchanged.

---

### User Story 10 - Automation reads and drives pools (Priority: P3)

Operators list pools, create and revoke tokens and remove pool agents from the command line, and dashboards or infrastructure tooling read pool data through the remote API, with the same access rules as the pages.

**Why this priority**: Needed for infrastructure-as-code workflows, but everything is first possible through the pages.

**Independent Test**: Run each command as an administrator, a maintainer and a read-only user and confirm results match the access table; read a pool through the remote API as each of the three and confirm no token value or hook secret ever appears.

**Acceptance Scenarios**:

1. **Given** a maintainer, **When** they run the create-token command with uses, lifetime and note, **Then** the token value is printed once and the token appears on the Tokens tab attributed to them.
2. **Given** a maintainer, **When** they run the revoke-token command with a prefix that matches exactly one token of the pool, **Then** it is revoked; a prefix matching none or several is rejected without revoking anything.
3. **Given** a read-only user reading a pool through the remote API with detail expanded, **Then** they receive Overview, Agents, Bootstrap (with token placeholders) and redacted Activity data, and no Tokens or Settings data.

---

### Edge Cases

- **Requested name is not a valid node name**: invalid characters are replaced with `-`; if the result is empty, reserved, too long or otherwise unusable, the request is refused as invalid rather than guessed at.
- **No name and no hostname supplied**: the agent is named `<pool>-<8 random hexadecimal characters>`.
- **Two different machines with the same hostname** (common with cloned images): the second is refused with a conflict while the first is connected; the bootstrap material tells teams to supply a unique name in that case.
- **Requested name equals a label used elsewhere** (every agent is implicitly matched by its own name): refused unless the pool is permitted to offer that label.
- **Many simultaneous enrollments near a limit**: the agent ceiling and each token's maximum are never exceeded, however many requests arrive together; the surplus requests get a conflict error.
- **Enrollment fails after passing the token check** (hook refusal, name conflict, save failure): no token use is consumed and no partial agent is left behind.
- **Ceiling lowered below the current agent count**: existing agents stay; new machines are refused until the count drops; returning agents of the pool may still re-enroll.
- **Reported labels that are malformed** (contain spaces or label-expression operators): ignored and recorded, never interpreted as an expression.
- **Oversized or malformed request** (body too large, not valid, too many facts or labels): refused as a bad request before any other processing.
- **Unknown pool name**: answered exactly like an unknown token, so pool names cannot be discovered by probing.
- **Flood of requests with invalid tokens**: does not create agents, does not push genuine entries out of the Activity, and does not prevent valid enrollments from being served.
- **Hook redirects** to a destination that is not permitted for the pool: the redirect is not followed and the hook counts as having given no well-formed decision.
- **Hook returns a very large or slow-streaming response**: reading stops at a fixed size and at the 10-second limit.
- **Controller address not configured**: enrollment cannot return a usable address; the Bootstrap tab warns maintainers, and enrollment is refused with a service-unavailable error until it is set.
- **Controller reachable only over an unencrypted address**: the Bootstrap tab warns that tokens and connection secrets would travel unprotected.
- **Maintainer removed from a pool**: loses access at once; tokens they created keep working until expiry or revocation and stay attributed to them.
- **Pool deleted while agents are building**: after the administrator confirms, agents are disconnected and removed as with any deleted node; running builds on them end.
- **Feature switched off**: pages, links, commands, remote API and the enrollment address all answer as if they do not exist; previously enrolled agents remain as ordinary nodes and are no longer auto-removed.

## Requirements *(mandatory)*

### Functional Requirements

#### Pools

- **FR-001**: The system MUST provide an **Agent Pools** page, reachable from Manage Jenkins, the Nodes page and the dashboard side panel, listing all pools with their labels and online/ceiling agent counts.
- **FR-002**: Administrators MUST be able to create, edit and delete pools. A pool has: name, description, pool labels, executors per agent (default 1), maximum executors per agent (default equal to executors per agent), remote root directory, agent ceiling, retention time in minutes (default 10), optional admission hook (address, optional shared secret, behaviour when unreachable), maintainers (users and groups), permitted labels, permitted hook destinations, and the pools its agents may move to.
- **FR-003**: Pool names MUST be unique, limited to letters, digits, `-` and `_`, start with a letter or digit, be at most 64 characters, and be fixed once the pool is created. Any other name MUST be rejected.
- **FR-004**: Only administrators MUST be able to create or delete a pool or change its agent ceiling, maintainers, permitted labels and permitted hook destinations. These restrictions MUST be enforced on every route (pages, command line, remote API, directly submitted forms), not only by hiding controls.
- **FR-005**: Maintainers of a pool and administrators MUST be able to edit that pool's description, pool labels, executors per agent, maximum executors per agent, remote root directory, retention time, admission hook settings and the pools its agents may move to.
- **FR-006**: Every pool label MUST fall within the pool's permitted labels; a save that would violate this MUST be rejected. Permitted labels are a list of label names, each optionally ending in `*` to permit a family of labels (for example `cuda*`).
- **FR-007**: Each pool page MUST offer the tabs Overview, Agents, Tokens, Bootstrap, Activity and Settings. Overview MUST show the pool's labels, online and ceiling agent counts and executor utilization over the last 24 hours.
- **FR-008**: Deleting a pool MUST require confirmation, MUST disconnect and remove all of its agents and MUST make all of its tokens unusable.
- **FR-009**: Changes to a pool's settings MUST take effect for subsequent enrollments and retention decisions without a restart.
- **FR-010**: Pool agents MUST only run jobs whose label expression matches them; they MUST never pick up jobs that have no label expression.

#### Enrollment tokens

- **FR-011**: Maintainers of a pool and administrators MUST be able to create tokens for that pool with a note, an expiry of 1 hour, 24 hours (default) or 7 days, and a maximum number of enrollments between 1 and the pool's agent ceiling.
- **FR-012**: Every token MUST expire no later than 7 days after creation. The system MUST NOT offer any way to create a token that does not expire; a command-line request for a zero or unlimited lifetime MUST be rejected with an explanation.
- **FR-013**: Token values MUST be unguessable, MUST be valid only for the pool they were created in, and MUST be shown in full exactly once, at creation. Afterwards only the note, a short identifying prefix (first 6 characters), creator, created and expiry times, use count and status are shown. Knowing the prefix MUST NOT make the rest of the value practical to guess.
- **FR-014**: Stored token data MUST NOT allow token values to be recovered, with the single exception of each pool's current default token (FR-017), which MUST be stored protected and be retrievable only for display to that pool's maintainers and administrators.
- **FR-015**: Token values MUST NOT appear in the Activity, in system logs, in the remote API, in error messages or in anything sent to an admission hook.
- **FR-016**: Maintainers and administrators MUST be able to revoke any token of the pool. Revocation MUST stop new enrollments with that token immediately and MUST NOT disconnect agents already enrolled with it. A separate action MUST let them remove all agents of the pool that last enrolled with a given token.
- **FR-017**: Each pool MUST have one default token, created with the pool, with a 7-day expiry and no enrollment limit other than the pool ceiling. One day before it expires the system MUST create a replacement, which becomes the default; the previous default MUST keep working until its own expiry unless revoked. Revoking the current default MUST immediately create a replacement.
- **FR-018**: Every token MUST record who created it. Default tokens MUST be attributed to the administrator who created the pool and, after rotation, marked as rotated automatically.

#### Bootstrap

- **FR-019**: The Bootstrap tab MUST show ready-to-paste snippets for cloud-init, a Kubernetes DaemonSet, a systemd unit and a Windows service, each with a Copy action. Each snippet MUST enroll the machine and then start the agent with the returned values, without requiring an agent launcher that supports enrollment natively.
- **FR-020**: For maintainers of the pool and administrators, snippets MUST be pre-filled with the controller's configured address, the pool name and the pool's current default token. For every other viewer, and in the remote API for all callers, the token MUST be replaced by a clearly marked placeholder.
- **FR-021**: The Bootstrap tab MUST warn when the controller address is not configured or is not encrypted in transit.

#### Enrollment

- **FR-022**: The system MUST accept enrollment requests at `POST /agent-pools/<pool>/enroll`, with the token in an `Authorization: Bearer` header and a structured body that may contain: requested name, hostname, operating system, architecture, Java version, reported labels, requested executors and free-form facts. No Jenkins account, session or anti-forgery token is required; the token is the only credential considered, and any signed-in session accompanying the request MUST be ignored.
- **FR-023**: Enrollment MUST succeed only if, in this order: the pool exists and the token belongs to it, is not revoked, is not expired and has uses remaining; the pool has capacity (FR-029); the admission hook, if configured, allows it (FR-040 to FR-047); and the agent name is acceptable (FR-025 to FR-028).
- **FR-024**: On success the system MUST create or update the agent, count one use of the token, record the enrollment in the Activity, and return the agent name, its connection secret, the controller's configured address, the transport indicator and the working directory. The agent then connects exactly as a manually created inbound agent does.
- **FR-025**: The agent name MUST be the requested name if given, otherwise the hostname, otherwise `<pool>-<8 random hexadecimal characters>`. Characters not allowed in node names MUST be replaced with `-`. Names that are empty after normalisation, reserved, or longer than the node-name limit MUST be refused as invalid.
- **FR-026**: If no node with the resolved name exists, a new agent MUST be created as a member of the pool.
- **FR-027**: If a node with the resolved name exists, enrollment MUST proceed only when that node is a pool agent, is not currently connected, and either (a) belongs to the token's pool, or (b) belongs to another pool whose settings allow its agents to move to the token's pool. In case (a) the existing agent is kept with its history and statistics and its labels, executors and membership details are refreshed. In case (b) the same happens, the agent becomes a member of the token's pool, and the move is recorded in both pools' Activity. In every other case — including nodes that are not pool agents and the built-in node — enrollment MUST be refused with a conflict error, the node MUST NOT be modified, and nothing about it (including its connection secret) may be disclosed.
- **FR-028**: Enrollment MUST be refused when the resolved name equals a label that is assigned to any node outside the pool, or that is within another pool's permitted labels, unless that label is within the token's pool's permitted labels.
- **FR-029**: A pool MUST never hold more agents than its ceiling and a token MUST never be used more times than its maximum, including when many requests arrive at the same moment. A returning agent of the same pool does not need a free place; a new agent or an agent moving in does. A use is consumed only by an enrollment that succeeds.
- **FR-030**: An enrolled agent's labels MUST be the pool's labels, plus those reported labels, hook-supplied labels and operating-system and architecture values that are (i) well-formed single labels and (ii) within the pool's permitted labels. Everything else MUST be left off the agent and recorded in the Activity; it MUST NOT cause the enrollment to fail. Labels are recomputed in full on every enrollment.
- **FR-031**: An enrolled agent's executor count MUST be the requested number if given, otherwise the pool's executors per agent, and in all cases at least 1 and at most the pool's maximum executors per agent.
- **FR-032**: The working directory returned MUST be the pool's remote root directory. When the pool's remote root is left at its default, machines reporting a Windows operating system get `C:\jenkins\agent` and all others `/home/jenkins/agent`.
- **FR-033**: Refusals MUST return a machine-readable error code and a human-readable message, with these outcomes: bad request (malformed or oversized request, unusable name), not authorised (unknown pool, unknown, wrong-pool, expired or revoked token — indistinguishable from one another), forbidden (hook refused), conflict (pool full, token used up, name in use or not available), and service unavailable (hook unreachable where the pool requires it, hook gave no well-formed decision, controller address not configured).
- **FR-034**: Everything a machine or a hook supplies (names, hostname, labels, facts, reasons, response bodies) MUST be treated as untrusted: limited in size and count, shown as plain text wherever it is displayed, and unable to forge, split or corrupt Activity entries.
- **FR-035**: The enrollment address MUST limit request size and MUST withstand high volumes of invalid requests without creating agents, without displacing genuine Activity entries (repeated unauthorised attempts are summarised rather than logged one by one), and without stopping valid enrollments from being served.

#### Agents, retention and removal

- **FR-036**: Enrolled agents MUST be ordinary agents: listed under Nodes, usable by all job types, matched by existing label expressions, and subject to the existing agent permissions. Each MUST carry its pool membership: pool, token used, enrollment time and last reported facts.
- **FR-037**: The Agents tab MUST list the pool's agents with name, status, labels, executors, enrollment time, token note, reported image and last build.
- **FR-038**: Maintainers of a pool and administrators MUST be able to disconnect, remove, and mark or unmark as *Keep* any agent of that pool. These rights apply only to agents that are currently members of that pool and MUST be checked against the agent's actual membership on every route. Being a maintainer MUST NOT grant any other right over the agent (such as editing its configuration) or any right over other nodes.
- **FR-039**: A pool agent that has been offline for longer than the pool's retention time MUST be removed automatically unless marked *Keep*; the removal MUST be recorded in the Activity.

#### Admission hook

- **FR-040**: A pool MAY have one admission hook: an `http` or `https` address, an optional shared secret, and a setting for when the hook is unreachable (*refuse enrollment*, the default, or *allow enrollment*).
- **FR-041**: A hook address MUST be accepted only if its destination is among the pool's permitted hook destinations, which only administrators set. A pool with no permitted destinations cannot have a hook unless an administrator configures it. The controller MUST NOT send any request, including a test request, to a destination that is not permitted.
- **FR-042**: When a hook is configured, each enrollment that passed the token and capacity checks MUST send the hook the machine's enrollment details together with the pool name and the token's note, and wait at most 10 seconds for a decision of allow or refuse, with an optional reason and optional labels.
- **FR-043**: Redirects from the hook MUST be followed only to permitted destinations and only a small fixed number of times. The shared secret MUST be sent only to the destination the hook was configured with, and only over an encrypted connection; saving a shared secret together with an unencrypted hook address MUST be rejected.
- **FR-044**: A refusal by the hook MUST refuse the enrollment with the hook's reason. An allow MUST continue the enrollment, with the hook's labels handled under FR-030.
- **FR-045**: If the hook cannot be reached or does not answer in time, the pool's unreachable setting decides. If the hook answers with anything other than a well-formed decision, enrollment MUST be refused whatever that setting is.
- **FR-046**: The hook's shared secret MUST never be displayed after it is saved, and MUST NOT appear in the remote API, the Activity or logs. The hook address MUST be visible only to maintainers of the pool and administrators.
- **FR-047**: Maintainers of a pool and administrators MUST be able to trigger *Test hook*, which sends a sample enrollment to the pool's saved hook under the same destination, redirect and time rules, and shows the status, response headers and a size-limited response body to the person who triggered it. It MUST be a deliberate, forgery-protected action.

#### Activity and reporting

- **FR-048**: Each pool MUST keep an Activity of its last 5,000 events: enrollments (agent, token note, token creator, source address, reported facts, labels and executors adjusted or ignored), refusals with reason, hook calls (status, duration and, when the answer was not a well-formed success, up to the first 2 KB of the response), token creation, rotation and revocation, agent removal, pool moves and settings changes (who and what).
- **FR-049**: Users with read access MUST see Activity events with agent, event type, time, outcome, token note and token creator. Source addresses, full reported facts, hook addresses and hook response excerpts MUST be visible only to maintainers of the pool and administrators.
- **FR-050**: Each pool MUST report enrollments over time, refusals by reason, hook response times, current agent count and time from enrollment to first build, viewable on the pool pages and through the remote API.

#### Command line and remote API

- **FR-051**: The command line MUST offer: `list-agent-pools`; `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`, which prints the token once; `revoke-enrollment-token <pool> <token-prefix>`, which acts only on an unambiguous match within that pool; and `remove-pool-agent <pool> <agent>`, which acts only on an agent that is a member of that pool. Each MUST apply the same access rules as the corresponding page action.
- **FR-052**: Each pool's page data MUST be readable through the remote API in the standard structured formats. With detail expanded it MUST include Overview, Agents, Bootstrap and Activity data for any reader, and Tokens and Settings data only for maintainers of the pool and administrators. It MUST apply the same redactions as the pages and MUST never include a token value or a hook shared secret for any caller.

#### Access and rollout

- **FR-053**: Access MUST follow this table, enforced wherever the action can be reached:

  | Action | Who |
  |---|---|
  | See the pool list, and each pool's Overview, Agents, Bootstrap (token placeholder) and Activity (redacted) | Any user with read access |
  | Create or delete a pool; set ceiling, maintainers, permitted labels, permitted hook destinations | Administrators |
  | See the Tokens and Settings tabs; create and revoke tokens; see snippets with the default token; see full Activity details | Maintainers of that pool, administrators |
  | Edit pool labels (within permitted labels), executors, remote root, retention, hook, allowed moves; test the hook | Maintainers of that pool, administrators |
  | Disconnect, remove, mark *Keep* an agent of the pool | Maintainers of that pool, administrators |
  | Enroll a machine | Anyone presenting a valid token for that pool |

- **FR-054**: Maintainer status MUST be evaluated at the time of each action from the pool's current list of users and groups.
- **FR-055**: Every state-changing action other than enrollment MUST require a signed-in, authorised user and the product's standard protection against forged requests.
- **FR-056**: The feature MUST be available without any opt-in, showing an empty Agent Pools page until a pool is created. A documented instance-level switch MUST turn the feature off entirely: pages, links, commands, remote API and the enrollment address all become unavailable, not merely hidden.
- **FR-057**: User documentation MUST include a migration guide from the Swarm plugin (how its labels, name and executors options map to enrollment) and MUST explain permitted labels and permitted hook destinations to administrators.

### Key Entities

- **Agent Pool**: A named, instance-level group of self-enrolled agents owned by a team. Holds the administrator-set boundaries (ceiling, maintainers, permitted labels, permitted hook destinations) and the maintainer-set operating settings (pool labels, executors, remote root, retention, hook, allowed moves).
- **Enrollment Token**: A short-lived credential belonging to exactly one pool. Has a note, creator, creation and expiry times, a maximum number of enrollments, a use count, a revoked flag and a short identifying prefix. One token per pool is the default token.
- **Pool Agent**: An ordinary Jenkins agent that carries pool membership: its pool, the token it last enrolled with, when it enrolled, the facts it last reported and whether it is marked *Keep*.
- **Enrollment Request**: What a machine says about itself when joining: requested name, hostname, operating system, architecture, Java version, labels, executors and facts. Untrusted input.
- **Admission Hook**: A team-run service a pool consults before admitting a machine; returns allow or refuse, an optional reason and optional labels. Untrusted input.
- **Activity Entry**: One timestamped record of something that happened in a pool, with details whose visibility depends on the viewer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A machine holding a valid token is online and able to take builds within 60 seconds of starting its bootstrap, with no administrator action.
- **SC-002**: 300 machines enrolling in one pool at the same time are all admitted or refused within 60 seconds, and neither the pool's ceiling nor any token's maximum is exceeded by even one.
- **SC-003**: 95% of enrollments in pools without an admission hook complete in under half a second; a hook that takes the full 10 seconds for one machine adds no measurable delay to others enrolling at the same time.
- **SC-004**: A maintainer who is not an administrator can take a pool from "just created" to "first agent building" (token or snippet, machine boots, job runs) in under 5 minutes without help.
- **SC-005**: In testing, 100% of attempts by a token holder to obtain a label outside the pool's permitted labels, to take over a node outside the token's pool, or to obtain such a node's connection secret fail and are recorded.
- **SC-006**: In testing, 100% of attempts by non-maintainers to obtain a token value, a hook secret or restricted Activity details through any page, command or remote API call fail.
- **SC-007**: Every enrollment in the Activity can be traced to the token used and the person who created it; no token is usable more than 7 days after it was created.
- **SC-008**: A machine rebuilt under the same name in the same pool results in exactly one agent entry with its earlier history, in 100% of cases.
- **SC-009**: Median time from "team needs an agent" to "agent building" for the design partners is under 2 minutes by May 2027.
- **SC-010**: Support tickets about agent provisioning fall by 50% within six months of the LTS release, and 30% of Swarm plugin users have migrated within a year.

## Assumptions

### Decisions that tighten or depart from the PRD

Nobody was available to confirm these. Each was decided in favour of keeping existing label routing, existing nodes and stored credentials safe; the PRD owners should review them before planning.

- **Permitted labels (new, administrator-set)**. The PRD lets machines, hooks and non-administrator maintainers put any label on a pool agent. Labels are how sensitive jobs are routed (the PRD's own `release-signing` example), so any token holder or maintainer could have attracted another team's release jobs, and the credentials those jobs use, to a machine they control. The spec adds an administrator-set list of labels each pool may offer; pool labels, reported labels, hook labels and OS/architecture values are all held to it, and unpermitted labels are dropped and recorded rather than failing the enrollment. Because an agent's own name also works as a label, names are held to the same rule (FR-028).
- **Returning machines are limited to pool agents**. The PRD treats any existing node with the requested name as "the machine coming back". As written, a token for any pool could rename itself into a hand-made agent (such as a signing Mac) or the built-in node, rewrite it and receive its connection secret. The spec limits this to agents of the token's own pool, refuses when the agent is still connected, and never modifies or discloses anything about other nodes.
- **Moves between pools need the source pool's consent**. The PRD lets a token for pool B pull any agent out of pool A. The spec keeps the promotion use case but requires pool A to list pool B as an allowed destination (default: none).
- **No non-expiring tokens**. The PRD's `--ttl 0` contradicts its goal G4 (every token expires, at most 7 days). G4 wins; the option is rejected. Fleets with long-lived launch templates rely on default-token rotation or on creating tokens from automation.
- **Default token is not shown to read-only users**. The PRD puts the default token in Bootstrap snippets on a tab every user with read access can open and in the remote API, which would let any such user enroll machines. Snippets carry the token only for maintainers and administrators; everyone else, and the remote API for all callers, gets a placeholder. The default token is the single exception to "shown once", as the PRD's pre-filled snippets require.
- **Tokens and Settings data are not in the read-only API view**. The PRD's "everything … with `depth=1` includes Tokens" conflicts with its own access table; the access table wins, and token values and hook secrets are never returned to anyone.
- **Permitted hook destinations (new, administrator-set)**. The PRD lets a non-administrator point the controller at any address, follows redirects, and shows the response (Test hook) or stores it where every reader can see it (Activity). That would let a maintainer read internal services reachable from the controller, such as cloud instance-credential endpoints. The spec restricts hooks and redirects to administrator-approved destinations, limits what is read and shown, restricts hook response excerpts to maintainers, and only sends the shared secret to the configured destination over an encrypted connection.
- **Fail-open is narrowed**. *Allow enrollment if the hook is unreachable* applies only when the hook cannot be reached or times out; an answer that is not a well-formed decision always refuses.
- **Requested executors are capped** by a per-pool maximum (default: the pool's executors per agent), since the PRD allowed any number.
- **Limits hold under concurrency**. The PRD's "no pool-wide lock" is kept as the outcome "one slow enrollment does not delay others", alongside the outcome that the ceiling and token maximums are never exceeded.
- **Activity detail is redacted for read-only users** (source addresses, full facts, hook addresses and responses), and repeated unauthorised attempts are summarised so they cannot flush the 5,000-entry record.
- **Maintainer rights are scoped by membership**. Remove/disconnect actions and commands check that the target is an agent of that pool; maintainer status grants no node-configuration rights.
- **The feature switch disables, not just hides**, the enrollment address and every other entry point.

### Other assumptions

- Every successful enrollment, including a returning machine's, consumes one token use; a single-use token therefore enrolls one machine once.
- A request with a requested name always uses it; teams whose machines share a hostname are expected to supply a unique name.
- Lowering a ceiling never removes agents. Removing a maintainer does not revoke tokens they created.
- Enrolled agents connect over the existing inbound transport with the node's existing connection secret; the remoting protocol, agent-to-controller access rules and how connection secrets are derived are unchanged and out of scope. A consequence that already holds today is that a node's connection secret is tied to its name and cannot be rotated individually.
- Source addresses in the Activity are determined the way the controller already determines client addresses behind reverse proxies.
- The product has no built-in metrics facility, so "metrics" are delivered on the pool pages and remote API (FR-050) with no new dependency.
- Native enrollment support in the agent launcher is a later, separate delivery; the snippets work without it.
- PRD open questions are resolved for v1 as: no cost estimates on Overview; no per-pool maintenance mode (revoke tokens or lower the ceiling instead); no Ansible snippet; no label autocomplete on job configuration.
- Out of scope for v1: folder-scoped pools, cloud-instance identity as an alternative to tokens, pool-level build quotas, autoscaling decisions, and replacing cloud plugins.
- The interface elements named in this spec (the enrollment address, status outcomes, command names, remote API location) are part of the product contract given by the PRD and are stated as such, not as implementation guidance.
- The project constitution is still an unfilled template, so it imposes no additional constraints on this spec.
