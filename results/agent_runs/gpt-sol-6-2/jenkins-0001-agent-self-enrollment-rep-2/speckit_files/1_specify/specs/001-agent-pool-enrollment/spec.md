# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: Detached HEAD (no branch hook configured)

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved Agent Pools & Self-Enrollment PRD v1.2

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate ownership of a pool (Priority: P1)

A Jenkins administrator creates a GPU pool with a ceiling of 40 and delegates day-to-day management to the build infrastructure group.

**Why this priority**: Teams can manage their fleets without administrator privileges.

**Independent Test**: Create a pool and exercise its controls as an administrator, a member of the named group, a maintainer of another pool, and a user with Overall/Read.

**Acceptance Scenarios**

1. **Given** a pool with a named maintainer group, **when** a group member changes the pool's executors or retention, **then** the change is saved without restarting Jenkins.
2. **Given** a maintainer without Overall/Administer, **when** they try to change the ceiling, assign maintainers, delete the pool, or manage an unrelated pool, **then** Jenkins denies the action.
3. **Given** a pool with agents and valid tokens, **when** an administrator deletes it, **then** Jenkins disconnects and removes its agents and invalidates its tokens.

### User Story 2 - Bootstrap and rebuild agents (Priority: P1)

A maintainer copies a bootstrap snippet into a launch template. A new machine joins the pool, and a rebuilt machine can reclaim its existing agent record by proving its identity.

**Why this priority**: Machines can start taking builds without per-machine administrator work.

**Independent Test**: Copy a snippet from a configured pool, boot a machine, run a labeled build, then rebuild and enroll the machine with its established identity.

**Acceptance Scenarios**

1. **Given** a valid bootstrap snippet, spare capacity and a queued matching job, **when** a reference machine boots, **then** it appears under Nodes and starts the job within 60 seconds.
2. **Given** an existing pool agent and verified returning identity, **when** the rebuilt machine enrolls with updated capabilities, **then** the existing record, history, workspace location and statistics are preserved and the labels are refreshed.
3. **Given** a verified returning machine authorized to join a different pool, **when** it enrolls with a valid destination token and available destination capacity, **then** Jenkins moves the same agent and records the move in both pools.

### User Story 3 - Control and audit admission (Priority: P2)

A maintainer issues a one-use token for a Windows host and configures an inventory service to admit known machines and supply approved location labels.

**Why this priority**: Operators can limit credential reuse and explain how each machine joined.

**Independent Test**: Use an inventory service fixture and tokens with known expiry, revocation, and use counts. Exercise allowed, denied, and unavailable responses.

**Acceptance Scenarios**

1. **Given** a one-use token, **when** two otherwise eligible machines enroll concurrently, **then** only one succeeds and the use count is one.
2. **Given** an inventory response denying admission, **when** a machine attempts to enroll, **then** the machine receives the reason and no token use or agent change is committed.
3. **Given** a token with an online agent, **when** the maintainer revokes the token, **then** subsequent enrollment fails and the existing connection stays online until independently disconnected or removed.
4. **Given** a default token approaching expiry, **when** rotation occurs, **then** the Bootstrap tab uses the replacement and the old token stays usable until expiry unless revoked.

### User Story 4 - Discover capacity and operate a fleet (Priority: P3)

A developer checks available labels before writing a job's label expression. A maintainer reviews fleet health and removes unused agents.

**Why this priority**: Teams can route jobs and maintain fleet capacity using the same agent model they already use.

**Independent Test**: Seed a pool with online, offline, and kept agents. Compare UI and remote read views, run jobs, and observe retention.

**Acceptance Scenarios**

1. **Given** an Overall/Read user, **when** they view a pool, **then** they can see available labels, online/ceiling counts, and 24-hour utilization without receiving enrollment credentials.
2. **Given** pool agents with matching labels, **when** Freestyle and Pipeline jobs use a matching label expression, **then** they can run on those agents. Jobs with no label expression are ineligible.
3. **Given** two agents offline for the full retention interval, **when** only one is marked Keep, **then** Jenkins removes the other and preserves the kept agent.

### Edge Cases

- Concurrent claims for a name, capacity slot, or final token use must have consistent outcomes. A refusal or persistence failure leaves no partial enrollment or consumed token use.
- A verified return into the same pool is eligible at the ceiling because it adds no agent. A move uses one destination slot. Offline and kept agents count toward the ceiling. Lowering the ceiling below current membership blocks additions until room becomes available.
- A name collision with an unrelated agent is refused, including when distinct inputs normalize to the same name. Pool credentials alone do not prove ownership of an existing agent.
- If deletion or revocation completes during a slow hook call, the pending enrollment cannot subsequently commit using that deleted pool or revoked credential.
- A machine coming online before the retention deadline cancels that offline interval. A matching token-prefix operation must reject an ambiguous prefix.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Jenkins MUST expose Agent Pools under Manage Jenkins, with links from the dashboard side panel and Nodes. Only Overall/Administer can create or delete pools, set the ceiling or assign maintainer users and groups. A pool has a unique URL-safe name, description, space-separated labels, an executor default of one, a remote root defaulting to Linux or Windows as appropriate (/home/jenkins/agent or C:\jenkins\agent), a ceiling, offline retention defaulting to 10 minutes, optional admission settings, and maintainers. Deleting a pool disconnects and removes its members and revokes its tokens.
- **FR-002** A pool MUST have Overview, Agents, Tokens, Bootstrap, Activity and Settings tabs, subject to permissions. Overview shows configured labels, online count against ceiling and executor utilization over the preceding 24 hours. Read views are available with Overall/Read. Protected controls and data require their corresponding permissions on every surface.
- **FR-003** Maintainers and administrators MUST be able to change their pool's labels, executor default, remote root, retention and admission settings, manage tokens, and keep, disconnect or remove its agents. Existing Jenkins Computer permissions still govern ordinary node operations.
- **FR-004** Authorized users MUST be able to create pool-specific tokens with a note, 1-hour, 24-hour or 7-day expiry (default 24 hours), and a positive maximum use count up to the ceiling. Manual token values are displayed in full once. Token listings show the first six characters, note, creator, creation and expiry times, use count and revoke control. Revocation immediately blocks new enrollment and leaves existing agents connected. Maintainers can separately remove agents whose latest enrollment used that token.
- **FR-005** Pool creation MUST issue a default token valid for seven days. Rotate it automatically one day before expiry and retain the previous token through its expiry unless revoked. Default tokens can support repeated valid enrollments subject to current pool capacity. If the current default token is revoked, issue a replacement for subsequent authorized bootstrap copies.
- **FR-006** Bootstrap MUST offer copyable cloud-init, Kubernetes DaemonSet, systemd and Windows PowerShell service snippets. Credential-bearing copies include the configured controller URL, pool name and current default token and enroll and start the agent using its returned settings. Only administrators and pool maintainers can view or copy those credentials.
- **FR-007** Machines MUST be able to request enrollment over HTTPS using a pool bearer token alone, supplying an optional requested name, hostname, OS, architecture, Java version, reported labels, optional executors and machine facts. Jenkins validates pool, expiry, revocation, use limit and capacity, consults the configured hook, then records the enrollment and increments usage on success. The result supplies the agent name, connection secret, controller URL, WebSocket selection and work directory for the existing inbound agent connection. Pool limits, credential validity and name ownership must still hold when the enrollment commits.
- **FR-008** Jenkins MUST choose the requested name, then hostname, then a pool-prefixed name with eight random hexadecimal characters. It replaces invalid name characters with hyphens and validates the resulting name. A verified returning machine keeps its existing record and refreshes labels, executors and enrollment metadata. An authorized move preserves that record, updates membership and is recorded in both pools.
- **FR-009** Pool agents MUST be ordinary Jenkins agents that accept only jobs whose label expressions match. Their effective labels include authorized pool labels and approved machine and admission-service labels, including reported OS and architecture when approved. Enrollment refreshes these labels. Requested executors take precedence over the pool default when supplied and within administrator-approved bounds. Jenkins must enforce routing authorization against all effective labels, including the agent's own name.
- **FR-010** Enrollment failures MUST return a machine-readable code and message. Use 400 for invalid input, 401 for unknown, expired, revoked or wrong-pool credentials, 403 for denied admission or unauthorized identity, 409 for a full pool, exhausted token, or conflicting name claim, and 503 for an unavailable required hook. A hook denial includes its safe reason.
- **FR-011** Maintainers MUST be able to configure an administrator-authorized admission service with an optional shared secret. The service receives the enrollment details, pool and token note and can allow or deny enrollment with a reason and approved additional labels. Enforce a 10-second deadline and treat unreachable, unsuccessful or malformed responses as service failures. The pool chooses whether these failures refuse enrollment (default) or allow it. Follow redirects only to authorized destinations, and send shared credentials only to their authorized recipient. Test hook sends a sample without enrolling an agent and displays the service status and permitted diagnostics.
- **FR-012** Agents MUST list name, status, labels, executors, enrollment time, token note, image fact and last build. Remove agents offline for a continuous retention interval unless marked Keep.
- **FR-013** Jenkins MUST support command-line operations to list pools, create a token with note, use limit and supported expiry, revoke by unambiguous prefix, and remove a pool agent. The remote pool read interface MUST provide JSON and XML and offer expanded Agents, Tokens, Bootstrap and Activity information with the same permissions and credential restrictions as the UI.
- **FR-014** Each pool MUST retain its last 5,000 Activity entries. Record successful enrollments with agent, token note, creator, source IP and permitted reported facts, plus refusals with reason, hook status and latency, token creation and revocation, agent removal, and moves. Authorized diagnostics for unsuccessful or malformed hook replies may show sanitized excerpts up to 2 KB. Activity, hook tests and remote views must protect credentials and restrict sensitive diagnostics to authorized operators. Metrics cover enrollments per minute, refusals by reason, hook latency, agents per pool and enrollment-to-first-build time.
- **FR-015** Pool changes MUST take effect without a Jenkins restart. Enrollment MUST work through supported reverse proxies and TLS termination using the configured controller URL. The feature is enabled by default, initially lists no pools, and can be disabled instance-wide, including enrollment and management surfaces. Migration guidance MUST show how existing Swarm names, labels and executor settings map to enrollment.
- **FR-016** Enrollment MUST accept concurrent requests to the same pool. A pending admission call must not delay independent enrollment requests, while capacity, name ownership, agent state, token usage and successful-enrollment audit records stay consistent.

### Key Entities *(include if feature involves data)*

- **Agent pool** — Instance-level configuration, delegated maintainers, capacity, defaults and admission policy.
- **Enrollment token** — Pool credential with creator, note, lifetime, use policy and revocation status.
- **Pool agent** — Jenkins agent record with verified machine identity, pool membership, enrollment provenance, reported facts and retention status.
- **Admission policy** — Approved service destination, credential, label and executor authority, and service-failure behavior.
- **Activity entry** — Timestamped pool event with actor or token attribution and appropriate diagnostic details.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In a reference bootstrap with a valid credential, available capacity and a queued matching job, a machine starts a build within 60 seconds of boot without administrator action.
- **SC-002** In a single-pool test on an 8-vCPU reference controller, 300 eligible concurrent enrollments finish within 60 seconds. A hook invocation held until timeout does not prevent successful unrelated requests from completing while it is pending.
- **SC-003** With no hook enabled, the 95th percentile enrollment completion time is below 500 milliseconds in the reference workload.
- **SC-004** A named maintainer can copy bootstrap instructions, issue and revoke a one-use credential, and remove the resulting agent without help from an administrator after pool setup.
- **SC-005** Design partners achieve median time to agent readiness under two minutes by May 2027. Agent provisioning support tickets fall 50% within six months of LTS against the comparable preceding six months, and 30% of existing Swarm users migrate within a year.

## Assumptions

- The PRD's short-lived credential goal governs every issuance path. The CLI's proposed non-expiring option is excluded. Default tokens are reusable subject to live capacity, and automatic issuance and rotation are attributable to Jenkins and the administrator who created the pool.
- Overall/Read grants discovery and access to non-sensitive pool data. Bootstrap credential access, token metadata and sensitive admission diagnostics require pool maintenance authority. Neither enrollment nor hook credentials are included in read APIs, logs or metrics.
- Jenkins requires durable proof of machine identity to reclaim a name or move pools. The operator must preserve or re-establish that proof across rebuilds. A move also requires authorization from the source pool or a Jenkins administrator. A retained record can be reclaimed while it exists. Once retention removes it, any new record follows normal naming rules.
- Administrator-controlled routing policy determines which labels pools may grant, including reported capabilities, hook labels and implicit agent names. Executor overrides follow an administrator-approved limit. Changes to labels, executor defaults and remote-root defaults apply to subsequent enrollments.
- Administrators approve admissible hook destinations and any permitted redirect destinations. Maintainers can select an approved service for their pool. Diagnostics are sanitized before display or retention. Store only the machine facts needed for operation and audit.
- V1 excludes cost estimates, enrollment maintenance mode, Ansible snippets, job-label autocomplete, folder-scoped pools, cloud identity credentials and concurrent build quotas. Jenkins accepts independently launched machines. Existing cloud provisioning and inbound agent access rules continue to apply.
- Bootstrap depends on existing inbound WebSocket connectivity and standard tooling available on the target image. The separate Remoting enrollment command is optional. V1 requires no new plugin. Release targets from the PRD are first weekly in February 2027 and May 2027 LTS baseline, subject to release scheduling.
