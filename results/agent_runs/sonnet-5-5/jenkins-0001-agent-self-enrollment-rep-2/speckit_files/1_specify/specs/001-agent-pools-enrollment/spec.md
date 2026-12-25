# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: `001-agent-pools-enrollment` (no branch was created; the checkout is on a detached HEAD and no branch hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Agent Pools & Self-Enrollment (v1.2): let teams own a pool of build agents and let machines join that pool on their own with a short-lived enrollment token, so a new VM, container or bare-metal host is building jobs within a minute of boot without an administrator creating a node by hand."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A machine enrolls itself with a token and starts building (Priority: P1)

A machine (VM, container, bare-metal host) that has been given an enrollment token for a pool contacts the controller once at boot, presenting the token, its host name, operating system, architecture, optional labels, optional executor count and optional descriptive facts. The controller validates the token and the pool's limits, creates an ordinary agent in that pool, and returns what the machine needs to connect. The machine connects as a normal inbound agent and begins taking builds whose label expressions match it.

**Why this priority**: This is the core value of the feature: removing the administrator from agent creation. Nothing else is useful without it.

**Independent Test**: Create a pool and a token, send an enrollment request with that token, connect with the returned details, and run a job restricted to one of the pool's labels. The job runs on the new agent.

**Acceptance Scenarios**:

1. **Given** a pool with a valid token and spare capacity, **When** a machine enrolls with a name, labels and executor count, **Then** an agent with that name appears among the instance's agents, belongs to the pool, has the requested executors, and the machine receives its name, connection secret, controller URL, transport type and working directory.
2. **Given** an enrolled agent that has connected, **When** a Freestyle or Pipeline job whose label expression matches the agent's labels is queued, **Then** the build runs on that agent.
3. **Given** an enrolled pool agent, **When** a job without any label expression is queued, **Then** the job is not run on that agent.
4. **Given** a request without a name, **When** the machine reports a host name, **Then** the host name is used (normalised to valid agent-name characters); **and when** neither is given, **Then** a name of the form `<pool>-<8 random hex characters>` is generated.
5. **Given** a request with no executor count, **When** the machine enrolls, **Then** the pool's default executors-per-agent value is used.
6. **Given** a machine with only a shell script available, **When** it enrolls, **Then** it can do so with a single HTTPS request carrying a bearer token and a JSON body, with no user account, session or anti-forgery token.

---

### User Story 2 - Administrator creates a pool and hands it to a team (Priority: P1)

An administrator creates a pool (name, description, labels, executors per agent, remote root directory, agent ceiling, retention, optional admission hook, maintainers) from **Manage Jenkins → Agent Pools**. The maintainers (users and groups) then run the pool without further administrator involvement. Administrators can edit and delete pools. A new pool automatically gets a default enrollment token.

**Why this priority**: Pools and maintainers are the unit of ownership; without them there is nothing to enroll into.

**Independent Test**: As an administrator create a pool naming a non-administrator group as maintainers; sign in as a member of that group and confirm they can manage tokens and settings but cannot change the ceiling or maintainers or delete the pool.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they create pool `helix-gpu` with ceiling 40 and a maintainer group, **Then** the pool appears in the list, has a default token, and has the specified settings.
2. **Given** a pool name that is not URL-safe or already in use, **When** an administrator tries to create it, **Then** creation is refused with a clear message.
3. **Given** a pool maintainer who is not an administrator, **When** they open the pool's Settings, **Then** they can edit labels, executors per agent, remote root, retention and admission hook, but the ceiling, maintainers and pool deletion are not available to them.
4. **Given** a pool with agents and tokens, **When** an administrator deletes it, **Then** all its agents are disconnected and removed and all its tokens are revoked.
5. **Given** the pool configuration is changed, **When** the next enrollment happens, **Then** the new configuration applies without restarting the controller.
6. **Given** the instance is started with the feature disabled by system property, **Then** Agent Pools pages, links, CLI commands and the enrollment endpoint are not available.

---

### User Story 3 - Maintainer manages enrollment tokens (Priority: P1)

A pool maintainer creates tokens from the **Tokens** tab (or the command line) with a note, an expiry of 1 hour, 24 hours (default) or 7 days, and a maximum number of enrollments (1 for a single machine, up to the pool ceiling for a scale-out group). The full token is shown once at creation; afterwards only the note, first 6 characters, creator, created/expiry times and use count are shown. A maintainer can revoke a token at any time, which immediately stops new enrollments with it while leaving already-enrolled agents connected; they may then remove the agents enrolled with that token in one action.

**Why this priority**: Tokens are the only credential machines hold; their lifecycle is the security boundary of the feature.

**Independent Test**: Create a single-use token, enroll one machine, then try to enroll a second: the second is refused. Revoke another token and confirm enrollment with it is refused immediately.

**Acceptance Scenarios**:

1. **Given** a maintainer, **When** they create a token with 1 use and 1 h expiry, **Then** the full value is displayed once and the Tokens tab then lists only its prefix and metadata.
2. **Given** a single-use token that has been used once, **When** another machine enrolls with it, **Then** enrollment is refused as "token used up".
3. **Given** an expired or revoked token, **When** a machine enrolls, **Then** enrollment is refused as an invalid-credential error.
4. **Given** a token that has agents enrolled, **When** the maintainer revokes it, **Then** those agents stay connected, and **When** the maintainer chooses "Remove agents enrolled with this token", **Then** exactly those agents are removed.
5. **Given** a token prefix that matches more than one token on the command line, **When** the maintainer revokes by prefix, **Then** nothing is revoked and the command reports the ambiguity.
6. **Given** a request for an expiry longer than 7 days or a non-expiring token (including a TTL of `0` on the command line), **When** the maintainer submits it, **Then** it is rejected.
7. **Given** a user who is neither a maintainer of the pool nor an administrator, **When** they try to create or revoke tokens by UI, CLI or API, **Then** they are denied.

---

### User Story 4 - Bootstrap snippets and the default token (Priority: P2)

The **Bootstrap** tab gives maintainers ready-to-paste snippets (cloud-init, Kubernetes DaemonSet, systemd unit, Windows service in PowerShell), each pre-filled with controller URL, pool name and the pool's current default token, with a Copy button. The default token has a 7-day lifetime and is replaced automatically one day before it expires; the previous default token stays valid until its own expiry so launch templates can be updated without downtime.

**Why this priority**: It turns the core capability into a copy-paste setup for autoscaling fleets, but the core works without it via explicit tokens.

**Independent Test**: Copy a snippet, run it on a clean machine, and observe the machine appear in the pool. Advance time to within one day of default-token expiry and see a new default token in the snippets while the old token still enrolls.

**Acceptance Scenarios**:

1. **Given** a pool, **When** a maintainer opens Bootstrap, **Then** four snippets are shown with the correct controller URL, pool name and current default token, each with a working Copy button.
2. **Given** a default token within 24 hours of expiry, **When** rotation occurs, **Then** a new default token (7-day expiry) is shown in the snippets and the old token still works until it expires.
3. **Given** a user who is only Overall/Read and not a maintainer, **When** they open the pool page, **Then** the Bootstrap tab and the default token are not visible to them.

---

### User Story 5 - Returning machines keep their identity (Priority: P2)

When a machine enrolls with a name that matches an existing agent of the pool (for example a VM rebuilt from a fresh disk with the same host name), the existing agent is kept with its build history, workspace paths and statistics; its labels, executors and membership details are refreshed from the new enrollment, and its connection details are returned. No duplicate such as `build-17-2` is created.

**Why this priority**: Prevents agent sprawl and loss of history in the rebuild-heavy fleets that are the target users.

**Independent Test**: Enroll a machine as `build-17`, run a build, enroll again with the same name, and confirm one agent with the build history and the refreshed labels.

**Acceptance Scenarios**:

1. **Given** pool agent `build-17`, **When** a machine enrolls with the same name using a token of the same pool, **Then** no second agent is created and its labels and executors reflect the latest request.
2. **Given** an existing agent that is **not** a pool agent (for example a manually created agent or a signing agent), **When** a machine enrolls requesting that name, **Then** the existing agent is not modified, no connection secret is returned for it, and enrollment is refused with a conflict.
3. **Given** a pool agent in pool A, **When** a machine enrolls requesting that name with a token from pool B, **Then** the agent moves to pool B only if pool B has been configured by an administrator to accept moves from pool A; otherwise enrollment is refused with a conflict and the agent is unchanged.
4. **Given** an allowed move, **When** it completes, **Then** both pools' Activity record the move.

---

### User Story 6 - Labels flow from the machine and the pool (Priority: P2)

An agent's labels are the pool's labels, plus labels the machine reports, plus labels returned by the admission hook, plus the machine's operating system and architecture as labels. Labels are recomputed on every enrollment so a new image version updates its agents' labels automatically. Labels an administrator has reserved (for scarce or sensitive hardware such as `release-signing`) can never be acquired through pool settings, machine-reported labels or hook responses.

**Why this priority**: Image-baked capabilities becoming labels is a primary partner ask, but must not let any holder of a token capture jobs meant for protected machines.

**Independent Test**: Enroll with `labels: ["cuda12"]` and confirm a `cuda12`-restricted job lands on it; enroll with a reserved label and confirm the label is not applied.

**Acceptance Scenarios**:

1. **Given** pool labels `linux docker` and a machine reporting `cuda12` on `linux`/`amd64`, **When** it enrolls, **Then** the agent has `linux docker cuda12 amd64` (no duplicates).
2. **Given** a re-enrollment reporting a different label set, **When** it completes, **Then** the agent's labels equal the newly computed set (stale labels removed).
3. **Given** an administrator-reserved label, **When** a machine reports it, a maintainer adds it to pool labels, or a hook returns it, **Then** the label is not applied to pool agents (and the refused/ignored labels are recorded in Activity for maintainers).
4. **Given** an admission hook that returns `rack-b4`, **When** the machine is allowed, **Then** the agent also has `rack-b4`.

---

### User Story 7 - Admission hook (Priority: P2)

A maintainer configures a URL (and optional shared secret) that the controller calls before admitting a machine, so only hosts known to an inventory (CMDB) can join and the inventory can add labels. The hook answers allow/deny with an optional reason and labels. A pool setting chooses whether an unreachable hook refuses (default) or allows enrollment. A **Test hook** button in Settings sends a sample enrollment and shows the result.

**Why this priority**: Required by the regulated design partner, but optional per pool.

**Independent Test**: Point a pool at a stub hook returning deny and confirm 403 with the hook's reason; stop the stub and confirm 503; switch to "allow if unreachable" and confirm enrollment succeeds.

**Acceptance Scenarios**:

1. **Given** a hook that answers `allow: false` with a reason, **When** a machine enrolls, **Then** it is refused with the reason and the token's use count and the pool's agent count do not change.
2. **Given** a hook that does not answer within 10 seconds or is unreachable, **When** the pool is set to refuse, **Then** enrollment fails as hook-unreachable; **and when** set to allow, **Then** enrollment proceeds without hook labels.
3. **Given** a hook configured with a shared secret, **When** the controller calls it, **Then** the secret is sent in the dedicated header and is never shown again in the UI, API, activity or logs.
4. **Given** a hook URL pointing to the controller's own host, loopback, link-local, cloud-metadata or other non-routable internal addresses, **When** a maintainer who is not an administrator saves or tests it, **Then** it is rejected unless an administrator has explicitly allowed that destination for the instance; the same check applies to every redirect hop and to the resolved address at call time.
5. **Given** a slow hook for one machine, **When** other machines enroll concurrently, **Then** they are not delayed by it.
6. **Given** the **Test hook** button, **When** a maintainer uses it, **Then** it shows the status code and body (truncated) the hook returned, subject to the same destination restrictions, and does not enroll anything; response headers that could carry credentials or internal details are not displayed.

---

### User Story 8 - Developers discover pools; maintainers monitor them (Priority: P3)

Anyone with Overall/Read can open **Agent Pools** (also linked from the Nodes page and dashboard side panel) and see each pool's labels, online-agents/ceiling counts and executor utilization for the last 24 hours, plus the list of agents. Maintainers additionally see Tokens, Bootstrap and Settings tabs and the full Activity. The Agents tab lists name, status, labels, executors, enrolled time, token note, image fact and last build, and lets maintainers disconnect or remove agents and mark an agent *Keep*.

**Why this priority**: Visibility and operations; valuable but not required for machines to join.

**Independent Test**: As a plain Read user, open the pool and write a label expression from what is shown; as a maintainer, remove an agent.

**Acceptance Scenarios**:

1. **Given** a Read-only user, **When** they open the pool, **Then** they see Overview, Agents and (limited) Activity but not Tokens, Bootstrap secrets or hook details.
2. **Given** a pool with 12 of 30 agents online, **When** it is viewed, **Then** the counts and offered labels are shown.
3. **Given** an agent offline beyond the pool's retention time and not marked *Keep*, **Then** it is automatically removed; a *Keep* agent is retained.
4. **Given** a non-pool-maintainer without Computer/Delete permission, **When** they try to remove a pool agent, **Then** they are denied.

---

### User Story 9 - Command line and machine-readable access (Priority: P3)

Command-line commands list pools, create a token, revoke a token by prefix and remove a pool agent, with the same permissions as the UI. Each pool's data is available as JSON and XML, with a deeper view including agents, tokens, bootstrap and activity for those entitled to see them.

**Why this priority**: Enables automation (Terraform, dashboards) but builds on the UI model.

**Independent Test**: Run each command as maintainer and as plain user; fetch the pool JSON as Read user and as maintainer and compare content.

**Acceptance Scenarios**:

1. **Given** a maintainer, **When** they run create-token with `--uses 5 --ttl 24h --note ci`, **Then** the token is printed once.
2. **Given** a Read-only user, **When** they fetch the pool JSON with the deep view, **Then** tokens, bootstrap/default-token and sensitive activity details are omitted.
3. **Given** a maintainer, **When** they fetch the deep view, **Then** agents, tokens (prefix and metadata only), bootstrap and activity are included.

---

### User Story 10 - Scale-out of hundreds of machines (Priority: P2)

A nightly scale-out of 300 machines enrolls concurrently against one pool, without queueing behind a slow machine or slow hook, and without ever exceeding the pool ceiling or a token's maximum enrollments.

**Why this priority**: Explicit goal (G5) from the largest partner; also exposes concurrency-safety of limits.

**Independent Test**: Fire 300 concurrent enrollments with a token limited to 250 uses and a ceiling of 280 against a deliberately slow hook for some requests; verify completion time, that no more than 250 succeed and that the rest receive the correct refusals.

**Acceptance Scenarios**:

1. **Given** 300 concurrent valid enrollments to one pool, **When** they run, **Then** all complete within 60 seconds on a reference 8-vCPU controller.
2. **Given** concurrent enrollments racing for the last slot of the ceiling or the last use of a token, **When** they complete, **Then** exactly the permitted number succeed.
3. **Given** a failed enrollment (hook denial, hook failure, internal error), **When** it completes, **Then** no slot or token use remains consumed by it.

---

### Edge Cases

- Requested name contains characters invalid for agent names: they are replaced with `-`; two different requested names that normalise to the same name are treated as the same machine (subject to the ownership rules in User Story 5).
- Requested name or labels are extremely long, contain control characters, or the request body is oversized or malformed: rejected with a clear client error; size limits apply to name, label count/length, facts and executor count (an upper bound is enforced so a machine cannot claim an unreasonable number of executors).
- Pool at its ceiling: refused as "pool full" — except that a returning pool agent that already counts toward the ceiling can re-enroll.
- Token belongs to a different pool than the one in the URL: treated as invalid credentials (no information about other pools is disclosed).
- Unknown pool name: same response as an invalid token, so pool existence is not revealed to unauthenticated callers.
- Repeated failed enrollment attempts from one source: throttled so tokens cannot be guessed by brute force.
- Default token rotation while enrollments are in progress: in-flight enrollments with either token succeed.
- Ceiling lowered below current agent count: existing agents are kept; new enrollments are refused until the count falls below the ceiling.
- Pool maintainers group changed or user removed: access changes take effect immediately; tokens they created remain valid until expiry/revocation but their creator attribution is retained.
- Pool deleted while a machine is mid-enrollment: that enrollment fails cleanly and leaves no orphaned agent.
- An agent that is currently connected is re-enrolled (e.g. cloned VM with same hostname): enrollment is accepted per the returning-machine rule and the event is recorded in Activity, so that duplicates are visible to maintainers.
- Admission hook returns malformed JSON, non-200 status, huge body, or redirects endlessly: treated as an unreachable/failed hook; body captured in Activity is truncated to 2 KB.
- Admission hook's response contains secrets or internal data: only truncated content is stored, and that content is visible only to maintainers.
- Controller restarts: pools, tokens, use counts and activity persist; the Activity log keeps only its most recent 5,000 entries.
- The controller root URL is not configured: Bootstrap snippets and enrollment responses cannot present a correct URL; the UI warns and the enrollment response does not return a misleading URL.

## Requirements *(mandatory)*

### Functional Requirements

**Pools**

- **FR-001**: The system MUST provide an **Agent Pools** page under Manage Jenkins listing all pools; it MUST also be reachable from the Nodes page and the dashboard side panel.
- **FR-002**: Administrators MUST be able to create, edit and delete pools. Pool attributes: URL-safe unique name, description, labels (space-separated), executors per agent (default 1), remote root directory (default `/home/jenkins/agent`; `C:\jenkins\agent` for Windows machines), agent ceiling (administrator-only), retention in minutes (default 10), optional admission hook (URL, optional secret, unreachable behavior), and maintainers (users and groups).
- **FR-003**: Pool agents MUST only accept builds whose label expression matches them; they MUST NOT run jobs without a label expression.
- **FR-004**: A pool page MUST provide Overview, Agents, Tokens, Bootstrap, Activity and Settings tabs; Overview MUST show labels, online/ceiling counts and executor utilization for the last 24 hours.
- **FR-005**: Deleting a pool MUST disconnect and remove all its agents and revoke all its tokens.
- **FR-006**: Pool configuration changes MUST take effect without restart.
- **FR-007**: Administrators MUST be able to designate **reserved labels** that pool agents can never carry regardless of pool settings, machine-reported labels or hook responses, and MUST be able to designate, per pool, which other pools it may take agents from (see FR-024).
- **FR-008**: When the feature is disabled by instance configuration, all pool UI, links, commands, API and the enrollment endpoint MUST be unavailable. When enabled with no pools defined, the page MUST be empty apart from the administrator's create action.

**Enrollment tokens**

- **FR-009**: Maintainers and administrators MUST be able to create tokens with a note, expiry of 1 h, 24 h (default) or 7 days, and a maximum number of enrollments between 1 and the pool ceiling.
- **FR-010**: No token may be created without an expiry or with an expiry beyond 7 days, through any interface.
- **FR-011**: A token's full value MUST be shown exactly once at creation. Thereafter only note, first 6 characters, creator, created and expiry times, use count and status MUST be shown.
- **FR-012**: Revocation MUST take effect immediately for new enrollments, leave connected agents untouched, and be followed by an optional one-step removal of all agents enrolled with that token.
- **FR-013**: Each pool MUST have exactly one current default token created with the pool (7-day expiry, uses limited only by the ceiling), automatically replaced one day before expiry; the previous default token MUST remain valid until its own expiry. The default token is the only token whose full value may be redisplayed, and only to maintainers and administrators.
- **FR-014**: Every token MUST record who created it; every enrollment MUST be traceable to the token used and its creator.

**Bootstrap**

- **FR-015**: The Bootstrap tab MUST offer ready-to-paste snippets for cloud-init, a Kubernetes DaemonSet, a systemd unit and a Windows service (PowerShell), pre-filled with controller URL, pool name and current default token, each with a Copy button. Each snippet MUST call the enrollment endpoint and start the agent with the values it returns.
- **FR-016**: The Bootstrap tab (and any API representation of it) MUST be visible only to maintainers and administrators, because it contains a live credential.

**Enrollment**

- **FR-017**: The system MUST expose an enrollment endpoint accepting a bearer token and a JSON body (optional requested name, host name, operating system, architecture, Java version, labels, executors, facts) that works without a user account, session or anti-forgery token, over the instance's configured root URL, including behind reverse proxies and TLS termination.
- **FR-018**: Enrollment MUST: (1) verify the token belongs to the pool, is not revoked or expired and has uses remaining; (2) verify the pool is below its ceiling; (3) consult the admission hook if configured; (4) resolve the agent name; (5) create or update the agent; (6) record the token use and Activity entry; (7) return name, connection secret, controller URL, transport type and working directory.
- **FR-019**: Limits (pool ceiling, token maximum uses) MUST hold under concurrent enrollment: capacity is claimed atomically before any slow step and released if the enrollment fails, without serializing unrelated enrollments.
- **FR-020**: Agent name MUST be the requested name, else the host name, else `<pool>-<8 random hex>`, normalised to valid agent-name rules.
- **FR-021**: Executors MUST be the requested count if present (within an enforced maximum), else the pool default.
- **FR-022**: Labels MUST be the union of pool labels, machine-reported labels, hook-returned labels, and the operating system and architecture, minus reserved labels, recomputed on every enrollment.
- **FR-023**: If an agent with the resolved name already exists and is a member of the same pool, it MUST be retained (history, workspace paths, statistics) and refreshed (labels, executors, membership) with no duplicate created.
- **FR-024**: If the existing agent is not a pool agent, enrollment MUST be refused and the existing agent left unchanged. If it belongs to another pool, it MUST move to the enrolling pool only when the enrolling pool is configured (by an administrator) to accept moves from that pool; otherwise enrollment is refused. Moves MUST appear in both pools' Activity.
- **FR-025**: Errors MUST be JSON with a code and message: 401 for unknown/expired/revoked/wrong-pool tokens (indistinguishable to the caller from an unknown pool), 403 when the hook refuses, 409 for pool full, token used up or name conflict, 503 when the hook is unreachable and the pool requires it, and 4xx for malformed or oversized requests. Messages MUST NOT disclose internal details.
- **FR-026**: Repeated failed enrollment attempts MUST be throttled per source.

**Agents, retention and removal**

- **FR-027**: The Agents tab MUST list name, status, labels, executors, enrolled time, token note, image fact and last build, and let maintainers disconnect or remove any agent of the pool and mark an agent *Keep*.
- **FR-028**: Pool agents offline longer than the pool's retention time MUST be removed automatically unless marked *Keep*.
- **FR-029**: Existing per-agent permissions (Configure, Connect, Disconnect, Delete) MUST continue to apply to pool agents; pool maintainership grants only pool-scoped actions on that pool's agents.

**Admission hook**

- **FR-030**: The controller MUST send the enrollment body plus pool name and token note to the hook as an HTTP POST, include the shared secret in a dedicated header when configured, honor the instance's proxy settings, time out after 10 seconds, and accept a 200 JSON answer with allow/deny, reason and labels.
- **FR-031**: Hook URLs MUST be http or https only and MUST NOT target the controller itself, loopback, link-local, cloud-metadata or other internal address ranges unless an administrator has explicitly permitted the destination; the check MUST apply to the resolved address at call time and to every redirect hop. Redirects MAY be followed (bounded in number) subject to this check.
- **FR-032**: The hook secret MUST be write-only: never redisplayed, never included in API output, Activity or logs.
- **FR-033**: Settings MUST offer a **Test hook** action that sends a sample enrollment and shows the status and truncated body, under the same restrictions and permission as editing the hook; it MUST NOT create or modify any agent.

**Activity and metrics**

- **FR-034**: Each pool MUST keep an Activity log of its most recent 5,000 entries covering enrollments (agent, token note, token creator, source address, reported facts), refusals with reason, hook calls (status, latency, and the first 2 KB of the body for non-2xx or unparseable answers), token creation and revocation, agent removal, pool moves and ignored reserved labels.
- **FR-035**: Activity entries containing source addresses, hook response bodies and facts MUST be visible only to maintainers and administrators; Overall/Read users see only a redacted summary (event type, agent, time).
- **FR-036**: The system MUST publish metrics for enrollments per minute, refusals by reason, hook latency, agents per pool and time from enrollment to first build.

**Access, CLI and API**

- **FR-037**: Permissions MUST be: Overall/Read sees pool list, Overview, Agents, redacted Activity and pool data; maintainers and administrators additionally see Tokens, Bootstrap, full Activity and Settings and can manage tokens, labels, executors, remote root, retention, hook and agents of their pools; only administrators create or delete pools or change ceiling, maintainers, reserved labels and allowed move sources; enrollment requires only a valid token.
- **FR-038**: Command-line commands MUST exist to list pools, create a token (uses, TTL of 1h/24h/7d, note), revoke a token by prefix (refusing ambiguous prefixes) and remove a pool agent, with the permissions of FR-037.
- **FR-039**: Each pool's data MUST be available as JSON and XML; a deeper view MUST include agents, tokens (prefix and metadata only), bootstrap and activity, filtered to what the caller may see per FR-016, FR-035 and FR-037.

### Key Entities

- **Agent Pool**: A named, instance-level group of self-enrolled agents with description, labels, default executors, remote root, ceiling, retention, optional admission hook (URL, write-only secret, unreachable behavior), maintainers, and allowed move-from pools.
- **Enrollment Token**: A credential for one pool with note, creator, created/expiry time, maximum and current uses, status (active, expired, revoked), and a value shown once (except the default token for maintainers).
- **Default Token**: The pool's current Bootstrap token, auto-rotated; the previous one stays valid until expiry.
- **Pool Membership**: The mark on an agent recording pool, token used, enrolled time, last reported facts and *Keep* flag.
- **Pool Agent**: An ordinary Jenkins agent with Pool Membership, label-restricted usage and pool retention.
- **Enrollment Request / Response**: Machine-supplied identity, labels, executors and facts; response with connection details.
- **Admission Hook**: Team-run service returning allow/deny, reason and labels.
- **Activity Entry**: One record in a pool's bounded history.
- **Reserved Label**: An administrator-designated label no pool agent may carry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A machine given a valid token is online and accepting matching builds within 60 seconds of boot, with no administrator action.
- **SC-002**: 300 concurrent enrollments against one pool complete within 60 seconds on an 8-vCPU controller, with zero ceiling or token-use overshoot.
- **SC-003**: Without an admission hook, 95% of enrollments complete in under 500 ms; a slow hook for some machines does not delay enrollments of others.
- **SC-004**: A pool maintainer who is not an administrator can create a token, enroll a machine, change labels and remove an agent without any administrator action (verified for 100% of maintainer tasks in acceptance testing).
- **SC-005**: 100% of tokens have an expiry of at most 7 days; 100% of enrollments can be traced from the Activity log to a token and its creator.
- **SC-006**: A machine rebuilt with the same name always rejoins as the same agent: zero duplicate agents in acceptance testing; non-pool agents and unauthorised cross-pool agents are never modified by enrollment.
- **SC-007**: No user lacking maintainer/administrator rights can obtain a live token value, hook secret, source addresses or hook response bodies through any page, API or command.
- **SC-008**: An image-reported label change is reflected in jobs matching the new label after the machine's next enrollment, with no configuration edit in Jenkins.
- **SC-009**: Design partners' median time from "need an agent" to "agent building" falls below 2 minutes by May 2027; `agents/provisioning` support tickets fall 50% within six months of the LTS release; 30% of Swarm-using controllers migrate within a year.
- **SC-010**: Changes to pool settings apply to the next enrollment without a restart.

## Assumptions

- Pools are instance-level in v1; folder scoping, cloud-identity documents, build quotas, cost estimates, a maintenance mode, an Ansible snippet and label autocomplete in job configuration are out of scope (the PRD's open questions are resolved as "not in v1"; revoking tokens covers stopping enrollment).
- Enrolled agents are ordinary permanent inbound agents using the existing WebSocket transport; the remoting protocol and agent-to-controller access rules are unchanged. Cloud-plugin replacement and autoscaling decisions are out of scope.
- **Deviation from PRD (token lifetime)**: the PRD's `--ttl 0` non-expiring token contradicts its own goal that every token expires within 7 days; it is not supported. Autoscaling groups use the auto-rotating default token or tokens of at most 7 days.
- **Deviation from PRD (visibility)**: the PRD lets Overall/Read see the Bootstrap tab, which embeds the default token, and the full Activity log. Because that would let any Read user enroll machines and read operational data, Bootstrap and detailed Activity are restricted to maintainers and administrators.
- **Deviation from PRD (name reuse)**: the PRD lets enrollment update any node with a matching name. Because that would allow a token holder to hijack manually created or other pools' agents, reuse is limited to agents of the same pool, with cross-pool moves allowed only where an administrator has allowed them (this still supports promotion from staging to production pools).
- **Deviation from PRD (labels)**: self-reported labels are accepted but administrator-reserved labels are never granted, so scarce hardware labels cannot be claimed by an enrolling machine or by a maintainer.
- **Deviation from PRD (hook destinations)**: the PRD follows redirects and shows full headers/body to non-administrators; the spec adds destination restrictions (FR-031), bounded redirects, and header-limited test output to prevent the hook from being used to probe internal services. Administrators can allow specific internal destinations where a legitimate hook lives on an internal network.
- Rate-limit thresholds, maximum executors per agent, label/fact size limits and the redirect bound are set to conservative defaults during planning.
- The enrollment endpoint reveals nothing about pool existence to unauthenticated callers.
- Machine-reported facts are informational only; they never grant permissions or labels by themselves.
- The Windows default remote root is applied when the machine reports a Windows operating system and the pool has not set its own value.
- Remoting 3300's built-in `-enroll` option is a nice-to-have; until it ships, snippets use an HTTP call followed by the existing agent start options.
- The instance's root URL is configured; if not, the UI warns.
- Existing audit/metrics facilities are reused for FR-036.
