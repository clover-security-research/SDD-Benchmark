# Research: Agent Pools & Self-Enrollment

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

Each entry records a decision, the reason for it, and the alternatives considered. Facts about the repository were checked by reading the code at the current checkout (Jenkins core `2.591-SNAPSHOT`). Items marked **SPIKE** must be confirmed by a short prototype before the related tasks are started.

## Facts verified in the repository

- Agent connection secret: `jenkins/slaves/JnlpAgentReceiver.java` defines `SLAVE_SECRET` (HMAC key). `JnlpAgentReceiver.JnlpAgentDatabase.getSecretOf(name)` returns `SLAVE_SECRET.mac(name)`, so the secret is derived from the agent name only. `jenkins/agents/WebSocketAgents.java:88` compares the presented secret with `JnlpAgentReceiver.DATABASE.getSecretOf(agent)` using `MessageDigest.isEqual`. JNLP and WebSocket share this check.
- `hudson/slaves/SlaveComputer.java:187` `getJnlpMac()` returns the same name-derived value.
- `JNLPLauncher` has constructors taking a `boolean enableWorkDir` and the tunnel and vmargs options. WebSocket mode is the inbound WebSocket agent connection (`websocket/` module at repo root, `jenkins/agents/WebSocketAgents`).
- `hudson/security/csrf/CrumbExclusion.java` exists, so a path can be exempt from the crumb check without a global change.
- `jenkins/model/Jenkins.java` and `hudson/model/Nodes`-style operations: `addNode`, `updateNode`, `removeNode`, `addNodeIfAbsent` exist in `jenkins/model/Nodes.java`.
- `hudson/model/AsyncPeriodicWork.java` and `hudson/slaves/ComputerListener.java` exist and are the standard extension points for periodic work and computer state changes.
- `hudson/util/Secret.java` exists for encrypted-at-rest settings (used already for agent-related secrets).
- `jenkins/model/experimentalflags` contains user-level flags. Those are not the right tool for an instance switch. Instance switches use `SystemProperties`.
- Test harness: `@WithJenkins` and `JenkinsRule` are used in `core/src/test` (for example `hudson/model/StubJob.java`). `core/src/test/java/hudson/slaves` has `JNLPLauncherRealTest` and `SlaveComputerTest`, which show how a real agent is exercised.
- CI: `Jenkinsfile` builds on JDK 21 and 25.
- Repository rules: `CONTRIBUTING.md` contains the contribution conventions. The constitution file is unfilled (template placeholders only).

## R-01 Where the feature lives

- **Decision**: New package `jenkins.pools` in `core`; CLI commands in `hudson.cli`; views in `src/main/resources/jenkins/pools`.
- **Rationale**: FR-049 requires core, no plugin. `jenkins.agents` and `jenkins.slaves` are the neighbouring packages for agent code.
- **Alternatives**: A separate plugin (rejected by FR-049). Putting code in `hudson.slaves` (rejected: it is already large and mixes launch and retention).

## R-02 Agent type and persistence of pool membership

- **Decision**: Pool agents are `hudson.slaves.DumbSlave` nodes. Pool membership, the enrolling token id, the secret generation, the `keep` flag, reported facts and the online/offline timestamps live in one `PoolAgentProperty` (`NodeProperty`) on the node.
- **Rationale**: The spec says a pool agent is an ordinary build agent (Key Entities, FR-043). Using the existing node model keeps history, permissions, launchers and labels working unchanged. Derivation from nodes avoids a second index that could drift; the ceiling count is a scan over nodes, which is cheap at this scale.
- **Alternatives**: A subclass of `Slave` (rejected: needs a new node descriptor visible to users and breaks the "ordinary agent" rule). A separate pool-to-agent table (rejected: two sources of truth).

## R-03 Per-agent connection secret, rotated on each enrollment (**SPIKE**)

- **Problem**: FR-024 requires the previous connection secret to stop working when a returning machine enrolls again. Today the secret is `SLAVE_SECRET.mac(name)`, which does not change for a given name. It is the same for JNLP and WebSocket checks.
- **Decision (to be verified)**: Give each pool agent a secret derived from the name and a generation number: `SLAVE_SECRET.mac(name + "#" + generation)`, with the generation stored in `PoolAgentProperty`. The enrollment response returns the current secret. The receiver's database must return the generation-specific value for pool agents. Preferred mechanism: a `JnlpClientDatabase` extension or a delegation point that pool agents can use. The spike has to confirm that `JnlpAgentReceiver.DATABASE` can delegate per agent. Fallback: a small, explicit core change in `JnlpAgentReceiver` that consults `PoolAgentProperty` first and otherwise keeps today's behaviour. That is the only planned change outside `jenkins.pools`.
- **Acceptance of the spike**: (a) enrollment with generation 1 connects; (b) re-enrollment with generation 2 connects; (c) generation 1 secret is refused on a new WebSocket and JNLP connection; (d) non-pool agents still use the name-derived secret unchanged.
- **Rationale**: Only a generation-based secret meets FR-024 without breaking existing agents.
- **Alternatives**: A random stored secret per agent (encrypted with `Secret`) is equally valid; choose it if the generation approach needs more invasive changes. Keeping the name-derived secret (rejected: violates FR-024).

**Spike outcome (T005, recorded during implementation).** Chosen mechanism: a small, explicit core change. `JnlpAgentReceiver.JnlpAgentDatabase.getSecretOf` now asks `jenkins.pools.PoolAgentSecrets.secretOf(name)` first. For a node carrying a `PoolAgentProperty` it returns `SLAVE_SECRET.mac(name + "#" + secretGeneration)`. For every other name it returns the name-derived secret, as before (criterion d). `DefaultJnlpSlaveReceiver.owns` already accepts any `Computer`, so pool agents need no receiver of their own. `WebSocketAgents` and the JNLP path both read `DATABASE.getSecretOf`, so one change covers both transports (criteria a to c). Checked by `EnrollmentServiceTest.connectionSecretIsTheSecretTheControllerAccepts`, `returningAgentKeepsOneNodeRefreshesLabelsAndRotatesTheSecret` and `nonPoolAgentsKeepTheNameDerivedSecret`. The spike's throwaway test was not kept, because those tests cover the same ground (T069 has nothing to delete).

## R-04 Token design

- **Decision**: Token = 32 random bytes from `SecureRandom`, encoded URL-safe base64 without padding, with a fixed prefix (for example `jpe_`) that makes tokens recognisable in logs and secret scanners. Stored: `HMAC-SHA256(TOKEN_KEY, token)` as hex, plus the first 6 characters of the token as the display prefix. `TOKEN_KEY` is a `HMACConfidentialKey` owned by `AgentPool`.
- **Rationale**: Tokens are high-entropy, so a fast keyed digest is enough; the stored digest cannot be reversed to a token, and the server key stops offline guessing from a leaked config file. FR-011 needs only the first 6 characters to be shown; the prefix is that display value.
- **Alternatives**: Storing the plain token (rejected: FR-011 and SC-008). BCrypt/PBKDF2 (rejected: unnecessary cost for 256-bit random tokens, and enrollment is on the hot path, SC-003).

## R-05 Concurrency model

- **Decision**: One global `ReentrantLock` in `AgentPools` guards: (A) token and capacity checks plus reservation, (C) commit (create or update node, increment token uses, Activity write, release reservation). The admission hook runs with no lock held (between A and C). Reservations are counted as used token uses and as ceiling slots.
- **Rationale**: Exact single-use and ceiling semantics (SC-004 and the Edge Cases) with no per-request locking of the hook. The lock sections are short, so a single lock is adequate at 300 concurrent enrollments (SC-002). The reservation design means a slow hook holds a slot, not the lock.
- **Alternatives**: Per-pool locks (rejected: moves between pools need two locks in a fixed order, see FR-025). Optimistic versioning (rejected: retry storms under the 300-way burst).
- **Risk**: Each commit writes `config.xml` for the node and the pool. Measured in `EnrollmentConcurrencyTest`; if the 300-way burst exceeds 60 s, batch writes or move token counts to a separate file.

## R-06 Admission hook client

- **Decision**: JDK `java.net.http.HttpClient` with `Redirect.NORMAL`, an overall 10 s timeout around the whole call (including redirects, as the spec states), a `Content-Type: application/json` POST, an optional `Authorization: Bearer <shared secret>` header, and strict response validation (`allow` boolean, `reason` string, optional `labels` array of valid label strings; anything else is "unreachable"). Non-2xx and unparseable answers keep the first 2 KB of the body for the Test hook view.
- **JSON library**: **SPIKE (small)**. Confirm which JSON library core already uses for JSON parsing and generation (R-06 check). Use it; do not add a new one.
- **Rationale**: No new dependency. The JDK client supports redirects and timeouts. Shared secret is kept as `hudson.util.Secret` and never shown again (FR-031).
- **Alternatives**: Apache HttpClient or OkHttp (rejected: new dependency without need). Blocking `HttpURLConnection` (rejected: poor timeout and redirect control).

**Spike outcome (T003).** Core already uses `net.sf.json` (json-lib) throughout (about 120 imports), so the feature uses it for request, response and hook JSON. No new JSON library is added. The hook client uses `java.net.http.HttpClient` as planned.

## R-07 Enrollment endpoint and CSRF

- **Decision**: `UnprotectedRootAction` with URL `agent-pool-enroll`; `POST /agent-pool-enroll/{poolName}`; `@RequirePOST`; bearer authentication only; the path is exempt from the crumb check through a `CrumbExclusion` that matches this path only (D-06). The request body is JSON with a 64 KB limit.
- **Rationale**: FR-018 says no session or browser step. A `CrumbExclusion` is the existing extension point for exactly this and does not weaken other endpoints.
- **Alternatives**: Disabling CSRF globally (rejected). Putting the endpoint under the pool object (rejected: the pool object's ACL would apply to an unauthenticated request).

## R-08 Permissions

- **Decision**: "Maintainer" means the user id or a group in the current `Authentication` (authorities). Administrators (`Jenkins.ADMINISTER`) bypass. Pool pages and actions use:
  - Read: `Jenkins.READ` (FR-040; Bootstrap tab viewable, see R-10).
  - Maintainer actions (tokens, labels, executors, remote root, retention, hook, disconnect/remove agents): maintainer or administrator (FR-041).
  - Ceiling and maintainer list: administrator only (FR-003).
  - Agent actions (FR-043): maintainer check AND the existing `Computer.DISCONNECT` or `Computer.DELETE` permission, so both must hold.
- **Rationale**: Matches the spec wording exactly; the stricter of the two checks always wins on agent actions.
- **Alternatives**: A new permission in `Jenkins` (not needed for v1; a later refinement).

## R-09 Metrics (FR-046)

- **Decision**: Record enrollments per minute, refusals by reason, hook latency, agents per pool and time from enrollment to first build using the metrics facility core already uses.
- **Status**: **SPIKE (small)**. Confirm the metrics library on core's classpath. The root POM manages `micrometer-observation`; confirm whether core depends on it directly before using it. If not, use the existing core approach, do not add a dependency without approval.
- **Time to first build**: `PoolAgentProperty.enrolledAt` is compared with the first `RunListener` start on that agent.

**Spike outcome (T004).** `micrometer-observation` is excluded from core's dependency tree in `core/pom.xml`, so it is not on core's classpath. No metrics library is added. `jenkins.pools.PoolMetrics` keeps in-process counters (enrollments, refusals by reason, hook calls and latency), exposed read-only as `metrics` in the pool list's structured data. `PoolAgentRunListener` sets `firstBuildAt` once per agent for the time-to-first-build figure.

## R-10 Bootstrap snippets and token exposure (conflict in spec)

- **Conflict**: FR-040 lets read-only users view the Bootstrap tab. FR-016 pre-fills each snippet with the current default token. A read-only user could then copy a working token.
- **Decision**: Read-only users see the same snippets with the token replaced by the placeholder `<enrollment-token>` and a note that a maintainer must supply it. Maintainers and administrators see the full default token. Structured data never includes token values (FR-048).
- **Rationale**: Honours both requirements in their intent. Viewing the snippet must not disclose a credential.
- **Alternatives**: Hide the Bootstrap tab from read-only users (contradicts FR-040 as written). Show the token to read users (rejected: credential disclosure).
- **Recorded as**: an explicit decision here, to be listed in the handoff so the spec owner can confirm.

**Decision added during implementation (default-token value).** The data model stores only digests, but FR-016 requires the Bootstrap snippets to hold the current default token, and a digest cannot be turned back into a value. The default token is therefore the one exception: its value is kept encrypted with `hudson.util.Secret` (`EnrollmentToken.sealedValue`), and only the newest active default's value is ever read, by the Bootstrap page for maintainers and administrators. Every other token keeps the digest only. The value never appears in structured data, the CLI, Activity or errors. When a new default is created, the previous default loses its sealed value (it stays valid by digest until its own expiry). Recorded for the spec owner to confirm alongside the R-10 read-only placeholder decision.

## R-11 Name validation and normalisation

- **Decision**: Pool names: `[a-z0-9][a-z0-9-]{0,62}`, URL-safe and unique on the instance. Agent names: characters outside `A-Za-z0-9-` become `-`, length 1 to 63, leading or trailing `-` kept (the spec does not require trimming). If the requested name normalises to empty, the host name is used; if that is also empty, `<pool>-<8 hex>` is generated. Node names are also checked with Jenkins' own name rules before use.
- **Rationale**: The spec example `Build_17.local` → `Build-17-local` is covered. Jenkins node names must already be safe for URLs and paths.
- **Alternatives**: Allowing `.` or `_` (rejected: the spec's example implies they are normalised).

## R-12 Retention and offline tracking

- **Decision**: `PoolAgentComputerListener` (`ComputerListener`) stamps the online/offline time on `PoolAgentProperty`. `PoolMaintenanceWork` (`AsyncPeriodicWork`, every minute) removes pool agents offline longer than the pool's retention and not marked `keep`. Removal goes through the same path as a maintainer's remove action and writes an Activity entry.
- **Rationale**: Uses the standard listener and periodic work; no timer threads.
- **Alternatives**: Relying on the existing `RetentionStrategy` (rejected: it does not implement per-pool retention for dumb agents).

## R-13 Default token rotation

- **Decision**: Each pool creates a default token (7 days, `maxUses` = ceiling, flagged `default`). `PoolMaintenanceWork` creates a new default token when the current one has less than 1 day left. The old default stays valid until its own expiry (FR-014). The bootstrap snippets always use the newest active default.
- **Rationale**: Autoscaling groups need a long-lived credential without a non-expiring one (spec Assumption on G4).

## R-14 Activity log storage

- **Decision**: `activity.jsonl` in the pool directory. Each line is an object built from typed fields only (time, event type, agent name, token note, token creator, actor, source address, outcome, reason, hook status, latency and body excerpt). No free-form token value can be written, and the data type has no token field. Compaction runs when the file passes 5,500 lines: keep the newest 5,000, written atomically.
- **Rationale**: Bounded, cheap to append, easy to read for the Activity tab and CLI. Keeping it out of `config.xml` avoids rewriting pool state on every enrollment.
- **Alternatives**: XML (rejected: rewrites on every append). Database (rejected: Jenkins core has no database layer for this).

**Implementation note.** Activity entries are built from typed fields only (`ActivityLog.ActivityEntry` has no free-form map), so a token value cannot reach the file. Tokens appear only as their note and their six-character prefix. `ActivityLogTest` checks the written lines.

## R-15 Feature switch

- **Decision**: `jenkins.agentPools.enabled` system property, default `true`. When `false`: no root action pages, no enrollment endpoint (404), no CLI commands, no maintenance work, no crumb exclusion.
- **Rationale**: Matches FR-050 and the existing core pattern for instance-level switches via `SystemProperties`.

## R-16 Structured data

- **Decision**: Use the existing `@Exported` and `Api` mechanism on the pool views. The nested-detail option is the standard `depth` parameter; `tree` selects fields. Token views expose prefix, note, creator, times, uses and state, never the digest or any value.
- **Rationale**: FR-048 asks for the same structured data as the pages, which `@Exported` provides with no new serialisation format.

## Open items that block nothing else

- R-03 SPIKE (secret mechanism) must be resolved before the enrollment response's connection-secret tasks start. Other tasks can proceed.
- R-06 SPIKE (JSON library) and R-09 SPIKE (metrics library) are small checks made when those tasks start.
