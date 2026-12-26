# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Agent Pools & Self-Enrollment PRD v1.2

Teams need externally launched machines to start building within a minute of boot without storing a Jenkins user credential in an image or opening an administrator ticket for each machine.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate a fleet and run its first build (Priority: P1)

An administrator gives Helix control of a 40-agent pool. A team lead copies startup instructions into a launch template and a new machine joins on boot.

**Why this priority**: This removes manual node creation while retaining central control of capacity.

**Independent Test**: Start with an empty controller, create the pool and boot a prepared machine with a matching build queued.

**Acceptance Scenarios**:

1. **Given** the Helix group maintains the pool, **When** a member edits labels and attempts to raise the ceiling, **Then** labels change immediately and the ceiling stays at 40.
2. **Given** valid startup instructions, **When** a machine reports Linux and Docker support, **Then** it appears online under Nodes and can run matching Freestyle and Pipeline builds while unrestricted jobs stay off it.
3. **Given** a populated pool, **When** its administrator deletes it, **Then** its agents disappear, connections close and every outstanding token stops working.

### User Story 2 - Control and audit admission (Priority: P1)

A maintainer issues a single-use Windows installer token and requires inventory approval.

**Why this priority**: Teams need to limit who joins and identify who authorized a machine.

**Independent Test**: Use a test inventory service and one token to attempt a denied enrollment, an approved enrollment and a repeat.

**Acceptance Scenarios**:

1. **Given** an unknown host, **When** inventory denies it, **Then** the machine receives the reason and the token remains unused.
2. **Given** approval with a rack label, **When** the machine joins, **Then** it gains that label, Activity identifies the issuer and a second use fails.
3. **Given** active agents, **When** a maintainer revokes their token, **Then** they remain connected until explicitly removed or disconnected through normal operations, and new attempts fail immediately.

### User Story 3 - Rebuild, promote and retire machines (Priority: P2)

An operator rebuilds a host with a new image, promotes it to production and retires unused machines.

**Why this priority**: Reusing identity preserves history and prevents abandoned entries consuming capacity.

**Independent Test**: Use two prepared pools and a retained offline machine with a previous build.

**Acceptance Scenarios**:

1. **Given** the same authorized host name, **When** the rebuilt machine reports CUDA 12, **Then** one node retains its history and paths, gains cuda12 and drops obsolete capabilities.
2. **Given** an authorized transfer, **When** the machine joins production with its token, **Then** membership changes once and both pools record the move.
3. **Given** two offline agents and one marked Keep, **When** retention elapses, **Then** only the unmarked agent is removed.

### User Story 4 - Find capacity for a job (Priority: P2)

A developer checks offered labels and utilization before choosing a job expression.

**Why this priority**: Developers need to find eligible machines without receiving fleet management rights.

**Independent Test**: Sign in with Overall/Read alone and compare pool details with a known fleet.

**Acceptance Scenarios**:

1. **Given** 12 online agents and a ceiling of 30, **When** the developer opens Overview, **Then** it shows 12/30, offered labels and the previous day's utilization.
2. **Given** the same reader, **When** they inspect expanded reports or Bootstrap, **Then** they see no usable credential and cannot change pool settings.

### Edge Cases

- Concurrent requests for the final slot or final use yield exactly one success. Revocation, expiry or deletion during a slow approval prevents a later success.
- A full pool rejects additions but permits a verified return with no net growth. Lowering a ceiling below membership blocks growth without evicting agents.
- Invalid or empty normalized names, ambiguous token prefixes and nonpositive executor counts fail without changing state. A collision with an unrelated node never reveals its connection details.
- A failed move leaves the source unchanged. Reconnection before retention expires cancels removal. After removal a fresh enrollment has no history guarantee.
- At a hook timeout, apply the selected failure policy. Explicit refusal always wins over permission to proceed on service failure.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Jenkins MUST provide instance-wide Agent Pools under Manage Jenkins, linked from Nodes and the dashboard sidebar. Start empty and enabled by default. The administrator disable setting MUST hide pool features and prevent pool operations including enrollment.
- **FR-002**: Only Overall/Administer MAY create or delete pools, set the agent ceiling and assign user or group maintainers. Require a unique URL-safe name and positive ceiling. Deletion MUST disconnect and remove all members and revoke all tokens.
- **FR-003**: Administrators and assigned maintainers MUST be able to edit description, space-separated labels, executors per agent (default 1), remote root (default `/home/jenkins/agent` or `C:\jenkins\agent` on Windows), offline retention (default 10 minutes) and admission settings without restart. Pool settings, membership, tokens, usage and activity MUST survive restart.
- **FR-004**: Overall/Read MUST grant list, Overview, Agents, Bootstrap and Activity access. Overview MUST show configured and effective labels, online count against ceiling and executor utilization over 24 hours. Restrict Tokens and Settings to pool maintainers and administrators. Preserve existing Computer Configure, Connect, Disconnect and Delete rights on individual nodes.
- **FR-005**: Maintainers and administrators MUST be able to issue tokens with a note, lifetime of 1 hour, 24 hours (default) or 7 days and a successful enrollment limit from 1 through the ceiling (default 1). Reveal issued values once. Subsequently list note, first six characters, creator, creation and expiry times, uses, limit, status and Revoke.
- **FR-006**: Each new pool MUST receive a seven-day default token with no cumulative use limit, subject to pool capacity. Rotate 24 hours before expiry, accepting the predecessor until expiry unless revoked. Replace a revoked current default immediately. Retain issuer and rotation provenance.
- **FR-007**: Revocation MUST immediately prevent new use without disconnecting existing agents. Authorized operators MUST be able to remove current members enrolled with a selected token in one action.
- **FR-008**: Bootstrap MUST offer individually copyable cloud-init, Kubernetes DaemonSet, systemd and Windows PowerShell service instructions using the configured controller address and pool. Authorized token managers receive the current default token prefilled. Each example MUST enroll and start the inbound agent using returned details without requiring native enrollment support.
- **FR-009**: A machine MUST be able to submit a secure, scriptable enrollment using only a pool bearer token, without a user, session or form crumb. Accept optional requested name, hostname, operating system, architecture, Java version, labels, executor count and reported facts including image, cloud and instance type.
- **FR-010**: Check token ownership, validity, remaining uses and capacity before admission. After approval resolve identity, save membership, count exactly one use and record success before returning name, connection secret, configured controller address, WebSocket selection and working directory. Refusals MUST consume neither capacity nor uses and return no connection secret.
- **FR-011**: Return a machine-readable code and message for invalid, expired, revoked or wrong-pool credentials (401), explicit hook denial with reason (403), exhausted uses or full pool (409), and required admission service failure (503). Distinguish invalid input (400) and identity conflicts (409).
- **FR-012**: Prefer requested name, then hostname, then pool name followed by a hyphen and eight random hexadecimal characters. Replace invalid Jenkins name characters with hyphens. Authorized returns MUST reuse the node, build history, workspace paths and statistics. Authorized destination-token moves MUST refresh membership and record both sides.
- **FR-013**: On each enrollment replace prior assigned labels with the union of pool, machine, hook, operating system and architecture labels. Use requested executors when supplied, otherwise the pool default. Members MUST use existing inbound WebSocket connections, normal agent access rules and exclusive label matching for both Freestyle and Pipeline.
- **FR-014**: Maintainers MUST be able to configure an optional HTTP or HTTPS inventory check with an optional shared secret. Send reported enrollment data, pool and token note, excluding credentials other than the configured hook secret. Honor controller proxy settings and permitted redirects within a total 10-second timeout. Accept an explicit approval with optional labels or denial with reason. Default to refusal on unavailable or invalid answers, with a per-pool option to allow.
- **FR-015**: Test hook MUST send sample data without creating a member or consuming a use and show response status, headers and body with secrets masked. Apply the same controller outbound restrictions to tests, live calls and redirect destinations. Never forward a shared secret to another origin.
- **FR-016**: Agents MUST show name, status, labels, executors, enrollment time, token note, image and last build. Maintainers and administrators MUST be able to disconnect, remove or mark members Keep. Remove unkept members after continuous offline time reaches retention.
- **FR-017**: Command-line users MUST be able to list pools, issue a token with uses, lifetime and note and receive its value, revoke by unique prefix and remove a named pool member under the same permissions as the pages.
- **FR-018**: Provide read-only JSON and XML pool reports with expanded detail at depth one covering Agents, Tokens, Bootstrap and Activity subject to the same access and masking rules. Never include connection or hook secrets in reports or activity.
- **FR-019**: Retain the latest 5,000 events per pool. Record enrollments with agent, token identifier, note, creator, source address and facts, refusals with reasons, token creation and revocation, removals, moves and hook status and latency. Include up to the first 2 KB of sanitized failed or unreadable hook responses for maintainers. Restrict sensitive diagnostics to authorized operators.
- **FR-020**: Expose enrollments per minute, refusals by reason, hook latency, membership per pool and time to first build. Support reverse proxies and TLS termination using the configured public address.
- **FR-021**: Provide Swarm migration guidance mapping labels, name and executor options to their enrollment equivalents. Require no additional plugin or change to existing agent transport.

### Key Entities

- **Pool** owns capacity, maintainers, defaults, admission policy, tokens and activity. Each retained member occupies one slot regardless of executor count.
- **Enrollment token** belongs to one pool and carries issuer, lifetime, usage and revocation history. A default token also belongs to a rotation sequence.
- **Membership** links one node to its current pool, most recent enrollment token, time, reported facts and Keep choice.
- **Activity event** records a timestamped outcome and its actor or machine, with related token and pool references where applicable.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In each of the four supported startup environments a prepared machine starts a queued matching build within 60 seconds of boot without administrator intervention.
- **SC-002**: On the eight-virtual-CPU reference controller, 300 simultaneous eligible machines join one sufficiently sized pool within 60 seconds. With one approval delayed ten seconds, the other 299 can finish before that approval returns.
- **SC-003**: Without admission checks the 95th percentile time from enrollment submission to receipt of connection details is below 500 milliseconds.
- **SC-004**: In acceptance trials every successful enrollment can be traced to its token and responsible issuer within retained activity. No concurrent trial exceeds a token limit or pool ceiling.
- **SC-005**: Each design partner's team lead can independently issue and revoke a token and remove its agents without administrator help. Across partners median time from machine request to online agent falls below two minutes by May 2027.
- **SC-006**: Six months after the long-term release, provisioning tickets fall by at least 50% against the preceding equal pre-release period. Within one year at least 30% of surveyed existing Swarm users have migrated.

## Assumptions

- The universal seven-day maximum takes precedence over the conflicting non-expiring command-line option. Zero lifetime is rejected. Only the automatically managed default is repeatedly revealable, exclusively to token managers. Other readers get masked examples. Automatic rotations retain the originating administrator and identify system action.
- A name identifies a candidate, not proof of ownership. A fresh disk can return through trusted inventory confirmation or prior owner authorization. Moves require source authorization plus the destination token. Manual, cloud-managed and built-in nodes cannot be claimed. These safeguards qualify the PRD's name-only reuse and token-only promotion examples.
- Labels route jobs across the controller. Existing protected routing restrictions must hold for every label source. A pool alone does not isolate workloads. Administrators must authorize use of restricted labels such as release-signing before pool agents can advertise them.
- Changes govern subsequent enrollments immediately. Existing agents refresh capabilities on re-enrollment. Offline members count until removed. Utilization means busy executor time divided by online executor time, shown as unavailable with no online time.
- Boot trials assume installed prerequisites, reachable services and a ready matching job. The separate native enrollment shortcut is optional. Adoption is measured from the first weekly release.
- Defer cost estimates, maintenance mode, Ansible examples and job label suggestions. Folder scope, cloud identity credentials, concurrent build quotas, provisioning decisions and cloud plugin replacement are outside this release.
