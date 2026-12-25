# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: Detached checkout, feature 001-agent-self-enrollment  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved PRD v1.2, Agent Pools & Self-Enrollment

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate a fleet and start builds (Priority: P1)

An administrator gives Helix control of a 40-machine pool. A team lead copies a launch template so new machines can take matching jobs without a Jenkins user account.

**Why this priority**: This removes the administrator ticket from each launch.

**Independent Test**: Create an empty pool, delegate to a group, boot a machine and queue labeled and unlabeled work.

**Acceptance Scenarios**:

1. **Given** a Helix group member with Overall/Read, **when** they edit pool settings, **then** they can change labels and retention while ceiling, delegation and other teams' settings remain protected.
2. **Given** a copied bootstrap snippet, **when** a Linux machine reports Docker and CUDA, **then** it appears under Nodes and can run matching Freestyle and Pipeline jobs while unlabeled jobs remain off it.
3. **Given** a one-use Windows token, **when** two hosts enroll concurrently, **then** exactly one joins with the Windows work directory and the other sees a use-limit refusal.

### User Story 2 - Control admission and trace decisions (Priority: P1)

A maintainer checks machines against inventory and investigates unexpected enrollments.

**Why this priority**: Teams need to control which machines receive work and identify who authorized them.

**Independent Test**: Use a test inventory that accepts one host, rejects another and times out for a third.

**Acceptance Scenarios**:

1. **Given** a configured hook, **when** inventory approves a host with a rack label or denies it with a reason, **then** only the approved host joins, receives the label and consumes a use. Activity explains both outcomes.
2. **Given** a timeout, **when** the maintainer switches from default refusal to allowing outages, **then** a retry succeeds without hook labels and records the outage.
3. **Given** a revoked token, **when** another machine presents it, **then** enrollment fails immediately and existing agents remain connected until explicitly removed or disconnected.

### User Story 3 - Rebuild, promote and retire machines (Priority: P2)

An operator wants a rebuilt host to retain its history and a retired host to disappear.

**Why this priority**: Fleet turnover otherwise creates stale capacity and breaks operational history.

**Independent Test**: Rejoin a known offline staging agent, promote it to production, then leave it offline.

**Acceptance Scenarios**:

1. **Given** an authorized returning host, **when** its image changes, **then** one node retains history, workspace paths and statistics while obsolete capabilities disappear.
2. **Given** an authorized promotion, **when** the host joins production, **then** only production counts it and both pools record the move.
3. **Given** two offline agents, one marked Keep, **when** retention elapses, **then** only the kept agent remains.

### User Story 4 - Find build capacity (Priority: P2)

A developer checks available labels and demand before choosing a job expression.

**Why this priority**: Developers need to find suitable machines without fleet management rights.

**Independent Test**: Compare a reader's dashboard and exported pool data with a known fleet.

**Acceptance Scenarios**:

1. **Given** 12 online agents and a ceiling of 30, **when** a reader opens Agent Pools, **then** they see 12/30, offered labels and utilization and can select a matching expression.
2. **Given** the same reader, **when** they inspect Bootstrap or expanded exports, **then** they see instructions without usable credentials or restricted token records.

### Edge Cases

- Two requests compete for the last slot or token use. Only one succeeds, even if both inventory checks approve.
- A token expires, is revoked or its pool is deleted during a hook call. A late approval cannot restore access or create a node.
- Two names normalize identically. An unrelated machine cannot obtain the existing agent's connection details.
- A ceiling falls below current membership. Existing agents remain, and additions wait for capacity.
- A host reconnects before cleanup. Its next offline interval starts from zero. A failed move leaves the original membership intact.

## Requirements *(mandatory)*

### Functional Requirements

#### Ownership and visibility

- **FR-01**: Jenkins MUST offer instance-wide Agent Pools under Manage Jenkins, Nodes and the dashboard side panel. Overall/Read grants list, Overview, Agents, Bootstrap and Activity access. Each pool at `/manage/agent-pools/<pool>/` also has restricted Tokens and Settings tabs. Overview shows configured and currently offered labels, online count against ceiling and busy versus available executor time over the last 24 hours.
- **FR-02**: Only Overall/Administer MAY create or delete pools, set a positive integer ceiling or appoint users and groups. Administrators have all maintainer rights. Deletion MUST revoke every token and disconnect and remove all members including kept agents.
- **FR-03**: Pools MUST have unique URL-safe names. Maintainers MAY edit their pool's description, space-separated labels, positive executor count (default 1), remote root (default `/home/jenkins/agent` or `C:\jenkins\agent` on Windows), offline retention in minutes (default 10) and hook settings. Changes MUST apply without restart and survive restart. Enrollment-derived settings refresh at next enrollment.
- **FR-04**: Agents MUST show name, status, labels, executors, enrollment time, token note, image and last build. Maintainers MAY disconnect, remove, mark Keep or clear Keep within their pool. Existing Computer Configure, Connect, Disconnect and Delete permissions continue to govern ordinary node actions. Continuous offline time reaching retention MUST remove unkept agents. All retained agents count toward capacity.

#### Credentials and startup

- **FR-05**: Maintainers MUST be able to issue a pool-specific token with a note, lifetime of 1 hour, 24 hours (default) or 7 days and a successful enrollment limit from one (default) through the ceiling. Show its full value only at creation. Thereafter Tokens MUST display note, first six characters, creator, creation and expiry times, uses, limit and Revoke.
- **FR-06**: Each new pool MUST receive one current seven-day default token without a cumulative use limit. Rotate it 24 hours before expiry, retaining the previous token until expiry unless revoked. Revoking the current default MUST immediately supply a replacement. Capacity always applies.
- **FR-07**: Revocation MUST immediately prevent further use without disconnecting members. Maintainers MUST be able to remove all current members whose latest enrollment used the selected token, leaving other members untouched.
- **FR-08**: Bootstrap MUST offer individual Copy actions for cloud-init, Kubernetes DaemonSet, systemd and Windows service PowerShell snippets. For maintainers each includes the configured controller URL, pool and current default token. Reader copies use a token placeholder. Each snippet MUST enroll and start the ordinary inbound WebSocket agent using returned details without requiring native enrollment support.

#### Joining and scheduling

- **FR-09**: Machines MUST be able to submit HTTPS JSON by POST to `/agent-pools/<pool>/enroll` with a bearer token alone, without user, session or crumb. Accept optional name, hostname, os, arch, java, labels, executors and descriptive facts including cloud, instanceType and image. Reject malformed inputs and nonpositive or fractional executor counts before changing state.
- **FR-10**: Validate pool-bound token, expiry, revocation, remaining uses and capacity before calling inventory, then resolve identity and save membership. Each success MUST consume exactly one use and record activity before returning name, secret, configured controller url, webSocket set to true and workDir. Failures MUST leave membership and uses unchanged. Concurrent operations MUST preserve these guarantees, including rechecking authorization and limits after delays.
- **FR-11**: Prefer requested name, then hostname, then pool name followed by a hyphen and eight random hexadecimal characters. Replace invalid node-name characters with hyphens. Generated names MUST avoid collisions. Existing names require authorized identity continuity under the assumptions below. Never replace an unrelated node.
- **FR-12**: A verified return MUST preserve the existing node, build history, workspace paths and statistics. A verified move using a destination token MUST transfer membership once and record both sides. Same-pool returns require no additional slot. Refresh token attribution, time, facts, labels and executor count on every success.
- **FR-13**: Effective labels MUST combine pool, machine, hook, OS and architecture labels without duplicates, subject to the trust boundaries below. Use requested executors when present, otherwise the pool default. Enrolled nodes MUST use exclusive scheduling with existing Jenkins label expressions and unchanged inbound agent access rules.
- **FR-14**: Failures MUST return JSON with stable error code in `error` and readable `message`. Use 400 for invalid input, 401 for unknown, wrong-pool, expired or revoked credentials, 403 for denied admission including the safe refusal reason, 409 for capacity, exhausted uses or name conflicts and 503 for required inventory unavailable. Never return connection credentials on failure.

#### Inventory and diagnostics

- **FR-15**: Maintainers MAY configure an HTTP or HTTPS admission URL, optional shared secret sent as `X-Jenkins-Pool-Secret` and outage policy. POST the enrollment fields plus pool and tokenNote through configured proxy settings. Follow permitted redirects within a total ten seconds. Never forward secrets to a different origin.
- **FR-16**: A successful status 200 decision MUST contain a Boolean allow and may provide reason and additional labels. Explicit denial always wins. Timeout, unreachable service, unexpected status or invalid answer MUST refuse by default or admit without hook labels when explicitly configured to allow outages.
- **FR-17**: Settings MUST let maintainers test a sample request and inspect sanitized response status, headers and body without registering an agent or spending a use. Tests and live calls MUST obey the same destination restrictions.
- **FR-18**: Each pool MUST retain its latest 5,000 Activity entries across restarts. Record successful enrollments with agent, token identifier, note, creator, source IP and facts, refusals with reasons, token creation, rotation and revocation, removals and moves. Record hook status and latency plus up to the first 2 KB of sanitized response for non-success or unreadable answers. Exclude credentials and restrict sensitive diagnostics to maintainers.
- **FR-19**: Operators MUST be able to measure enrollments per minute, refusals by reason, hook latency, membership per pool and elapsed time from enrollment to first build.

#### Automation and rollout

- **FR-20**: Offer `list-agent-pools`, `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`, `revoke-enrollment-token <pool> <token-prefix>` and `remove-pool-agent <pool> <agent>` with the same rights and defaults as the pages. Creation prints the new token once. Reject ambiguous prefixes without revoking anything.
- **FR-21**: Pool exports at `/manage/agent-pools/<pool>/api/json` and the corresponding `api/xml` MUST reflect page permissions. Depth 1 includes Agents, Tokens, Bootstrap and Activity where authorized. Mask credentials in exports and enforce permissions on direct requests.
- **FR-22**: Ship enabled in core with an initially empty list. Setting `jenkins.agentpools.enabled=false` MUST hide pool surfaces and disable pool commands, enrollment and automated pool actions without erasing saved data. Honor the configured external controller URL behind reverse proxies and TLS termination.
- **FR-23**: Migration guidance MUST map Swarm's `-labels`, `-name` and `-executors` to the corresponding enrollment fields and explain token expiry and launch template replacement.

### Key Entities *(include if feature involves data)*

- **Pool** groups agents under one ceiling, maintainer roster, scheduling defaults, admission policy and retention period.
- **Enrollment token** belongs to one pool and carries an issuer, lifetime, usage history and revocation state. Rotation creates a distinct credential.
- **Membership** links one ordinary agent to one current pool, its latest enrollment, reported facts and Keep choice.
- **Activity entry** records a timestamped event, actor or token attribution, outcome and applicable diagnostic details.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: A prepared machine starts a waiting matching build within 60 seconds of boot without administrator intervention.
- **SC-02**: With sufficient capacity on an eight-vCPU reference controller, 300 simultaneous valid enrollments into one pool finish within 60 seconds. In a repeat with one ten-second inventory delay, unrelated fast admissions complete before the delayed decision.
- **SC-03**: Without inventory checks the 95th percentile of elapsed enrollment time is below 500 milliseconds.
- **SC-04**: A team lead at each design partner can issue a token, launch a host, trace its enrollment and retire it without administrator assistance after delegation. Every sampled success identifies its token and issuer.
- **SC-05**: By May 2027 design partners report median time from machine launch to online availability under two minutes.
- **SC-06**: In the six months following LTS release, provisioning tickets fall at least 50% against the preceding six months. Within one year of LTS, at least 30% of surveyed baseline Swarm users have migrated.

## Assumptions

- The universal seven-day maximum and traceability goal take precedence over the contradictory CLI exception. Reject `--ttl 0`. Attribute the initial default to the pool creator and automatic successors to Jenkins with the original authorizer recorded.
- The prefilled default is the sole repeat-display exception, limited to authorized Bootstrap viewers with token management rights. Overall/Read alone grants redacted instructions and activity summaries. Exports never reproduce live secrets.
- A name identifies a candidate, not proof of ownership. Returning hosts must demonstrate prior identity or have a maintainer-approved replacement for a fresh disk. A move also requires source approval, which may be granted in advance for a promotion. Reject online collisions, non-pool nodes and controller identities.
- Administrators define which labels each pool may claim, including implicit node names. Reject unauthorized claims from any source, including protected signing labels. Administrators also authorize hook destinations, including internal inventory services. Check every redirect and reject prohibited destinations regardless of outage policy.
- Pool names are stable. Keeping a node preserves its slot. A move adopts destination retention and clears the source Keep choice. The 60-second target assumes ready prerequisites, reachable services and queued matching work.
- Version one excludes cost estimates, maintenance mode, Ansible, job autocomplete, folder scope, alternative cloud identity credentials and concurrent-build quotas. Jenkins makes no scaling decisions and does not replace cloud plugins.
- Existing inbound WebSocket support and ordinary machine startup tools suffice. No new plugin or Remoting 3300 dependency is required. Native enrollment support belongs to the separate Remoting project.
