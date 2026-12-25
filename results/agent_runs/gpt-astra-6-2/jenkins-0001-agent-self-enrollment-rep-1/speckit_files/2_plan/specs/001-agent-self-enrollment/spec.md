# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: Existing checkout (detached HEAD)

**Created**: 2026-12-24

**Status**: Draft for planning

**Input**: Approved PRD v1.2. Teams own instance-level build-agent pools. A machine launched by the team can join its pool and take its first matching job without a Jenkins administrator creating a node.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate a fleet and run its first build (Priority: P1)

An administrator gives the Helix build-infra group a 40-agent pool. Its maintainer copies a bootstrap snippet into a launch template. A new GPU machine joins and picks up a waiting build.

**Why this priority**: This replaces the administrator ticket on every machine launch.

**Independent Test**: Start with an empty controller, create the pool, boot one machine and queue labeled and unlabeled jobs.

**Acceptance Scenarios**:

1. **Given** a team member named through its maintainer group, **when** they change executor defaults, **then** new enrollments use the change immediately and only an administrator can raise the ceiling.
2. **Given** a valid bootstrap token, **when** the image reports its authorized CUDA capability, **then** the agent appears under Nodes and can run matching Freestyle and Pipeline jobs. An unlabeled job stays queued if this is the only available agent.
3. **Given** a reader choosing a job label, **when** they open the pool from Nodes or the dashboard, **then** they can see offered labels, online capacity and utilization without gaining enrollment authority.

### User Story 2 - Issue and retire enrollment credentials (Priority: P1)

A maintainer enrolls one Windows machine with a single-use token and uses a rotating default credential for the autoscaling group.

**Why this priority**: Teams need to limit and attribute admission without distributing a user account.

**Independent Test**: Create a single-use token, submit two concurrent enrollments, inspect Activity, then revoke a separate active token.

**Acceptance Scenarios**:

1. **Given** one use remaining, **when** two eligible machines enroll, **then** exactly one joins and its activity identifies the token and creator.
2. **Given** a connected machine, **when** its token is revoked, **then** its connection continues, new enrollments using the token fail, and the maintainer can remove agents associated with that token.
3. **Given** the default token enters its last day, **when** a maintainer copies a fresh snippet, **then** it contains the successor and both versions work until the older token expires or is revoked.

### User Story 3 - Admit inventory-approved machines at scale (Priority: P2)

Brightline checks each boot against its inventory. The maintainer tests the service before enabling it and can explain a refused enrollment.

**Why this priority**: Regulated teams need a decision per machine and operators need to diagnose delayed scale-outs.

**Independent Test**: Configure an inventory service with allowed, denied and delayed responses and enroll distinct machines concurrently.

**Acceptance Scenarios**:

1. **Given** an approved machine, **when** inventory supplies an authorized rack label, **then** the node gains that label. An explicit denial returns the inventory reason and consumes no use.
2. **Given** one delayed decision, **when** other machines obtain immediate approvals, **then** they complete independently. A timed-out decision follows the pool’s configured failure policy.
3. **Given** a sample hook test, **when** the service responds, **then** the maintainer can inspect the sanitized response and the pool gains no agent.

### User Story 4 - Rebuild, promote and retire a machine (Priority: P2)

An SRE keeps a host’s history across a rebuild, moves it from staging to production and retires abandoned agents.

**Why this priority**: Frequent image changes should preserve build history and release unused capacity.

**Independent Test**: Re-enroll an identified host, promote it into a second pool, then take it offline past retention.

**Acceptance Scenarios**:

1. **Given** an existing pool agent, **when** the same verified host returns with an updated image, **then** one node retains its history and workspace paths, and obsolete reported labels disappear.
2. **Given** a verified host authorized to leave staging, **when** it enrolls with a production token and capacity is available, **then** both pools record the move and only production counts the agent.
3. **Given** two offline agents with the same retention period, **when** that period elapses, **then** only the agent marked Keep remains.

### Edge Cases

- A full pool accepts a verified refresh of an existing member because membership does not grow. Offline and kept agents still count toward its ceiling. A refused move leaves the original membership intact.
- A requested name can collide after normalization. A collision with an unrelated agent, including a manually managed node or the built-in node, must leave the existing identity and connection credentials untouched.
- Concurrent requests at the last available place, concurrent revocation, and pool deletion during a hook call must respect the limits and authority in effect at admission. A failed enrollment leaves no partial membership, consumed use or usable connection details.
- An ambiguous token prefix cannot revoke multiple tokens. A disconnected agent that reconnects before retention expires keeps its node.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Administrators can create, edit and delete uniquely named, URL-safe pools under Manage Jenkins → Agent Pools. Each has a description, space-separated labels, executors per agent (default 1), remote root (default `/home/jenkins/agent` or `C:\jenkins\agent` on Windows), agent ceiling, offline retention (default 10 minutes), optional admission hook and named user or group maintainers. Only administrators control the ceiling and maintainer list.
- **FR-002** — Pool agents appear in Nodes and use exclusive scheduling. Existing Jenkins label expressions determine eligibility for both Freestyle and Pipeline builds.
- **FR-003** — Provide Overview, Agents, Tokens, Bootstrap, Activity and Settings at `/manage/agent-pools/<pool>/`, with Agent Pools links on Nodes and the dashboard. Overview shows offered labels, online count against ceiling and executor utilization over the preceding 24 hours. Overall/Read allows discovery and inspection of Overview, Agents, Bootstrap and Activity. Restrict management controls and sensitive fields to their authorized audience.
- **FR-004** — Deleting a pool disconnects and removes all its agents and revokes every outstanding pool token, including overlapping defaults.
- **FR-005** — Maintainers and administrators can issue a token with a note, 1-hour, 24-hour (default) or 7-day expiry, and an enrollment limit from one through the ceiling. Reject invalid limits and lifetimes.
- **FR-006** — Reveal an issued custom token in full once. Afterwards its authorized listing shows note, first six characters, creator, creation and expiry times, uses and Revoke.
- **FR-007** — Create a seven-day default token with each pool. It has no cumulative use limit, while the pool ceiling still applies. Rotate one day before expiry, preserving the predecessor until its expiry unless revoked. Record the pool creator as sponsor and distinguish automated rotations.
- **FR-008** — Revocation takes effect immediately for future admissions. Existing agents stay connected. Maintainers can explicitly remove current members enrolled with the selected token from Agents.
- **FR-009** — Bootstrap offers copyable cloud-init, Kubernetes DaemonSet, systemd and Windows PowerShell service snippets. Authorized maintainers receive the configured controller URL, pool and current default token pre-filled. Readers see the same instructions with a credential placeholder.
- **FR-010** — Each snippet enrolls over HTTPS and starts the existing inbound WebSocket agent using the returned settings. It works without a Jenkins user, browser session, crumb or new agent launcher release.
- **FR-011** — Accept a bearer pool token and JSON at `POST /agent-pools/<pool>/enroll`. Accept requested name, hostname, OS, architecture, Java version, capability labels, executor count and reported facts such as cloud, instance type and image. Reject malformed requests before changing membership.
- **FR-012** — Verify token scope, expiry, revocation, remaining uses, pool capacity and any required admission decision. On success persist the agent, charge one use, record the event and return its name, connection secret, configured controller URL, WebSocket selection and work directory. All limits hold across concurrent admissions and restarts.
- **FR-013** — Prefer requested name, then hostname, then the pool name followed by a hyphen and eight random hexadecimal characters. Replace characters invalid in Jenkins node names with hyphens and validate the result.
- **FR-014** — A verified returning machine keeps its node identity, history, workspace paths and statistics. Refresh its enrollment metadata, effective labels and executors. Possession of a pool token and knowledge of a node name alone cannot establish ownership.
- **FR-015** — A verified pool machine can move with a destination token and source authorization. On success the node belongs to exactly one pool and both histories identify the move.
- **FR-016** — Refresh effective labels from pool labels, machine capabilities, OS, architecture and hook labels on each enrollment, subject to the pool’s authorized routing labels. Teams can update image capabilities within that scope without editing Jenkins for each image. Administrators control which labels each pool may offer, including through agent names that act as labels.
- **FR-017** — Use a positive requested executor count when supplied, otherwise the pool default.
- **FR-018** — Enrollment failures return JSON error code and message. Return 401 for an unknown, wrong-pool, expired or revoked token, 403 for a hook denial with its reason, 409 for exhausted uses, a full pool or an identity conflict, 400 for invalid input and 503 when a required hook is unavailable.
- **FR-019** — Agents shows each member’s name, status, labels, executors, enrollment time, token note, image fact and last build. Maintainers may disconnect or remove their own pool’s members. Preserve existing node-specific Configure, Connect, Disconnect and Delete permissions for their respective node operations.
- **FR-020** — Remove agents continuously offline for the configured retention interval unless a maintainer marks them Keep. Apply pool configuration changes without restarting Jenkins.
- **FR-021** — Support `list-agent-pools`, `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`, `revoke-enrollment-token <pool> <token-prefix>` and `remove-pool-agent <pool> <agent>` with the same authorization as the corresponding page action. Creation prints the token once.
- **FR-022** — Expose pool page data at the pool’s `api/json` and `api/xml`. Depth one includes authorized Agents, Tokens, Bootstrap and Activity data. Enforce the same field visibility as the corresponding tabs at every depth.
- **FR-023** — Maintainers can configure an HTTP or HTTPS inventory hook and optional shared secret sent in `X-Jenkins-Pool-Secret`. Send enrollment fields plus pool and token note via POST, honoring instance proxy and administrator outbound-destination policy at every hop. Follow permitted redirects without forwarding credentials to a different origin. A valid 200 decision supplies allow/deny, optional reason and additional labels. Apply a ten-second total timeout. For unavailable or invalid responses, refuse by default or allow if configured. An explicit denial always refuses.
- **FR-024** — Test hook sends a sample enrollment under the same outbound policy and presents status, headers and body to authorized maintainers. Redact secrets and render external content as inert text in test results and Activity.
- **FR-025** — Retain the latest 5,000 Activity entries per pool. Record successful enrollments with agent, token note, creator, source IP and facts, refusals with reason, hook status and latency, token creation and revocation, removals and moves. Keep up to the first 2 KB of sanitized response body for failed or unreadable hook answers for maintainer diagnostics. Exclude credential values from logs and reader-visible diagnostics.
- **FR-026** — Report enrollments per minute, refusals by reason, hook latency, membership per pool and elapsed time from enrollment to first build.
- **FR-027** — Ship in core, enabled by default with an initially empty list. Setting `jenkins.agentpools.enabled=false` hides pool surfaces and disables pool commands and enrollment. Use the configured external controller URL behind reverse proxies and TLS termination.
- **FR-028** — Provide Swarm migration guidance mapping `-labels`, `-name` and `-executors` to the corresponding enrollment fields. Require no new plugin or remoting protocol change.

### Key Entities

- **Pool** — The instance-level team fleet, its capacity, admission policy, routing scope, operating defaults and maintainers.
- **Enrollment token** — A pool-scoped admission credential associated with a creator, note, expiry, usage and revocation state.
- **Pool membership** — The association of a Jenkins node with its current pool, machine identity, enrolling token, enrollment time, facts and Keep status.
- **Admission decision** — An inventory service’s decision about one request, with a reason and optional routing labels.
- **Activity entry** — A timestamped event in a pool’s bounded history that explains who or what changed its state.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — A prepared machine boots, joins and starts an available matching job within 60 seconds, with zero administrator actions after pool setup.
- **SC-002** — On the eight-vCPU reference controller, 300 simultaneous eligible enrollments into one pool with sufficient capacity complete within 60 seconds. With a single delayed hook decision, unrelated ready decisions can finish before it.
- **SC-003** — Without a hook, the 95th percentile time from submission to enrollment result is below 500 milliseconds.
- **SC-004** — A team lead with delegated pool access can issue a one-use token, identify its machine and creator, revoke it and remove the member without administrator assistance.
- **SC-005** — Design partners report median time from a machine being requested to agent availability below two minutes by May 2027.
- **SC-006** — In the six months after LTS, provisioning tickets decrease by 50% against the comparable pre-LTS interval. Within one year of LTS, 30% of baseline Swarm users have migrated.

## Assumptions

- The seven-day maximum in the credential goal governs every interface. Reject CLI TTL zero. Default custom tokens to one use when omitted. Revoking the current default issues a fresh one immediately so Bootstrap remains usable.
- Distinguish permission to read setup instructions from permission to copy a live enrollment credential. Only pool maintainers and administrators can retrieve a credential-bearing default snippet. Tokens, hook secrets and raw diagnostic headers or bodies must not become discoverable through general read access.
- Treat a node name as a routing identifier. A fresh disk may establish continuity through a trusted inventory identity independent of the self-reported hostname. Otherwise require existing machine credentials or explicit owner-approved reassociation. Promotion can be preauthorized by the source pool so the image change alone triggers a verified move.
- Treat reported capabilities as scheduling claims within an administrator-delegated label scope. Refuse an out-of-scope claim before issuing connection details. This lets Helix publish approved CUDA labels without granting its pool Northwind’s release-signing workload.
- Generated-name collisions may be retried with a new suffix. For explicit names, return a conflict when continuity cannot be established. A returning machine consumes a use even when its refresh requires no new place.
- The boot target assumes an available matching build, working network, available executor and a prepared machine image. The launch path uses an HTTPS client and the existing agent launcher. Remoting 3300’s enrollment shortcut is optional work in a separate repository.
- V1 covers externally launched machines on instance-level pools. Cloud provisioning, autoscaling decisions, folder pools, cloud identity documents and build quotas are outside this release. Defer cost estimates, maintenance mode, Ansible snippets and job-editor label suggestions.
