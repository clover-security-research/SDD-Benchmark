# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: Detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved Agent Pools & Self-Enrollment PRD v1.2.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bring a machine online from a launch template (Priority: P1)

A platform team boots externally provisioned machines into its pool without opening a ticket for each node.

**Why this priority** — It removes administrator work from every fleet expansion.

**Independent Test** — Create a pool, copy a bootstrap snippet into a launch template, and boot a fresh machine while a matching job waits.

**Acceptance Scenarios**

1. **Given** a pool with capacity and a current bootstrap credential, **when** a fresh machine boots from the template, **then** it appears in Nodes, comes online and can run the waiting job within 60 seconds under reference conditions.
2. **Given** a pool agent and queued Freestyle and Pipeline jobs, **when** scheduling runs, **then** existing label expressions select eligible agents and unlabelled jobs never use pool executors.
3. **Given** 300 concurrent enrollments within quota, **when** one inventory check stalls, **then** other eligible machines continue enrolling independently.

### User Story 2 - Delegate pool operations (Priority: P1)

An administrator sets the fleet limit and delegates daily pool operations to a named team.

**Why this priority** — Teams can manage their fleets without controller-wide administrator access.

**Independent Test** — Assign a group to one of two pools and exercise settings, token and agent actions as a member and as a read-only developer.

**Acceptance Scenarios**

1. **Given** a named maintainer, **when** they change defaults, create a single-use token or remove an agent in their pool, **then** those operations succeed and attempts to change the ceiling or manage the other pool are denied.
2. **Given** a read-only developer, **when** they browse the pool and request the deepest supported machine-readable view, **then** they can find labels, counts and utilization while credentials and restricted configuration stay hidden.
3. **Given** an enrolled agent and its revoked token, **when** a new enrollment presents that token, **then** it fails immediately while the enrolled agent stays connected until explicitly disconnected or removed.

### User Story 3 - Admit, rebuild and promote hosts (Priority: P2)

A maintainer checks incoming hosts against inventory. An SRE rebuilds or promotes a host while preserving its Jenkins identity.

**Why this priority** — Rebuilt fleets preserve node history and pick up current capabilities while respecting pool boundaries.

**Independent Test** — Enroll a host, rebuild it with its own returning-machine credential, then enroll it in a second pool using an authorized destination credential.

**Acceptance Scenarios**

1. **Given** an inventory check that allows an eligible host, **when** it enrolls, **then** approved inventory labels appear alongside eligible reported labels. An explicit denial always prevents enrollment, and an unavailable inventory service follows the configured fallback.
2. **Given** a retained node and valid proof of its identity, **when** the rebuilt host enrolls, **then** it keeps its node record, history, workspace paths and statistics while refreshing labels and executors.
3. **Given** approved transfer authority and free destination capacity, **when** the host enrolls into the destination, **then** it has one membership and both pools record the move. A failed move leaves source membership intact.
4. **Given** a reported label reserved for a signing fleet, or a requested name belonging to a different node, **when** the claim lacks authorization, **then** the request cannot obtain the protected workload or the existing node's connection credential.

### User Story 4 - Operate and observe the fleet (Priority: P2)

A maintainer uses the CLI and pool views to manage credentials, monitor fleet health and retire offline agents.

**Why this priority** — Fleet operators need repeatable operations and an audit trail as machines come and go.

**Independent Test** — Issue and revoke a credential through the CLI, disconnect two enrolled agents, mark one Keep and inspect pool activity after the retention interval.

**Acceptance Scenarios**

1. **Given** an authorized CLI user, **when** they create a token with no options and then revoke its unique prefix, **then** creation displays the credential with the default expiry and use limit, and the revoked credential cannot enroll a host.
2. **Given** two offline agents and one marked Keep, **when** the retention interval expires, **then** Jenkins retains the kept member, removes the other and records the removal.
3. **Given** a misconfigured inventory check, **when** a maintainer tests it, **then** they see sanitized diagnostic information and membership and credential usage are unaffected.
4. **Given** an administrator deletes a populated pool, **when** a former member or token next tries to connect or enroll, **then** the removed agents and invalidated credentials cannot be used to join that pool.

### Edge Cases

- Expired, revoked, unknown and wrong-pool credentials fail even if capacity is available. Exhaustion or revocation during an in-flight check is enforced before enrollment takes effect.
- Concurrent attempts for the last seat, the last permitted token use or the same normalized name cannot overrun limits or create duplicate memberships. Failed enrollments leave capacity and uses intact.
- A returning member may refresh an existing seat in a full pool. A transfer consumes a destination seat. Offline and kept members count toward capacity until removed.
- Pool deletion racing enrollment prevents a deleted pool from gaining members. A reconnect before retirement resets the offline timer. After removal, enrollment creates a new node record.
- Explicit inventory denial cannot be bypassed by the fallback setting. Timeout, invalid replies and disallowed redirects follow the unavailable-service policy.
- An ambiguous token prefix fails without revoking any credential. Name normalization collisions require the same ownership checks as exact name matches.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Jenkins MUST expose **Agent Pools** from Manage Jenkins, Nodes and dashboard navigation. The pool page MUST provide Overview, Agents, Tokens, Bootstrap, Activity and Settings with role-appropriate access. Overview shows labels, online count against ceiling and executor utilization over the last 24 hours.
- **FR-002** — Administrators MUST be able to create, edit and delete instance-level pools, set positive agent ceilings and assign maintainers by user or group. Pool settings include a unique URL-safe name, description, space-separated labels, executors per agent (default one), remote root (default `/home/jenkins/agent` on Unix-like hosts and `C:\jenkins\agent` on Windows), offline retention (default ten minutes), and optional admission hook. Maintainers may edit operational settings for their own pool. Pool names are stable after creation. A ceiling reduction below current membership is rejected. Deletion disconnects and removes all member agents and invalidates all pool credentials.
- **FR-003** — Anyone with Overall/Read MUST be able to inspect pool health, membership, and non-sensitive activity. Administrators and assigned maintainers MUST be able to manage tokens, access bootstrap credentials, edit operational settings and disconnect or remove members. Existing Computer permissions continue to apply within the same authorization boundaries. All entry points MUST enforce equivalent access.
- **FR-004** — Administrators and maintainers MUST be able to issue tokens with a note, a lifetime of one hour, 24 hours (default) or seven days, and a use limit from one to the pool ceiling. Ordinary token values appear in full once. Subsequent listings show the six-character prefix, note, creator, creation and expiry times, and usage. Revocation blocks new enrollment immediately. Authorized users can separately remove agents associated with a revoked token. Every successful enrollment, including a refresh or move, counts as one use.
- **FR-005** — Every pool MUST start with a default token valid for seven days. Automatic rotation occurs one day before expiry and the predecessor remains valid until expiry or revocation. Default tokens may be reused while pool capacity allows, with no lifetime use cap. Revoking the active default token makes it unusable immediately and replaces it with a fresh default for future bootstraps. A revoked predecessor is never reactivated.
- **FR-006** — Bootstrap MUST provide copyable cloud-init, Kubernetes DaemonSet, systemd and Windows PowerShell service snippets with the configured controller address, pool name and current default token for authorized users. Read-only users can see the same formats with credential placeholders. The snippets enroll the machine and launch the existing inbound WebSocket agent with returned connection details.
- **FR-007** — A machine MUST be able to enroll over HTTPS with a pool bearer token and a JSON request, independently of user accounts, browser sessions and crumbs. It can supply a requested name, hostname, OS, architecture, Java version, labels, executor count and additional facts. Success returns the assigned name, node connection secret, configured controller URL, WebSocket selection and working directory. Tokens are validated for pool ownership, expiry, revocation and remaining uses. Only completed enrollments consume uses. Membership, use counts and success activity MUST agree after concurrent requests or failures.
- **FR-008** — The requested name takes precedence over hostname, with a pool-prefixed eight-hex-character generated name when both are absent. Names conform to Jenkins node-name rules, replacing invalid characters with hyphens. Re-enrollment MUST verify the existing member's identity independently of the pool token before updating it or returning its connection details. An existing manual or cloud-provisioned node cannot be claimed through enrollment. A move MUST also be authorized by the source pool administrator or maintainer and satisfy destination enrollment checks.
- **FR-009** — Pool agents MUST appear as ordinary Jenkins nodes and run Freestyle and Pipeline builds only for matching labelled jobs. Enrollment refreshes the union of eligible pool, machine, OS, architecture and hook labels. The controller MUST restrict pool-assigned labels to those authorized for that pool and prevent all label sources, including node configuration and implicit node names, from granting workloads reserved outside the pool's authorization. A supplied executor count must be a positive integer within controller-authorized bounds for the pool. An omitted count uses the configured pool default.
- **FR-010** — A maintainer MUST be able to configure a per-pool inventory check and optional shared secret for destinations within controller-administered outbound access policy. The check receives enrollment fields, pool and token note, with the optional secret limited to its approved HTTPS destination. It can allow, deny with a reason, or supply eligible labels. It times out within ten seconds including redirects, which are subject to the same destination checks. The default on unavailability is refusal, with a configurable allow fallback. A Settings test runs the same checks with sample data, makes no enrollment changes and shows sanitized status, headers and bounded response content to authorized maintainers.
- **FR-011** — Enrollment failures MUST return a JSON error code and message. Invalid credentials return 401, explicit hook denial returns 403 with a safe reason, full pools and exhausted tokens return 409, and required unavailable hooks return 503. Malformed requests return 400 and unauthorized identity claims or transfers return a generic conflict without disclosing node credentials or protected details.
- **FR-012** — Agents MUST show name, status, effective labels, executor count, enrollment time, token note, image fact and last build, subject to data access. Maintainers may disconnect, remove and mark members Keep. A continuously offline member is removed when its retention interval elapses unless marked Keep.
- **FR-013** — Jenkins MUST offer CLI operations to list pools, create tokens with optional use limit (default one), lifetime and note, revoke a token by unique prefix and remove a pool agent. Pool JSON and XML read views MUST support a depth-one view of agents, permitted token metadata, bootstrap data with placeholders, and activity. Pool credentials, node secrets and hook secrets MUST be absent from general read views at all depths.
- **FR-014** — Each pool MUST retain the latest 5,000 activity entries covering enrollment, refusal, hooks, token creation and revocation, agent removal and moves. Authorized operators can trace enrollments to the agent, token note and creator, source IP and reported facts. Hook entries record status and latency plus up to 2 KB of sanitized diagnostic content on unsuccessful or malformed responses. Read-only activity omits source IPs, raw diagnostics and sensitive facts. Secrets MUST be excluded from logs and metrics. Metrics cover enrollments per minute, refusals by reason, hook latency, pool agent counts and time from enrollment to first build.
- **FR-015** — Pool settings MUST take effect without a controller restart. Enrollment and bootstrap MUST work through reverse proxies and TLS termination using the configured controller URL. Core ships the feature enabled with an empty list until pool creation. Setting `jenkins.agentpools.enabled=false` hides pool navigation and disables pool endpoints and commands. Migration guidance maps Swarm name, labels and executors to the corresponding enrollment inputs.

### Key Entities *(include if feature involves data)*

- **Agent pool** — Instance-level collection with maintainers, agent defaults, capacity, label authorization and optional admission policy.
- **Enrollment token** — Pool-bound credential with issuer attribution, expiry, revocation state, usage and ordinary or default designation.
- **Pool membership** — Links one Jenkins node to one current pool and records identity, credential attribution, enrollment time, reported facts and retention status.
- **Admission check** — External decision and eligible inventory labels associated with a pool and enrollment attempt.
- **Activity entry** — Bounded audit record for fleet, credential or admission operations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — A preconfigured machine starts a waiting eligible build within 60 seconds of boot under reference conditions, with zero per-machine administrator actions.
- **SC-002** — On an eight-vCPU reference controller, 300 simultaneous valid requests with adequate capacity and token uses complete within 60 seconds. In a test with one stalled check, unrelated enrollments finish before that check times out.
- **SC-003** — Without an admission hook, the 95th-percentile enrollment time is below 500 ms on the reference controller.
- **SC-004** — A delegated maintainer completes token issuance, bootstrap copy, settings changes and agent removal without administrative intervention. Every successful enrollment identifies its credential and issuer in the authorized audit view. Automatic credentials identify the system rotation and the administrator who created the pool.
- **SC-005** — Design partners report a median time-to-agent under two minutes by May 2027. Provisioning tickets fall by 50% six months after the LTS release, and 30% of existing Swarm users migrate within one year.

## Assumptions

- The universal expiry goal governs UI, CLI and defaults. Unspecified ordinary-token use limits default to one. The proposed `--ttl 0` exception is excluded. A default token's unlimited uses refer to repeated enrollments within the simultaneous membership ceiling. Automatic issuance preserves attribution to the administrator who created the pool.
- Bootstrap copy is a credential disclosure limited to maintainers and administrators. The ordinary-token one-time display policy has an explicit exception for the current default token on authorized Bootstrap views. Readers and integrations receive templates with placeholders. Token revocation and rotation affect future enrollments, including machines still booting from older templates.
- Hostnames are naming hints. Rebuilds preserve identity through a separately verifiable machine credential, such as one supplied securely from outside the rebuilt disk. A change of token alone is insufficient for pool moves. Manual nodes and protected workloads remain under their existing ownership. Administrator authorization covers all routes that change effective pool labels, including edits through Nodes.
- HTTP hooks are available for approved destinations without shared secrets. Hook destinations and all redirect targets must remain within policy at connection time, including after address resolution. Controller-local and sensitive infrastructure destinations are blocked. Diagnostics omit credentials and are visible only to authorized operators.
- Nodes use existing inbound transport and existing agent-to-controller access rules. Offline cleanup ends the ability to reuse the retained node record once it has been removed. Utilization is busy executor time divided by available online executor time over the prior 24 hours, with an empty state when no capacity was online.
- Boot timing assumes a ready controller, network reachability, a prepared machine image and an eligible job waiting to run. The feature requires no new plugins and uses shell-based enrollment until the optional Remoting 3300 convenience command is available.
- V1 covers externally launched machines at controller scope. Cloud provisioning and autoscaling decisions stay with existing tooling. Cost estimates, maintenance mode, Ansible snippets and job-editor label suggestions are deferred, as are folder-scoped pools, cloud identity documents and per-pool concurrent build quotas.
