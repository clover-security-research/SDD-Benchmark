# Phase 0 Research: Agent Pools & Self-Enrollment

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

No `[NEEDS CLARIFICATION]` markers existed in the spec (`checklists/requirements.md` confirms this). The unknowns below came from the Technical Context and the spec's Assumptions. Each is resolved with a decision. Where the decision depends on code that was read but not yet exercised, the entry says so.

Evidence was gathered by reading the checkout at `core/`, `cli/` and `websocket/`. File references are repo-relative.

---

## R-1: Where the enrollment endpoint lives and how it is reached without a user

**Question**: How does an unauthenticated machine reach a controller URL under the normal security model?

**Findings**:
- `core/src/main/java/jenkins/agents/WebSocketAgents.java` implements `UnprotectedRootAction`. It authenticates the agent by a header secret checked against `JnlpAgentReceiver.DATABASE`, not by a Jenkins user.
- `core/src/main/java/hudson/cli/CLIAction.java` and `core/src/main/java/hudson/security/WhoAmI.java` also implement `UnprotectedRootAction`.
- `core/src/main/java/hudson/security/csrf/CrumbFilter.java` enforces crumbs on POST. Crumb exclusions are `CrumbExclusion` extensions. Existing ones are `hudson/cli/CliCrumbExclusion.java` and `jenkins/security/ApiCrumbExclusion.java`.

**Decision**: Expose the endpoint as an `UnprotectedRootAction` named `agent-pools` with `POST /agent-pools/<pool>/enroll`. Add `EnrollmentCrumbExclusion` that matches only that path shape. The endpoint performs all authorization itself: bearer token → pool, then the FR-017 check order.

**Rationale**: It is the existing mechanism for unauthenticated, self-authenticated endpoints in core. The crumb exclusion is narrow, so other POST endpoints keep CSRF protection.

**Alternatives considered**:
- Put the endpoint under `/computer/` or `/nodes/`. Rejected: those are behind the Overall/Read and Computer ACL checks, and would require a user.
- Use an API token and a service user. Rejected: it recreates the Swarm user account model that G4 removes.

---

## R-2: Per-enrollment connection secret versus the core agent secret

**Question**: FR-024 requires a fresh connection secret on every enrollment, but `JnlpAgentReceiver.DATABASE.getSecretOf` returns `SLAVE_SECRET.mac(name)`, which is deterministic. How can a fresh secret be issued without breaking other agents?

**Findings**:
- `core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java` defines `SLAVE_SECRET` and `JnlpAgentDatabase.getSecretOf(name) = SLAVE_SECRET.mac(name)`.
- `core/src/main/java/jenkins/agents/WebSocketAgents.java` (line ~88) compares the presented secret with `JnlpAgentReceiver.DATABASE.getSecretOf(agent)`. The JNLP handshake uses the same database.
- `core/src/main/java/hudson/slaves/SlaveComputer.java` `getJnlpMac()` returns the same derived value. `jenkins/slaves/EncryptedSlaveAgentJnlpFile.java` uses it to build the JNLP file.
- `JnlpAgentReceiver` is an `ExtensionPoint` with `owns(clientName)`. `exists(clientName)` consults every receiver.

**Decision**:
1. Store a random 256-bit connection secret per pool agent, in `PoolAgentProperty` as `hudson.util.Secret` (encrypted at rest with the controller key).
2. Add `PoolAgentJnlpReceiver extends JnlpAgentReceiver`. Its `owns(name)` is true when the node has a `PoolAgentProperty`.
3. Change `JnlpAgentDatabase.getSecretOf(name)` so that it asks the receivers for a per-agent secret first (new protected hook, for example `JnlpAgentReceiver#secretOf(String)` returning `null` by default) and falls back to `SLAVE_SECRET.mac(name)` only when none answers.
4. Each successful enrollment replaces the stored secret. The previous secret stops working immediately (the spec's Assumption).
5. Compare secrets in constant time. The existing `MessageDigest.isEqual` in `WebSocketAgents` already does this.

**Rationale**: This is the smallest change that keeps non-pool agents exactly on the existing path. Pool agents get the per-enrollment secret the spec requires, and both JNLP and WebSocket transports get it because they share `DATABASE`.

**Alternatives considered**:
- Rotate the JNLP MAC by changing the agent name or the controller secret. Rejected: changing the controller secret breaks every agent.
- Keep the deterministic secret and rely on revocation. Rejected: a copied secret would stay valid after a rebuild, which the spec rejects.
- A separate secret store outside the node. Rejected: it adds a second place to clean up on removal and on pool deletion.

**Risk for security review**: this is the only change to an existing authentication path. Non-pool agents must be tested to behave exactly as before.

---

## R-3: Storage layout and persistence of pool state

**Question**: How are pools, tokens and Activity persisted, and how are they kept consistent with nodes?

**Findings**:
- `core/src/main/java/jenkins/model/Nodes.java` stores nodes as XML under `$JENKINS_HOME/nodes/` through `XmlFile`, and writes under `Queue.withLock`. `updateNode`, `addNode`, `removeNode` and `replaceNode` all use this lock.
- `core/src/main/java/jenkins/model/Jenkins.java` exposes `addNode`, `updateNode`, `removeNode`, `setNodes`.
- `core/src/main/java/hudson/XmlFile.java` is the XML persistence helper that core model objects use.

**Decision**:
- Pool configuration and token records: `$JENKINS_HOME/agent-pools/<pool>/config.xml` (XML via `XmlFile`, saved on change). Token records include the SHA-256 hash, first six characters, note, creator and timestamps, but never the token value.
- Activity: `$JENKINS_HOME/agent-pools/<pool>/activity.log`, one JSON object per line. It is appended on each event and compacted to the newest 5,000 entries when it exceeds 5,000 + a fixed slack. It is not rewritten on each enrollment.
- Agents remain ordinary nodes in `Nodes`. Pool membership lives in `PoolAgentProperty` on the node, so removing a pool or a node leaves no orphaned membership.
- Pool-to-agent counts are derived from `Jenkins.get().getNodes()` filtered by `PoolAgentProperty`, under the pool lock. No separate count is persisted, which avoids a second source of truth.

**Rationale**: Matches the existing Jenkins storage style. Keeping Activity out of `config.xml` avoids rewriting a large XML file on every enrollment (NFR-002). Deriving counts from nodes avoids drift.

**Alternatives considered**:
- A relational database or new service. Rejected: Jenkins core has no database dependency, and the spec limits v1 to the controller.
- In-memory Activity. Rejected: Activity must survive restart.
- A count field in pool config. Rejected: two writers (enrollment and node removal) could drift.

---

## R-4: Atomic ceiling and token-use checks without a pool-wide lock during the hook

**Question**: FR-028 requires atomic reservation of the ceiling and each token's uses, with no lock held during the hook call. How is that achieved?

**Findings**:
- `Queue.withLock`/`Queue.runWithLock` (`core/src/main/java/hudson/model/Queue.java`) is the global lock that `Nodes` uses. Holding it during a 10-second hook would block all of Jenkins' scheduling.

**Decision**: Use a `ReentrantLock` per `AgentPool` (not the `Queue` lock). The enrollment flow is:
1. Parse the token from `Authorization: Bearer`. Hash it with SHA-256 and look it up in the pool's token index. No lock is needed for this read; the index is copy-on-write (`volatile` snapshot).
2. Pre-check FR-017 items 1–2 without the lock (revoked, expired, uses left, pool ceiling). Failing here is a cheap refusal.
3. Call the admission hook (if configured) with **no lock held**. Hook calls run on the request thread with a 10-second timeout (`AdmissionHookClient`). A slow hook therefore delays only its own request (NFR-003).
4. Commit under the pool lock: re-validate token state and uses, re-count pool agents, create or update the node, increment the token's uses, save the token record, and append Activity. If the node write needs the `Queue` lock, it is taken inside the pool lock. The global order is always **pool lock → Queue lock**, and no path takes the pool lock while holding the `Queue` lock.
5. If the commit-time check fails (ceiling reached or token used up while the hook ran), refuse with 409 and still record the hook call in Activity (spec Edge Cases).

**Rationale**: The lock is held only for in-memory checks and one node write. Lock ordering is fixed, so there is no deadlock. Per-pool locks let different pools enroll independently.

**Alternatives considered**:
- One global enrollment lock. Rejected: serializes hooks and violates NFR-003.
- Compare-and-set counters only. Rejected: node creation cannot be made atomic with a counter, so a counter can drift from the real node set.
- Queue lock for everything. Rejected: blocks the scheduler during hook calls.

**Measurement**: NFR-001 and NFR-002 are verified by `EnrollmentConcurrencyTest` and the timing steps in `quickstart.md`. If the Queue lock becomes the bottleneck, node writes are the first candidate for batching. That is not in v1.

---

## R-5: Token generation, hashing and rate limiting

**Question**: How are tokens made unguessable, stored safely and protected from guessing (FR-009, FR-013, NFR-004)?

**Decision**:
- Generate tokens from `java.security.SecureRandom` with 32 bytes (256 bits), encoded in URL-safe base64 without padding, with a fixed prefix so that scanners can recognise them. The first six characters after the prefix are stored for display.
- Store only `SHA-256(token)` (hex). SHA-256 is sufficient because the token has 256 bits of entropy, so a slow password hash adds nothing and would cost enrollment latency (NFR-002).
- Compare hashes with `MessageDigest.isEqual`.
- Rate limit only failed token lookups: a per-source-address fixed window (for example 30 failures per minute) held in a Guava `Cache` with expiry. Successful enrollments are not counted, so 300 machines behind one NAT are not throttled by success traffic. Source address is `request.getRemoteAddr()`. Behind a reverse proxy this is the proxy address unless the instance's proxy trust is configured. That is recorded as a risk (see Open Risks).

**Rationale**: 256-bit random tokens cannot be guessed, so rate limiting is a second layer that limits brute force on prefixes. Hashing protects tokens from disk and backup exposure.

**Alternatives considered**:
- Bcrypt or PBKDF2 for token hashes. Rejected: unnecessary for high-entropy tokens and adds latency to every enrollment.
- Store tokens encrypted with `Secret`. Rejected: the spec requires the full value to be shown only once, so the controller never needs to decrypt it.
- Rate limit on all requests. Rejected: it would throttle the 300-machine scale-out.

---

## R-6: Admission hook client

**Question**: How is the hook called, with which timeout, proxy and redirect behaviour (FR-030–FR-033, FR-037)?

**Findings**:
- `core/src/main/java/hudson/ProxyConfiguration.java` is the instance proxy configuration. Other core code uses it to open connections.
- The JDK `java.net.http.HttpClient` supports `Redirect.NORMAL` and per-request timeouts.

**Decision**: Use `java.net.http.HttpClient` built with the instance proxy settings from `ProxyConfiguration` (how to map them onto `HttpClient` is to be confirmed when implementing; the spec requires only that the instance's proxy settings apply) and `Redirect.NORMAL`, a 10-second request timeout (FR-032), and the body read limited to 2 KB for Activity (FR-037). The request is JSON: the enrollment description plus `pool` and `tokenNote` (FR-030). The shared secret, if set, goes in a header named `X-Jenkins-Pool-Hook-Secret`. Classification (FR-031): HTTP 200 with a valid JSON `allowed`, `reason`, `labels` document → allow or refuse; any other status, timeout, connection failure, or unparseable body → unreachable. The Settings tab Test hook action uses the same client and never touches tokens or nodes.

**Rationale**: `HttpClient` gives the 10-second timeout and redirect rules without new dependencies. Using the instance proxy keeps behaviour consistent with plugins.

**Alternatives considered**:
- `HttpURLConnection`. Rejected: no per-request timeout that covers the whole exchange.
- Hook call through a Jenkins `Launcher`/`Channel`. Rejected: not an HTTP concern.

**Risk**: The hook URL can point to internal addresses (spec Assumptions, recorded for the security review). The Test hook output is bounded to status, headers and 2 KB of body.

---

## R-7: Labels, executors and remote root on enrollment

**Question**: How are labels computed (FR-022), reserved labels applied (FR-029), executors chosen (FR-023) and the remote root set (FR-001)?

**Decision**:
- Labels = union of pool labels, machine-reported labels minus reserved labels, hook labels, plus `os` and `arch` facts (`linux`, `amd64`). Machine labels are validated with the same rules as node labels. Attempts to add reserved labels are recorded in Activity (FR-029).
- Executors = machine-requested count if it is a positive integer, otherwise the pool default (FR-023).
- Remote root = pool setting; Windows machines get `C:\jenkins\agent` by default when the reported OS is Windows (FR-001).
- Labels, executors and pool membership are recomputed on every enrollment (FR-019, FR-022).

**Rationale**: Recomputation makes image changes flow into labels without admin action (User Story 4).

---

## R-8: Name resolution and collisions

**Question**: How is the agent name derived and how are collisions with non-pool nodes or other pools handled (FR-018–FR-021)?

**Decision**: Resolve the name in this order: requested name, then hostname, then `<pool>-<8 hex>`. Convert it to the controller's valid node-name form by replacing invalid characters with `-` (reuse the existing node-name validation in `Jenkins` and `Nodes`). Then:
- existing node that is a pool agent of the same pool → update (FR-019);
- existing node that is a pool agent of another pool → move, which requires a valid token of the target pool (FR-021);
- existing node that is not a pool agent → 409, node unchanged (FR-020);
- no node → create.

**Rationale**: Matches the spec's collision rules. The move is recorded in both pools' Activity.

---

## R-9: Retention and removal

**Decision**: `PoolAgentRetentionWork extends PeriodicWork` (`core/src/main/java/hudson/model/PeriodicWork.java`) runs at a short interval and removes pool agents offline for longer than their pool's retention time, unless marked Keep. Offline time comes from `Computer` state. Removal uses `Jenkins.removeNode` so the existing node-removal listeners run. Pool deletion disconnects and removes all agents and revokes all tokens (FR-005).

**Rationale**: Uses the existing periodic-work scheduling of core.

**Alternative considered**: Use `RetentionStrategy` on each agent. Rejected: retention is a pool setting and must apply without touching each agent (FR-006).

---

## R-10: UI placement, permissions and API

**Decision**:
- Manage Jenkins entry: `ManagementLink` (`core/src/main/java/hudson/model/ManagementLink.java`), titled "Agent Pools". Its visibility is gated by the feature switch (FR-043).
- Nodes page and dashboard side panel link: contributed as links to `/agent-pools/`. The exact dashboard-panel extension point was not verified in this phase. The fallback is a Nodes-page link plus the Manage Jenkins entry, which still meets FR-004. Verify during implementation.
- Permissions: Pool list, Overview, Agents, Activity and JSON are `Jenkins.READ` (Overall/Read). Tokens, bootstrap snippets with token values and hook bodies are shown only to maintainers and administrators (FR-041), checked with an ACL helper on the pool. Create and revoke tokens, labels, executors, remote root, retention, reserved labels, hook, remove agents: maintainers and administrators (FR-042). Ceiling, maintainers, create and delete pool: administrators only (FR-002).
- Data: `Api` on each pool model object (`core/src/main/java/hudson/model/Api.java`) gives JSON and XML. `depth=1` includes Agents, Tokens, Bootstrap and Activity, each filtered by the requester's permission (FR-039).

**Rationale**: Uses the same permission checks as the existing Nodes page and `Computer` actions, so the security model does not fork.

---

## R-11: CLI

**Decision**: Four `CLICommand` subclasses in `core/src/main/java/hudson/cli/`, each calling the same service method as the matching UI action and checking the same permission (FR-038). Commands: `list-agent-pools`, `create-enrollment-token`, `revoke-enrollment-token`, `remove-pool-agent`. `--ttl 0` (never expires) is accepted only by the CLI (FR-008).

**Rationale**: Existing command pattern in `hudson/cli`, and one permission path per action.

---

## R-12: Testing approach

**Decision**:
- Unit and integration tests run under JUnit 5 with the Jenkins test harness, as in `core/src/test/java/hudson/slaves/`.
- Hook tests use the JDK `com.sun.net.httpserver.HttpServer`, so no new test dependency is added.
- The 300-concurrency test uses an `ExecutorService` and a `CountDownLatch` start gate, with the reference "one slow hook" case implemented as a delayed handler.
- No `Messages` text is hard-coded in tests; they assert on error codes.

---

## Open Risks (carried to the security review)

1. **Hook destinations**: arbitrary http and https URLs can reach internal services (spec Assumptions). Output is bounded, but the request itself is not restricted in v1.
2. **Source address behind a reverse proxy**: the rate limiter keys on the remote address. If the instance is behind a proxy without trust configuration, all machines share one bucket and the limit could block legitimate enrollments. Mitigation in v1: document that proxy trust must be configured; limit only failures.
3. **Secret path change in core** (R-2): the only edit to existing authentication; needs focused tests for non-pool agents.
4. **Dashboard side-panel placement** (R-10) is not verified and falls back to Nodes and Manage Jenkins.
