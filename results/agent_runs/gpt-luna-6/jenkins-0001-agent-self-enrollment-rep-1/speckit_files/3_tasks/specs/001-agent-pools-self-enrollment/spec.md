# Feature Specification: Agent Pools and Self-Enrollment

**Feature Branch**: `(not set; working tree is detached)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Create the Agent Pools & Self-Enrollment feature described in the approved v1.2 PRD for Jenkins.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and manage a team pool (Priority: P1)

A Jenkins administrator creates an instance-wide agent pool, sets its capacity, and assigns the team members who will maintain it. A maintainer can then configure the pool’s labels, agent defaults, retention, and optional admission checks without needing administrator rights.

**Why this priority**: A pool with clear ownership is the foundation for team-managed agents and avoids routine requests for administrator-created nodes.

**Independent Test**: An administrator creates a pool and assigns a maintainer. That maintainer can update pool settings and create or revoke enrollment credentials, while an unrelated read-only user can see pool capacity and offered labels but cannot change settings or view token values.

**Acceptance Scenarios**:

1. **Given** a Jenkins administrator, **When** they create a pool with a URL-safe name, description, agent ceiling, and maintainers, **Then** the pool appears in the Agent Pools list and the named maintainers can manage it.
2. **Given** a pool maintainer, **When** they update pool labels, default executors, remote work directory, offline retention, or the admission check, **Then** the updated settings take effect without restarting Jenkins.
3. **Given** a user with read access, **When** they open the pool overview, **Then** they can see its offered labels, online and ceiling counts, and recent executor utilization, but cannot manage the pool or see token values.
4. **Given** a pool with agents and credentials, **When** an administrator deletes it, **Then** its agents are disconnected and removed, and its credentials can no longer enroll machines.

---

### User Story 2 - Enroll a machine and connect it as an agent (Priority: P1)

A maintainer creates an enrollment token and puts it into a machine’s startup configuration. The machine submits its identity, capabilities, and optional facts, receives the details needed to connect, and becomes a normal Jenkins agent that can run matching Freestyle and Pipeline jobs.

**Why this priority**: Self-service enrollment directly removes manual node setup from machine provisioning and makes the feature useful to teams.

**Independent Test**: With a configured pool and valid enrollment token, a machine enrolls without a Jenkins user session, appears as an agent, and accepts a job restricted to one of its labels. Invalid, expired, revoked, exhausted, and over-capacity attempts are rejected with a clear reason.

**Acceptance Scenarios**:

1. **Given** a pool with capacity and a valid token, **When** a machine enrolls with its hostname, operating system, architecture, capabilities, and facts, **Then** Jenkins creates an agent, returns its connection details, and the machine can connect using Jenkins’ supported agent connection method.
2. **Given** a pool agent, **When** a job has a label expression matching the agent, **Then** the agent can run that job; **when** a job has no label expression, **Then** that pool agent does not take the job.
3. **Given** a token that is unknown, expired, revoked, or already used to its limit, **When** a machine attempts enrollment, **Then** Jenkins rejects it and records the refusal.
4. **Given** a pool at its agent ceiling, **When** another machine attempts enrollment, **Then** Jenkins rejects the enrollment without exceeding the ceiling.
5. **Given** a request with no requested name or hostname, **When** enrollment succeeds, **Then** Jenkins assigns a unique name; invalid name characters are replaced with hyphens.
6. **Given** multiple machines enroll at the same time, **When** their requests compete for the remaining token uses or pool capacity, **Then** neither limit is exceeded and otherwise eligible requests proceed without being held behind a slow unrelated enrollment.

---

### User Story 3 - Reuse machines and route work by reported capabilities (Priority: P2)

A rebuilt machine can return under its existing name and retain its Jenkins history. Maintainers can also move a machine between pools by changing its enrollment token, while machine-reported capabilities and approved admission-check labels keep job routing current as images change.

**Why this priority**: Stable machine identity preserves useful agent history, and automatic capability labels avoid ongoing manual label maintenance.

**Independent Test**: Enroll a machine, rebuild it with the same name and updated facts or labels, and verify that the existing agent is refreshed rather than duplicated. Then enroll it using a different pool’s token and verify the move is visible to both pools.

**Acceptance Scenarios**:

1. **Given** an agent already enrolled in a pool, **When** the same named machine enrolls again, **Then** Jenkins retains its history and workspace identity while refreshing its labels, executor count, facts, and pool membership.
2. **Given** an existing manually managed node with the requested name, **When** a machine attempts to enroll under that name, **Then** Jenkins does not take over or alter that node and reports a name conflict.
3. **Given** an enrolled machine, **When** it reports new labels or uses a token for another pool, **Then** its labels and membership are updated and both pools record the move.
4. **Given** a successful enrollment, **When** Jenkins constructs the agent’s labels, **Then** they include pool labels, machine-reported labels, operating system, architecture, and any labels supplied by an approving admission check.
5. **Given** a machine reports fewer or changed capabilities on a later enrollment, **When** its labels are refreshed, **Then** labels no longer reported or supplied by the pool are removed.

---

### User Story 4 - Bootstrap fleets and govern enrollment (Priority: P2)

A maintainer can copy a ready-to-use startup example for common machine environments. The maintainer can also require an external inventory or approval service to approve each enrollment and can inspect activity to understand successful enrollments, refusals, and credential changes.

**Why this priority**: Ready-to-use examples reduce setup time, while optional admission checks and an audit trail support large or controlled fleets.

**Independent Test**: Copy each provided startup example and verify that it uses the pool’s current default token. Configure an admission service to allow, refuse, and time out; verify enrollment outcomes and activity records for each case.

**Acceptance Scenarios**:

1. **Given** a pool, **When** its maintainer opens Bootstrap, **Then** they can copy cloud-init, Kubernetes DaemonSet, systemd, and Windows service examples pre-filled with the controller address, pool name, and current default token.
2. **Given** the default token is nearing expiry, **When** automatic rotation occurs, **Then** Bootstrap uses the new token and the prior default remains usable until its own expiry.
3. **Given** a configured admission service, **When** it approves an enrollment, **Then** enrollment may continue and its returned labels are applied; **when** it refuses, **Then** enrollment is rejected with the supplied reason.
4. **Given** an admission service cannot be reached or its response cannot be understood, **When** a machine enrolls, **Then** Jenkins follows the pool’s configured failure choice and records the result.
5. **Given** an admission service URL, **When** a maintainer uses Test Hook, **Then** they can inspect the returned status, headers, and body without enrolling a real machine.
6. **Given** pool activity, **When** an authorized user opens the Activity tab, **Then** recent enrollments, refusals, admission-check results, token creation and revocation, agent removals, and pool moves are available with relevant actor, machine, and timing details.

---

### User Story 5 - Observe, retain, and administer pool agents (Priority: P3)

A maintainer can review the pool’s agents, see their status and workload, disconnect or remove agents, and rely on the pool’s offline retention setting to clean up machines that do not return.

**Why this priority**: Fleet visibility and cleanup keep pools understandable and prevent stale offline agents from accumulating after the enrollment path is working.

**Independent Test**: Enroll multiple agents, inspect their statuses and reported details, remove one, and verify that an offline agent is removed after the configured retention period unless it is marked to keep.

**Acceptance Scenarios**:

1. **Given** a pool with agents, **When** a maintainer opens Agents, **Then** each entry shows its name, status, labels, executors, enrollment time, token note, image fact when supplied, and most recent build.
2. **Given** a pool agent, **When** a maintainer disconnects or removes it, **Then** the requested action is applied and recorded in pool activity.
3. **Given** an agent that remains offline longer than the pool retention period, **When** it is not marked Keep, **Then** Jenkins removes it; an agent marked Keep remains.
4. **Given** a pool maintainer, **When** they request removal of agents enrolled with a revoked token, **Then** only those agents are removed.

---

### User Story 6 - Manage pools through automation and command-line tools (Priority: P3)

Administrators and maintainers can use supported command-line operations and read-only pool data to incorporate pool management and reporting into their existing workflows.

**Why this priority**: Automation supports larger Jenkins installations and reduces the need to perform routine pool operations only through the web interface.

**Independent Test**: Use the supported commands to list pools, create and revoke a token, and remove a pool agent; use the pool data interface to retrieve the same visible pool information available to the caller in the UI.

**Acceptance Scenarios**:

1. **Given** an authorized user, **When** they list pools, create a token with a note, use limit, and supported lifetime, revoke a token by prefix, or remove a pool agent using the command line, **Then** the matching action is completed and permission checks match the web interface.
2. **Given** a user with read access, **When** they request pool data in either supported structured representation, **Then** they receive pool information they are authorized to see, including expanded agent, token metadata, Bootstrap, and activity data when requesting greater detail.
3. **Given** a maintainer creating a token, **When** token creation succeeds, **Then** its full value is displayed only once; later views show a short prefix, note, creator, dates, use count, and revoke action.

### Edge Cases

- Concurrent enrollment requests must not exceed a token’s use limit or the pool ceiling, even when capacity is nearly exhausted.
- A slow admission check must not prevent unrelated enrollment requests from progressing. The check times out after 10 seconds; if it is unreachable, the pool’s configured failure choice determines whether enrollment is refused.
- A repeated enrollment for an existing pool agent updates that agent; a name collision with a manually managed node is refused without changing the existing node.
- A requested name with characters Jenkins does not allow is normalized. If normalization produces a name already in use, enrollment is refused rather than overwriting that node.
- An enrollment token belonging to another pool cannot be used for the requested pool.
- A revoked token prevents new enrollments immediately but does not disconnect agents that already enrolled with it.
- Deleting a pool removes its agents and invalidates all its tokens; machines using those tokens cannot rejoin.
- A hook refusal, malformed response, redirect, or timeout produces a clear result and an activity record; hook responses larger than the recorded preview are truncated in the activity view.
- A pool agent that is offline is retained for the configured period unless marked Keep; removal occurs after the period elapses.
- If the feature is disabled for an instance, Agent Pools is hidden and machines cannot enroll through the feature.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Jenkins MUST provide an Agent Pools area linked from the management interface, Nodes, and the dashboard. The instance-wide pool list and pool overview MUST be readable by users with Overall/Read.
- **FR-002**: Administrators MUST be able to create, edit, and delete pools; set URL-safe names, descriptions, labels, executor defaults, remote work directories, agent ceilings, offline retention, optional admission checks and their optional shared secret, and pool maintainers. The defaults MUST be one executor per agent, `/home/jenkins/agent` for Linux work directories, `C:\jenkins\agent` for Windows work directories, and 10 minutes of offline retention. When configured, Jenkins MUST send the shared secret to the admission service without displaying it to read-only users.
- **FR-003**: Only administrators MUST be able to create or delete pools, set agent ceilings, or change pool maintainers. Pool maintainers and administrators MUST be able to manage their pool’s other settings, tokens, and agents without requiring Overall/Administer for those pool tasks.
- **FR-004**: Pool pages MUST provide Overview, Agents, Tokens, Bootstrap, Activity, and Settings views. The Overview MUST show pool labels, online count against the ceiling, and executor utilization over the last 24 hours.
- **FR-005**: Pool agents MUST only accept jobs with label expressions that match those agents; they MUST NOT accept jobs lacking a label expression.
- **FR-006**: Maintainers MUST be able to create enrollment tokens with a note, an expiry choice of one hour, 24 hours, or seven days, and a maximum number of enrollments up to the pool ceiling.
- **FR-007**: A newly created token’s full value MUST be shown only once. Subsequent token views MUST show its note, first six characters, creator, creation and expiry times, use count, and a revoke action.
- **FR-008**: Each pool MUST receive a default token for Bootstrap when it is created. The default token MUST have a seven-day lifetime and a use limit bounded by the pool ceiling. Jenkins MUST rotate it one day before expiry while allowing the old token to remain valid until its own expiry.
- **FR-009**: Revoking a token MUST immediately prevent new enrollments using it without disconnecting agents already enrolled with it. Maintainers MUST be able to remove the agents enrolled with a selected token.
- **FR-010**: Bootstrap MUST offer copyable examples for cloud-init, a Kubernetes DaemonSet, systemd, and a Windows service, pre-filled with the configured controller address, pool, and current default token. The examples MUST enroll the machine and start it as an agent using the returned connection details.
- **FR-011**: A machine MUST be able to submit an enrollment request using a pool token without a Jenkins user account, browser session, or user-authenticating page interaction. The request MUST support an optional agent name, hostname, operating system, architecture, Java version, reported labels, executor count, and arbitrary machine facts.
- **FR-012**: Jenkins MUST validate that an enrollment token belongs to the requested pool, is not expired or revoked, and has remaining uses; it MUST also enforce the pool’s agent ceiling and any configured admission check before accepting an enrollment.
- **FR-013**: Jenkins MUST resolve an agent name from the requested name, then hostname, then a unique pool-prefixed random name, in that order. Invalid characters MUST be replaced with hyphens.
- **FR-014**: When a machine enrolls again under the name of an existing pool agent, Jenkins MUST retain that agent’s identity and history while refreshing its labels, executors, facts, and pool membership. Jenkins MUST NOT take over a same-named manually managed node.
- **FR-015**: When an existing pool agent enrolls using a token from a different pool, Jenkins MUST move it to the new pool and record the move in both pools’ activity.
- **FR-016**: An enrolled agent’s labels MUST combine pool labels, machine-reported labels, operating system, architecture, and labels returned by an approving admission check. Jenkins MUST refresh this set on each enrollment.
- **FR-017**: The machine’s requested executor count MUST be used when provided; otherwise Jenkins MUST use the pool’s configured executor default.
- **FR-018**: Enrollment failures MUST return a machine-readable error and a clear message. Unknown, expired, and revoked tokens MUST be distinguished as authentication failures; a refused admission check MUST be reported as a refusal; full pools and exhausted tokens MUST be reported as conflicts; and an unreachable required admission check MUST be reported as unavailable.
- **FR-019**: The Agents view MUST list each pool agent’s name, status, labels, executor count, enrollment time, token note, image fact when supplied, and most recent build. Maintainers MUST be able to disconnect and remove their pool’s agents, subject to applicable Jenkins computer permissions.
- **FR-020**: Jenkins MUST remove an agent after it has been offline for the pool’s configured retention period, which defaults to 10 minutes, unless a maintainer has marked that agent Keep. Maintainers MUST be able to mark and unmark an agent to keep.
- **FR-021**: Command-line operations MUST support listing pools, creating enrollment tokens with use and lifetime options, revoking tokens by prefix, and removing pool agents. An explicitly requested zero lifetime MUST create a non-expiring token through the command line only.
- **FR-022**: Pool data MUST be available in supported JSON and XML representations, with an expanded response able to include agent, token metadata, Bootstrap, and activity data. Authorization MUST be consistent with the corresponding pool page; token values MUST never be returned after their one-time display.
- **FR-023**: Each pool MUST retain up to the latest 5,000 activity entries, including enrollment successes and refusals, token creation and revocation, admission-check results, agent removals, and pool moves. Entries MUST include relevant agent, token note and creator, source address, reported facts, reason, and timing. Non-successful or unparseable admission-check responses MUST retain no more than the first 2 KB of response body.
- **FR-024**: Jenkins MUST expose pool metrics for enrollment and refusal rates, admission-check latency, agents per pool, and time from enrollment to first build.
- **FR-025**: Pool configuration changes MUST take effect without a Jenkins restart and the configured controller root address MUST be used in enrollment and Bootstrap instructions.
- **FR-026**: Administrators MUST be able to disable the feature for an instance. When disabled, the pool interface MUST be hidden and enrollment MUST be unavailable.
- **FR-027**: Pool agent pages, API behavior, and label matching MUST remain compatible with ordinary Jenkins agent and job behavior. Existing computer permissions MUST continue to apply to pool agents.

### Key Entities *(include if feature involves data)*

- **Agent pool**: An instance-wide group of self-enrolling agents with a name, labels, limits, defaults, retention policy, optional admission check, maintainers, and associated activity.
- **Enrollment token**: A revocable pool credential with a creator, note, creation and expiry times, use limit, use count, and status. Its full value is disclosed only at creation.
- **Pool agent**: An ordinary Jenkins agent associated with a pool and enrollment token, with a stable name, connection status, labels, executor count, enrollment time, reported facts, and build history.
- **Machine report**: The machine-provided identity, operating environment, capabilities, executor preference, and facts used to create or refresh a pool agent.
- **Admission check**: An optional external decision for an enrollment, with allow or refuse result, reason, additional labels, response details, and latency.
- **Pool activity entry**: A time-stamped record of enrollment outcomes and pool administration actions, attributable to a machine, token, user, or admission check as applicable.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A correctly configured machine with a valid enrollment token can become available to run a matching job within 60 seconds of boot without administrator action.
- **SC-002**: Under the reference controller conditions defined for release evaluation, 300 concurrent enrollment attempts for one pool complete within 60 seconds without exceeding token-use or pool-capacity limits.
- **SC-003**: At least 95% of successful enrollments without an admission check complete in under 500 milliseconds, measured from enrollment submission to the returned connection details.
- **SC-004**: Enrollment through a slow admission check does not prevent unrelated eligible machines from completing enrollment within the same 60-second fleet-start window.
- **SC-005**: By May 2027, participating design partners report a median time-to-agent below two minutes.
- **SC-006**: Within six months after the LTS release, Jenkins provisioning support tickets tagged for agent provisioning decrease by at least 50% against the prior comparable six-month period.
- **SC-007**: Within one year after release, at least 30% of surveyed Swarm users report migrating their self-enrollment use to Agent Pools.
- **SC-008**: A maintainer can find the cause of a failed enrollment from the pool’s activity record, including the token identity and admission-check outcome when applicable.

## Assumptions

- Pools are instance-wide in this release; folder-scoped ownership is out of scope.
- The pool uses Jenkins’ existing supported agent connection behavior; this feature does not change agent connectivity or launch machines on behalf of users.
- The default token and tokens created in the web interface expire within seven days. The PRD separately requests a command-line-only zero-lifetime option; this is treated as an explicit, opt-in exception to the general expiry policy for automation that accepts the associated credential risk.
- A machine may reuse or move only a node already recognized as a pool agent. A same-named manually managed node is left untouched and enrollment fails with a conflict.
- Pool pages and data interfaces follow the same authorization rules. Token values are never included in later page or API responses, even when token metadata is available to a maintainer.
- A configured admission check defaults to refusing enrollment when unreachable; maintainers may explicitly select allow-on-unreachable. The check has a 10-second timeout and may follow redirects.
- The feature is enabled by default and may be disabled by an administrator for the whole instance.
- V1 does not include cost estimates, pool maintenance mode, an Ansible Bootstrap example, or label autocomplete in job configuration.
- Existing Jenkins computer permissions continue to apply to pool agents in addition to pool-maintainer permissions.
- Enrollment reports and source addresses may contain operationally sensitive information; access to activity follows pool visibility and authorization, and the activity history is limited to the latest 5,000 entries per pool.
