# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: Detached checkout, feature `001-agent-self-enrollment`
**Created**: 2026-12-25
**Status**: Draft
**Input**: Approved Agent Pools & Self-Enrollment PRD v1.2. Teams manage their own build capacity and machines join at boot without administrator credentials.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate a fleet (Priority: P1)

An administrator gives Helix build leads responsibility for their GPU fleet while retaining control of its size and ownership.

**Why this priority**: Delegation removes the administrator from routine provisioning.

**Independent Test**: Create two pools with different groups and compare what each lead can change.

**Acceptance Scenarios**:

1. **Given** an empty installation, **When** an administrator creates helix-gpu with a ceiling of 40 and assigns the Helix group, **Then** its members can edit fleet settings immediately.
2. **Given** a Helix lead without other privileges, **When** they attempt to raise the ceiling, appoint another lead or change the other pool, **Then** all three changes are denied.
3. **Given** an occupied pool, **When** an administrator deletes it, **Then** its agents disappear from Nodes, its tokens stop working and other pools remain intact.

### User Story 2 - Start building at boot (Priority: P1)

A maintainer copies a launch template for a fleet or issues a single-use credential for a Windows installer.

**Why this priority**: This delivers the first build without manual node creation.

**Independent Test**: Boot a machine from each supported snippet with a matching build waiting.

**Acceptance Scenarios**:

1. **Given** a valid template, **When** the machine boots, **Then** it appears online in Nodes and can run matching Freestyle and Pipeline jobs while unrestricted jobs remain ineligible.
2. **Given** two simultaneous requests using one single-use token, **When** both finish, **Then** one succeeds and the other reports exhaustion.
3. **Given** a connected fleet, **When** its maintainer revokes its credential, **Then** existing connections survive, new uses fail and targeted removal affects only current members enrolled with that credential.
4. **Given** a default token one day from expiry, **When** rotation occurs, **Then** fresh copies use the replacement and existing copies work until their own expiry unless revoked.

### User Story 3 - Rebuild and promote machines (Priority: P1)

An operator rebuilds build-17 with CUDA support and later promotes it from staging to production.

**Why this priority**: Repeated boots must preserve history and route work to current capabilities.

**Independent Test**: Record a build, rebuild from a fresh disk and compare the node before and after promotion.

**Acceptance Scenarios**:

1. **Given** an offline member, **When** its authorized replacement reports cuda12 and drops cuda11, **Then** the same node retains history and uses the new capabilities.
2. **Given** authorized transfer and destination capacity, **When** the host enrolls with the destination token, **Then** only the destination counts it and both histories record the move.
3. **Given** a manually managed signing machine, **When** a pool machine requests its name or reserved signing label, **Then** it receives neither the existing connection details nor signing work.

### User Story 4 - Admit and retire hosts (Priority: P2)

A regulated team checks inventory before admission and investigates failed attempts.

**Why this priority**: Inventory approval is optional for general fleets and essential for this team.

**Independent Test**: Exercise approval, denial and timeout against a sample inventory service and disconnect two accepted machines.

**Acceptance Scenarios**:

1. **Given** an approving service, **When** it supplies rack-b4, **Then** the agent offers that label. A denied host sees the reason and consumes no use.
2. **Given** an unreachable service, **When** the deadline passes, **Then** admission fails unless the maintainer selected allow on failure.
3. **Given** two offline agents with only one marked Keep, **When** retention elapses, **Then** only the kept agent remains and Activity identifies the removal.

### User Story 5 - Find capacity and automate operations (Priority: P2)

A developer chooses labels from available capacity and an operator reconciles fleet records with dashboards.

**Why this priority**: Visibility makes routing and support self-service.

**Independent Test**: Compare a reader's dashboard, exported records and command-line listing with a maintainer's view.

**Acceptance Scenarios**:

1. **Given** 12 online agents and a ceiling of 30, **When** a reader opens the pool, **Then** they see 12/30, offered labels and utilization without usable credentials.
2. **Given** a maintainer-created command-line token, **When** a machine joins, **Then** the maintainer can trace the use to its creator, revoke by unique prefix and remove the member by name.

### Edge Cases

- At the last slot, concurrent successful admissions cannot exceed capacity. A delayed approval cannot override intervening revocation, deletion, expiry or a reduced ceiling.
- A failed move leaves the source unchanged. Two names that normalize identically cannot silently replace an unrelated machine.
- Reconnection before retention expires cancels removal. Kept and offline members still occupy slots.
- An ambiguous token prefix revokes nothing. An invalid hook answer follows the failure policy and an explicit denial always wins.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Provide instance-wide Agent Pools under Manage Jenkins, linked from Nodes and the dashboard side panel. Start enabled with an empty list. Setting `jenkins.agentpools.enabled=false` hides all pool surfaces and stops enrollment and pool automation without deleting stored data.
- **FR-002**: Only Overall/Administer may create or delete pools, set a positive agent ceiling or assign user and group maintainers. Require a unique URL-safe name and support a description. Deletion disconnects and removes all members and revokes every token.
- **FR-003**: Administrators and assigned maintainers may edit space-separated labels, positive executors per agent (default one), remote root (default `/home/jenkins/agent` or Windows `C:\jenkins\agent`), offline retention in minutes (default ten) and admission settings. Save changes without restart. Preserve configuration, membership, usage and history across restarts.
- **FR-004**: Overall/Read grants list, Overview, Agents, Bootstrap and Activity access. Overview shows offered labels, online count against ceiling and executor utilization over the preceding 24 hours. Restrict Tokens and Settings to administrators and respective maintainers. Apply equivalent scope to every interaction, including direct requests and exports. Preserve existing Computer Configure, Connect, Disconnect and Delete rights.
- **FR-005**: Authorized token managers can issue a noted token with lifetime 1 hour, 24 hours (default) or 7 days and a successful enrollment limit from one through the ceiling. Reveal its value only at issuance. Thereafter list note, first six characters, creator, creation and expiry times, uses, limit, status and Revoke.
- **FR-006**: Create a default token with each pool, valid seven days with no cumulative use limit. Rotate one day before expiry, retaining the previous token until expiry unless revoked. Apply capacity limits throughout. Immediately replace a revoked current default and never revive revoked tokens.
- **FR-007**: Revocation immediately prevents further admissions without disconnecting existing members. Offer separate bulk removal by most recent enrollment token in Agents.
- **FR-008**: Provide individual Copy actions for cloud-init, Kubernetes DaemonSet, systemd and Windows PowerShell service snippets. For token managers prefill the configured controller address, pool and current default token. Readers see redacted templates. Each working snippet enrolls and starts the ordinary inbound WebSocket agent using returned details, without requiring native enrollment support.
- **FR-009**: Accept secure scripted enrollment using only a pool-specific bearer token, without a user account, session or crumb. Accept optional name, hostname, operating system, architecture, Java version, labels, executor count and reported facts including cloud, instance type and image. Reject malformed input and nonpositive executor counts before making changes.
- **FR-010**: Check token scope, validity, remaining uses and capacity before calling inventory. After approval resolve identity, save membership, count one use and record success before returning name, connection secret, configured controller URL, WebSocket selection and working directory. Honor reverse proxies and TLS termination. Recheck limits and authorization at acceptance. Failed requests leave no partial member or consumed use.
- **FR-011**: Prefer requested name, then hostname, then pool name plus a hyphen and eight random hexadecimal characters. Replace invalid node-name characters with hyphens and enforce Jenkins naming rules. Retry generated collisions. Preserve history, workspace paths and statistics on authorized returns. Never adopt manually managed or cloud nodes.
- **FR-012**: An authorized move uses the new pool token and updates membership, enrollment time, token association, facts and settings together. Record both sides. A name alone grants no authority over another node.
- **FR-013**: Refresh labels on each enrollment from the union of pool, reported, inventory, operating system and architecture labels within authorized scope. Use requested executors when supplied, otherwise the pool default. Show ordinary agents in Nodes and allow only matching labeled jobs using existing expression rules.
- **FR-014**: Return a machine-readable error code and explanatory message. Distinguish invalid, expired, revoked or wrong-pool credentials (401), admission denial with reason (403), full pool or exhausted token (409), and required inventory unavailable (503). Report malformed requests as 400 and unresolved name conflicts as 409.
- **FR-015**: Support an optional HTTP or HTTPS admission service per pool, using instance proxy settings. Send the submitted details plus pool and token note and optionally a shared secret in the designated pool-secret header. Accept an explicit allow or deny decision from a successful 200 response with optional reason and labels. Follow permitted redirects within a total ten-second deadline. Default to refusal on timeout, unreachable service, invalid reply or unsuccessful status, with an explicit allow-on-failure option.
- **FR-016**: Test hook sends sample data without enrolling or spending a use. Show authorized operators the response status, headers and body with secrets masked. Apply the same administrator-approved destination restrictions to tests, live calls and every redirect. Never forward credentials to a different origin or expose controller-local services without explicit authorization.
- **FR-017**: Agents lists name, status, labels, executors, enrollment time, token note, image and last build. Maintainers and administrators can disconnect, remove, mark Keep and clear Keep within their pools. Automatically remove unkept agents after continuous offline time reaches retention.
- **FR-018**: Provide command-line operations `list-agent-pools`, `create-enrollment-token` (pool, uses, lifetime and note, printing the issued value), `revoke-enrollment-token` (pool and unique prefix) and `remove-pool-agent` (pool and name). Apply the same permissions and lifetime limits as the pages.
- **FR-019**: Offer JSON and XML pool views with depth one including permitted Agents, Tokens, Bootstrap and Activity data. Never export usable credentials. Restrict private facts, source addresses and hook diagnostics to pool operators. Render submitted values as data and redact secrets from logs and diagnostics.
- **FR-020**: Keep the latest 5,000 Activity entries per pool. Record enrollments with agent, token reference, note, creator, source address and facts, refusals with reasons, token creation, rotation and revocation, removals and moves. Record hook status and latency and the first 2 KB of non-successful or unparseable response bodies after redaction.
- **FR-021**: Expose enrollments per minute, refusals by reason, admission latency, membership per pool and elapsed time from enrollment to first build. Process simultaneous requests independently so a slow inventory check does not delay unrelated admissions.
- **FR-022**: Provide Swarm migration guidance mapping labels, name and executors to their enrollment equivalents. Require no new plugin or change to inbound access rules.

### Key Entities

- **Pool** groups agents under a unique name, owners, capacity, defaults and admission policy.
- **Enrollment token** belongs to one pool and carries issuer, note, validity, use history and revocation state. A pool has one current default.
- **Agent membership** links one ordinary node to its current pool, latest enrollment, reported facts and retention choice.
- **Admission decision** describes one attempted join, its outcome, reason and supplemental labels.
- **Activity entry** records a dated event, responsible person or machine and outcome for one pool.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Each supported boot template brings a prepared machine online and starts an available matching build within 60 seconds of boot without administrator intervention.
- **SC-002**: On the eight-vCPU reference controller, 300 eligible simultaneous joins to one adequately sized pool finish within 60 seconds. With one ten-second inventory delay, other approved machines can finish before it returns.
- **SC-003**: Without inventory checks, the 95th percentile elapsed enrollment time is below 500 milliseconds on the reference controller.
- **SC-004**: Every successful enrollment in the retained audit window identifies its token and responsible creator. Concurrent last-use and last-slot trials produce zero excess admissions.
- **SC-005**: Each beta partner's team lead can independently issue a credential, enroll a machine, verify routing and retire it. Median partner time from provisioning request to available agent falls below two minutes by May 2027.
- **SC-006**: Monthly provisioning support tickets fall 50% against the pre-release monthly average six months after LTS. Within one year of LTS, 30% of baseline Swarm users have migrated.

## Assumptions

- The seven-day maximum takes precedence over the conflicting non-expiring command-line option. Reject zero lifetime. Omitted uses default to one. Attribute automatic rotations to the system and retain the original pool creator as the responsible issuer.
- One-time display applies to ordinary tokens. The reusable default is available repeatedly only to token managers through Bootstrap. Read access permits inspection of sanitized examples and history.
- For fresh disks, the same pool token authority plus an offline matching pool member permits replacement. An online member requires verified continuity. Cross-pool moves require prior source-owner authorization for that host and destination or administrator approval. A same-pool return consumes a use but no extra slot, even at capacity. Lowering a ceiling never evicts members.
- Administrators reserve sensitive labels and node names across all label sources, including implicit node labels. Reject unauthorized claims. Administrator-approved service destinations may include internal inventory systems. These boundaries protect existing jobs and controller resources while allowing delegated maintenance.
- Pool names are stable and descriptions administrator-managed. Enrollment defaults apply at the next join, retention changes at the next evaluation. Utilization measures busy executor time divided by available online executor time, with no data shown when none were online.
- Boot timing assumes a prepared image, reachable controller, available capacity and queued matching work. Existing inbound WebSocket connectivity is required. Native enrollment in Remoting 3300 is optional.
- Defer cost estimates, maintenance mode, Ansible examples and job label autocomplete. Folder ownership, alternative cloud identity, concurrent-build quotas, machine provisioning, autoscaling decisions and cloud plugin replacement remain outside v1.
