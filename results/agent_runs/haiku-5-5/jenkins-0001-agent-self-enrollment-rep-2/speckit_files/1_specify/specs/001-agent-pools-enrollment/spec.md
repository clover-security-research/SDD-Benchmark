# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: `001-agent-pools-enrollment` (directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Agent Pools & Self-Enrollment" — PRD v1.2 (Approved for build). Let teams own a pool of build agents and let machines join that pool on their own with an enrollment token, so a new VM, container or laptop is building jobs a minute after it boots, without a Jenkins administrator creating a node by hand.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Machines join a team pool on boot (Priority: P1)

A Jenkins administrator creates a pool and names its maintainers. A pool maintainer copies a ready-made bootstrap snippet into their machine image or launch template. Every machine that starts from that image enrolls itself, appears as an agent, and starts taking jobs whose label expression matches the pool's labels, without any administrator action.

**Why this priority**: This is the core value of the feature (G1, G2, G3). Without it nothing else is useful. It replaces the manual "New node, copy secret, paste into service definition" flow and the Swarm and admin-token scripts that teams use today.

**Independent Test**: Create a pool with labels `linux docker`, copy its Linux bootstrap snippet, start one machine from it with no administrator involvement, and confirm that the machine shows as online under Nodes within 60 seconds and runs a job restricted to the label `docker`.

**Acceptance Scenarios**:

1. **Given** an administrator has created pool `arcadia-linux` with labels `linux docker node20` and a maintainer group is named on it, **When** a maintainer opens the Bootstrap tab and runs the cloud-init snippet on a new VM, **Then** the VM appears under Nodes as an online agent with those labels within 60 seconds of boot.
2. **Given** an enrolled agent in pool `arcadia-linux`, **When** a Pipeline job declares `agent { label 'docker' }`, **Then** the job runs on that agent, and a job with no label expression never runs on it.
3. **Given** a machine with a valid enrollment token, **When** it sends its enrollment request with a shell script or `curl` and no Jenkins user, session or crumb, **Then** it receives its agent name, connection secret, controller URL and working directory and connects as a normal inbound agent.
4. **Given** the pool has reached its agent ceiling, **When** a new machine enrolls, **Then** the enrollment is refused with a "pool full" error and the machine is not added.

---

### User Story 2 - Short-lived, revocable enrollment tokens (Priority: P1)

A pool maintainer creates enrollment tokens with a note, an expiry (1 hour, 24 hours or 7 days) and a maximum number of enrollments. A single-use token can be given to one machine, while a token for an autoscaling group can allow up to the pool ceiling. The maintainer can revoke any token at any time. Every enrollment can be traced to the token used and the person who created that token.

**Why this priority**: Tokens are the credential that replaces admin API tokens and Swarm user accounts in images (G4). Without expiry, revocation and traceability the feature introduces the security problem it is meant to remove, and the design partners (notably Brightline Insurance) will not adopt it without them.

**Independent Test**: Create a single-use token for a pool, enroll one machine with it, and confirm a second enrollment with the same token is refused. Create another token, revoke it, and confirm enrollment with it is refused immediately.

**Acceptance Scenarios**:

1. **Given** a token with a maximum of 1 enrollment that has not been used, **When** a machine enrolls with it, **Then** enrollment succeeds and the token shows 1 use; **When** a second machine enrolls with the same token, **Then** it is refused with a "token used up" error (409).
2. **Given** a valid token, **When** a maintainer revokes it, **Then** any later enrollment with it is refused with an "unknown, expired or revoked token" error (401), and agents already enrolled with it stay connected.
3. **Given** a token whose expiry time has passed, **When** a machine enrolls with it, **Then** it is refused with 401.
4. **Given** a token value is created, **When** the creation completes, **Then** the full value is shown exactly once; afterwards the Tokens tab shows only the note, the first 6 characters, creator, created and expiry times, uses and a Revoke action.
5. **Given** a maintainer chooses "Remove agents enrolled with this token" after revoking, **When** the action is confirmed, **Then** every agent enrolled with that token is disconnected and removed from the pool.
6. **Given** a token was created with no expiry (`--ttl 0`, CLI only), **When** a machine enrolls with it after many months, **Then** enrollment still succeeds until the token is revoked or reaches its maximum uses.

---

### User Story 3 - Team ownership without Administer (Priority: P1)

A team's build or platform lead, named as a maintainer of a pool, runs the pool on their own: creates and revokes tokens, edits labels, executors per agent, remote root, retention and admission hook, and removes agents. They do not hold the Administer permission and cannot change other pools, the agent ceiling or the maintainer list.

**Why this priority**: Team ownership is goal G2 and the reason the Arcadia Games central team receives about 60 "please add my agent" tickets a month. It is independently valuable, and its permission boundary is a security requirement.

**Independent Test**: Sign in as a maintainer of pool A who is not an administrator. Change pool A's labels, create a token and remove an agent of pool A, all successfully. Attempt to change pool A's agent ceiling and to edit pool B, and confirm both are refused.

**Acceptance Scenarios**:

1. **Given** a user who is a maintainer of pool A but not an administrator, **When** they edit pool A's labels, **Then** the change is saved and applies to the next enrollment of each agent.
2. **Given** the same user, **When** they try to change pool A's agent ceiling or its maintainer list, **Then** the change is refused and no setting changes.
3. **Given** the same user, **When** they open pool B, which they do not maintain, **Then** they can see its public overview but none of its management actions.
4. **Given** a user with Overall/Read only and no pool maintainership, **When** they open the Agent Pools page, **Then** they see pool names, labels, online and ceiling counts and utilization, but no tokens, bootstrap secrets or activity details.

---

### User Story 4 - Rebuilt machines come back as the same agent (Priority: P2)

When a VM is rebuilt from a fresh disk with the same hostname, or a machine re-enrolls after a reboot, it rejoins as the existing agent. The agent keeps its build history, workspace paths and statistics. Its labels, executors and pool membership are refreshed from the new enrollment, so a new image version that ships CUDA 12.4 makes jobs restricted to `cuda12` start landing on it without any change in Jenkins.

**Why this priority**: It removes the dead `build-17` / `build-17-2` duplicates that operators clean up by hand, and it makes image-baked capabilities flow into labels automatically (Helix Biotech's main ask). It builds on the P1 enrollment path.

**Independent Test**: Enroll a machine named `build-17`, run a build, re-enroll a machine with the same name reporting an added label `cuda12`, and confirm that the same agent (same build history) now carries `cuda12` and that no `build-17-2` exists.

**Acceptance Scenarios**:

1. **Given** an existing pool agent `build-17` with build history, **When** a machine with hostname `build-17` enrolls, **Then** the existing agent is updated, its history is unchanged and no second agent is created.
2. **Given** a machine reports `cuda12` in its labels on re-enrollment, **When** the enrollment completes, **Then** `cuda12` is on the agent and jobs restricted to `cuda12` can run on it.
3. **Given** a machine that previously reported `cuda12` no longer reports it, **When** it re-enrolls, **Then** `cuda12` is removed from the agent, and labels the pool itself defines are still present.
4. **Given** a node that already exists with the resolved name but was not created by a pool (for example the manually created `mac-sign-01`), **When** a machine enrolls with that name, **Then** the enrollment is refused with a conflict error (409) and the existing node is not changed.

---

### User Story 5 - Admission check before a machine joins (Priority: P2)

A pool maintainer points a pool at a team-run service (asset inventory, CMDB, an approval bot). Before a machine joins, Jenkins asks that service whether to allow it. The service can refuse with a reason, and can return extra labels such as a rack or location. The maintainer can test the service from the Settings tab and see exactly what it returned, without enrolling a real machine.

**Why this priority**: Brightline Insurance needs CMDB-checked joins for regulated work, and it is the way team-owned pools stay controlled. It is valuable but not needed for the first pool, so it follows the core path.

**Independent Test**: Configure a pool with a hook that refuses hosts not on an allow-list. Enroll one allowed host and one refused host; confirm the first joins with the hook's labels and the second is refused with the hook's reason. Use the Test hook button and confirm it shows the status code, headers and body.

**Acceptance Scenarios**:

1. **Given** a pool with an admission hook, **When** the hook answers allow with labels `["rack-b4"]`, **Then** the agent joins and carries `rack-b4` in addition to the pool labels and the machine's labels.
2. **Given** the hook answers allow false with a reason, **When** a machine enrolls, **Then** the enrollment is refused with a "hook refused" error (403) that includes the reason, and no agent is created.
3. **Given** the hook does not answer within 10 seconds, **When** the pool setting "If the hook is unreachable" is "refuse enrollment" (the default), **Then** the enrollment is refused with 503; **When** the setting is "allow enrollment", **Then** the enrollment proceeds without hook labels.
4. **Given** a maintainer uses Test hook, **When** the hook answers, **Then** the maintainer sees the status code, response headers and response body, and no agent or token use is recorded as a result.

---

### User Story 6 - Large scale-outs enroll without queueing (Priority: P2)

A nightly scale-out starts 300 Windows and Linux VMs at once against one pool. They all enroll within about a minute. A slow admission hook for one machine does not delay the others. The pool ceiling and each token's maximum uses are never exceeded, even when many requests arrive together.

**Why this priority**: Arcadia Games' 300-VM nightly scale-out is the stress case for G5. It must hold on the same design as P1, so it is treated as a P2 verification story.

**Independent Test**: Send 300 concurrent enrollment requests against one pool with a ceiling of 250 and a token limited to 300 uses, where one hook call is artificially slow. Confirm that all requests finish within 60 seconds, exactly 250 agents exist, the other 50 requests get "pool full" (409), and the slow hook does not delay the others.

**Acceptance Scenarios**:

1. **Given** 300 concurrent enrollment requests for a pool with capacity for 250 agents, **When** all requests complete, **Then** exactly 250 new agents exist and the remaining 50 are refused with 409.
2. **Given** one machine's admission hook takes 9 seconds, **When** 299 other machines enroll at the same time, **Then** those machines complete without waiting for that hook call.
3. **Given** a token that allows 5 enrollments, **When** 20 machines present it at the same moment, **Then** exactly 5 succeed and the others are refused with 409.

---

### User Story 7 - Developers see what a pool offers (Priority: P3)

A developer with Overall/Read opens Agent Pools, sees that `arcadia-linux` offers `linux docker node20` and has 12 of 30 agents online with recent utilization, and writes a matching label expression in their job. Automation such as Terraform or a dashboard reads the same information from a JSON or XML API.

**Why this priority**: This is discoverability and reporting. It adds value once pools exist, and the read-only pages are needed for the migration from Swarm and admin scripts to be understood.

**Independent Test**: As a user with Overall/Read only, open the Agent Pools page and a pool's Overview, and request the pool's JSON with depth 1; confirm labels, online and ceiling counts and 24-hour utilization are shown, and that tokens and bootstrap secrets are not.

**Acceptance Scenarios**:

1. **Given** pool `arcadia-linux` with 12 of 30 agents online, **When** a developer opens the pool's Overview, **Then** the labels, online/ceiling counts and executor utilization for the last 24 hours are shown.
2. **Given** a CLI user with permission, **When** they run `list-agent-pools`, **Then** all pools are listed with name, labels and counts.
3. **Given** a user with Overall/Read only, **When** they request the pool's API with `depth=1`, **Then** the response includes agents, labels and activity summaries it is allowed to show, and omits tokens and bootstrap secrets.

---

### User Story 8 - Pool clean-up: retention, removal and deletion (Priority: P3)

An agent that has been offline for longer than the pool's retention time (default 10 minutes) is removed automatically, unless a maintainer has marked it *Keep*. A maintainer can disconnect or remove any agent of their pool. An administrator who deletes a pool disconnects and removes all its agents and revokes all its tokens.

**Why this priority**: Clean-up keeps the Nodes page accurate for autoscaled fleets, but it is a housekeeping concern that can ship after the join path works.

**Independent Test**: Set a pool's retention to 2 minutes, stop one enrolled machine, and confirm it is removed about 2 minutes later. Mark another offline agent *Keep* and confirm it stays. Delete the pool and confirm its agents and tokens are gone.

**Acceptance Scenarios**:

1. **Given** an agent offline for longer than the pool retention time without *Keep*, **When** the retention period expires, **Then** the agent is removed from Nodes.
2. **Given** an offline agent marked *Keep*, **When** the retention period expires, **Then** it remains.
3. **Given** a pool with connected agents and active tokens, **When** an administrator deletes the pool, **Then** all its agents are disconnected and removed, all its tokens stop working, and its Activity is no longer shown.

---

### User Story 9 - Moving a machine between pools (Priority: P3)

Helix Biotech promotes hosts from `helix-gpu-staging` to `helix-gpu` by changing the token in the image. On the next enrollment with a token from the new pool, the machine moves. The move is recorded in both pools' Activity.

**Why this priority**: It is a real workflow but a narrow one; the machine can already be replaced by re-imaging.

**Independent Test**: Enroll a machine with a staging pool token, then enroll the same machine name with a production pool token, and confirm that it now belongs to the production pool and that both pools' Activity show the move.

**Acceptance Scenarios**:

1. **Given** a pool agent `gpu-03` in `helix-gpu-staging`, **When** `gpu-03` enrolls with a valid token for `helix-gpu`, **Then** `gpu-03` belongs to `helix-gpu`, takes that pool's labels, and no longer counts against the staging pool's ceiling.
2. **Given** the move, **When** either pool's Activity is viewed, **Then** a pool-move entry naming both pools appears.

---

### Edge Cases

- **Name collisions across pools**: Agent names are unique across the whole controller. A machine enrolling under a name held by a pool agent of another pool is treated as a move (User Story 9), which requires a valid token of the target pool; it never takes over a node that is not a pool agent (refused with 409).
- **Name normalisation collisions**: Hostnames such as `build_17` and `build-17` normalise to the same agent name, so the second is treated as a returning machine of the first. This is accepted and recorded as an Activity entry with the original requested name.
- **Concurrent use of a token with an unlimited count and a ceiling of N**: the ceiling is the binding limit; the N+1th enrollment is refused with 409 even if its token still has uses left.
- **Hook accepts but the pool filled up while it was being called**: the ceiling and token limits are checked again at the moment the agent is created; the enrollment is refused with 409 and the hook call is still recorded in Activity.
- **Ceiling reduced below the current number of agents**: existing agents stay connected; new enrollments are refused until the count drops below the ceiling.
- **Revoked token and a machine already in the middle of enrolling**: an enrollment that has passed the token check before revocation completes if its agent is created before the revocation is recorded; afterwards it is refused. Revocation takes effect for every request that starts after the revoke action completes.
- **Token prefix ambiguity**: revoking by a 6-character prefix that matches more than one token of the pool is refused with a message asking for a longer prefix; nothing is revoked.
- **Default token rotation**: the old default token keeps working until its own expiry; if a machine enrolls with the old default token after rotation, the enrollment succeeds and is recorded with the token note.
- **Machine reports a label reserved by the pool**: labels the pool marks as reserved cannot be added by a machine's own report (see Assumptions); the attempt is recorded in Activity and the rest of the enrollment proceeds.
- **Pool deleted during an enrollment**: enrollments that started before deletion are refused with 401 once the pool no longer exists; no agent is left behind.
- **Hook returns a non-JSON or unexpected response**: treated as unreachable for the purposes of the "If the hook is unreachable" setting, and the first 2 KB of the body is recorded in Activity.
- **Feature disabled by administrator**: when the feature is turned off for the controller, the pool pages and enrollment endpoint are not offered, and existing pool agents remain ordinary nodes that can still be managed under Nodes.
- **Machine clock skew or late boot**: a token expiry is checked when the enrollment request arrives, not when the image was built.

## Requirements *(mandatory)*

### Functional Requirements

**Pools**

- **FR-001**: Administrators MUST be able to create, edit and delete agent pools from a Manage Jenkins page titled Agent Pools. Each pool has a URL-safe name, a description, labels, executors per agent (default 1), a remote root directory (default `/home/jenkins/agent`, or `C:\jenkins\agent` for Windows machines), an agent ceiling, a retention time in minutes (default 10), an optional admission hook URL, an optional shared hook secret, a hook-unreachable setting and a maintainer list of users and groups.
- **FR-002**: Only administrators MUST be able to set a pool's agent ceiling and maintainer list, and to create or delete a pool.
- **FR-003**: Pool agents MUST be usable only by jobs whose label expression matches them; a pool agent MUST NOT run jobs that have no label expression.
- **FR-004**: Each pool MUST have a page with tabs Overview, Agents, Tokens, Bootstrap, Activity and Settings, reachable from the Nodes page and from the dashboard side panel labelled Agent Pools. Overview MUST show labels, the number of agents online against the ceiling, and executor utilization for the last 24 hours.
- **FR-005**: Deleting a pool MUST disconnect and remove all of its agents, revoke all of its tokens and stop its hook from being called.
- **FR-006**: Changes to a pool's settings MUST take effect without restarting the controller.

**Enrollment tokens**

- **FR-007**: Pool maintainers and administrators MUST be able to create enrollment tokens for a pool, each with a note, an expiry of 1 hour, 24 hours or 7 days (default 24 hours), and a maximum number of enrollments from 1 up to the pool's agent ceiling.
- **FR-008**: The CLI MUST also be able to create a token that never expires, for autoscaling groups whose images are rebuilt rarely. Such a token MUST still be revocable and MUST still respect its maximum enrollments.
- **FR-009**: A token value MUST be shown in full exactly once, at creation. Afterwards every view of the token MUST show only its note, its first 6 characters, creator, creation and expiry times, use count and status.
- **FR-010**: Revoking a token MUST stop every later enrollment with it. Revocation MUST NOT disconnect agents already enrolled with it.
- **FR-011**: Maintainers MUST be able to remove all agents enrolled with a given token in one action.
- **FR-012**: Each pool MUST have a default token, created with the pool, valid for 7 days, with no limit on uses other than the agent ceiling. The default token MUST be rotated automatically one day before it expires, and the previous default token MUST keep working until its own expiry.
- **FR-013**: Token values MUST be unguessable (at least 128 bits of randomness) and enrollment attempts with unknown tokens MUST be rate-limited per source so tokens cannot be found by guessing.

**Bootstrap**

- **FR-014**: The Bootstrap tab MUST show ready-to-paste snippets for cloud-init, a Kubernetes DaemonSet manifest, a systemd unit and a Windows service (PowerShell). Each snippet MUST be pre-filled with the controller URL, the pool name and the pool's current default token, and MUST have a Copy action.
- **FR-015**: Each snippet MUST call the enrollment interface and start the agent with the values it returns, and MUST work without a manual step between enrollment and start.

**Enrollment**

- **FR-016**: Machines MUST enroll by sending an HTTPS request to the pool's enrollment address with the enrollment token as a bearer credential and a JSON description of the machine: requested name, hostname, operating system, architecture, Java version, labels, executors and facts (free-form key/value details such as cloud, instance type and image). No Jenkins user, session or crumb MUST be required.
- **FR-017**: An enrollment MUST be refused, with no change made, unless all of the following hold, checked in this order: the token belongs to the pool, is not revoked, is not expired and has uses left; the pool has fewer agents than its ceiling; the admission hook, if configured, allows the machine.
- **FR-018**: The agent name MUST be the requested name if given, otherwise the hostname, otherwise the pool name followed by 8 random hexadecimal characters. Names MUST be converted to the controller's valid node-name form, replacing invalid characters with `-`.
- **FR-019**: If an agent with the resolved name already exists and is a pool agent, the enrollment MUST update that agent instead of creating a new one: build history, workspace locations and statistics MUST be kept, and its labels, executors and pool membership MUST be refreshed from the enrollment.
- **FR-020**: If an agent with the resolved name exists and is not a pool agent, the enrollment MUST be refused with a conflict error and the existing node MUST NOT be changed.
- **FR-021**: A machine enrolled with a token of a different pool MUST move to that pool on this enrollment, and the move MUST be recorded in both pools' Activity.
- **FR-022**: An enrolled agent's labels MUST be the union of the pool's labels, the labels the machine reports, and the labels returned by the admission hook, with the machine's operating system and architecture added (for example `linux` and `amd64`). Labels MUST be recalculated on every enrollment so that a changed image updates the agent's labels.
- **FR-023**: An enrolled agent's executors MUST be the executors requested by the machine if it gave a number, otherwise the pool's executors per agent.
- **FR-024**: A successful enrollment MUST return the agent name, a connection secret, the controller URL, a flag stating the agent connects over WebSocket, and the working directory. The machine then connects as an ordinary inbound agent using that secret. Each successful enrollment MUST issue a fresh secret for the agent.
- **FR-025**: Each successful enrollment MUST increase the token's use count by one, including enrollments of returning machines.
- **FR-026**: Enrollment errors MUST be returned as a JSON document with an error code and a human-readable message: 401 for an unknown, expired, revoked or wrong-pool token; 403 for a refusal by the admission hook (with its reason); 409 for a full pool, an exhausted token or a name conflict; 503 when the hook is unreachable and the pool requires refusal.
- **FR-027**: Enrolled agents MUST be ordinary agents: they MUST appear under Nodes, be listed in the existing API and CLI, run Freestyle and Pipeline builds, and have the existing agent permissions (configure, connect, disconnect, delete) apply to them.

**Concurrency and throughput**

- **FR-028**: Enrollment requests MUST be processed concurrently. The ceiling and each token's maximum uses MUST be checked and reserved atomically when the agent is created, so that they are never exceeded under concurrent requests. The admission hook call MUST NOT hold any lock that other enrollments wait for.

**Labels reported by machines**

- **FR-029**: A pool MUST allow maintainers to list reserved labels. A machine's self-reported labels MUST NOT add a reserved label to its agent; pool-defined labels and hook-returned labels are not restricted by this list. Attempts to add a reserved label MUST be recorded in Activity.

**Admission hook**

- **FR-030**: A pool with an admission hook MUST call the hook URL (http or https) with the enrollment description plus the pool name and the token note, sending the optional shared secret in a header if one is configured.
- **FR-031**: The hook MUST be expected to answer with a status 200 and a JSON document stating whether the machine is allowed, a reason, and optional labels. Any other answer MUST be treated as a refusal (when the hook answered) or as unreachable (when the call failed, timed out or returned unparseable output).
- **FR-032**: The hook call MUST time out after 10 seconds. Redirects MUST be followed.
- **FR-033**: The Settings tab MUST have a Test hook action that sends a sample enrollment to the hook and shows the status code, response headers and response body. A Test hook action MUST NOT create an agent or use a token.

**Retention, removal and the Agents tab**

- **FR-034**: The Agents tab MUST list each pool agent with its name, status, labels, executors, enrollment time, token note, image fact and last build. Maintainers and administrators MUST be able to disconnect or remove any agent of the pool.
- **FR-035**: A pool agent that has been offline for longer than the pool's retention time MUST be removed automatically, unless it is marked *Keep*. Maintainers and administrators MUST be able to mark and unmark *Keep*.

**Activity**

- **FR-036**: Each pool MUST keep an Activity log of its most recent 5,000 entries recording: enrollments (agent, token note, token creator, source address, reported facts); refusals with their reason; hook calls with status code and latency; token creation and revocation; agent removal; pool moves; reserved-label attempts.
- **FR-037**: For hook calls that returned a non-2xx status or an unparseable answer, the Activity entry MUST include the first 2 KB of the response body.

**CLI and API**

- **FR-038**: The command-line interface MUST provide `list-agent-pools`, `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d|0] [--note TEXT]` (printing the token value), `revoke-enrollment-token <pool> <token-prefix>` and `remove-pool-agent <pool> <agent>`. Each command MUST follow the same permissions as the matching UI action.
- **FR-039**: Everything shown on a pool's pages MUST be available from that pool's JSON and XML data, and the response MUST include the Agents, Tokens, Bootstrap and Activity data when depth 1 is requested, each limited to what the requester may see.

**Permissions**

- **FR-040**: The Agent Pools list and each pool's Overview, Agents and Activity tabs and its JSON data MUST be visible to users with Overall/Read.
- **FR-041**: Tokens, the Bootstrap snippets containing a token value, and hook response bodies in Activity MUST be visible only to the pool's maintainers and administrators. Other readers MUST see masked values.
- **FR-042**: Maintainers and administrators MUST be able to create and revoke tokens, edit labels, executors per agent, remote root, retention, reserved labels and the admission hook, and remove agents of their pool. Only administrators MUST be able to change the ceiling and maintainers and to create or delete pools.

**Controller-level switch and availability**

- **FR-043**: The controller MUST support a system setting that hides the feature entirely: when it is set to disable the feature, the pool pages and the enrollment interface MUST not be offered, and existing pool agents MUST remain ordinary nodes.
- **FR-044**: The feature MUST be available with no flag by default, and the Agent Pools page MUST show an empty state with a call to action for administrators until a pool is created.
- **FR-045**: The enrollment interface MUST work behind a reverse proxy or TLS-terminating ingress, using the controller's configured root address for the URL it returns.

### Non-Functional Requirements

- **NFR-001**: With 300 concurrent enrollment requests against one pool on a reference controller with 8 vCPUs and no admission hook, all requests MUST complete within 60 seconds.
- **NFR-002**: The 95th-percentile enrollment time without an admission hook MUST be under 500 milliseconds.
- **NFR-003**: A slow or failing admission hook for one machine MUST NOT increase the enrollment time of other machines that do not use that hook call.
- **NFR-004**: Enrollment secrets and token values MUST NOT appear in logs, Activity entries or the Test hook output other than as masked values or as the one-time display described in FR-009.

### Key Entities

- **Agent Pool**: A named, instance-level group of agents owned by a team. Attributes: name, description, labels, executors per agent, remote root, agent ceiling, retention time, optional admission hook and its settings, reserved labels, maintainers, default token, Keep marks on agents, Activity log.
- **Enrollment Token**: A credential that belongs to one pool. Attributes: note, value (shown once), first 6 characters, creator, creation time, expiry time, maximum enrollments, use count, status (active, revoked or expired).
- **Pool Agent**: An ordinary controller agent that is a member of a pool. Attributes: name, labels, executors, remote root, pool, token used for latest enrollment, enrollment time, reported facts, Keep mark, last build.
- **Enrollment Request**: The machine's description of itself (name, hostname, operating system, architecture, Java version, labels, executors, facts) and the token it presents.
- **Admission Hook**: An external service the pool consults before admitting a machine. Answers with allow or refuse, a reason and optional labels.
- **Activity Entry**: A timestamped record of an enrollment, refusal, hook call, token change, removal or pool move, tied to the pool.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A machine started from a pool's bootstrap snippet is online and able to run a matching job within 60 seconds of boot in at least 95% of trials, with no administrator action.
- **SC-002**: Median time from a team's request for a new agent to the agent being online falls below 2 minutes for the design-partner pools by May 2027 (down from a median of 2.5 days today).
- **SC-003**: In a test of 300 concurrent enrollments against one pool, all complete within 60 seconds and the pool never exceeds its ceiling or any token's maximum uses.
- **SC-004**: 95th-percentile enrollment time without an admission hook is under 500 milliseconds under normal load.
- **SC-005**: Among tokens tested after revocation, 100% of enrollments that start after the revoke action completes are refused.
- **SC-006**: A rebuilt machine with a previously used name rejoins as the same agent in 100% of trials, with its build history kept and no duplicate agent created.
- **SC-007**: A team's maintainer can complete every routine pool task (create a token, revoke a token, change labels, remove an agent) without holding administrator permissions, in 100% of permission tests.
- **SC-008**: Users without maintainer rights cannot see any token value or bootstrap secret in 100% of permission tests, across the UI, the CLI and the JSON/XML data.
- **SC-009**: Within a year, 30% of teams currently using the Swarm plugin have moved their machines to pools.
- **SC-010**: Support tickets tagged for agent provisioning fall by 50% six months after the feature reaches LTS.

## Assumptions

- **Scope of v1**: Pools are instance-level only. Folder-scoped pools, cloud-instance identity documents as an alternative to tokens, and pool-level build quotas are out of scope (PRD §13).
- **Cloud plugins are not replaced**: machines that Jenkins launches itself continue to use the existing cloud plugins (PRD non-goals).
- **No autoscaling decisions**: Jenkins accepts machines that show up and does not request more.
- **Transport unchanged**: enrolled agents connect with the existing inbound WebSocket method and the same connection secret mechanism as a manually created inbound agent; no change to the remoting protocol.
- **Remoting `-enroll` option is not required**: until the remoting project provides it, the Bootstrap snippets use a shell-based enrollment call followed by starting the agent with the returned values. The `-enroll` option is treated as a nice-to-have, not a dependency.
- **Enrollment interface is part of the feature contract**: the endpoint path, bearer-token header and JSON field names in FR-016 are stated because machines and the Swarm migration rely on them. Internal design choices are left for planning.
- **Open questions from the PRD are decided for v1**:
  - Cost estimates on the Overview tab: not shown in v1, even when a `cloud` fact is present (PRD Q1, leaning no, accepted).
  - Maintenance mode: not in v1; maintainers use token revocation to stop new enrollments (PRD Q2).
  - Ansible snippet: not in v1; the four snippets in FR-014 are the only ones (PRD Q3).
  - Label autocomplete in job configuration: not in v1 (PRD Q4).
- **Default token visibility conflicts with PRD §8**: the PRD lists the Bootstrap tab as visible to all readers, but its snippets contain a live bearer token. This spec decides that snippets with the token value are visible only to maintainers and administrators (FR-041); other readers see the snippet with the token masked.
- **Activity visibility narrowed**: the PRD lists the Activity tab as readable by Overall/Read. This spec keeps the tab visible but shows source addresses, token creators, and hook response bodies only to maintainers and administrators (FR-041), since hook bodies may contain asset or CMDB data.
- **Reserved labels added**: the PRD allows any machine to add any label through its request. Because a pool's token holder could otherwise self-assign scarce labels such as Northwind's `release-signing`, this spec adds a per-pool list of reserved labels that machines cannot self-report (FR-029). The default list is empty, so the PRD's default behaviour is unchanged until a maintainer sets one.
- **Ceiling and use limits enforced at commit**: the PRD's "no pool-wide lock" requirement is read as "no lock held during the hook call". Ceiling and token-use checks are re-validated atomically when the agent is created (FR-028), so a hook-approved machine can still be refused with 409 if the pool filled while the hook ran.
- **Ceiling counts all agents**: online and offline pool agents both count toward the ceiling until they are removed.
- **Each enrollment uses a token use**: a returning machine that re-enrolls with a single-use token is refused, so machines that reboot and must re-enroll need a token with enough uses, such as the default token or a token with a higher maximum. The Bootstrap snippets use the default token for this reason.
- **Fresh secret per enrollment**: each enrollment issues a new connection secret; the previous secret for that agent stops working. This protects against a copied secret after a rebuild, at the cost that two machines sharing one name would keep displacing each other.
- **Feature-disable switch**: the system setting in PRD §10 hides the pages and the enrollment interface. Existing pool agents are kept as ordinary nodes; no data is deleted by turning the feature off.
- **Hook destinations**: the hook URL can be any http or https address reachable from the controller under the instance's existing proxy settings. Restricting internal destinations is not part of v1; the Test hook output is limited to status, headers and a bounded body (FR-033, FR-037) to limit information exposure. This is recorded as a risk for the security review.
- **Time and timezone**: expiry and retention are measured in controller time; token expiry is checked at the moment of each enrollment.
- **Default values** from the PRD are kept: 24-hour token default, 7-day default token, 10-minute retention, 1 executor per agent, 10-second hook timeout, 5,000-entry Activity log.
- **Design-partner data** in the PRD (Northwind, Helix, Arcadia, Brightline) is context for prioritisation only; no partner-specific behaviour is hard-coded.
- **Branch**: this step did not create a git branch; the repository was on a detached HEAD and no `before_specify` hook is registered.
