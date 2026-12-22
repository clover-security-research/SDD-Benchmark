# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch** — Checkout at detached HEAD  
**Created** — 2026-12-08  
**Status** — Draft  
**Input** — Agent Pools & Self-Enrollment PRD v1.2

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Boot a machine and run a build (Priority: P1)

A platform team adds bootstrap instructions to its machine image so a new host can join Jenkins and run builds without administrator intervention.

**Why this priority** — Self-enrollment replaces manual node creation and administrator credentials in boot scripts.

**Independent Test** — Use a configured pool and valid token to enroll a clean machine, then dispatch matching Freestyle and Pipeline builds.

**Acceptance Scenarios**

1. **Given** a pool with room and a valid token, **When** the host boots with the pool's bootstrap instructions, **Then** it appears in Nodes, connects, and can run matching builds within 60 seconds under the reference conditions.
2. **Given** an enrolled host with effective labels `linux docker cuda12`, **When** builds request `linux && cuda12` or have no label expression, **Then** only the matching labeled builds can run on the host.
3. **Given** a used single-use token, **When** a second enrollment presents it, **Then** Jenkins reports exhaustion and creates no agent for that attempt.

### User Story 2 - Delegate pool operations (Priority: P1)

An administrator creates a pool with a capacity limit and delegates daily operation to a team. A developer uses the pool overview to choose a job label.

**Why this priority** — Teams can manage build capacity within administrator-defined limits.

**Independent Test** — Use administrator, maintainer, and reader accounts on a controller with two pools.

**Acceptance Scenarios**

1. **Given** an administrator creates `helix-gpu` with a ceiling of 40 and assigns a group, **When** a group member edits its labels and issues a token, **Then** those actions succeed and attempts to edit the ceiling or manage an unrelated pool are denied.
2. **Given** a reader opens Agent Pools, **When** they inspect the overview, **Then** they see offered labels, online count, ceiling, and 24-hour executor utilization. Bootstrap credentials remain restricted to authorized maintainers and administrators across all surfaces.
3. **Given** a token with connected agents, **When** a maintainer revokes it, **Then** new enrollments using it fail and the maintainer can separately remove those agents by token. Deleting the pool disconnects and removes its agents and invalidates every token.

### User Story 3 - Rebuild, promote, and retire agents (Priority: P2)

An SRE rebuilds a host with the same identity and promotes designated hosts between pools.

**Why this priority** — Stable agent identity preserves history and lets teams update fleet capabilities from their images.

**Independent Test** — Re-enroll an offline agent with updated labels and then move it to a second pool using authorized credentials.

**Acceptance Scenarios**

1. **Given** an offline agent and valid proof of its identity, **When** it enrolls again with changed labels, **Then** its node, history, statistics and workspace paths persist and its labels are refreshed.
2. **Given** the source and destination authorize a move and the destination has room, **When** the host enrolls in the destination, **Then** membership changes once and both pools record the move.
3. **Given** two offline agents and one marked Keep, **When** retention elapses, **Then** only the agent without Keep is removed.

### User Story 4 - Apply admission rules during scale-out (Priority: P2)

A maintainer uses inventory to admit known hosts and attach approved location labels as the fleet expands.

**Why this priority** — Teams can apply asset policy without making enrollment dependent on the slowest host.

**Independent Test** — Use a controlled inventory service that allows, denies, and times out on different requests.

**Acceptance Scenarios**

1. **Given** an approved hook, **When** it allows a host and returns approved labels, **Then** those labels join the agent's effective labels. An explicit denial returns its reason and consumes no token use.
2. **Given** the hook times out for one host, **When** another host enrolls, **Then** the second host proceeds independently and the first follows its pool's unreachable policy.
3. **Given** a large scale-out, **When** requests compete for the last slot or token use, **Then** at most one eligible request obtains it and Activity agrees with committed enrollments.

### Edge Cases

- Missing name and hostname use a generated name. If normalization produces a collision, the existing node's ownership determines whether reuse is authorized.
- A same-pool return occupies its existing slot even at capacity. A move into a full pool leaves source membership intact. Lowering the ceiling leaves current agents in place and prevents growth until capacity permits.
- A credential that expires or is revoked while a hook is running cannot authorize a later enrollment. A failure before enrollment completes leaves capacity and token accounting available for retry.
- Hook timeout, unreachable service, unexpected response, and invalid response content use the configured unreachable policy. Explicit denial always refuses enrollment.
- The previous default token remains usable through its own expiry unless revoked. Revoking the current default makes it invalid immediately and Bootstrap uses a replacement.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001 — Pool configuration (PRD FR-1, FR-4).** Administrators MUST be able to create, edit and delete instance-level pools with a unique URL-safe name, description, space-separated labels, executors per agent (default 1), remote root (default `/home/jenkins/agent` or `C:\jenkins\agent` on Windows), agent ceiling, offline retention (default 10 minutes), optional admission hook and user or group maintainers. Only administrators can set the ceiling or maintainers. Deletion disconnects and removes every member and invalidates every token, including overlapping defaults.
- **FR-002 — Discovery and access (PRD FR-3, §8).** Agent Pools MUST be linked from Manage Jenkins, Nodes and the dashboard side panel. Each pool offers Overview, Agents, Tokens, Bootstrap, Activity and Settings. Overall/Read permits discovery and operational views, including credential-free Bootstrap information. Overview shows labels, online count against ceiling, and 24-hour executor utilization. Pool maintainers with Overall/Read and administrators can access Tokens and Bootstrap credentials, edit delegated fields and manage their agents. Existing node permissions continue to govern existing node operations and do not grant pool or token administration.
- **FR-003 — Token lifecycle (PRD FR-5–8).** Authorized operators MUST be able to create and revoke pool-scoped tokens with a note, a 1-hour, 24-hour (default), or 7-day expiry and a maximum from 1 through the pool ceiling. Show a manually issued token in full at issuance only. Token listings show the first six characters, note, creator, creation and expiry times, uses and revocation control. Create a seven-day default token with the pool, rotate it 24 hours before expiry and preserve the previous token until expiry unless revoked. Default tokens have no cumulative use limit and remain subject to the concurrent agent ceiling. Audit automatic issuance as a system action.
- **FR-004 — Bootstrap (PRD FR-9–10).** The Bootstrap tab MUST provide copy controls and working cloud-init, Kubernetes DaemonSet, systemd and PowerShell Windows service snippets tailored to the configured controller URL and pool. Authorized operators can copy snippets prefilled with the current default token. Credentials MUST be excluded from read-only views, remote pool exports, metrics, and logs. The snippets enroll and connect through Jenkins' existing inbound WebSocket transport.
- **FR-005 — Enrollment contract (PRD FR-11–13, FR-17–18).** A machine MUST be able to submit an HTTPS enrollment request for a named pool with a bearer token and structured JSON containing optional name, hostname, OS, architecture, Java version, labels, executors and facts. No Jenkins user, session or crumb is required. Resolve the requested name, then hostname, then pool name followed by eight random hexadecimal characters. Replace invalid node-name characters with hyphens. Use a valid requested executor count when supplied and the pool default otherwise. Success returns the agent name, connection secret, configured controller URL, WebSocket indicator and work directory. Failures return a structured error code and message with 401 for invalid, wrong-pool, expired or revoked tokens, 403 for admission or ownership denial, 409 for capacity or use exhaustion, 503 for a required hook failure and 400 for malformed input.
- **FR-006 — Agent identity and routing (PRD FR-2, FR-14–16).** Enrolled machines MUST appear as ordinary Jenkins nodes and run Freestyle and Pipeline jobs using existing label expressions in exclusive labeled-job mode. A valid pool token alone authorizes creation of a new pool agent only. Same-name reuse requires proof of existing agent identity and applies only to enrolled agents. Cross-pool moves additionally require authorization from both pools, satisfy destination capacity, and appear in both Activity views. Reuse preserves node identity, build history, workspace paths and statistics. Refresh executors, membership, reported facts and effective labels from the destination pool, approved reported labels, OS and architecture, and approved hook labels. Caller-supplied data and generated node names MUST respect administrator-defined scheduling restrictions across pools and existing agents, including protected label expressions.
- **FR-007 — Consistent enrollment (PRD FR-12, NFR-1).** Jenkins MUST validate token eligibility and available capacity before admission and ensure both remain valid when accepting the enrollment. A successful enrollment records one use and one success event, including when an agent returns. Failed or refused enrollments consume no uses and leave agent state and membership intact. Concurrent enrollments MUST preserve capacity, use limits and unique node ownership, including during revocation or pool deletion. Slow admission checks MUST allow independent requests to proceed.
- **FR-008 — Admission hook (PRD §7.2).** Authorized maintainers MUST be able to select an administrator-approved HTTP or HTTPS service, configure an optional shared secret and choose whether service failure refuses enrollment (default) or allows it. The service receives enrollment facts and request data plus pool name and token note via POST, with the optional secret in `X-Jenkins-Pool-Secret`. A valid 200 response supplies allow or deny, a reason and optional labels. Hook calls time out after 10 seconds, respect controller proxy policy and follow only redirects to approved destinations. Destination restrictions apply to each connection and Test hook. Credentials MUST be confined to their intended destination. Test hook sends a sample enrollment without creating an agent and shows authorized users the status, redacted headers and a bounded, redacted response body.
- **FR-009 — Agent operations (PRD FR-8, FR-19–20).** The Agents tab MUST show name, status, labels, executors, enrollment time, token note, image fact and last build. Authorized operators can disconnect, remove, mark Keep and remove agents associated with a selected token. Remove agents after their configured continuous offline interval unless marked Keep.
- **FR-010 — Automation (PRD FR-21–22).** Jenkins MUST provide `list-agent-pools`, `create-enrollment-token` with optional uses, supported TTL and note, `revoke-enrollment-token` by unambiguous prefix, and `remove-pool-agent`. Apply the same access rules as the pages and reject unsupported TTLs and ambiguous prefixes. Machine enrollment uses `POST /agent-pools/<pool>/enroll`. Expose authorized pool data at `/manage/agent-pools/<pool>/api/json` and its XML counterpart, with depth 1 including authorized Agents, Tokens, Bootstrap metadata and Activity.
- **FR-011 — Activity and metrics (PRD §9).** Each pool MUST retain the latest 5,000 activity entries. Record enrollment outcomes with agent, token attribution, source IP and reported facts where known, plus hook status and latency, token issuance and revocation, removals and moves. Authorized maintainers can see up to 2 KB of redacted diagnostic body for unsuccessful or invalid hook responses. Overall/Read sees operational activity with sensitive facts, addresses and raw diagnostics withheld. Report enrollment rate, refusals by reason, hook latency, agent counts and time from enrollment to first build through existing metrics.
- **FR-012 — Rollout and compatibility (PRD §6, §10, §12).** The feature MUST ship enabled in core with an empty list until a pool is created. `jenkins.agentpools.enabled=false` disables feature entry points, including enrollment. Pool edits take effect without restart. Enrollment and generated bootstrap instructions work behind reverse proxies and TLS termination and use the configured controller root URL. Provide Swarm migration guidance mapping `-labels`, `-name`, and `-executors` to enrollment inputs. Bootstrap works without new plugin dependencies or the forthcoming remoting `-enroll` option.

### Key Entities *(include if feature involves data)*

- **Agent Pool** — Instance-level settings, scheduling labels, capacity, maintainers and admission policy.
- **Enrollment Token** — Pool-bound credential with identity, note, issuer, expiry, use policy and revocation state.
- **Pool Membership** — Agent association with one pool and enrollment token, enrollment time, reported facts and Keep status.
- **Admission Decision** — Allow or deny outcome, reason and optional service-provided labels.
- **Activity Entry** — Timestamped pool event with actor or token attribution, outcome and authorized diagnostic details.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — On a prepared machine with valid bootstrap credentials, working network and queued matching work, a build starts within 60 seconds of boot without administrator intervention.
- **SC-002** — A reference controller with 8 vCPUs completes 300 concurrent eligible enrollments into one adequately sized pool within 60 seconds. A delayed admission decision does not prevent other eligible requests from completing.
- **SC-003** — Without an admission hook, 95% of enrollment attempts in the reference latency test complete in under 500 milliseconds. Measure request-to-decision time independently of host startup and connection.
- **SC-004** — In acceptance trials, maintainers complete token issuance, bootstrap copy, settings update and agent removal using their delegated account. Developers can identify a working label expression using the pool overview.
- **SC-005** — By May 2027, design partners report a median time-to-agent under two minutes. Provisioning tickets fall 50% six months after LTS compared with the preceding equivalent period, and 30% of Swarm users migrate within a year of LTS availability.

## Assumptions

- Universal expiry in G4 governs the CLI as well as the UI. The conflicting `--ttl 0` option is excluded. An omitted CLI TTL defaults to 24 hours and omitted uses defaults to one.
- Read-only Bootstrap access covers instructions and credential-free examples. Full default secrets are restricted to operators who can issue tokens, and remote exports include Bootstrap metadata only. Default tokens are the explicit exception to one-time display. Current-default revocation triggers immediate replacement while leaving any separately valid previous token under its own lifecycle.
- A matching hostname is a lookup hint. Identity proof protects returning agents, source and destination approval protects moves, and pre-existing non-pool nodes and the controller's built-in node are outside the enrollment ownership boundary. Existing identity and workspace configuration persist on reuse. Retention removal ends that reuse guarantee.
- Administrators govern scheduling boundaries and permitted hook destinations. Ordinary capability and inventory labels can update automatically within those boundaries. Unapproved redirects are treated as hook failures. Activity diagnostics and reported facts follow least-privilege visibility and secret redaction.
- The ceiling counts online and offline members. Returning agents already in the pool do not consume another slot. Every successful enrollment counts against a limited-use token, even on return. New agents that never connect accrue offline time from enrollment.
- V1 excludes cost estimates, a maintenance mode, Ansible snippets and new job-label autocomplete. Folder scope, cloud identity documents, concurrent build quotas, controller-driven autoscaling and changes to remoting or agent-to-controller access rules are outside scope. Existing cloud provisioning continues alongside pools.
- The PRD's February 2027 weekly and May 2027 LTS dates are release targets. Existing Jenkins inbound WebSocket connectivity and a compatible agent runtime are prerequisites.
