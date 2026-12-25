# Phase 0 Research: Agent Pools & Self-Enrollment

**Feature**: `001-agent-pools-enrollment` | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

No `NEEDS CLARIFICATION` markers remained in the Technical Context after code reading. Each item below
records a decision, its rationale and the alternatives considered. Code references are to the repository at
`core/src/main/java` unless noted.

## R1. Where pool state is persisted

- **Decision**: Each pool is a `Saveable` model persisted with `XmlFile` under `$JENKINS_HOME/agent-pools/<pool-name>/config.xml` (pool settings, default-token id, maintainers, hook, and the token records without token values). The activity log is a separate `activity.xml` in the same directory.
- **Rationale**: This is how core persists its own configuration (`Nodes`, `Jenkins` config, job configs). Pool data changes infrequently and is small, so an XML file per pool is enough. Splitting the activity log keeps frequent writes out of the configuration file.
- **Alternatives considered**: Storing pools in the global `Jenkins` config (rejected: every activity write would rewrite global config and the 5,000-entry log would bloat it). A database or plugin storage (rejected: no new dependency, and the spec forbids new plugins or identity providers in A-20).

## R2. How a pool agent is represented

- **Decision**: A pool agent is an ordinary `hudson.slaves.DumbSlave` with a `NodeProperty` named `PoolAgentProperty` (`jenkins.agentpools`). The property stores pool name, enrolling token id, hostname, source address, reported facts, enrollment time, `offlineSince` and the `keep` flag. Its mode is `Node.Mode.EXCLUSIVE`, so it never takes jobs without a label expression (FR-004). Membership of a pool is decided by the presence and pool name of this property.
- **Rationale**: The spec says pool agents are "an ordinary agent in every other respect" and must pass the existing agent permissions (FR-052). Reusing `DumbSlave` and the existing `JNLPLauncher` keeps the node list, executor, label and workspace behaviour unchanged. The property is the single marker that separates pool agents from hand-made nodes (FR-024).
- **Alternatives considered**: A new `Slave` subclass (rejected: more persistence and UI work, and it would not be "ordinary"). A marker derived from the node name or description (rejected: fragile and it could be spoofed by renaming).

## R3. Connection secret and the non-pool node rule

- **Decision**: The connection secret is obtained from `JnlpAgentReceiver.DATABASE.getSecretOf(name)`. Enrollment only calls it after confirming that the resolved name belongs to a pool agent of the requesting pool (or is free). Any other node with that name results in a `conflict` error before any secret is read or returned.
- **Rationale**: `JnlpAgentDatabase.getSecretOf` returns `SLAVE_SECRET.mac(clientName)`, which depends only on the agent name. Anyone who knows the name can therefore derive the secret of any node. This is why FR-024 and SC-008 exist: the name check is the security boundary, and it must come before the secret is computed or returned.
- **Alternatives considered**: Generating a per-agent random secret for pool agents (deferred: it would change the secret model for the whole transport and is outside the spec's "remoting unchanged" assumption A-13). Noted as a follow-up hardening item.

## R4. Transport

- **Decision**: The enrollment response sets `webSocket: true`. Agents connect through the existing `jenkins.agents.WebSocketAgents` endpoint (`/wsagents`), which already checks the agent name and secret. No change to remoting or to `WebSocketAgents`.
- **Rationale**: A-13 keeps the remoting protocol unchanged. The WebSocket endpoint already validates `JnlpConnectionState.CLIENT_NAME_KEY` and `SECRET_KEY`, so enrollment only has to supply the name and secret.
- **Alternatives considered**: JNLP over TCP port (rejected: the spec's feature targets environments behind ingress and reverse proxies, FR-055, where the WebSocket path works).

## R5. Token format and storage

- **Decision**: A token is 32 bytes from `SecureRandom`, encoded as base64url with no padding. Only its SHA-256 digest is stored, together with a token id (UUID) and the first 6 characters for display (FR-008). Verification computes the digest of the presented value and looks it up in an in-memory index that is rebuilt from `config.xml` on load.
- **Rationale**: A 256-bit random value cannot be brute forced, so a plain digest meets FR-013 ("store only what is needed to verify") without a per-token salt. An index gives O(1) lookup on the hot enrollment path (SC-004).
- **Alternatives considered**: `ConfidentialStore`/HMAC keys (rejected: adds key management for no security gain with a high-entropy value). Storing the raw value (forbidden by FR-013).
- **Implementation note (deviation, recorded during implementation)**: The default token of each pool is the one exception. Its raw value is kept encrypted with Jenkins `Secret` (in `defaultTokenSecret`) so that the Bootstrap tab can render the install snippets for maintainers after creation. All other tokens store only the digest. The raw value is visible only to users who can manage the pool, and it never appears in the activity log, the data interface, or the hook request. Revisit if FR-013 must be enforced strictly for the default token.

## R6. Concurrency model

- **Decision**: One `ReentrantLock` per `AgentPool` protects the admission critical section: re-validating the token, checking the ceiling, incrementing the token use count, and creating or updating the node. The admission hook call happens outside the lock. The lock is re-taken afterwards and the token and ceiling are re-checked before commit. Node creation goes through `Jenkins.addNode` / `updateNode`, and the pool lock is always taken before any Jenkins-level lock, never the reverse.
- **Rationale**: FR-031 requires a slow hook not to delay other enrollments, while SC-007 requires the ceiling and use limit never to be exceeded. Calling the hook outside the lock and re-validating inside it satisfies both. Holding the lock only for memory operations and node writes keeps the 300-machine scenario (SC-003) within budget.
- **Alternatives considered**: One global lock (rejected: a slow hook in one pool would block every pool). Optimistic counters with retry (rejected: more complex and gives no simpler guarantee at this scale).

## R7. Admission hook HTTP client

- **Decision**: Use `java.net.HttpURLConnection` with the instance's `hudson.ProxyConfiguration` (`createProxy(host)`), a 10-second connect and read timeout, and `setInstanceFollowRedirects(false)`. Redirects are followed manually up to a small fixed limit. The shared-secret header is added only when the target scheme, host and port equal the configured hook URL's. The secret is decrypted from `hudson.util.Secret` just before sending and is never logged.
- **Rationale**: Manual redirect handling is required because the header must be withheld from other hosts (FR-035, A-11). Java's automatic redirect would copy custom headers. `ProxyConfiguration` is the existing mechanism for outbound proxy settings (FR-038).
- **Alternatives considered**: `java.net.http.HttpClient` (rejected: per-host proxy selection is awkward and redirect rules still need custom code). Jenkins' own HTTP utilities (none suitable for a POST with a custom header and manual redirect control).

## R8. Permissions

- **Decision**: Read pages and data use `Jenkins.READ`. Create or delete a pool, set the ceiling and maintainers use `Jenkins.ADMINISTER`. Pool management actions use `pool.canManage(user)`, which is true for an administrator or a user whose id or granted authority matches the maintainer list. Removing an agent requires both the pool-management check and the existing `Computer.DELETE` permission on that agent (FR-052, read conservatively). Enrollment is unauthenticated apart from the token.
- **Rationale**: Maps directly to the Permissions table in the spec and reuses Jenkins' existing `Permission` objects (A-20).
- **Alternatives considered**: Granting maintainers `Computer.DELETE` implicitly (rejected: it would silently widen agent rights beyond the pool). This choice may need revisiting if maintainers report being unable to remove their own agents; recorded as an open question below.

## R9. Unauthenticated enrollment endpoint

- **Decision**: Two root actions. `AgentPools` (`RootAction`, URL `agent-pools`) serves the authenticated UI and the data interface. `AgentPoolEnrollment` (`UnprotectedRootAction`, URL `agent-enroll`) serves only `POST /agent-enroll/{pool}`. A `CrumbExclusion` exempts that POST path from the CSRF crumb check. Both return 404 when `jenkins.agentpools.enabled=false`.
- **Rationale**: Jenkins `RootAction` requires authentication to reach the URL, so enrollment needs its own unprotected root action (FR-017, FR-051). Separating the two keeps every authenticated page behind normal checks.
- **Alternatives considered**: Putting enrollment under `agent-pools` with per-method checks (rejected: one missed check would expose the authenticated pages). Using the existing `wsagents` path (rejected: it is for the transport, not enrollment).

## R10. Retention and offline tracking

- **Decision**: `AgentPoolRetentionWork` extends `hudson.model.PeriodicWork` with a one-minute recurrence. It removes each pool agent whose `offlineSince` is older than the pool's retention time and whose `keep` flag is false. `offlineSince` is set by a `hudson.slaves.ComputerListener` `onOffline` hook and cleared on `onOnline`.
- **Rationale**: Uses existing extension points and avoids touching `RetentionStrategy`, which the existing `DumbSlave` already configures. A one-minute period keeps removal within a minute of the retention time.
- **Alternatives considered**: A custom `RetentionStrategy` (rejected: the existing strategy is per-node and would need per-pool configuration duplicated on each agent). Relying on `Computer` idle time (rejected: it measures idleness, not offline duration).

## R11. Metrics (FR-047)

- **Decision**: Core has no metrics registry. `micrometer-observation` is present, but there is no `micrometer-core` registry on the core classpath. `AgentPoolMetrics` keeps in-process counters and timers (enrollments, refusals by reason, hook latency, agents per pool, enrollment-to-first-build) and exposes them through the pool data interface (`metrics` block). Wiring them to an external metrics system is an open item.
- **Rationale**: Delivers the required measurements without adding a dependency to core. The gap is reported rather than hidden.
- **Alternatives considered**: Adding Micrometer registry to core (rejected for this feature: a new core dependency needs its own review). Logging-only metrics (rejected: not queryable).

## R12. Hook payload and data minimisation

- **Decision**: The hook body is `{"pool": <name>, "tokenNote": <note>, "request": <enrollment body>}`. The token value, token id, connection secret and the agent's secret are never included (FR-033, A-10). The hook response is parsed as JSON with `allow`, `reason` and `labels` (see [contracts/admission-hook.md](contracts/admission-hook.md)).
- **Rationale**: Matches the spec's data minimisation rule and keeps the hook contract small.

## R13. Label and name rules

- **Decision**: Labels are validated using the same rules that Jenkins applies to labels in node configuration (`hudson.model.labels.LabelAtom` and `hudson.model.Label` parsing). A label is invalid if it is empty, contains whitespace, or contains a label operator (`&`, `|`, `!`, `(`, `)`). An invalid label rejects the whole request (FR-028) with `invalid_request`. Node names are normalised by replacing each character Jenkins rejects with `-`, then validated with `Jenkins.checkGoodName` (FR-021).
- **Rationale**: Reusing the existing label and name rules means pool labels behave exactly like node labels (SC-009).

## R14. Data interface and API

- **Decision**: `AgentPool` exposes its data with `hudson.model.Api` and `@Exported` view objects (`AgentView`, `TokenView`, `ActivityEntryView`, `HookView`). Token views omit values and hashes. The `depth` parameter includes agents, tokens, bootstrap and activity from depth 1 (FR-043).
- **Rationale**: Core already serves JSON and XML this way, so it needs no new serializer. Whitelisting the view objects keeps secrets out of responses (SC-008).

## R15. Feature gate

- **Decision**: `AgentPoolsFeature.isEnabled()` reads `jenkins.agentpools.enabled` with `jenkins.util.SystemProperties.getBoolean(name, true)`. It is checked at the start of each root action, each CLI command and each enrollment request.
- **Rationale**: Matches FR-053 and FR-054 and uses the project's standard property helper.

## R16. Token lifetimes and default-token rotation

- **Decision**: Token lifetimes are 1 hour, 24 hours or 7 days, with 24 hours as the default (FR-007). Each pool gets a default token valid for 7 days. A `PeriodicWork` creates a new default token when the current one has one day or less left, and records the rotation in the activity log. Old default tokens remain valid until they expire (FR-010, A-9).

## R17. Re-enrollment and token use accounting

- **Decision**: A token use is consumed only when a machine joins for the first time or moves in from another pool. Re-enrollment by the same machine with the same token id does not consume a use (A-6, FR-020). "Same machine" means the same agent name and the same stored hostname, or the same agent name when no hostname was sent. A single-use token is consumed by the first enrollment and may be reused only by the same machine (A-7).

## R18. Returning machine and online conflicts

- **Decision**: A returning machine whose agent is currently online is accepted only if the request comes from the same hostname and source address as the stored values. Otherwise the request is refused with `conflict` (FR-025, A-5). Returning machines do not count against the ceiling (FR-019).

## R19. Executor bounds

- **Decision**: The executor count must be between 1 and 64 inclusive. A request outside this range is refused with `invalid_request`. The spec does not give a bound; 64 is chosen to match typical controller-side limits and can be changed in one constant.

## R20. Repository conventions

- **Decision**: Java source under `core/src/main/java/jenkins/agentpools/`, Jelly views and help files under `core/src/main/resources/jenkins/agentpools/`, unit tests under `core/src/test/java/jenkins/agentpools/`, integration tests with `JenkinsRule` under `test/src/test/java/jenkins/agentpools/`. Formatting with `mvn spotless:apply` (CONTRIBUTING.md). No new third-party dependencies.
- **Rationale**: Follows `jenkins/agents/` and `WebSocketAgents` as nearby precedent and CONTRIBUTING.md.

## Open questions carried forward

1. Whether maintainers should be able to remove agents without holding `Computer.DELETE` (R8).
2. How FR-047 metrics reach an external metrics system (R11).
3. Whether per-agent secrets should replace the name-derived secret for pool agents (R3). Out of scope for this feature.
