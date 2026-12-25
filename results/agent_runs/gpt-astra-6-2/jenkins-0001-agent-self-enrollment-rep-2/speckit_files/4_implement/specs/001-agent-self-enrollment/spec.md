# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Agent Pools & Self-Enrollment PRD v1.2

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate a fleet and run its first build (Priority: P1)

An administrator gives the Helix build-infrastructure group a 40-agent pool. Its lead copies a bootstrap snippet into the team's image. A new VM joins and runs a queued build without anyone creating a node by hand.

**Why this priority**: This removes the administrator from the critical path for every new machine.  
**Independent Test**: Start with an empty controller, a team group, one VM and a queued job restricted to an approved GPU label.

**Acceptance Scenarios**

1. **Given** the new pool, **when** a group member changes its labels and copies a bootstrap snippet, **then** the snippet enrolls the VM and the Nodes page shows it online with the configured work directory.
2. **Given** that VM is idle, **when** a matching Freestyle or Pipeline build is queued, **then** it can run there. An unrestricted job stays queued if only pool agents are available.
3. **Given** the team lead owns only this pool, **when** they attempt to raise its ceiling or manage another team's tokens, **then** Jenkins denies the action.

### User Story 2 - Issue and retire fleet credentials (Priority: P1)

A maintainer issues a one-use token for a Windows installer and uses the rotating default token for a launch template.

**Why this priority**: Teams need to limit who can enroll and trace which machines used a credential.  
**Independent Test**: Issue two credentials in a populated pool and compare the effects of exhaustion, rotation and revocation.

**Acceptance Scenarios**

1. **Given** a one-use token, **when** two installers enroll concurrently, **then** exactly one succeeds and Activity identifies the credential and its creator.
2. **Given** a scheduled rotation, **when** a maintainer copies a new snippet, **then** it contains the successor token and the previous snippet works until its token expires or is revoked.
3. **Given** a revoked token, **when** the maintainer removes its agents, **then** only current pool members last enrolled with that token are removed. Revocation alone leaves connections intact.

### User Story 3 - Rebuild or promote a known host (Priority: P2)

An SRE rebuilds a host with an updated image, then promotes it from staging into production.

**Why this priority**: Stable node identity preserves operational history as fleets change.  
**Independent Test**: Re-enroll a known offline host with a new image, then with an authorized destination token.

**Acceptance Scenarios**

1. **Given** an independently identified returning host, **when** its new image reports an approved CUDA label, **then** its existing node keeps its history and workspace path and becomes eligible for the new label.
2. **Given** an authorized move with destination capacity, **when** enrollment succeeds, **then** one node belongs to the destination and both pools record the move.
3. **Given** an offline member, **when** its retention interval elapses, **then** Jenkins removes it unless a maintainer has marked it Keep.

### User Story 4 - Admit inventory-approved machines (Priority: P2)

A maintainer connects the pool to the team's inventory service to check membership and add location labels.

**Why this priority**: Teams with inventory controls need an admission decision before a host can take work.  
**Independent Test**: Configure a sample service that approves, refuses or times out for selected hosts.

**Acceptance Scenarios**

1. **Given** an approved host, **when** inventory supplies an authorized rack label, **then** the enrolled host offers that label.
2. **Given** an explicit refusal, **when** the host requests admission, **then** it receives the reason and consumes neither capacity nor a token use.
3. **Given** one slow inventory lookup, **when** a second host receives a prompt approval, **then** its enrollment can finish before the first lookup returns.

### User Story 5 - Find build capacity (Priority: P2)

A developer inspects available labels, online agents and utilization before choosing a job's label expression.

**Why this priority**: Existing job routing delivers value only when teams can discover suitable machines.  
**Independent Test**: Sign in with Overall/Read and inspect a pool with known labels and a mix of online and offline agents.

**Acceptance Scenarios**

1. **Given** 12 online agents and a ceiling of 30, **when** the developer opens Overview, **then** it shows 12/30, the offered labels and the last day's executor utilization.
2. **Given** the same reader, **when** they inspect the pool through a dashboard export, **then** they see equivalent authorized data without reusable credentials.

### Edge Cases

- Concurrent requests for the last slot or use can produce at most one new allocation. Refusals leave membership, connection details and usage counts untouched. Revocation or deletion during an inventory check takes effect before admission completes.
- An offline retained node occupies capacity. A verified return to its own pool consumes a successful use but needs no extra slot. A failed move preserves the source membership.
- A name collision after normalization requires the same ownership check as an exact match. A collision with the controller, a manually managed node or an unverified host must yield a conflict without disclosing connection details.
- Malformed enrollment data, including nonpositive executor counts, receives a validation error before any node change. An ambiguous token prefix cannot revoke multiple tokens.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001 — Pool administration.** Manage Jenkins → Agent Pools must start empty. Overall/Administer can create, edit and delete instance-wide pools with unique URL-safe names, descriptions, space-separated labels, positive executor counts (default 1), remote roots (default `/home/jenkins/agent` or `C:\jenkins\agent` on Windows), positive agent ceilings, offline retention in minutes (default 10), optional admission hooks and named user/group maintainers. Only administrators set ceilings and maintainers. Changes apply without a restart.
- **FR-002 — Discovery.** Link Agent Pools from Nodes and the dashboard side panel. The pool page at `/manage/agent-pools/<pool>/` offers Overview, Agents, Tokens, Bootstrap, Activity and Settings according to permissions. Overview shows offered labels, online/ceiling and busy executor time as a fraction of available executor time over the last 24 hours.
- **FR-003 — Ownership.** Overall/Read grants discovery and read access to Overview, Agents, Activity and Bootstrap instructions. Administrators and the pool's maintainers manage its tokens, credential-bearing snippets, labels, executors, root, retention, hook, and agents. Existing Computer permissions continue to govern ordinary node operations. Pool deletion disconnects and removes every member, including kept agents, and revokes every pool token.
- **FR-004 — Issuance.** Tokens carry a note, issuing identity, creation/expiry times and successful-use count. A maintainer chooses 1 hour, 24 hours (default) or 7 days and a maximum from 1 through the ceiling. Show the full manually issued value once. Thereafter show the note, first six characters, creator, times, uses and Revoke control on Tokens.
- **FR-005 — Default token.** Create a seven-day default token with the pool. Its lifetime use count is unlimited, subject to available pool capacity. Rotate it one day before expiry. Record the initiating administrator and identify automatic rotations. Previous generations expire on their original schedules. Explicit revocation takes effect immediately, including during overlap. Replace a revoked current default for future snippets.
- **FR-006 — Bootstrap.** Offer copyable cloud-init, Kubernetes DaemonSet, systemd and Windows service (PowerShell) examples. For authorized maintainers and administrators, each contains the configured controller URL, pool and current default token. Each enrolls over HTTPS and starts the ordinary inbound WebSocket agent with the returned connection details and work directory.
- **FR-007 — Admission request.** Accept a JSON POST to `/agent-pools/<pool>/enroll` with a pool-scoped bearer token. A machine needs no Jenkins account, browser session or crumb. Accept optional requested name, hostname, OS, architecture, Java version, labels, executor count and named inventory facts such as cloud, instance type and image.
- **FR-008 — Result.** Check token validity and uses, available capacity and configured admission policy before admitting the machine. A successful enrollment durably records membership, one token use and Activity and returns name, node secret, configured controller URL, WebSocket enabled and workDir. Reverse proxies and TLS termination must work with the configured root URL. Concurrent admissions must preserve these guarantees without serializing unrelated machines behind a slow hook.
- **FR-009 — Identity.** Prefer requested name, then hostname, then pool name followed by a hyphen and eight random hex digits. Replace invalid node-name characters with hyphens. A verified returning machine keeps its node, history, workspace paths and statistics. Refresh its membership, facts, labels and executor count. Permit authorized transfers between pools and record both sides.
- **FR-010 — Scheduling.** Combine pool labels, approved machine and hook labels, OS and architecture. Refresh on each enrollment, dropping obsolete contributions. Administrators bound the routing labels each pool may offer, including implicit node-name labels. Within that scope maintainers and images can change capabilities without editing individual nodes. Use the requested executor count when supplied, otherwise the pool default. Pool nodes run only jobs whose label expressions match, using ordinary Freestyle and Pipeline routing.
- **FR-011 — Refusals.** Return JSON with a stable error code and explanatory message. Invalid, wrong-pool, expired or revoked credentials receive 401. Explicit hook refusals receive 403 with the reason. Exhausted credentials, full pools and identity collisions receive 409. Required but unavailable hooks receive 503. Malformed requests receive 400.
- **FR-012 — Admission hook.** Maintainers can configure an HTTP(S) inventory URL, optional shared secret sent as `X-Jenkins-Pool-Secret`, and an unavailable-service policy (default refuse, optionally allow). Use controller proxy settings. POST the enrollment data plus pool and token note. A valid 200 reply gives an allow decision, optional reason and labels. Treat timeouts (10 seconds total), invalid replies and unsuccessful status codes as unavailable. Follow permitted redirects, checking destination policy on each hop. Send shared secrets only to their designated trusted destination over HTTPS.
- **FR-013 — Hook diagnostics.** Test hook sends a sample without enrolling a host or consuming a use. Display status, sanitized headers and body to authorized maintainers. Apply the same administrator-controlled destination restrictions to tests and live calls, including redirects. Credentials and sensitive response content must be redacted from diagnostics, logs and exports.
- **FR-014 — Agent operations.** List name, status, labels, executors, enrollment time, token note, image fact and last visible build. Maintainers can disconnect, remove, mark Keep, clear Keep or remove members enrolled with a selected token. Measure retention from the start of uninterrupted offline time. Reconnection cancels pending removal.
- **FR-015 — Automation.** Support `list-agent-pools`, `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]` (print the new token once), `revoke-enrollment-token <pool> <token-prefix>` and `remove-pool-agent <pool> <agent>`. Apply the same permissions as the UI. Expose authorized pool page data in JSON and XML under the pool's management URL at `api/json` and `api/xml`. Depth 1 includes authorized Agents, Tokens, Bootstrap and Activity data. Exports omit credential values.
- **FR-016 — Audit and metrics.** Retain the most recent 5,000 events per pool across restarts. Record successful admissions with agent, token identifier, note, creator, source IP and reported facts. Record refusals and reasons, hook status and latency, token creation/rotation/revocation, removals and transfers. For unsuccessful or unparseable hook replies retain up to the first 2 KB of sanitized diagnostic content, visible only to authorized operators. Measure enrollments per minute, refusals by reason, hook latency, pool sizes and time to first build.
- **FR-017 — Delivery.** Ship enabled in core with no new plugin prerequisite. Setting `jenkins.agentpools.enabled=false` hides the feature and disables its entry points. Document Swarm migration for labels, name and executors. All snippets must work with separate enrollment and agent startup before the optional Remoting 3300 enrollment command is available.

### Key Entities

- **Pool** — An instance-level team fleet with owners, operating settings, allowed capabilities and a capacity limit.
- **Enrollment token** — A credential issued for one pool with an accountable creator, expiry, revocation state and usage history.
- **Pool membership** — An ordinary inbound agent's current pool, verified machine identity, latest enrollment credential, timestamp, facts and retention choice.
- **Admission decision** — The inventory service's answer for one enrollment, including a reason and any authorized location or capability labels.
- **Activity entry** — A time-ordered record linking a pool operation to its actor, credential or machine and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A prepared host starts a waiting matching build within 60 seconds of boot with no administrator action.
- **SC-002** On an eight-vCPU reference controller with capacity available, all 300 concurrent admissions to one pool complete within 60 seconds. Without a hook, the 95th percentile enrollment time is below 500 ms.
- **SC-003** A team lead can bootstrap a fleet, revoke its credential and remove its members using only pool-level authority and Overall/Read. Every successful admission can be traced to its issuing identity within the retained activity window.
- **SC-004** Design partners achieve a median time to an available agent below two minutes by May 2027. Six months after LTS, monthly provisioning tickets fall by 50% against the pre-release monthly average. Within a year of release, 30% of baseline Swarm users have migrated.

## Assumptions

- The universal seven-day expiry limit takes precedence over the conflicting CLI exception. Reject TTL zero. Omitted manual use limits default to one. Default-token rotation preserves attribution to the administrator who established the pool.
- Overall/Read permits viewing example templates with token placeholders. Only a pool operator can copy its live default token. Ordinary issued tokens remain show-once. General-purpose exports use placeholders even for operators.
- A pool token authorizes joining a pool. Reusing an existing identity requires independent proof of host continuity, such as trusted inventory identity surviving a disk rebuild. A transfer additionally requires source-owner or administrator authorization and a valid destination credential. An operator can preauthorize promotion before an image change.
- Administrator-approved label scopes and hook destinations bound delegated authority. An unapproved routing label or conflicting implicit name causes refusal. A team can preauthorize an image capability family so an image update needs no per-host edit. Hook diagnostics respect existing visibility of jobs, inventory and credentials.
- Capacity counts distinct retained members. Successful same-pool returns can proceed at capacity. Lowering a ceiling below current membership prevents growth and leaves existing agents connected.
- V1 defers cost estimates, maintenance mode, Ansible snippets and job-editor label suggestions. Folder scope, alternative cloud identity enrollment credentials, concurrent-build quotas, provisioning decisions and remoting protocol changes are outside this release. Existing cloud plugins continue to serve controller-launched fleets.
- Performance acceptance assumes healthy prepared hosts, network connectivity, a waiting eligible build for the boot test and sufficient capacity and token uses for the burst test. Rollout targets are the February 2027 weekly and May 2027 LTS.
