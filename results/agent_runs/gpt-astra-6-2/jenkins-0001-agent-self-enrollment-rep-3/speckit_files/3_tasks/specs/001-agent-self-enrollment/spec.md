# Feature Specification: Agent Pools & Self-Enrollment

**Feature Branch**: Existing detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved product requirements for Agent Pools & Self-Enrollment, v1.2.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate a fleet and start its first build (Priority: P1)

An administrator gives the Helix build-infrastructure group a pool with room for 40 machines. A maintainer copies its cloud-init snippet into a launch template. From then on, each new VM can take a matching job as soon as it boots.

**Why this priority**: This replaces the administrator ticket or privileged boot script on the path to the first build.

**Independent Test**: Start with an empty controller, one administrator, one group member and a queued labeled job. Create the pool and boot a VM from the copied template.

**Acceptance Scenarios**

1. **Given** an empty pool, **when** the maintainer bootstraps the VM, **then** it appears online in both Nodes and the pool and runs the matching job.
2. **Given** the same maintainer, **when** they change the pool's executor default, **then** the next machine receives the new value without a restart. Only the administrator can raise the ceiling or change ownership.

### User Story 2 - Issue and retire a machine credential (Priority: P1)

A team lead issues a single-use token for a Windows installer and can later identify and remove the machine that used it.

**Why this priority**: Teams need bounded access and named accountability before distributing launch templates.

**Independent Test**: Give a maintainer a pool and two machines. Attempt both enrollments with one single-use token.

**Acceptance Scenarios**

1. **Given** one remaining use, **when** both machines apply concurrently, **then** precisely one joins and Activity identifies the creator and token used.
2. **Given** a reusable token with an online agent, **when** the maintainer revokes it, **then** a fresh enrollment fails immediately and the online agent continues working until explicitly removed.

### User Story 3 - Discover capacity and route a build (Priority: P1)

A developer uses the pool overview to select labels for a Freestyle or Pipeline job. A platform team updates its image and machines report the capabilities it now provides.

**Why this priority**: Enrollment delivers value when jobs reach suitable machines through existing job configurations.

**Independent Test**: Use a pool offering linux and an image reporting docker and cuda12. Queue matching, unmatched and unlabeled jobs.

**Acceptance Scenarios**

1. **Given** an authorized capability, **when** the image reports it, **then** the agent can run jobs matching the combined label expression. Unmatched and unlabeled jobs stay off that agent.
2. **Given** a read-only user, **when** they inspect the pool, **then** they can identify its labels, online count, ceiling and utilization without receiving an enrollment credential.

### User Story 4 - Admit inventory-approved hosts (Priority: P2)

A maintainer connects the pool to asset inventory. Inventory can refuse unknown hosts and supply rack labels for known ones.

**Why this priority**: Regulated teams need an admission decision they can inspect before trusting a machine.

**Independent Test**: Configure a test inventory service with a known host, an unknown host and a delayed response.

**Acceptance Scenarios**

1. **Given** a working inventory service, **when** the two hosts apply, **then** the known host gets its approved rack label and the unknown host receives the inventory refusal reason.
2. **Given** a service timeout, **when** a host applies, **then** the configured availability policy determines the outcome and Activity records the failure. Other requests can progress independently.

### User Story 5 - Rebuild, promote and retire hosts (Priority: P2)

An SRE rebuilds a machine from a fresh disk, promotes it from staging to production, then retires it at the end of its service life.

**Why this priority**: Stable agent records preserve build history and keep fleet capacity counts meaningful.

**Independent Test**: Start with a known agent, authorize its replacement and promotion, and observe its history and both pools' counts through removal.

**Acceptance Scenarios**

1. **Given** an authorized returning host, **when** it enrolls with its previous name, **then** its history and workspace paths remain and obsolete capabilities disappear.
2. **Given** an authorized move and space in production, **when** the host uses its production token, **then** one node remains and both pools record the move.
3. **Given** two offline agents of equal age with one marked Keep, **when** retention elapses, **then** only the unmarked agent is removed.

### Edge Cases

- Concurrent requests for the last place or last token use yield exactly one success. Revocation, deletion or expiry while inventory is responding takes effect before admission completes.
- A returning member occupies its existing place even at capacity. A failed transfer leaves the source membership intact. Offline and kept members occupy places until removed.
- Normalization can give distinct requested names the same spelling. An unverified collision, including with an independently managed node, returns a conflict and leaves the existing node and connection details private.
- If an agent reconnects before its retention interval ends, the next disconnection starts a fresh interval. A restart preserves elapsed offline time, Keep status, token limits and membership.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Observable requirement |
| --- | --- |
| FR-01 | Manage Jenkins → Agent Pools lists instance-wide pools. Only Overall/Administer can create or delete pools, set ceilings and assign maintainer users or groups. Pool names must be unique and URL-safe. |
| FR-02 | Administrators and the named pool's maintainers can edit description, space-separated labels, executors per agent (default 1), remote root (default `/home/jenkins/agent` or `C:\jenkins\agent` on Windows), offline retention (default 10 minutes) and admission settings. Changes take effect without restart. |
| FR-03 | Nodes and the dashboard link to Agent Pools. Each pool at `/manage/agent-pools/<pool>/` has Overview, Agents, Tokens, Bootstrap, Activity and Settings. Overall/Read grants discovery, Overview, Agents, Bootstrap and Activity. Overview displays offered labels, online members versus ceiling and busy executor time as a share of available executor time over the preceding 24 hours. Indicate when no capacity was observed. |
| FR-04 | Deletion disconnects and removes every pool member and revokes every token, including overlapping defaults. Existing Jenkins Computer permissions continue to govern ordinary node actions. Delegated pool management applies only to the named pool. |
| FR-05 | Maintainers and administrators can issue a token with a note, expiry of 1 hour, 24 hours (default) or 7 days, and a maximum of 1 through the pool ceiling successful enrollments. Display its full value once on issuance. Thereafter Tokens shows the first six characters, note, creator, creation and expiry times, uses and Revoke. Only maintainers and administrators can access Tokens. |
| FR-06 | Create a seven-day default token with each pool. It admits any number of machines over its lifetime subject to available places. Rotate one day before expiry and honor the predecessor through its own expiry unless revoked. Revoking the current default provides a fresh bootstrap credential immediately. |
| FR-07 | Revocation prevents further enrollment while enrolled agents stay connected. The Agents action “Remove agents enrolled with this token” removes current members whose latest successful enrollment used the selected token. |
| FR-08 | Bootstrap offers individually copyable cloud-init, Kubernetes DaemonSet, systemd and Windows PowerShell service snippets. For maintainers and administrators each contains the configured controller URL, pool and live default token. Other readers see the same instructions with a token placeholder. Each snippet enrolls the host and starts the inbound agent with the returned connection settings. |
| FR-09 | A machine can send HTTPS JSON to `POST /agent-pools/<pool>/enroll` with a pool bearer token and no user account, session or crumb. Accept optional name, hostname, os, arch, java, labels (list), executors and facts (named machine attributes). Success returns name, secret, url, webSocket set to true and workDir. Use the configured external root URL behind reverse proxies and TLS termination. |
| FR-10 | Validate the token, pool capacity and admission decision before granting connection details. Each committed admission creates or updates one agent, consumes one use and records one success. Failure leaves membership and use counts unchanged. Independent admissions can finish while another waits on its hook. |
| FR-11 | Resolve the name from requested name, then hostname, then pool name plus a hyphen and eight random hexadecimal digits. Replace invalid node-name characters with hyphens. A verified same-machine enrollment preserves the node, build history, workspace paths and statistics and refreshes membership, labels, facts and executor count. An authorized move using a destination token changes the existing membership and records both sides. |
| FR-12 | Use exclusive labeled-job scheduling for every member. Refresh labels from pool labels, machine labels, os, arch and hook labels on each successful enrollment, subject to the routing authority described below. Use requested positive executor count when supplied, otherwise the pool default. Support existing Freestyle and Pipeline label expressions and ordinary inbound WebSocket connections. |
| FR-13 | Failures return JSON with error code and human-readable message. Return 401 for unknown, wrong-pool, expired or revoked credentials, 403 for admission refusal (include its safe reason), 409 for exhausted uses, full pool or identity conflict, 400 for malformed input, and 503 for required inventory unavailable. |
| FR-14 | Maintainers can configure an HTTP or HTTPS admission URL, optional shared secret and unreachable policy. Send the submitted machine attributes plus pool and tokenNote by POST, with the optional secret in X-Jenkins-Pool-Secret. Honor controller proxy settings. A successful service response supplies a boolean allow, optional reason and optional labels. Explicit denial always refuses enrollment. |
| FR-15 | Bound the whole hook call including redirects to 10 seconds. Follow permitted redirects. Timeout, invalid reply and non-200 status use the pool's unreachable policy (refuse by default, optionally allow without hook labels). Test hook sends a sample under the same destination rules and displays sanitized response status, headers and body without creating an agent or consuming a use. |
| FR-16 | Agents lists name, status, labels, executors, enrollment time, token note, image fact and last build. Maintainers can disconnect, remove or mark their pool's members Keep. Remove a continuously offline member when its retention interval expires unless kept. |
| FR-17 | Support list-agent-pools, create-enrollment-token with pool, optional --uses, --ttl and --note, revoke-enrollment-token by pool and prefix, and remove-pool-agent by pool and name. Apply the corresponding page permissions. Creation prints the token. Reject ambiguous prefixes without revoking anything. |
| FR-18 | Pool api/json and api/xml under the management URL expose the caller's permitted page data. Depth 1 includes permitted Agents, Tokens, Bootstrap and Activity details. General-purpose exports omit reusable secrets even for maintainers. |
| FR-19 | Keep the latest 5,000 activity entries per pool across restarts. Record enrollments with agent, token note and creator, source IP and facts, refusals with reasons, hook status and latency, creation and revocation of tokens, removals and moves. For non-success or unparseable hook replies include up to the first 2 KB of sanitized diagnostic body. Treat supplied content as text and redact credentials from all diagnostic surfaces. |
| FR-20 | Publish enrollments per minute, refusals by reason, hook latency, agents per pool and elapsed time from enrollment to first build through the controller's existing metrics facilities. |
| FR-21 | Ship in core, enabled by default, initially with an empty listing. Setting jenkins.agentpools.enabled=false hides pool navigation and disables pool interfaces and enrollment. Supply Swarm migration guidance mapping -labels, -name and -executors to the corresponding enrollment fields. |

### Key Entities

- **Pool** groups agents under one ceiling, scheduling policy, admission policy and set of maintainers.
- **Enrollment token** belongs to one pool and carries issuer, note, validity period, use allowance, consumption and revocation state. Each rotation has a distinct identity.
- **Agent membership** associates an ordinary Jenkins node with one current pool, its enrollment provenance, capabilities, facts, status and retention decision.
- **Admission decision** records whether inventory accepted a request and which additional capabilities it attested.
- **Activity entry** describes a dated event in one pool. A move is visible in both affected histories.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** A prepared machine with a valid token starts a queued matching build within 60 seconds of boot with no administrator action.
- **SC-02** On an eight-vCPU reference controller with available capacity, 300 simultaneous enrollments into one pool finish within 60 seconds. Delaying one inventory response for 10 seconds allows unaffected enrollments to finish before it returns.
- **SC-03** Without inventory checks, the 95th percentile of enrollment response times is under 500 milliseconds on the reference controller.
- **SC-04** A non-administrator team lead can complete each of the four bootstrap workflows, issue and revoke a one-off credential, and retire its machine without administrator assistance.
- **SC-05** By May 2027 the design partners' median time from machine boot to available agent is under two minutes. Six months after LTS, provisioning ticket volume is at least 50% below the equivalent pre-release period. Within one year of release, at least 30% of baseline Swarm users have migrated.

## Assumptions

- The all-tokens-expire goal governs UI and CLI alike. The CLI rejects --ttl 0. Default manually issued tokens to one use. Attribute initial default issuance to the administrator creating the pool and identify automatic rotations as such with the original issuer lineage.
- The default token is the sole repeat-display exception to one-time disclosure. Only people permitted to issue credentials can copy it. Read access to Bootstrap or a nested export confers no enrollment authority.
- A name identifies a candidate record. Reuse requires independently verified continuity, such as possession of the existing machine credential or confirmation of a stable machine identity by trusted inventory. A fresh-disk rebuild can use inventory confirmation. A transfer also requires source-owner authorization (which may be granted in advance). Ordinary manually managed and controller nodes are ineligible for adoption.
- Administrators define which scheduling labels each pool can confer, including implicit node-name labels. Maintainers, images and inventory can select within that authority. Reject enrollment or settings that would grant an unauthorized label. This lets Helix change approved CUDA capabilities while preserving exclusive routing to Northwind's signing machines.
- Hook testing and live admission share an administrator-controlled destination policy covering resolved addresses and every redirect. Send the shared secret only to its authorized origin. Reader-visible activity uses safe facts and diagnostic summaries, with detailed sanitized hook diagnostics limited to maintainers and administrators.
- Capacity measures current membership, while token uses count successful enrollments including returns and moves. A same-pool refresh needs no free place. If a ceiling is lowered below occupancy, existing members remain and new members wait for capacity.
- The boot target assumes a prepared image, reachable controller, spare capacity and a waiting eligible job. Existing inbound transport and agent access controls apply. No new plugin is required. Bootstrap uses an HTTPS client and the existing agent launcher, so delivery does not depend on the separate remoting 3300 enrollment option.
- V1 covers externally launched machines in instance-level pools. Cloud provisioning, autoscaling decisions, folder ownership, cloud identity documents and concurrent-build quotas are outside scope. Defer cost estimates, maintenance mode, Ansible snippets and job-label autocomplete. Release targets are the February 9, 2027 weekly and May 2027 LTS.
