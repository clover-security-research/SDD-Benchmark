# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: `001-agent-pools-enrollment`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Agent Pools & Self-Enrollment (v1.2, approved for build): let teams own a pool of build agents and let machines join that pool on their own with an enrollment token, so a new VM, container or laptop-in-a-closet is building jobs a minute after it boots, without a Jenkins administrator creating a node by hand."

## Overview

Today every agent is either created by hand by an administrator or launched by a cloud plugin that Jenkins drives. Teams whose machines come from autoscaling groups, DaemonSets or golden images work around this with the Swarm plugin (a full user account baked into images), boot scripts holding administrator API tokens, or tickets to the central Jenkins team (median 2.5 days to an agent).

This feature introduces **agent pools**: instance-level objects an administrator creates and hands to named **maintainers**. Maintainers issue short-lived **enrollment tokens**; a machine presenting a valid token enrolls itself and becomes an ordinary agent of that pool, matched by the label expressions jobs already use.

Because enrollment is reachable without a Jenkins account and pools are run by people who are not administrators, this specification also states the trust boundaries the feature must hold. Three boundaries matter throughout:

- **Token holder → pool.** A token lets a machine join *its* pool and nothing more. It must not let the holder take over other agents, attract jobs meant for other machines, or read anything from the controller.
- **Maintainer → instance.** A maintainer runs their own pool. Being a maintainer must not become a way to affect other pools, agents outside the pool, administrator-only settings, or systems the controller can reach.
- **Reader → pool.** Anyone who can view Jenkins can see what a pool offers. Viewing must never reveal anything that lets the viewer enroll a machine.

Where the PRD's wording would cross one of these boundaries, or contradicts itself, the decision taken is recorded under [Assumptions](#assumptions) so it can be reviewed.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Administrator creates a pool and hands it to a team (Priority: P1)

A Jenkins administrator opens **Manage Jenkins → Agent Pools**, creates a pool (for example `helix-gpu`), sets its agent ceiling to 40, and names the Helix build-infra group as maintainers. From then on the team runs the pool without the administrator.

**Why this priority**: Nothing else exists without a pool, and delegation without granting Administer is the core organisational promise (PRD G2).

**Independent Test**: As an administrator, create a pool with a ceiling and a maintainer group; sign in as a member of that group who is not an administrator and confirm they can manage that pool's day-to-day settings but cannot change the ceiling, the maintainers, or any other pool.

**Acceptance Scenarios**:

1. **Given** an administrator on the Agent Pools page, **When** they create a pool with a name, labels, ceiling and maintainers, **Then** the pool appears in the list, has a default token, and its page shows the Overview, Agents, Tokens, Bootstrap, Activity and Settings tabs.
2. **Given** a pool with a named maintainer who is not an administrator, **When** the maintainer edits the pool's labels, executors per agent, remote root directory, retention or admission hook, **Then** the change is saved and takes effect without a restart.
3. **Given** the same maintainer, **When** they attempt to change the agent ceiling, the maintainers list, the pool name or the pool's granted protected labels by any route (page, command line, remote interface, hand-crafted request), **Then** the attempt is refused and nothing changes.
4. **Given** a maintainer of pool A, **When** they attempt any maintainer action on pool B, **Then** it is refused.
5. **Given** a user with only read access, **When** they attempt to create, edit or delete a pool, **Then** it is refused.
6. **Given** an administrator, **When** they delete a pool and confirm, **Then** all of the pool's agents are disconnected and removed, all of its tokens stop working, and no agent outside the pool is affected.

---

### User Story 2 - A machine enrolls itself with a token and builds jobs (Priority: P1)

A pool maintainer creates an enrollment token (for example a single-use token for a one-off Windows box). The machine presents the token to the enrollment endpoint once, receives its connection details, connects as a normal inbound agent, and starts running jobs whose label expression matches it.

**Why this priority**: This is the feature's reason to exist (PRD G1, G3): minutes instead of days, with no administrator action.

**Independent Test**: With one pool and one token, send a single enrollment request from a machine with no Jenkins account, start the agent with the returned values, and run a job restricted to one of the pool's labels on it.

**Acceptance Scenarios**:

1. **Given** a pool with a valid token and free capacity, **When** a machine sends an enrollment request with that token, **Then** it receives an agent name, connection secret, controller address, the instruction to use the WebSocket transport, and a working directory; and a new agent with that name appears under Nodes and in the pool's Agents tab.
2. **Given** the enrolled machine, **When** it connects with the returned details, **Then** it comes online like any manually created inbound agent and runs Freestyle and Pipeline builds whose label expression matches its labels.
3. **Given** an enrolled pool agent, **When** a job with no label expression is queued, **Then** the pool agent does not pick it up.
4. **Given** a request with a token that is unknown, expired, revoked, or belongs to a different pool, or a request naming a pool that does not exist, **When** it is sent, **Then** it is refused as unauthorised with the same response in every one of these cases, no agent is created or changed, and no admission hook is called.
5. **Given** a token whose maximum number of enrollments has been reached, **When** it is used again, **Then** the request is refused as a conflict and no agent is created.
6. **Given** a pool already at its ceiling, **When** a new machine enrolls, **Then** the request is refused as a conflict.
7. **Given** a single-use token, **When** 50 machines present it at the same moment, **Then** exactly one enrolls.
8. **Given** a pool with ceiling 40 and 39 agents, **When** 20 new machines enroll at the same moment with a multi-use token, **Then** exactly one enrolls and the pool has 40 agents.
9. **Given** a machine that sends no session, no user credentials and no anti-forgery token, **When** it enrolls with a valid token, **Then** the request succeeds.

---

### User Story 3 - Maintainer controls the token lifecycle (Priority: P2)

A maintainer creates tokens with a note, an expiry and a maximum number of enrollments, sees who created each token and how often it was used, and revokes a token the moment it is no longer wanted. Every enrollment can be traced to the token used and the person who created it.

**Why this priority**: Tokens are the credential that replaces administrator accounts in boot scripts; their limits and traceability are what make the replacement acceptable to regulated users (PRD G4).

**Independent Test**: Create a token, observe its full value once, enroll with it, revoke it, confirm a further enrollment fails, and confirm the Activity tab links the enrollment to the token note and its creator.

**Acceptance Scenarios**:

1. **Given** a maintainer on the Tokens tab, **When** they create a token, **Then** its full value is shown exactly once, and afterwards only its note, first 6 characters, creator, creation and expiry times, use count and a Revoke action are shown.
2. **Given** a token, **When** its expiry time passes, **Then** enrollment with it is refused.
3. **Given** a token, **When** a maintainer revokes it, **Then** the very next enrollment attempt with it is refused, while agents already enrolled with it stay connected.
4. **Given** a revoked token that enrolled several agents, **When** a maintainer chooses *Remove agents enrolled with this token*, **Then** exactly those agents are disconnected and removed.
5. **Given** a user who is neither a maintainer of the pool nor an administrator, **When** they open the Tokens tab, request token data from the remote interface, or run a token command, **Then** they are refused.
6. **Given** anyone, by any route, **When** they request a token's expiry beyond 7 days or with no expiry, **Then** the request is refused.
7. **Given** a completed enrollment, **When** a maintainer reads the Activity tab, **Then** the entry names the agent, the token's note, the token's creator, the source address and the reported facts.

---

### User Story 4 - Maintainer bootstraps a fleet from the Bootstrap tab (Priority: P2)

A maintainer opens the pool's **Bootstrap** tab, copies the cloud-init snippet into the team's launch template, and every VM the autoscaling group starts appears in Jenkins on its own.

**Why this priority**: This is the shortest path from "pool exists" to "fleet is building" and the main driver of the time-to-agent goal for autoscaled fleets.

**Independent Test**: As a maintainer, copy a snippet unchanged onto a fresh machine and confirm the machine enrolls and comes online; as a read-only user, open the same tab and confirm no usable token is present.

**Acceptance Scenarios**:

1. **Given** a maintainer on the Bootstrap tab, **When** the tab loads, **Then** it shows cloud-init, Kubernetes DaemonSet, systemd unit and Windows service (PowerShell) snippets, each pre-filled with the controller address, the pool name and the pool's current default token, each with a Copy action.
2. **Given** a snippet copied unchanged by a maintainer, **When** it runs on a fresh machine, **Then** the machine enrolls and starts the agent with the returned values.
3. **Given** a user with read access who is not a maintainer or administrator, **When** they open the Bootstrap tab or read the pool through the remote interface, **Then** they see the snippets with a clearly marked placeholder where the token would be, and the token's value appears nowhere in what they receive.
4. **Given** a default token one day from expiry, **When** rotation runs, **Then** a new default token becomes the one shown on the Bootstrap tab and the previous one keeps working until its own expiry.
5. **Given** a controller with no configured address, **When** a maintainer opens the Bootstrap tab, **Then** they see a warning that the controller address must be configured instead of snippets with a guessed address.

---

### User Story 5 - Machine-reported capabilities become labels, within limits the pool sets (Priority: P2)

The team's image ships CUDA 12.4. Agents built from it report `cuda12`, and jobs restricted to `cuda12` start landing on them without anyone editing labels in Jenkins. At the same time, a machine holding a token for one pool cannot make itself eligible for jobs reserved for other machines, such as release jobs restricted to `release-signing` on two hardened signing hosts.

**Why this priority**: Image-baked capabilities are a headline design-partner ask; unbounded self-declared labels would let any token holder redirect any labelled job, and the credentials that job uses, to a machine of their choosing.

**Independent Test**: Configure a pool to accept `cuda*` as reported labels; enroll a machine reporting `cuda12` and `release-signing`; confirm it carries `cuda12`, does not carry `release-signing`, and the dropped label is visible in Activity.

**Acceptance Scenarios**:

1. **Given** a pool with labels `linux docker` that accepts reported labels matching `cuda*` and `node*`, **When** a machine reports `cuda12` and `node20` with `os` linux and `arch` amd64, **Then** the agent's labels are `linux docker cuda12 node20 amd64`.
2. **Given** the same pool, **When** a machine also reports `release-signing`, **Then** enrollment succeeds, the agent does not carry `release-signing`, and Activity records that the label was not applied and why.
3. **Given** an administrator has listed `release-signing` as a protected label and not granted it to the pool, **When** a maintainer tries to add it to the pool's labels or accepted reported labels, **Then** the change is refused with an explanation.
4. **Given** an existing agent named `mac-sign-01` outside the pool, **When** a machine reports the label `mac-sign-01` (or supplies it as `os` or `arch`), **Then** the enrolled agent does not carry that label.
5. **Given** an agent enrolled from an older image, **When** the machine enrolls again reporting a different set of labels, **Then** the agent's labels are replaced by the newly computed set.
6. **Given** a machine requesting more executors than the pool's maximum executors per agent, **When** it enrolls, **Then** the agent is given the pool's maximum and Activity records the reduction.
7. **Given** a new pool on which the maintainers have not yet configured accepted reported labels, **When** a machine reports labels, **Then** the agent carries only the pool's labels and the recognised operating-system and architecture labels.

---

### User Story 6 - A rebuilt machine comes back as the same agent, and hosts can be promoted between pools (Priority: P2)

When a VM is rebuilt from a fresh disk with the same hostname, it rejoins as the same agent with its history instead of leaving a dead `build-17` and creating `build-17-2`. A team promotes hosts from `helix-gpu-staging` to `helix-gpu` by changing the token in the image.

**Why this priority**: Avoiding duplicate and orphaned agents keeps pools tidy and histories intact; but "an agent with that name already exists" must not become a way to obtain another machine's identity.

**Independent Test**: Enroll `build-17`, take it offline, enroll again with the same name and confirm there is one agent with its history; then try to enroll with the name of a manually created agent and confirm the request is refused and that agent is untouched.

**Acceptance Scenarios**:

1. **Given** an offline pool agent `build-17`, **When** a machine enrolls into the same pool with the name `build-17`, **Then** the existing agent is kept with its build history and statistics, its labels, executors and enrollment details are refreshed, its connection details are returned, and no second agent is created.
2. **Given** an agent that is **not** a pool agent (created by hand, or by a cloud plugin, or the built-in node), **When** a machine enrolls with that agent's name, **Then** the request is refused as a name conflict, the agent is not modified, and no connection secret is returned.
3. **Given** an agent in pool `helix-gpu-staging` that is not connected, **When** a machine with the same name enrolls with a token for `helix-gpu` and that pool has free capacity, **Then** the agent moves to `helix-gpu`, takes that pool's labels and settings, and the move appears in both pools' Activity.
4. **Given** an agent in pool A that is currently connected, **When** a machine enrolls under the same name with a token for pool B, **Then** the request is refused as a name conflict and the agent in pool A is left as it is.
5. **Given** a pool at its ceiling, **When** one of its own offline agents re-enrolls, **Then** the request succeeds, because no additional agent is created.
6. **Given** two requests enrolling the same new name at the same moment, **When** both complete, **Then** exactly one agent with that name exists.
7. **Given** a request with no `name` and no `hostname`, **When** it enrolls, **Then** the agent is named after the pool followed by 8 random hexadecimal characters.

---

### User Story 7 - Maintainer gates enrollment with an admission hook (Priority: P3)

A maintainer points the pool at the team's asset-inventory service so only hosts the inventory knows can join, and the inventory can add the host's rack or location labels. A **Test hook** action lets the maintainer get the hook working without enrolling a machine.

**Why this priority**: Required by regulated partners, but pools are fully usable without it.

**Independent Test**: Configure a hook that allows one hostname and refuses others; enroll both; confirm one joins with the hook's labels and the other is refused with the hook's reason.

**Acceptance Scenarios**:

1. **Given** a pool with a hook, **When** a machine with a valid token enrolls and the hook answers allow with labels, **Then** the machine is enrolled and carries the hook's labels that the pool accepts.
2. **Given** the hook answers that the machine is not allowed, **When** the machine enrolls, **Then** the request is refused as forbidden with the hook's reason, and nothing is created.
3. **Given** the hook does not give a usable answer within 10 seconds and the pool is set to *refuse enrollment*, **When** a machine enrolls, **Then** the request is refused as temporarily unavailable; with the pool set to *allow enrollment*, the machine is enrolled without hook labels and Activity records that the hook was bypassed.
4. **Given** a hook taking 9 seconds to answer, **When** 300 machines enroll at once, **Then** no request waits for another machine's hook answer.
5. **Given** a maintainer in Settings, **When** they use **Test hook**, **Then** a sample enrollment is sent to the configured address and the status, headers and beginning of the body received are shown to that maintainer.
6. **Given** a hook address that points at the controller itself, at a loopback or link-local address, or at an instance-metadata service — directly, through a name that resolves there, or through a redirect — **When** it is saved, tested or called, **Then** no request is delivered to that destination and the maintainer sees why.
7. **Given** a hook that redirects to a different host, **When** it is called, **Then** the redirect is not followed and the call is treated as failed; a redirect to another path on the same host is followed.
8. **Given** a user who cannot edit the pool's hook, **When** they attempt to trigger **Test hook** by any route, including by being lured into following a link, **Then** no request is sent.
9. **Given** a hook with a shared secret, **When** any user views the pool's pages, Activity or remote interface, **Then** the secret's value is never shown.

---

### User Story 8 - Developer sees what pools offer (Priority: P3)

A developer opens **Agent Pools**, sees that `arcadia-linux` offers `linux docker node20` and has 12 of 30 agents online, and writes the job's label expression accordingly.

**Why this priority**: Makes pools discoverable to the people who target them; valuable but not required for enrollment to work.

**Independent Test**: As a read-only user, open the pool list and a pool's Overview and Agents tabs and confirm labels, online/ceiling counts and utilisation are shown and no management action or secret is available.

**Acceptance Scenarios**:

1. **Given** a user with read access, **When** they open Agent Pools from the dashboard side panel or the Nodes page, **Then** they see each pool's name, description, labels and online/ceiling counts.
2. **Given** the same user on a pool's page, **When** they open Overview, Agents, Bootstrap and Activity, **Then** they see labels, counts, executor utilisation for the last 24 hours, the agent list and the activity history, with no token value, no hook secret, no hook response content, and no management actions.
3. **Given** the same user, **When** they try to open Tokens or Settings, **Then** they are refused.
4. **Given** a user without read access, **When** they request any pool page or pool data, **Then** they are refused.

---

### User Story 9 - Pools clean up after themselves (Priority: P3)

Agents that go away are removed automatically after the pool's retention time, so an autoscaled fleet does not leave hundreds of dead agents behind. A maintainer can mark an agent *Keep*, and can disconnect or remove any agent of their pool.

**Why this priority**: Keeps pools usable over time; the enrollment path works without it for a first release slice.

**Independent Test**: Enroll an agent, take it offline, and confirm it is removed after the retention time; repeat with *Keep* set and confirm it stays.

**Acceptance Scenarios**:

1. **Given** a pool with a 10-minute retention, **When** an agent has been offline for 10 minutes and is not marked *Keep*, **Then** it is removed and Activity records the removal.
2. **Given** an agent marked *Keep*, **When** it stays offline beyond the retention time, **Then** it is not removed.
3. **Given** a machine that enrolled but never connected, **When** the retention time has passed since enrollment, **Then** its agent is removed and its place under the ceiling is free again.
4. **Given** a maintainer on the Agents tab, **When** they disconnect or remove an agent of their pool, **Then** it happens and is recorded in Activity.
5. **Given** a maintainer, **When** they try to disconnect or remove an agent that is not a member of their pool — through the page, the command line or a hand-crafted request — **Then** it is refused.

---

### User Story 10 - Automation reads and manages pools (Priority: P3)

Infrastructure tooling lists pools, creates and revokes tokens and removes agents from the command line, and dashboards read pool data from the remote interface.

**Why this priority**: Needed for fleets managed as code, but the same operations are already available on the pages.

**Independent Test**: Run each command as a maintainer and as a non-maintainer and compare the results with the same action on the pages.

**Acceptance Scenarios**:

1. **Given** a user with read access, **When** they run `list-agent-pools`, **Then** they get every pool with its labels and online/ceiling counts.
2. **Given** a maintainer, **When** they run `create-enrollment-token <pool> --uses 30 --ttl 7d --note asg`, **Then** the token is created and its value printed once.
3. **Given** a maintainer, **When** they run `create-enrollment-token <pool> --ttl 0`, **Then** the command fails with a message that tokens must expire within 7 days, and no token is created.
4. **Given** a maintainer, **When** they run `revoke-enrollment-token <pool> <prefix>` and the prefix matches exactly one active token, **Then** it is revoked; if it matches none or several, nothing is revoked and the command says so.
5. **Given** a maintainer, **When** they run `remove-pool-agent <pool> <agent>` for an agent that is not in that pool, **Then** the command fails and the agent is untouched.
6. **Given** a caller of the pool's remote interface, **When** they request the pool with extended depth, **Then** they receive the Agents, Bootstrap and Activity data that they could see on the pages, and the Tokens and Settings data only if they could open those tabs.

---

### Edge Cases

- **Name collision with a non-pool agent**: refused as a conflict; the existing agent is never modified and its secret is never returned (User Story 6).
- **Requested name is unusable after normalisation** (empty, only separators, a reserved name, the built-in node's name, too long): refused as an invalid request rather than silently renamed.
- **Malformed or oversized request** (not valid JSON, wrong field types, body or `facts` beyond the size limits, a label containing whitespace or expression operators): refused as an invalid request; nothing is created and the token's use count is unchanged.
- **Enrollment refused at any step** (hook refusal, ceiling, conflict): the token's use count and the pool's agent count are the same as before the request.
- **Returning agent that is currently connected, same pool**: enrollment succeeds and refreshes the agent; the existing connection is not forcibly dropped by enrollment, and the usual rules for a second connection under the same name apply.
- **Maintainer lowers the pool's labels or accepted reported labels**: existing agents keep their current labels until they next enroll; the Settings page says so.
- **Administrator lowers the ceiling below the current number of agents**: no agent is removed; new enrollments are refused until the count falls below the ceiling.
- **Administrator adds a protected label already carried by pool agents**: the label is removed from pool agents of pools that have not been granted it, and from those pools' labels and accepted reported labels, and Activity records it.
- **Someone edits a pool agent's labels by hand on the node's own configuration page**: the next enrollment replaces them; pool membership itself cannot be added, changed or removed there.
- **Current default token is revoked**: a new default token is created immediately so the Bootstrap tab always has a working token for maintainers.
- **Token's maximum enrollments exceeds a ceiling that was later lowered**: the ceiling still applies to every enrollment.
- **Maintainer is removed from the pool, or their account is deleted**: tokens they created remain valid until expiry or revocation and remain attributed to them; they lose access to the pool's maintainer functions immediately.
- **Retention shorter than a rebuild**: a rebuilt machine that returns after its agent was removed is enrolled as a new agent under the same name, without the earlier history; maintainers who need history across rebuilds raise the retention or use *Keep*.
- **A flood of requests with invalid tokens**: each is refused quickly, no hook is called, and the pool's Activity history of real events is not pushed out.
- **Hook answers with something other than a well-formed allow/refuse answer** (non-success status, unparseable body, oversized body, redirect off-host): treated as "hook unreachable" and handled by the pool's unreachable setting.
- **Feature switched off by the instance operator**: pool pages, links, commands and the enrollment endpoint are all unavailable; agents enrolled earlier remain ordinary agents and are not automatically removed while the feature is off.
- **Pool deleted while enrollments are in flight**: in-flight requests are refused; no agent is left behind referring to a pool that no longer exists.
- **Controller address not configured**: enrollment is refused with an explanatory error; the address returned to machines is never taken from the incoming request.

## Requirements *(mandatory)*

References such as *(PRD FR-5)* point at the source requirement in the PRD.

### Functional Requirements

#### Pools

- **FR-001**: The system MUST provide an **Agent Pools** page under Manage Jenkins that lists all pools, reachable also from the Nodes page and the dashboard side panel for users with read access. *(PRD FR-1, FR-3)*
- **FR-002**: Administrators MUST be able to create, edit and delete pools. A pool has: a name (URL-safe, unique, fixed after creation), description, labels (space-separated), executors per agent (default 1), maximum executors per agent (default 16), remote root directory (default `/home/jenkins/agent`; `C:\jenkins\agent` for machines reporting Windows), agent ceiling, retention in minutes (default 10, minimum 1), accepted reported labels (default none), granted protected labels (default none), admission hook settings (optional), and maintainers (users and groups). *(PRD FR-1)*
- **FR-003**: Only administrators MUST be able to create or delete a pool or change its agent ceiling, maintainers or granted protected labels. Maintainers and administrators MUST be able to edit the pool's description, labels, executors per agent, maximum executors per agent, remote root directory, retention, accepted reported labels and admission hook. *(PRD §8)*
- **FR-004**: Each pool MUST have a page with the tabs **Overview**, **Agents**, **Tokens**, **Bootstrap**, **Activity** and **Settings**. Overview MUST show the pool's labels, online and ceiling counts, and executor utilisation over the last 24 hours. *(PRD FR-3)*
- **FR-005**: Deleting a pool MUST require confirmation, disconnect and remove all agents that are members of that pool, and invalidate all of its tokens. It MUST NOT affect any other agent. *(PRD FR-4)*
- **FR-006**: Pool configuration changes MUST take effect without a restart. *(PRD NFR-3)*

#### Enrollment tokens

- **FR-007**: Maintainers and administrators MUST be able to create tokens for a pool with a note, an expiry chosen from 1 hour, 24 hours (default) or 7 days, and a maximum number of enrollments between 1 (default) and the pool's ceiling. *(PRD FR-5)*
- **FR-008**: Every token MUST expire no later than 7 days after creation. No page, command or interface may create a token without an expiry or with a longer one. *(PRD G4; see Assumptions D1)*
- **FR-009**: A token's value MUST be unguessable and MUST be shown in full only once, at creation. Afterwards only its note, first 6 characters, creator, creation and expiry times, use count and state are shown. Apart from the default token (FR-011), the system MUST NOT be able to reproduce a token's value after creation. *(PRD FR-6)*
- **FR-010**: Maintainers and administrators MUST be able to revoke a token at any time. Revocation MUST stop enrollments with that token immediately and MUST NOT disconnect agents already enrolled with it. A separate action MUST remove all agents enrolled with a given token. *(PRD FR-8)*
- **FR-011**: Each pool MUST have exactly one current **default token**, created with the pool, valid for 7 days, usable for any number of enrollments up to the pool's ceiling. It MUST be replaced automatically one day before it expires; the replaced token MUST remain valid until its own expiry. If the current default token is revoked, a new one MUST be created immediately. *(PRD FR-7)*
- **FR-012**: Token values — including the default token — MUST be visible only to the pool's maintainers and to administrators, on every surface: pages, remote interface, command output, Activity, and system logs. Token values MUST NOT be written to logs or Activity by the system. *(see Assumptions D2)*
- **FR-013**: The Tokens tab and all token operations MUST be available only to the pool's maintainers and to administrators. *(PRD §8)*

#### Bootstrap

- **FR-014**: The Bootstrap tab MUST show ready-to-paste snippets for cloud-init, a Kubernetes DaemonSet, a systemd unit and a Windows service (PowerShell), each with a Copy action, each calling the enrollment endpoint and starting the agent with the values it returns. *(PRD FR-9, FR-10)*
- **FR-015**: For maintainers and administrators the snippets MUST be pre-filled with the controller's configured address, the pool name and the pool's current default token. For every other viewer the snippets MUST contain a clearly marked placeholder instead of the token. *(PRD FR-9; see Assumptions D2)*
- **FR-016**: Snippets MUST keep the token and the returned connection secret readable only by the account that runs the agent on the machine, and MUST reuse saved connection details on restart rather than enrolling again when those details still work.

#### Enrollment

- **FR-017**: The system MUST accept enrollment at `POST /agent-pools/<pool>/enroll` with the token presented as `Authorization: Bearer <token>` and a JSON body with the optional fields `name`, `hostname`, `os`, `arch`, `java`, `labels` (list), `executors` (number) and `facts` (flat map of short text values). The endpoint MUST work without a Jenkins user, session or anti-forgery token; that exemption MUST apply to this endpoint only. *(PRD FR-11)*
- **FR-018**: Enrollment MUST apply these checks in order and stop at the first failure: (1) the token exists, belongs to the named pool, is not revoked, is not expired, and has enrollments left; (2) the request is well-formed and within size limits; (3) the pool has room, unless the request is a returning agent of the same pool; (4) the admission hook, if configured, allows it; (5) the agent name resolves without conflict. On success it MUST create or update the agent, count one use of the token, record the event in Activity, and return `name`, `secret`, `url`, `webSocket: true` and `workDir`. *(PRD FR-12)*
- **FR-019**: A token MUST be sufficient only to enroll into its own pool. A request without a valid token for the named pool MUST NOT cause any outbound call, any change to any agent, or any response that distinguishes between an unknown pool, an unknown token, a token of another pool, an expired token and a revoked token.
- **FR-020**: The agent ceiling and each token's maximum number of enrollments MUST be hard limits that hold under any number of simultaneous requests. *(PRD FR-12, NFR-1)*
- **FR-021**: Enrollment requests MUST be processed concurrently; a slow request, including one waiting for an admission hook, MUST NOT delay other requests to the same or another pool. *(PRD NFR-1, G5)*
- **FR-022**: The agent name MUST be the request's `name` if present, otherwise its `hostname`, otherwise the pool name followed by 8 random hexadecimal characters; characters not allowed in agent names are replaced with `-`. A name that is still unusable after this MUST be refused as an invalid request. *(PRD FR-13)*
- **FR-023**: If an agent with the resolved name exists **and is a member of the same pool**, enrollment MUST treat the request as that machine returning: keep the existing agent and its history, refresh its labels, executors and enrollment details, and return its connection details. *(PRD FR-14)*
- **FR-024**: If an agent with the resolved name exists and is **not a pool agent** — including the built-in node — enrollment MUST be refused as a name conflict. The existing agent MUST NOT be modified and its connection secret MUST NOT be returned. *(see Assumptions D3)*
- **FR-025**: If an agent with the resolved name exists in a **different pool**, enrollment MUST move it to the token's pool only when that agent is not currently connected and the destination pool has room; the move MUST be recorded in both pools' Activity. If the agent is currently connected, enrollment MUST be refused as a name conflict. *(PRD FR-15; see Assumptions D3)*
- **FR-026**: Pool membership MUST be established, changed and removed only by enrollment, agent removal, and pool deletion. It MUST NOT be possible to place an agent into a pool, or alter its recorded membership, by editing the agent's own configuration through any page, command or remote interface.
- **FR-027**: An enrolled agent's labels MUST be recomputed on every enrollment as the union of: the pool's labels; the recognised operating-system and architecture labels derived from `os` and `arch`; and those machine-reported and hook-returned labels that match the pool's accepted reported labels. *(PRD FR-16; see Assumptions D4)*
- **FR-028**: Machine-reported and hook-returned labels that do not match the pool's accepted reported labels MUST be left off the agent without failing the enrollment, and Activity MUST record which labels were left off. Values of `os` and `arch` outside the recognised set MUST be handled as machine-reported labels.
- **FR-029**: Administrators MUST be able to maintain an instance-wide list of **protected labels** and to grant individual protected labels to individual pools. A pool agent MUST NOT carry a protected label its pool has not been granted, from any source: pool labels, accepted reported labels, machine report or hook. *(see Assumptions D4)*
- **FR-030**: A pool agent MUST NOT carry a label equal to the name of any other agent or of the built-in node, or any label the built-in node carries.
- **FR-031**: The agent's executor count MUST be the request's `executors` if present, otherwise the pool's executors per agent; in either case at least 1 and at most the pool's maximum executors per agent, with reductions recorded in Activity. *(PRD FR-17)*
- **FR-032**: Enrolled agents MUST be ordinary agents: listed under Nodes, subject to the existing per-agent permissions, connecting over the existing inbound WebSocket transport with the agent's usual connection secret, and only building jobs whose label expression matches them. *(PRD FR-2, G3, §8)*
- **FR-033**: The controller address returned to machines and shown in snippets MUST be the controller's configured address and MUST NOT be derived from the enrollment request. If no address is configured, enrollment MUST be refused with an explanatory error. *(PRD NFR-4)*
- **FR-034**: Errors MUST be returned as `{ "error": "<code>", "message": "…" }` with these outcomes: unauthorised (401) for FR-019 cases; invalid request (400) for malformed or oversized requests and unusable names; forbidden (403) when the hook refuses, carrying the hook's reason; conflict (409) when the pool is full, the token has no enrollments left, or the name conflicts; temporarily unavailable (503) when the hook is unreachable and the pool requires it, or the controller address is not configured. Error messages MUST NOT disclose information about other pools, other agents or the controller's internals. *(PRD FR-18)*
- **FR-035**: Everything a machine or hook supplies — names, hostnames, labels, facts, reasons, response bodies — MUST be bounded in size and treated as untrusted text wherever it is stored, displayed or returned, so that it can never be interpreted as markup, script or commands by a viewer's browser or by the controller.

#### Admission hook

- **FR-036**: Maintainers and administrators MUST be able to configure, per pool, an admission hook address (`http://` or `https://`), an optional shared secret, and the behaviour when the hook is unreachable: *refuse enrollment* (default) or *allow enrollment*. *(PRD §7.2)*
- **FR-037**: For each enrollment that passes the token and capacity checks, the system MUST send the enrollment request's content plus the pool name and the token's note to the hook, with the shared secret if configured, honouring the instance's outbound proxy settings, and wait at most 10 seconds. The enrollment token's value MUST NOT be sent to the hook. *(PRD §7.2)*
- **FR-038**: A well-formed answer with `allow: true` permits enrollment and may add labels (subject to FR-027–FR-030); a well-formed answer with `allow: false` refuses it with the given reason. Anything else — timeout, connection failure, non-success status, unparseable or oversized answer — is "unreachable" and handled by the pool's setting. *(PRD §7.2)*
- **FR-039**: The system MUST NOT deliver hook or Test-hook requests to the controller itself, to loopback or link-local addresses, or to instance-metadata services. This MUST hold for the configured address, for whatever its host name resolves to at the time of each call, and for every redirect. *(see Assumptions D5)*
- **FR-040**: Redirects from the hook MUST be followed only when they stay on the configured host and do not downgrade from `https` to `http`, up to a small fixed number of hops. The shared secret and the enrollment content MUST never be sent to any other host. *(PRD §7.2; see Assumptions D5)*
- **FR-041**: The shared secret MUST be stored protected, MUST never be displayed or returned after it is saved, and MUST be replaceable without revealing the old value. Settings MUST warn when a secret is configured for an `http://` address.
- **FR-042**: A **Test hook** action in Settings MUST send a clearly marked sample enrollment to the configured address and show the status, headers and first 2 KB of the body received to the person who ran it. It MUST be available only to those who may edit the pool's hook, MUST be an explicit action that cannot be triggered by following a link or by a request forged from another site, and MUST obey FR-039 and FR-040. *(PRD §7.2)*

#### Agents, retention and removal

- **FR-043**: The Agents tab MUST list the pool's agents with name, status, labels, executors, enrollment time, token note, reported image and last build. *(PRD FR-19)*
- **FR-044**: Maintainers and administrators MUST be able to disconnect, remove, and mark or unmark *Keep* on agents **that are members of the pool**, and on no other agent, regardless of the route used. *(PRD FR-19, §8)*
- **FR-045**: A pool agent that has been offline for the pool's retention time — measured from enrollment if it never connected — MUST be removed automatically unless marked *Keep*. *(PRD FR-20)*

#### Visibility and permissions

- **FR-046**: Users with read access MUST be able to see the pool list and each pool's Overview, Agents, Bootstrap and Activity tabs. Users without read access MUST NOT see any pool information. *(PRD §8)*
- **FR-047**: Every permission rule in this specification MUST be enforced by the system on every route to the same data or action — pages, command line, remote interface and direct requests — and not merely by hiding controls.
- **FR-048**: Every action that changes state, other than enrollment itself, MUST require an authenticated, authorised user and MUST be protected against being triggered by a request forged from another site. Viewing a page or reading data MUST never change state or cause an outbound call.

#### Command line and remote interface

- **FR-049**: The system MUST provide the commands `list-agent-pools` (read access), `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]` (prints the token once; `--uses` defaults to 1, `--ttl` to 24h), `revoke-enrollment-token <pool> <token-prefix>` (revokes only on a unique match) and `remove-pool-agent <pool> <agent>` (only for members of that pool), each with the same permissions as the equivalent page action. *(PRD FR-21; see Assumptions D1)*
- **FR-050**: Pool data MUST be readable in JSON and XML at the pool's page address; with extended depth it MUST include the Agents, Tokens, Bootstrap and Activity data. Each caller MUST receive only what they could see on the corresponding pages: Tokens and Settings data, the default token inside Bootstrap data, and hook response content only for maintainers and administrators; the hook's shared secret and non-default token values for no one. *(PRD FR-22; see Assumptions D2)*

#### Activity and measurements

- **FR-051**: Each pool MUST keep an Activity history of its last 5,000 entries covering: enrollments (agent, token note, token creator, source address, reported facts, labels left off), refusals with reason, hook calls (status, duration), token creation and revocation, default-token rotation, agent removal, pool moves, and changes to pool settings with the person who made them. *(PRD §9)*
- **FR-052**: For hook calls that fail or cannot be understood, Activity MUST keep the first 2 KB of the response body for debugging. That content MUST be visible only to the pool's maintainers and to administrators. *(PRD §9; see Assumptions D5)*
- **FR-053**: Refusals of requests that did not present a valid token for the pool MUST be recorded in summarised form so that no volume of such requests can push other entries out of the Activity history.
- **FR-054**: The system MUST make these measurements available to operators: enrollments per minute, refusals by reason, hook duration, agents per pool, and time from enrollment to first build. *(PRD §9)*

#### Rollout

- **FR-055**: The feature MUST be available without a feature flag and show an empty Agent Pools page until a pool is created. An instance operator MUST be able to switch the whole feature off at start-up, which removes the pages, links, commands and the enrollment endpoint. *(PRD §10)*
- **FR-056**: User documentation MUST include a migration guide from the Swarm plugin (how its labels, name and executors options map to the enrollment request) and MUST explain accepted reported labels, protected labels and the fact that an enrollment token gives its holder the ability to run the pool's jobs. *(PRD §10)*

### Key Entities *(include if data involved)*

- **Agent pool**: An instance-level group of self-enrolled agents owned by a team. Holds its name, description, labels, executor defaults and maximum, remote root directory, agent ceiling, retention, accepted reported labels, granted protected labels, admission hook settings and maintainers. Has many tokens, many agents and one Activity history.
- **Maintainer**: A user or group named on a pool by an administrator; may run that pool day to day but not change its ceiling, maintainers or protected-label grants.
- **Enrollment token**: A short-lived credential for one pool. Has a note, creator, creation and expiry times, maximum number of enrollments, use count, and state (active, expired, revoked, used up). One token per pool is the current default token.
- **Pool agent**: An ordinary agent with a recorded pool membership: the pool, the token it enrolled with, when it enrolled, the facts it last reported, and whether it is marked *Keep*.
- **Enrollment request**: What a machine presents: token, optional name and hostname, operating system, architecture, Java version, labels, executors and facts.
- **Admission hook**: A team-run service a pool consults before admitting a machine; has an address, an optional shared secret and an unreachable policy.
- **Protected label**: A label an administrator reserves instance-wide; pool agents may carry it only if their pool has been granted it.
- **Activity entry**: A time-stamped record of something that happened in a pool, with who or what caused it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A machine holding a valid token is online and able to take builds within 60 seconds of starting, with no administrator action.
- **SC-002**: 300 machines enrolling into one pool at the same time are all enrolled within 60 seconds on the reference controller (8 vCPU).
- **SC-003**: Without an admission hook, 95% of enrollment requests are answered in under 500 ms.
- **SC-004**: With an admission hook that takes 9 seconds to answer, a request that needs no hook wait (for example an invalid token) is still answered in under 500 ms while 300 enrollments are in progress.
- **SC-005**: Under any concurrency tested, a pool never holds more agents than its ceiling and a token is never used more often than its maximum.
- **SC-006**: A user who is not an administrator can, as a pool maintainer, take a pool from empty to a building fleet — token, bootstrap, enrollment — without any administrator involvement after the pool is created.
- **SC-007**: 100% of enrollments in the Activity history identify the token used and the person who created it.
- **SC-008**: No token is ever valid for more than 7 days, and a revoked token is refused on the first attempt after revocation.
- **SC-009**: In testing, a holder of a valid token for one pool cannot: obtain connection details for, or modify, any agent that is not a member of a pool; disturb a connected agent of another pool; or cause their agent to carry a protected label, another node's name as a label, or any label outside what the pool accepts.
- **SC-010**: In testing, a read-only user cannot obtain any value — from pages, remote interface or command line — that lets them enroll a machine.
- **SC-011**: In testing, a maintainer cannot use the admission hook or Test hook to obtain a response from the controller itself, a loopback or link-local address, or an instance-metadata service.
- **SC-012**: Design partners' median time from "machine exists" to "agent building" is under 2 minutes by May 2027.
- **SC-013**: Support tickets tagged `agents/provisioning` fall by 50% within six months of the LTS release containing the feature.
- **SC-014**: 30% of controllers using the Swarm plugin have moved to agent pools within a year of that LTS release.

## Assumptions

### Decisions that differ from, or add to, the PRD

These were decided without a stakeholder available. Each is a place where the PRD contradicts itself or where following it literally would cross one of the trust boundaries in the Overview. They should be confirmed by the product manager and engineering lead before planning is finalised.

- **D1 — No non-expiring tokens.** PRD FR-21 offers `--ttl 0` for a token that never expires; PRD G4 and FR-5 say every token expires within at most 7 days. The goal wins: `--ttl 0` is rejected (FR-008, FR-049). Teams with rarely rebuilt launch templates use the auto-rotating default token or a 7-day token.
- **D2 — Token values are shown only to maintainers and administrators.** PRD §8 gives every user with read access the Bootstrap tab and the pool's remote interface, and PRD FR-9 puts the default token on that tab; PRD FR-22 includes Tokens and Bootstrap data at extended depth. Taken together, anyone who can view Jenkins (on some instances, anonymous visitors) could copy a working token and enroll a machine of their own to receive the pool's jobs. Read-only viewers therefore see the snippets with a placeholder, and the remote interface returns to each caller only what they may see on the pages (FR-012, FR-015, FR-050). As a consequence the default token is the one token whose value the system can show again, to maintainers only (FR-009).
- **D3 — "Returning machine" applies only to pool agents.** PRD FR-14 treats *any* existing node with the resolved name as the returning machine and returns its connection details. Since the name is chosen by the requester, a token for any pool would yield the connection secret of any agent on the instance — for example the hardened signing hosts in the PRD's own Northwind example — and re-label it. Re-enrollment is limited to agents of the same pool; a name held by a non-pool agent is a conflict (FR-023, FR-024, FR-026). Moves between pools (PRD FR-15) are kept, but only when the agent is not currently connected, so a token for one pool cannot pull working agents out of another (FR-025).
- **D4 — Labels a machine or hook may add are bounded.** PRD FR-16 adds every reported label, plus `os` and `arch` verbatim. Labels decide which jobs, and therefore which credentials and release artefacts, reach an agent, so a machine with any pool's token could declare `release-signing` and receive release jobs. Two controls are specified: maintainers list the reported labels their pool accepts (exact names or simple wildcards such as `cuda*`; default none), which keeps "new image, new labels, no change in Jenkins" working once the pattern is set (FR-027, FR-028); and administrators can reserve protected labels that no pool may carry without a grant, which also bounds maintainers (FR-029). Labels equal to another node's name are never applied (FR-030). Unaccepted labels are dropped and recorded rather than failing the enrollment, so an image change cannot take a fleet offline.
- **D5 — Admission-hook calls are constrained.** The PRD lets non-administrator maintainers point the controller at any address, follow any redirect, see the full response via Test hook, and store failed responses in an Activity history visible to all readers. That would let a maintainer read from services only the controller can reach, including cloud instance-metadata credentials, and let readers see the result. Destinations on the controller itself, loopback, link-local and metadata addresses are blocked (FR-039); redirects are followed only on the same host, which covers the PRD's stated reason for following them (FR-040); Test hook is an explicit, authorised action with a truncated body (FR-042); stored hook response content is visible to maintainers and administrators only (FR-052). Hooks on internal networks remain allowed, since that is where inventory services live; an administrator-managed list of permitted hook hosts was considered and left out of v1.
- **D6 — Limits hold under concurrency.** PRD NFR-1 rules out a pool-wide lock around enrollment, and PRD FR-12 checks the ceiling and use count before the hook and counts the use afterwards. Read literally, simultaneous requests could exceed both limits. The limits are specified as hard (FR-020) alongside the no-blocking requirement (FR-021); how both are achieved is for planning.
- **D7 — Executors a machine may request are capped** by a per-pool maximum (default 16) rather than accepted as sent (FR-031).
- **D8 — Unauthorised responses are uniform and Activity is flood-resistant** (FR-019, FR-053), because the endpoint is reachable without an account. An invalid-request outcome (400) and a name-conflict outcome (409) are added to the PRD's error list (FR-034).

### PRD open questions, resolved for v1

- Overview does not show cost estimates.
- There is no per-pool maintenance mode; revoking tokens or lowering the ceiling is the way to stop enrollments.
- The Bootstrap tab does not offer an Ansible snippet.
- The job configuration page does not suggest pool labels.

### Other assumptions

- Pools are instance-level; folder-scoped pools, cloud identity documents as an alternative to tokens, pool-level build quotas, autoscaling decisions and any change to the agent protocol or agent-to-controller access rules are out of scope.
- A pool's name cannot be changed after creation.
- Maintainers need read access to the instance to reach their pool; being named a maintainer does not grant it.
- Maintainer rights over a pool's agents come from pool membership and are in addition to, not a replacement for, the existing per-agent permissions.
- Every successful enrollment, including a returning machine, counts as one use of the token. A single-use token therefore cannot re-enroll the same machine later; snippets reuse saved connection details across restarts for this reason (FR-016).
- The default token and its rotations are attributed to the administrator who created the pool, marked as system-issued.
- The recognised operating-system and architecture labels are a fixed, documented set (for example `linux`, `windows`, `macos`, `amd64`, `arm64`).
- The source address in Activity is the address the controller sees under its existing reverse-proxy handling; it is informational and not used for any decision.
- The agent's connection secret is the same one a manually created inbound agent of that name would have. Removing an agent stops its machine from connecting because the agent no longer exists; if an agent of the same name is later enrolled, the earlier machine's saved details would work again. This is existing behaviour for all inbound agents; whether pool agents need stronger separation is left for planning.
- "Existing metrics hooks" in the PRD is taken to mean whatever measurement facility the product already has; if there is none suitable, the measurements in FR-054 are at least available on the Overview tab and through the pool's remote interface.
- The reference controller for SC-002 and SC-003 is the 8-vCPU configuration named in the PRD, with no admission hook unless stated.
- The `agent.jar -enroll` convenience option is delivered separately by the remoting team; this feature does not depend on it, and snippets use a plain HTTP call followed by the existing agent start-up options.
- The PRD's component design (§7.1, §7.3) is input for the planning step and is deliberately not restated here. The enrollment address, request and response fields, error format and command names are kept because machines, scripts and launch templates depend on them.
- The project constitution (`.specify/memory/constitution.md`) is still the unfilled template, so it imposes no additional constraints on this specification.
