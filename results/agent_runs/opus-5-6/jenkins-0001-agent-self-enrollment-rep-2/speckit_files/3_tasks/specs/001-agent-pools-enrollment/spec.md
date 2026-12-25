# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: `001-agent-pools-enrollment`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Agent Pools & Self-Enrollment (v1.2, approved for build): Let teams own a pool of build agents and let machines join that pool on their own with an enrollment token, so a new VM, container or laptop-in-a-closet is building jobs a minute after it boots, without a Jenkins administrator creating a node by hand."

## Overview

Today every agent is either created by hand by an administrator or launched by a cloud plugin that Jenkins drives. Teams whose machines come from autoscaling groups, Terraform, DaemonSets or golden images work around this with the Swarm plugin (a full user account baked into images), administrator-token boot scripts, or tickets with a median 2.5-day wait.

This feature adds **agent pools**. An administrator creates a pool, sets its limits and names its maintainers. The maintainers then run the pool without Overall/Administer, and machines join it by presenting a short-lived **enrollment token**. Enrolled machines are ordinary Jenkins agents.

**Personas**

| Persona | Access | Role in this feature |
|---|---|---|
| Administrator | Overall/Administer | Creates and deletes pools, sets the limits a pool operates within, names maintainers |
| Pool maintainer | Named on the pool; usually Overall/Read otherwise | Runs the pool day to day: tokens, labels, executors, retention, hook, agents |
| Developer | Overall/Read | Looks at pools to decide what to put in a job's label expression |
| Machine | Holds an enrollment token, no Jenkins account | Enrolls at boot, then connects as an inbound agent |

**Trust model.** An enrollment token authorizes a machine to join *one pool, within that pool's limits*, and nothing more. Maintainers and machines are not administrators: neither may use a pool to attract builds meant for other agents, take over other agents, or reach network destinations an administrator has not permitted. Requirements marked **(PRD deviation)** narrow or change the PRD to hold to this model or to resolve a contradiction in it; reasons are under *Assumptions*.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A machine enrolls itself and runs builds (Priority: P1)

An administrator creates a pool. A machine holding a token for it calls the enrollment endpoint at boot, receives its connection details, connects, and runs jobs whose label expression it matches. Nobody creates a node by hand.

**Why this priority**: This is the core value; everything else supports it.

**Independent Test**: Create a pool, take its default token, enroll one machine with a shell script, and run a Freestyle and a Pipeline build restricted to one of the pool's labels.

**Acceptance Scenarios**:

1. **Given** pool `helix-gpu` with a valid token, **When** a machine sends a valid enrollment request, **Then** it receives an agent name, secret, controller URL and work directory, and an agent with that name appears under Nodes.
2. **Given** those details, **When** the machine connects, **Then** the agent is online and accepts Freestyle and Pipeline builds whose label expression it matches.
3. **Given** an online pool agent, **When** a job with no label expression is queued, **Then** it does not run on the pool agent.
4. **Given** a token that is unknown, expired, revoked or belongs to another pool, **When** a machine enrolls with it, **Then** it gets a 401 JSON error that does not say which of these applied, and no agent is created.
5. **Given** a pool at its ceiling, **When** a new machine enrolls, **Then** it is refused with 409 and no agent is created.
6. **Given** a single-use token, **When** 50 machines present it at the same moment, **Then** exactly one is enrolled.

---

### User Story 2 - A team runs its own pool without Administer (Priority: P1)

An administrator names a group as maintainers of a pool. Its members create and revoke tokens, change the pool's settings within the administrator's limits, and disconnect or remove its agents. They gain no rights over other pools, other agents or the rest of Jenkins.

**Why this priority**: Delegation is the second headline goal, and unsafe delegation would make the feature undeployable.

**Independent Test**: As a user with only Overall/Read plus maintainership of one pool, perform each maintainer action on that pool, then attempt the same on another pool and attempt the administrator-only actions.

**Acceptance Scenarios**:

1. **Given** a maintainer of `arcadia-linux`, **When** they create a token with a note, expiry and maximum enrollments, **Then** its value is shown once and afterwards only its note, first 6 characters, creator, times and uses are visible.
2. **Given** a maintainer of `arcadia-linux`, **When** they try to manage `helix-gpu`, or to change their own pool's ceiling, maintainers, permitted labels, permitted names, permitted hook destinations or permitted move targets, **Then** they are refused in the UI, CLI and API alike.
3. **Given** a revoked token, **When** a machine enrolls with it, **Then** it is refused, while agents that already used it stay connected until a maintainer removes them.
4. **Given** a maintainer, **When** they add the label `release-signing` to the pool and an administrator has not permitted it there, **Then** the change is refused with a message naming the label.
5. **Given** a user with only Overall/Read, **When** they view a pool in the UI, API or CLI, **Then** they see no usable token value, no hook secret and no agent secret.

---

### User Story 3 - Bootstrap a fleet from a copied snippet (Priority: P1)

A maintainer opens the **Bootstrap** tab, copies a snippet already filled in with controller URL, pool name and default token, and pastes it into a launch template. Every machine started from it joins.

**Why this priority**: This is how design partners will adopt the feature and reach the one-minute goal.

**Independent Test**: As a maintainer, copy each of the four snippets unmodified onto a matching clean host and confirm the agent comes online.

**Acceptance Scenarios**:

1. **Given** a maintainer on the Bootstrap tab, **When** they copy the cloud-init, Kubernetes DaemonSet, systemd or Windows service snippet, **Then** it works as pasted on a host with the documented prerequisites.
2. **Given** a user with Overall/Read who is not a maintainer or administrator, **When** they open the Bootstrap tab or read its data through the API, **Then** they see the snippets with a placeholder instead of the token.
3. **Given** a default token within one day of expiry, **When** rotation runs, **Then** the snippets show a new token and the previous one works until its own expiry.
4. **Given** an enrolled machine that reboots while its agent still exists, **When** the snippet's service restarts, **Then** it reconnects with its saved details without consuming another enrollment.

---

### User Story 4 - Image capabilities become labels, safely (Priority: P2)

A machine reports what its image contains (`docker`, `cuda12`). Labels within what the administrator permitted for the pool become agent labels and refresh at each enrollment, so an image bump needs no Jenkins change. A machine cannot give itself a label reserved for other hardware.

**Why this priority**: It removes the most-requested manual step, but a pool with fixed labels is already useful.

**Independent Test**: Permit `cuda*` on a pool, enroll a machine reporting `cuda12` and `release-signing`, and check which labels the agent has and which jobs reach it.

**Acceptance Scenarios**:

1. **Given** a pool permitting `docker` and `cuda*`, **When** a machine reports `docker` and `cuda12`, **Then** the agent has both and jobs restricted to `cuda12` can run on it.
2. **Given** the same pool, **When** a machine reports `release-signing`, **Then** enrollment succeeds without that label, the response and Activity list it as ignored, and no `release-signing` job runs on that agent.
3. **Given** an agent that had `cuda12`, **When** it re-enrolls reporting `cuda13` instead, **Then** it has `cuda13` and no longer `cuda12`.
4. **Given** a machine asking to be named `release-signing` or `mac-sign-01`, both in use outside its pool, **When** it enrolls, **Then** it is refused with 409.

---

### User Story 5 - Rebuilt machines rejoin as the same agent (Priority: P2)

A VM rebuilt from a fresh disk with the same hostname rejoins as the same agent with its history. A machine can be promoted from a staging to a production pool when the staging pool allows it. A token can never be used to take over an agent outside those cases.

**Why this priority**: It avoids dead duplicates in rolling fleets, and its safety limits protect every existing agent.

**Independent Test**: Enroll `build-17`, disconnect it, enroll again from a clean disk, and compare history. Then attempt to enroll under the names of a manually created node and of an agent in an unrelated pool.

**Acceptance Scenarios**:

1. **Given** disconnected agent `build-17` in a pool, **When** a machine with that hostname enrolls in the same pool, **Then** the existing agent is kept with its history, its labels and executors are refreshed, and no `build-17-2` exists.
2. **Given** manually created node `mac-sign-01`, online or offline, **When** a machine enrolls under that name, **Then** it is refused with 409, the node is unchanged, and no secret is returned.
3. **Given** disconnected agent `gpu-3` in `helix-gpu-staging`, and that pool permits moves to `helix-gpu`, **When** the machine enrolls with a `helix-gpu` token, **Then** the agent moves and both pools' Activity show it.
4. **Given** the same agent but no such permission, **When** a machine enrolls as `gpu-3` in `helix-gpu`, **Then** it is refused with 409 and the staging agent is unchanged.
5. **Given** `build-17` is currently connected, **When** another machine enrolls under that name, **Then** it is refused with 409 and the running agent and its builds are undisturbed.
6. **Given** a pool at its ceiling, **When** one of its own disconnected agents re-enrolls, **Then** it succeeds, because the count does not grow.

---

### User Story 6 - An inventory service approves machines (Priority: P2)

A maintainer points the pool at an asset-inventory service. Jenkins asks it before admitting each machine; it can refuse with a reason or add labels such as a rack location.

**Why this priority**: Required by regulated customers; other pools work without it.

**Independent Test**: Configure a stub service on a permitted host and enroll machines while it allows, refuses, times out, redirects and returns invalid answers.

**Acceptance Scenarios**:

1. **Given** a hook that refuses a host with a reason, **When** it enrolls, **Then** it gets 403 with that reason and no agent is created.
2. **Given** a hook returning `rack-b4` and a pool permitting `rack-*`, **When** a host enrolls, **Then** the agent has `rack-b4`.
3. **Given** a hook that does not answer in 10 seconds, **When** a host enrolls, **Then** it gets 503 if the pool is set to refuse (the default), or is enrolled if set to allow.
4. **Given** a maintainer, **When** they set a hook URL on a host the administrator has not permitted, or a permitted host redirects to one that is not, **Then** Jenkins sends no request there and reports why.
5. **Given** a maintainer on a pool with a permitted hook, **When** they press **Test hook**, **Then** they see the status, headers and start of the body, and no agent is created.

---

### User Story 7 - A nightly scale-out of 300 machines (Priority: P2)

Three hundred VMs start together and enroll in one pool. All join promptly, and a slow hook answer for one does not delay others.

**Why this priority**: A stated need of the largest partner; smaller fleets get value before it is proven.

**Independent Test**: Load test with 300 simultaneous enrollments, with and without some slow hook answers, while also loading ordinary Jenkins pages.

**Acceptance Scenarios**:

1. **Given** a pool with ceiling 300, **When** 300 machines enroll at once, **Then** all are enrolled within 60 seconds.
2. **Given** a pool with ceiling 300, **When** 350 machines enroll at once, **Then** exactly 300 are enrolled and 50 are refused as pool full.
3. **Given** some hook answers take the full 10 seconds, **When** others answer promptly, **Then** the others are not held up and the Jenkins UI stays responsive.

---

### User Story 8 - Developers find the right labels (Priority: P3)

A developer opens **Agent Pools**, sees that `arcadia-linux` offers `linux docker node20` with 12 of 30 agents online, and writes a label expression accordingly.

**Why this priority**: Useful discovery, but jobs run without it.

**Independent Test**: As an Overall/Read user, find a pool from the dashboard and read its labels, counts and utilization.

**Acceptance Scenarios**:

1. **Given** Overall/Read, **When** a user opens a pool's Overview, **Then** they see labels, online/ceiling counts and executor utilization for the last 24 hours.
2. **Given** an agent whose last build belongs to a job the user cannot see, **When** they open the Agents tab, **Then** that build is not revealed.

---

### User Story 9 - Agents are cleaned up and every join is traceable (Priority: P3)

Machines that disappear are removed after the retention time. Maintainers and administrators can see which token let each machine in and who created it.

**Why this priority**: Matters for steady operation and audit once machines are joining.

**Independent Test**: Enroll agents with two tokens, stop some, mark one *Keep*, wait out retention, and inspect Agents and Activity.

**Acceptance Scenarios**:

1. **Given** retention of 10 minutes, **When** an agent has been disconnected that long, **Then** it is removed and Activity records it.
2. **Given** an agent marked *Keep*, **When** the time passes, **Then** it remains.
3. **Given** a suspect token, **When** a maintainer chooses *Remove agents enrolled with this token*, **Then** exactly the pool's agents whose latest enrollment used it are disconnected and removed.
4. **Given** the controller restarts, **When** agents have not yet reconnected, **Then** none is removed until the full retention time has passed since startup.

---

### User Story 10 - Automate pools from CLI and API (Priority: P3)

Teams list pools, create and revoke tokens and remove agents from scripts, and read pool state from Terraform or dashboards.

**Why this priority**: Everything is possible in the UI first.

**Independent Test**: Run each command, and read the API as administrator, maintainer, other user and anonymous; compare with the UI.

**Acceptance Scenarios**:

1. **Given** a maintainer, **When** they run `create-enrollment-token arcadia-linux --uses 10 --ttl 24h --note nightly`, **Then** the token is printed once and appears in the Tokens tab.
2. **Given** anyone, **When** they request `--ttl 0` or more than 7 days, **Then** the command fails, names the allowed values and creates no token.
3. **Given** a prefix matching two tokens, **When** `revoke-enrollment-token` runs, **Then** nothing is revoked and the ambiguity is reported.

### Edge Cases

- **Limits change mid-enrollment**: if the token is revoked or expires, or the pool is deleted, while the hook is being called, the enrollment is refused and leaves no agent behind.
- **Failed enrollment**: a refusal or error at any step gives back the use and pool slot it had claimed.
- **Two machines with the same hostname** (cloned images): they resolve to one agent. The first to connect holds it; later enrollments are refused while it is connected.
- **Crashed machine rebuilt quickly**: until Jenkins notices the old connection is gone the name is refused as in use; snippets retry with back-off.
- **Agent removed while its machine was off**: saved connection details no longer work, so the snippet enrolls again.
- **Names that normalise badly**: empty, `.`/`..`, trailing dot, overlong or names reserved for the built-in node are refused with 400, or fall through to the next name source if the field was blank. Names differing only by letter case are treated as the same name.
- **Hostile input**: labels containing spaces or operators, markup or line breaks in facts, oversized bodies, zero, negative or huge executor counts.
- **Ceiling lowered below current count**: existing agents stay; new ones are refused until the count falls.
- **Permitted labels narrowed**: labels no longer permitted leave the pool and its agents at once, not at next enrollment.
- **Pool agent copied or edited as a node**: a copy is not a pool agent, and pool membership cannot be changed through node configuration.
- **Controller down when rotation is due**: rotation happens at startup.
- **Controller root URL missing**: enrollment and Bootstrap report the misconfiguration rather than guess an address from the request.

## Requirements *(mandatory)*

### Functional Requirements

#### Pools

- **FR-001**: The system MUST provide a **Manage Jenkins → Agent Pools** page, reachable by anyone with Overall/Read and linked from the Nodes page and dashboard side panel, listing pools with labels and online/ceiling counts.
- **FR-002**: Administrators, and only administrators, MUST be able to create and delete pools and set these **administrator-controlled fields**: name (URL-safe, unique ignoring case, fixed after creation), agent ceiling, maintainers, permitted labels, permitted agent names, permitted hook destinations and permitted move targets.
- **FR-003**: Maintainers and administrators MUST be able to edit these **maintainer-controlled fields**: description, labels (within permitted labels), executors per agent (default 1), remote root directory (default `/home/jenkins/agent`, or `C:\jenkins\agent` on Windows), retention minutes (default 10), admission hook URL, hook secret, and hook-unreachable behavior (default refuse).
- **FR-004**: Maintainers MUST be recorded explicitly as users or groups, so that a user cannot gain maintainership by having the same name as a group or vice versa. Anonymous MUST NOT be accepted as a maintainer.
- **FR-005**: A pool page MUST offer the tabs Overview, Agents, Tokens, Bootstrap, Activity and Settings, showing each user only what FR-050 allows.
- **FR-006**: Overview MUST show the pool's labels, online and ceiling counts, and executor utilization for the last 24 hours.
- **FR-007**: Deleting a pool MUST, after a confirmation stating how many agents and running builds are affected, revoke all its tokens, then disconnect and remove all its agents. An enrollment in progress MUST NOT leave an agent behind.
- **FR-008**: Pool configuration changes MUST take effect without a restart.

#### Enrollment tokens

- **FR-009**: Maintainers MUST be able to create tokens with a note, an expiry of 1 hour, 24 hours (default) or 7 days, and a maximum number of enrollments from 1 to the pool ceiling (default 1).
- **FR-010**: Every token MUST expire no more than 7 days after creation, however it was created. No interface may create a non-expiring token. **(PRD deviation)**
- **FR-011**: Token values MUST be unguessable (at least 128 bits of randomness beyond any displayed prefix) and valid for one pool only.
- **FR-012**: A maintainer-created token's value MUST be shown once, at creation, and MUST NOT be recoverable afterwards, including from stored data. The default token, which must be redisplayed, MUST be stored encrypted.
- **FR-013**: The Tokens tab MUST show each token's note, first 6 characters, creator, creation and expiry time, uses and a *Revoke* action.
- **FR-014**: Each pool MUST have a default token, created with the pool, with 7-day expiry and no use limit other than the ceiling. It MUST be replaced automatically one day before expiry, the previous one staying valid until its own expiry.
- **FR-015**: Revoking a token MUST immediately stop enrollments with it, including any not yet completed, and leave enrolled agents connected. Revoking the current default token MUST immediately issue a replacement.
- **FR-016**: Each token MUST record the person who created it. Automatically rotated default tokens MUST be marked as such and retain the person who created the pool or last replaced the token manually.
- **FR-017**: Full token values MUST NOT appear in logs, Activity, error messages, URLs, hook requests or metrics.

#### Bootstrap

- **FR-018**: The Bootstrap tab MUST offer snippets, each with a *Copy* button, for cloud-init, a Kubernetes DaemonSet, a systemd unit and a Windows service (PowerShell), pre-filled with controller URL and pool name.
- **FR-019**: Snippets MUST contain the current default token only for maintainers of that pool and administrators. Everyone else MUST see a placeholder and a note to ask a maintainer. This applies equally to the API. **(PRD deviation)**
- **FR-020**: Snippets MUST enroll the machine, store the returned details readable only by the agent's service account, start the agent, reconnect with saved details after a reboot, and enroll again only if those details no longer work. They MUST retry temporary failures with increasing, randomized delays.
- **FR-021**: Snippets MUST NOT expose the token or agent secret on process command lines, MUST NOT disable certificate checks, and MUST treat enrollment response values as data, never as commands. The Kubernetes snippet MUST hold the token in a Secret.
- **FR-022**: The Bootstrap tab MUST warn when the controller's root URL is not HTTPS.

#### Enrollment

- **FR-023**: Machines MUST be able to enroll with `POST /agent-pools/<pool>/enroll`, an `Authorization: Bearer <token>` header and a JSON body with optional `name`, `hostname`, `os`, `arch`, `java`, `labels`, `executors` and `facts`. No Jenkins user, session or crumb is needed. The exemption from login and crumb checks MUST cover this one operation only.
- **FR-024**: On success the response MUST contain `name`, `secret`, `url`, `webSocket: true`, `workDir`, and `ignoredLabels` when labels were dropped. It MUST be marked as not cacheable.
- **FR-025**: Enrollment MUST be refused unless the token belongs to the pool, is not revoked or expired, and has uses left. These checks MUST precede any hook call or disclosure about the pool.
- **FR-026**: The token's maximum enrollments and the pool's ceiling MUST never be exceeded, however many requests arrive at once. A use and, for a new agent, a slot MUST be claimed before the hook is called, and released if enrollment fails.
- **FR-027**: Token and pool validity MUST be checked again after the hook answers and before the agent is created or changed.
- **FR-028**: Every successful enrollment, including a returning machine's, MUST count as one use. A returning machine already in the pool MUST NOT need a free slot.
- **FR-029**: The agent name MUST be the request's `name`, else `hostname`, else `<pool>-<8 random hex>`, with invalid characters replaced by `-`. All later checks MUST use the normalised name.
- **FR-030**: Because an agent's name also acts as a label, enrollment MUST be refused with 409 if the name equals a label carried by a node outside the pool, provided by a cloud, configured on another pool, or used in a job's configured label restriction where the pool is not permitted that label. If the administrator set permitted agent names, the name MUST match one.
- **FR-031**: If a node with the resolved name exists, enrollment MUST succeed only if that node is a pool agent, is not currently connected, and is either in this pool or in a pool whose permitted move targets include this pool. Otherwise it MUST be refused with 409, leave the node unchanged and return no secret. **(PRD deviation)**
- **FR-032**: When a returning machine is accepted, the system MUST keep the existing node and its history and refresh its labels, executors, membership and facts, without creating a duplicate.
- **FR-033**: A move MUST count against the new pool's ceiling, apply the new pool's settings and limits, and appear in both pools' Activity.
- **FR-034**: An agent's labels MUST be the pool's labels plus those reported by the machine, returned by the hook, and derived from `os` and `arch`, recomputed at every enrollment.
- **FR-035**: Every label from any of those sources MUST be a single valid label and match the pool's **permitted labels**, a list of names and `*` patterns set by administrators. Recognized standard operating system and architecture names are permitted in `os` and `arch` only. Labels an administrator puts on the pool become permitted. The default permits nothing further. **(PRD deviation)**
- **FR-036**: A machine- or hook-supplied label that is not permitted MUST be dropped, reported in the response and recorded in Activity, without failing the enrollment. A maintainer's attempt to configure one MUST be refused.
- **FR-037**: Narrowing the permitted labels MUST remove no-longer-permitted labels from the pool and its existing agents immediately.
- **FR-038**: Executors MUST be the request's `executors` if present, else the pool's value; both MUST be from 1 to 100.
- **FR-039**: Pool agents MUST only build jobs with label expressions matching them, and MUST be ordinary agents: visible under Nodes, usable by Freestyle and Pipeline, subject to existing agent permissions and to the existing agent-to-controller access rules.
- **FR-040**: Errors MUST be JSON `{ "error": "<code>", "message": "…" }` with: 400 malformed or out-of-range request; 401 unknown pool or unknown, expired, revoked or wrong-pool token, indistinguishably; 403 hook refused; 409 pool full, token used up or name unavailable, with distinct codes; 413 body over 64 KB; 503 hook unreachable when required, or temporarily overloaded.
- **FR-041**: The system MUST limit the number and length of labels and facts, and treat everything supplied by a machine or hook as untrusted text wherever it is stored or shown, so it cannot run script in a page or forge log entries.
- **FR-042**: Repeated requests with invalid tokens MUST NOT be able to crowd out a pool's Activity or grow stored data without limit.

#### Admission hook

- **FR-043**: If a pool has a hook, the system MUST send it the enrollment request body plus `pool` and `tokenNote`, with the optional secret in `X-Jenkins-Pool-Secret`, and expect `200` with `{ "allow", "reason", "labels" }` within 10 seconds in total. The instance's proxy settings MUST apply.
- **FR-044**: Only `allow: true` in a valid answer admits a machine. A timeout, connection failure, blocked destination, non-200 status or invalid answer counts as *unreachable* and follows the pool's setting. An explicit `allow: false` always refuses.
- **FR-045**: Hook requests, including tests, MUST only go to destinations (scheme, host and port) on the pool's **permitted hook destinations**, set by administrators and empty by default. Loopback, link-local and cloud metadata addresses MUST always be refused, judged on the address actually contacted when Jenkins connects directly. **(PRD deviation)**
- **FR-046**: Redirects MUST be followed up to 5 times, applying FR-045 to each step, keeping the request method and body. A redirect from HTTPS to HTTP MUST be refused, and the secret MUST NOT be sent to a different destination than the one configured.
- **FR-047**: Maintainers and administrators MUST have a **Test hook** action that sends a clearly marked sample enrollment and shows status, headers and at most the first 2 KB of the body as plain text. It creates no agent and uses no token.
- **FR-048**: The hook secret MUST be stored encrypted and never displayed or returned after being set. The amount of hook response read MUST be bounded.

#### Permissions

- **FR-049**: All pool actions MUST be checked on the server, identically for UI, CLI and API. State-changing actions other than enrollment MUST have the usual protection against cross-site requests.
- **FR-050**: Access MUST be as follows:

  | Information or action | Overall/Read | Pool maintainer | Administrator |
  |---|---|---|---|
  | Pool list, Overview, Agents, Bootstrap with placeholder | Yes | Yes | Yes |
  | Activity without source IPs and hook diagnostics | Yes | Yes | Yes |
  | Activity source IPs and hook diagnostics | No | Yes | Yes |
  | Tokens tab, current default token, hook configuration (never the secret) | No | Yes | Yes |
  | Create and revoke tokens, edit maintainer-controlled fields, test hook | No | Yes | Yes |
  | Disconnect, remove or *Keep* agents of the pool | No | Yes | Yes |
  | Create or delete pools, edit administrator-controlled fields | No | No | Yes |

- **FR-051**: Being a maintainer MUST NOT grant any permission outside that pool, including node configuration or reading agent secrets.
- **FR-052**: Pool membership MUST NOT be settable, alterable or copyable through ordinary node creation, configuration or copying.

#### Agents and retention

- **FR-053**: The Agents tab MUST list each agent's name, status, labels, executors, enrollment time, token note, image fact and last build, the last only if the viewer may see that job.
- **FR-054**: Maintainers MUST be able to disconnect or remove any agent of their pool, mark it *Keep*, and remove all agents whose latest enrollment used a given token.
- **FR-055**: An agent not marked *Keep* MUST be removed once continuously disconnected for the retention time, counted from the latest of disconnection, enrollment and controller startup. An agent that is connected but marked temporarily offline MUST NOT be removed.

#### CLI and API

- **FR-056**: The CLI MUST provide `list-agent-pools`; `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`; `revoke-enrollment-token <pool> <token-prefix>`, which acts only on a unique match; and `remove-pool-agent <pool> <agent>`, which acts only on agents of that pool.
- **FR-057**: Pool data MUST be readable at `/manage/agent-pools/<pool>/api/json` and `/api/xml`, with Agents, Tokens, Bootstrap and Activity at `?depth=1`. Each part MUST follow FR-050 for the requesting user; the API never returns more than the UI would. **(PRD deviation)**

#### Activity, metrics and operation

- **FR-058**: Each pool MUST keep its latest 5,000 Activity entries: enrollments (agent, token note, token creator, source IP, facts), refusals with reason, hook calls (status, latency, and for failed or invalid answers the first 2 KB of body), token creation, rotation and revocation, settings changes with the person responsible, agent removals and moves.
- **FR-059**: Source IP MUST be determined as elsewhere in Jenkins, not taken from headers an arbitrary client can set.
- **FR-060**: The system MUST expose enrollments per minute, refusals by reason, hook latency, agents per pool, and time from enrollment to first build.
- **FR-061**: The feature MUST be on by default with no pools. Setting `jenkins.agentpools.enabled=false` MUST remove its pages, links, CLI commands, API and enrollment endpoint; existing pool agents remain as nodes and are not removed automatically.
- **FR-062**: Documentation MUST cover maintainer and administrator use, permitted labels and why they matter, hook setup, and migration from Swarm (`-labels`→`labels`, `-name`→`name`, `-executors`→`executors`).

#### Performance

- **FR-063**: On a reference controller (8 vCPU), 300 simultaneous enrollments in one pool MUST complete within 60 seconds, and without a hook 95% of enrollments MUST complete within 500 ms under normal load.
- **FR-064**: No enrollment may wait on another's hook call, and waiting hook calls MUST NOT use up the capacity that serves other Jenkins requests.
- **FR-065**: Enrollment MUST work behind reverse proxies and TLS termination, always using the configured root URL.

### Key Entities

- **Agent pool**: A named set of agents with administrator-controlled limits and maintainer-controlled settings. Owns its tokens, membership and Activity.
- **Enrollment token**: A short-lived credential for one pool; has note, displayed prefix, creator, creation and expiry times, maximum and actual uses, revoked state and whether it is the default.
- **Pool agent**: An ordinary Jenkins agent with a membership.
- **Pool membership**: Links an agent to one pool; holds the token used, enrollment time, latest facts and *Keep* flag.
- **Admission hook**: A pool's optional external approver: URL, secret, unreachable behavior.
- **Activity entry**: A timestamped record of a pool event, with some fields restricted by viewer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A machine started from an unmodified Bootstrap snippet is online and can take builds within 60 seconds of boot, with no administrator action.
- **SC-002**: 300 machines starting together are all enrolled within 60 seconds, and slow approval of some does not delay the rest.
- **SC-003**: Under any concurrent load, no pool exceeds its ceiling through enrollment and no token exceeds its maximum uses.
- **SC-004**: A maintainer without Administer can complete every day-to-day pool task, with zero requests to an administrator while staying within the pool's limits.
- **SC-005**: In security testing, no token holder or maintainer can obtain a build restricted to a label not permitted for the pool, take over an agent outside it, or make Jenkins contact a destination that is not permitted.
- **SC-006**: No user with only Overall/Read can obtain a usable token or secret through any page, command or API.
- **SC-007**: 100% of enrollments retained in Activity identify the token used and the person responsible for it, and no token is usable more than 7 days after creation.
- **SC-008**: An image update that adds a capability within the permitted labels reaches jobs with no Jenkins change.
- **SC-009**: Rebuilding a machine under the same hostname yields zero duplicate agents.
- **SC-010**: Median time-to-agent for design partners is under 2 minutes by May 2027 (from 2.5 days at Arcadia Games).
- **SC-011**: `agents/provisioning` support tickets fall 50% within six months of the LTS release.
- **SC-012**: 30% of Swarm users migrate within a year.

## Assumptions

### Decisions that change the PRD

Nobody was available to confirm these. Each should be reviewed by the product manager and engineering lead.

| Topic | PRD | Decision and reason |
|---|---|---|
| Labels (FR-035) | Any label a machine or hook reports, or a maintainer sets, is applied | Labels decide which jobs, with their credentials, run on a machine. Unrestricted, any token holder could report `release-signing` and receive release builds. Administrators set permitted labels once per pool; patterns such as `cuda*` keep image updates hands-free. |
| Existing names (FR-031) | Any existing node of that name is treated as the machine returning, and its secret returned | Any token could then take over any agent, including `mac-sign-01`. Limited to disconnected agents of the same pool. |
| Moves (FR-031) | Any other pool's token moves an agent | Lets one team take another's agents. The source pool must list the target; Helix sets this once. |
| Names as labels (FR-030) | Not addressed | Jenkins treats every node name as a label, so a chosen name would bypass the label limits. |
| Bootstrap token (FR-019, FR-057) | Bootstrap tab and API, including the token, visible to Overall/Read, while the Tokens tab is maintainers only | These conflict. The token is a credential, so only maintainers and administrators see it. |
| `--ttl 0` (FR-010) | Creates a non-expiring token | Contradicts goal G4 (at most 7 days). Goal wins; rarely rebuilt templates can fetch the current default token through the API. |
| Hook destinations (FR-045, FR-046) | Maintainers set any URL; redirects followed; response shown | Would let non-administrators read internal services through Jenkins. Administrators permit destinations; maintainers choose URLs within them. |
| Hook diagnostics and source IPs (FR-050) | All Activity visible to Overall/Read | May contain internal service output and addresses; limited to maintainers and administrators. |
| Concurrency (FR-026) | Use count checked first, incremented last, no pool-wide lock | Would let simultaneous requests exceed limits. Uses and slots are claimed up front; nothing is held locked during a hook call, so the throughput goal stands. |

### Accepted risk

- The PRD keeps the existing inbound connection secret, which in Jenkins depends only on the agent's name. A machine that once enrolled under a name therefore keeps a working secret for any later inbound agent of that name, even after removal or a move. Revoking a token or removing an agent does not cancel it. This matches manually created agents today and changing it is outside the PRD's scope, but self-enrollment makes name reuse more common, so it MUST be documented and should be reviewed before release.

### Other assumptions

- Machines within one pool trust each other: a token holder may claim the name of a disconnected agent of the same pool.
- Tokens stay valid if their creator stops being a maintainer; remaining maintainers can revoke them, and all expire within 7 days.
- PRD open questions, for v1: no cost estimates, no maintenance mode, no Ansible snippet, no label autocompletion.
- Existing controls (Overall/Read, user and group identities, secret encryption, proxy configuration, agent permissions) are reused.
- Core has no metrics library, and the PRD allows no new plugin dependency. FR-060 is met by exposing values from core that monitoring plugins can consume; planning picks the mechanism.
- Hosts have a supported Java version, outbound access to the controller, and a way to obtain `agent.jar` from it.

### Scope and dependencies

- **Out of scope**: replacing cloud plugins, changing the remoting protocol or agent-to-controller rules, folder-scoped pools, autoscaling decisions, cloud identity documents, per-pool build quotas.
- **Dependency**: `agent.jar -enroll` in Remoting 3300 is optional; snippets use `curl` or its Windows equivalent until then.
- **Design input for planning**: PRD section 7.1 proposes reusing ordinary permanent agents with the inbound WebSocket connection, a node property for membership, a dedicated retention strategy, and per-pool storage under `$JENKINS_HOME/agent-pools/<pool>/` (`config.xml`, `tokens.xml`, `activity.log`). Where that design and this specification differ, this specification governs.
- **Dates**: enrollment and Bootstrap complete 11 Jan 2027; code freeze 2 Feb 2027; first weekly 9 Feb 2027; LTS baseline May 2027.
