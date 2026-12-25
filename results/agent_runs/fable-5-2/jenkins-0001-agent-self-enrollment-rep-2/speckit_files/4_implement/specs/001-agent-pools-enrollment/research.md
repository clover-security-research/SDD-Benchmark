# Phase 0 Research: Agent Pools & Self-Enrollment

**Feature**: `001-agent-pools-enrollment` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions, so every open point below was decided from the spec and from what
Jenkins core already does. Each entry gives the decision, why, and what was rejected. Code references are to
this repository at the planning commit.

There are no remaining `NEEDS CLARIFICATION` items.

---

## R1. Where the feature lives

- **Decision**: Implement inside Jenkins core, in a new Java package `jenkins.agents.pools` in the `core` module,
  with views and messages under `core/src/main/resources/jenkins/agents/pools/`, functional tests in the `test`
  module and plain unit tests in `core/src/test`.
- **Rationale**: The spec asks for a built-in feature ("available without any opt-in", links from Manage Jenkins,
  the Nodes page and the dashboard). The neighbouring built-in agent features (`jenkins.agents.CloudSet`,
  `jenkins.agents.WebSocketAgents`, `jenkins.slaves.JnlpAgentReceiver`) live in the same area. No new Maven
  module or third-party dependency is required.
- **Alternatives considered**: A plugin (rejected: the spec's rollout requirement and the Nodes-page link need
  core changes anyway); a new Maven module (rejected: nothing in the feature needs separate packaging).

## R2. One URL space that is partly public

- **Decision**: A single root object `AgentPools` at `/agent-pools` implements `UnprotectedRootAction` and
  `StaplerProxy`. Its `getTarget()` requires `Jenkins.READ` for every request **except** a `POST` whose path is
  exactly `/agent-pools/<name>/enroll`. A dedicated `CrumbExclusion` exempts the same exact path and nothing
  else. Every model operation additionally performs its own access check (R4), so `getTarget()` is a second
  barrier, not the only one.
- **Rationale**: The spec fixes the enrollment address at `POST /agent-pools/<pool>/enroll` and requires it to
  work with no account, while the pages under the same prefix must need read access.
  `Jenkins.isSubjectToMandatoryReadPermissionCheck` exempts a whole prefix for any `UnprotectedRootAction`
  (`core/src/main/java/jenkins/model/Jenkins.java`), so the exemption has to be narrowed again inside the action;
  `StaplerProxy.getTarget()` is the mechanism core already uses for that (`hudson.cli.CLIAction`). The default is
  "require read", so a new sub-URL added later is protected unless someone deliberately lists it.
- **Alternatives considered**: Putting enrollment on a different prefix (rejected: the address is part of the
  spec's contract); making the whole prefix public and relying on per-view checks alone (rejected: one forgotten
  check on a new view would expose it to anonymous callers).

## R3. Enrollment ignores any session and runs with no user identity

- **Decision**: The enroll handler reads the token only from `Authorization: Bearer`. It never consults the
  current `Authentication`; validation runs without elevated rights and only the final node create/replace runs
  inside `ACL.as2(ACL.SYSTEM2)`. Tokens in query strings, form fields or cookies are not accepted. The response
  carries `Cache-Control: no-store`.
- **Rationale**: FR-022 says the token is the only credential and an accompanying session must be ignored. Query
  strings end up in access logs, which FR-015 forbids for token values.
- **Alternatives considered**: Accepting the token as a form field for convenience (rejected: logging risk and a
  second parser to keep safe).

## R4. Access model: no new global permissions

- **Decision**: Three levels, all evaluated at the time of each call from the current `Authentication`:
  *read* = `Jenkins.READ`; *administrator* = `Jenkins.ADMINISTER`; *maintainer of pool P* = administrator, or
  the caller's user id is in P's maintainer users, or one of the caller's granted authorities is in P's
  maintainer groups. The checks live in the model (`AgentPool.checkMaintainer()`, `AgentPools.checkAdminister()`)
  and every route — page action, CLI command, remote API getter — goes through the same model methods. No new
  `Permission` object is declared.
- **Rationale**: FR-053/FR-054 define maintainers by the pool's own list, evaluated per action. A new global
  `Permission` would appear in authorization-strategy plugins and let an administrator's matrix grant
  "maintainer" across all pools, which is not the model in the spec. Putting the check in the model rather than
  in the web layer is what makes FR-004's "every route" hold by construction.
- **Alternatives considered**: A per-pool `ACL` object with custom permissions (rejected: more surface, and
  authorization plugins would need to learn about it); checking only in Jelly/`do*` handlers (rejected: CLI and
  API would each need to repeat it).

## R5. Restricted tabs are separate URL objects

- **Decision**: `AgentPool.getTokens()` and `AgentPool.getSettings()` return Stapler-bound child objects and
  throw `AccessDeniedException3` unless the caller is a maintainer. The Tokens and Settings views and their
  form actions hang off those child objects. Remote-API output uses different, `@Exported` getters that return
  `null` for non-maintainers and never touch secret fields.
- **Rationale**: URL traversal itself enforces the rule, so a view or action added to the Tokens tab later is
  covered automatically (User Story 2 scenario 5, User Story 3 scenario 5).
- **Alternatives considered**: A check at the top of each Jelly view (rejected: easy to forget on the next view).

## R6. Agents are ordinary inbound agents

- **Decision**: An enrolled agent is a `hudson.slaves.DumbSlave` with a `JNLPLauncher`, `Node.Mode.EXCLUSIVE`,
  `RetentionStrategy.Always`, the computed label string and executor count, the pool's remote root, and one
  `AgentPoolMembershipProperty` (a `NodeProperty`). The connection secret returned is the node's existing inbound
  secret (`JnlpAgentReceiver.SLAVE_SECRET.mac(nodeName)`), unchanged.
- **Rationale**: FR-036 requires ordinary agents subject to existing permissions; FR-010 is exactly
  `Mode.EXCLUSIVE`. Reusing `DumbSlave` means nothing in the remoting protocol, the Nodes page or job types
  needs to change (spec assumption).
- **Alternatives considered**: A new `Slave` subclass (rejected: with the feature switched off the class would
  still have to load and behave, and plugins that special-case `DumbSlave` would treat it differently);
  a custom `RetentionStrategy` for cleanup (rejected: see R14).

## R7. Pool membership has one authoritative record, held by the pool

- **Decision**: Each pool keeps its own member registry (agent name → token id, enrollment time, *Keep* flag) in
  the pool's state file. The `AgentPoolMembershipProperty` on the node is a display copy. A node counts as "an
  agent of pool P" only if P's registry lists its name **and** a node with that name exists; all enrollment,
  removal, disconnect and retention decisions use the registry. The property's descriptor is not offered in the
  node configuration form.
- **Rationale**: Node configuration can be rewritten by anyone holding `Computer.CONFIGURE` or `Computer.CREATE`
  (`config.xml` POST, `update-node`, `create-node`). If the node property were authoritative, such a user could
  stamp a hand-made node (for example `mac-sign-01`) as a pool member, after which a token holder could re-enroll
  under that name and receive its connection secret — the takeover FR-027 forbids. With the registry
  authoritative, editing a node's XML can at most remove the display copy. A renamed or deleted node simply stops
  matching its registry entry (fail closed) and the entry is dropped by a `NodeListener`.
- **Alternatives considered**: Property-only membership (rejected for the reason above); a registry keyed by an
  internal node id (rejected: nodes have no stable id other than their name).

## R8. Limits under concurrency without a pool-wide wait

- **Decision**: Two-step admission.
  1. *Reserve* (short, in-memory, under the pool's lock): check token state and uses, check capacity, and take a
     reservation that counts against both the token maximum and the ceiling.
  2. Call the admission hook, if any, **outside every lock**.
  3. *Commit* (short, under one feature-wide commit lock): re-check that the pool and token still exist and are
     not revoked, resolve the name, create or replace the node, convert the reservation into a token use and a
     registry entry, and save. On any failure the reservation is released and nothing else changes.

  New nodes are added with `Nodes.addNodeIfAbsent`, returning nodes with `Nodes.replaceNode(old, new)`; both are
  atomic inside core's queue lock, so a node created by hand at the same instant cannot be overwritten. Lock
  order is always commit lock → queue lock.
- **Rationale**: FR-029 and SC-002 need hard limits; User Story 7 scenario 7 and SC-003 need a slow hook not to
  delay others. Reserving before the hook also bounds the number of simultaneous outbound hook calls to the
  capacity left, so a burst of valid requests cannot fan out into unbounded outbound traffic. One commit lock
  (rather than one per pool) avoids lock-ordering problems for moves that touch two pools.
- **Consequence recorded**: while a reservation is waiting on a hook, a request that would need the same last
  place gets a conflict even if the first is later refused. Limits are never exceeded; a retry succeeds. The
  bootstrap snippets retry with back-off.
- **Alternatives considered**: Holding a pool lock across the hook call (rejected: violates SC-003);
  check–hook–recheck without reservations (rejected: unbounded concurrent hook calls, and many machines get an
  "allow" from the hook only to be refused afterwards).

## R9. Token format, storage and lookup

- **Decision**: A token value is 48 characters from `[A-Za-z0-9]` produced by `SecureRandom`; the first 6 are
  the display prefix and the other 42 carry about 250 bits. Only the SHA-256 of the full value is stored (hex),
  compared with `MessageDigest.isEqual`. Lookup is within the addressed pool only, so a token for pool A is
  simply unknown at pool B. The single exception is each pool's current default token, whose value is also kept
  as a `hudson.util.Secret` (encrypted at rest with the instance key) and is cleared when it stops being the
  default. Expiry is limited to exactly 1 hour, 24 hours or 7 days. Token records are purged 30 days after expiry
  or revocation once no member refers to them; Activity entries keep their own copy of the note and creator.
- **Rationale**: Mirrors how core stores API tokens (`jenkins.security.apitoken.ApiTokenStore`: SHA-256, constant
  time compare). Because the value is high-entropy random data, a fast hash is appropriate. FR-013/FR-014/FR-017.
- **Alternatives considered**: HMAC-derived tokens that need no storage (rejected: cannot be revoked or counted
  individually); storing all tokens as `Secret` (rejected: FR-014 forbids recoverable storage).

## R10. Unknown pool, wrong pool and bad token look identical

- **Decision**: All four cases return the same `401` body and headers. When the pool does not exist the handler
  still hashes the presented value and performs one comparison so the work done is the same. Unknown-pool
  attempts are counted in a controller-wide counter and logged as a periodic summary; attempts against an
  existing pool are folded into one rolling "unauthorised attempts" Activity entry per 10-minute window (count,
  first and last time) instead of one entry each. Lookups do no disk I/O.
- **Rationale**: FR-033, FR-035 and the "unknown pool name" and "flood" edge cases.
- **Alternatives considered**: `404` for unknown pools (rejected: reveals pool names); per-source rate limiting
  (rejected for v1: source addresses behind proxies are unreliable, and the cheap in-memory path already meets
  the requirement).

## R11. Request parsing

- **Decision**: The body must be `application/json`, at most 16 KB (checked from `Content-Length` and enforced
  while reading with a bounded stream, as `jenkins.security.csp.impl.ReportingAction` does). It is parsed with
  the JSON library core already ships (`net.sf.json`). Every field is type-checked explicitly: strings must be
  strings, `labels` an array of strings, `executors` an integer, `facts` an object of string values; anything
  else is a `400`. Limits: name and hostname ≤ 255 characters before normalisation, ≤ 32 labels of ≤ 64
  characters, ≤ 32 facts with keys ≤ 64 and values ≤ 256 characters. Control characters are stripped from every
  accepted string at this point, once.
- **Rationale**: FR-034 and the "oversized or malformed request" edge case. `net.sf.json` is known to coerce
  some string values that look like JSON into objects or arrays, so the parser must reject by type rather than
  trust the shape. Stripping control characters at ingestion means no later consumer (Activity, logs, hook
  payload) has to remember to.
- **Alternatives considered**: Adding Jackson to core (rejected: new dependency for one endpoint).

## R12. Agent names

- **Decision**: Resolve as requested name → hostname → `<pool>-<8 hex>`. Replace every character rejected by
  `Jenkins.checkGoodName`, plus whitespace and the label-expression characters `( ) " ' , =`, with `-`. Refuse
  (`400 invalid_name`) if the result is empty, consists only of `-` or `.`, starts or ends with `.`, exceeds 128
  characters, or equals a reserved name (`.`, `..`, `built-in`, `master`, `(built-in)`, case-insensitive).
- **Rationale**: FR-025. Core has no explicit node-name length limit; node names become directory names, so 128
  characters keeps well inside file-system limits. Excluding expression characters keeps an agent's implicit
  self-label a plain atom.
- **Alternatives considered**: Rejecting instead of replacing invalid characters (rejected: FR-025 says replace).

## R13. A name is also a label

- **Decision**: FR-028 is implemented as: the resolved name N is refused (`409 name_unavailable`) when N is not
  within the token's pool's permitted labels **and** any of these hold: N is in the configured label set of any
  node that is not a member of the token's pool (including the built-in node); N is within another pool's
  permitted labels; or some configured `Cloud` reports it can provision the label N. The check builds label atoms
  directly and never registers N in the controller's label cache.
- **Rationale**: Every node is matched by its own name as a label (`Node.getSelfLabel`), so a name is a way to
  claim a label. The cloud case is the same exposure as the first two — a scarce label that exists but has no
  node right now — and costs one in-memory call per cloud.
- **Residual risk (flagged)**: a label that is referenced only by job configurations, with no node, pool or cloud
  currently offering it, is not detected: core keeps no cheap index of "labels jobs ask for" (the label cache is
  trimmed to labels that some node or cloud serves, see `Jenkins.trimLabels`). Administrators protect such labels
  by not leaving them unserved, or by reserving them in a pool's permitted labels. This is called out in the
  administrator documentation (FR-057).
- **Alternatives considered**: Scanning all jobs per enrollment (rejected: cost grows with instance size and
  breaks SC-003).

## R14. Labels on an enrolled agent

- **Decision**: Final labels = pool labels ∪ {candidate ∈ reported labels ∪ hook labels ∪ normalised OS ∪
  normalised architecture | candidate is well-formed ∧ candidate is permitted}. *Well-formed* means it matches
  `[A-Za-z0-9][A-Za-z0-9._+-]{0,63}`. *Permitted* means it equals a permitted entry, or a permitted entry ends in
  `*` and the candidate starts with the text before it; `*` is honoured only as the last character and a bare
  `*` entry is rejected when saved. The same matcher validates pool labels on save. Dropped candidates are
  listed in the enrollment's Activity entry. The label string is rebuilt from scratch on every enrollment.
- **Rationale**: FR-006, FR-030 and the "malformed labels" edge case. A closed character set is easier to reason
  about than "everything except operators", and guarantees a reported value is never parsed as an expression.
- **Alternatives considered**: Regular expressions for permitted labels (rejected: spec defines name-or-prefix
  only, and regexes invite over-broad entries).

## R15. Admission hook: destinations, redirects, limits

- **Decision**:
  - A *permitted hook destination* is an origin `scheme://host[:port]` (scheme `http` or `https`, host compared
    case-insensitively, default ports normalised, no wildcards). A hook address is accepted only if it parses as
    an absolute `http`/`https` URL with no user-info and its origin is in the pool's list.
  - The check is made when the address is saved **and again immediately before every outbound request**,
    against the pool's current list, so narrowing the list takes effect at once and a stale saved address can
    never be called.
  - Requests use the JDK HTTP client through `ProxyConfiguration.newHttpClientBuilder()` with automatic redirects
    disabled. Redirects (`301/302/303/307/308`) are followed by hand, at most 3 times, each target checked
    against the list; a redirect to anywhere else ends the call as "no well-formed decision".
  - The shared secret is sent as `Authorization: Bearer <secret>` only when the hop's origin equals the
    configured address's origin and the scheme is `https`. Saving a secret with an `http` address is rejected.
  - One 10-second budget covers connecting, all hops and reading the body; at most 64 KB of body is read.
  - A decision is well-formed only if the final status is `200` and the body is a JSON object with a boolean
    `allow`, an optional string `reason` (≤ 500 characters kept) and an optional `labels` array of strings.
  - *Unreachable* = connection failure, TLS failure or time-out → the pool's setting decides. Every other
    outcome that is not a well-formed decision (other status, bad JSON, over-long body, forbidden redirect, too
    many redirects) → `503`, whatever the setting.
  - *Test hook* uses the same code path and shows status, up to 30 response headers and the first 4 KB of the
    body as plain text.
- **Rationale**: FR-040 to FR-047 and the spec's reasoning for administrator-set destinations: without them a
  maintainer could make the controller fetch internal addresses and read the answers. Matching on the name the
  administrator approved (not on resolved IP addresses) keeps the rule simple and puts the trust decision with
  the administrator.
- **Alternatives considered**: Blocking private IP ranges instead of an allow-list (rejected: hooks are usually
  internal services, and deny-lists are bypassed by DNS tricks); sending an HMAC signature instead of the secret
  (rejected: FR-043 speaks of the secret being sent; noted as a possible later improvement).

## R16. Hook calls must not exhaust request threads

- **Decision**: A controller-wide cap on hook calls in flight (default 50, adjustable by system property). A
  request that would exceed it is answered `503 busy` with `Retry-After`, independent of the pool's unreachable
  setting. No request waits in a queue.
- **Rationale**: Each waiting hook call occupies a servlet thread for up to 10 seconds; without a cap, one pool
  with a slow hook and a burst of machines could starve the rest of the controller. Queuing would make one
  pool's slow hook delay others, which SC-003 forbids. Saturation is not "hook unreachable", so it must not turn
  into fail-open.
- **Alternatives considered**: Asynchronous servlet processing (rejected for v1: much larger change for the same
  outcome).

## R17. Persistence

- **Decision**: Under `$JENKINS_HOME/agent-pools/<pool>/`:
  `config.xml` (settings, written on settings changes), `state.xml` (tokens and member registry, written on
  every committed enrollment and token change), `activity.log` (one JSON object per line, appended as events
  happen, compacted when it passes twice the 5,000-entry limit) and `stats.xml` (hourly counters, written by the
  periodic task). XML files use `XmlFile` with atomic writes like the rest of core. The hook secret and the
  default token value are `Secret` fields.
- **Rationale**: Splitting settings from fast-changing state keeps `config.xml` stable for backup and
  configuration tooling and keeps the per-enrollment write small. Rewriting a 5,000-entry XML file on every
  event would dominate enrollment time under SC-002; an append is constant cost and survives a crash. Activity
  entries are written by a JSON serializer field by field, so no supplied text can introduce a line break or a
  second record (FR-034).
- **Alternatives considered**: One `config.xml` per pool holding everything (rejected: write amplification);
  in-memory Activity flushed periodically (rejected: loses the most recent security-relevant events on a crash).

## R18. Retention, default-token rotation and statistics

- **Decision**: One `AsyncPeriodicWork` (`AgentPoolMaintenance`, every minute) that, for each pool: removes
  members that are offline for longer than the pool's retention time and not marked *Keep*; rotates the default
  token when it is within one day of expiry; purges old token records; samples online agents and busy/total
  executors into a 24-hour ring of one-minute samples; and saves statistics. An `ExecutorListener` extension
  records the first build on each member (time from enrollment to first build). A `NodeListener` drops registry
  entries for nodes deleted elsewhere.
- **Rationale**: FR-017, FR-039, FR-050. A separate periodic task rather than a custom `RetentionStrategy` means
  that switching the feature off stops auto-removal (as the spec requires) while agents stay valid `DumbSlave`
  nodes. "Offline since" is taken from the computer's offline time when known, otherwise from the first time the
  task saw it offline, so a controller restart does not cause mass removal.
- **Limitation recorded**: utilization samples are in memory, so the 24-hour chart restarts with the controller.
  Hourly counters (enrollments, refusals by reason, hook latency buckets) persist for 7 days.
- **Alternatives considered**: Reusing `LoadStatistics` (rejected: it is per label or per node, and a pool is
  neither).

## R19. Feature switch

- **Decision**: System property `jenkins.agents.pools.AgentPools.disabled` (read at start-up, following core's
  `<class>.disabled` convention). When set, an `ExtensionFilter` removes every extension of the feature — root
  action, management link, crumb exclusion, CLI commands, periodic work, listeners — except the membership
  property's descriptor, and the Nodes-page link is not rendered.
- **Rationale**: FR-056 requires the entry points to be unavailable, not hidden. Filtering extensions removes
  the URL, the public-path exemption (R2 depends on the action being registered), the commands and the
  background work in one place. Keeping the property descriptor lets existing agents load and display as
  ordinary nodes.
- **Alternatives considered**: An `if (disabled)` check in each entry point (rejected: one missed check leaves an
  entry point alive).

## R20. Transport and controller address

- **Decision**: The address returned and shown in snippets is the configured Jenkins URL
  (`JenkinsLocationConfiguration`), never one derived from the request. If it is not configured, enrollment
  answers `503 controller_url_not_configured` and the Bootstrap tab warns; the tab also warns when the URL is
  `http`. The transport is `websocket` when `WebSockets.isSupported()`, otherwise `tcp` when the inbound agent
  port is enabled, otherwise `503`. The node's `JNLPLauncher` is created to match.
- **Rationale**: FR-021, FR-024 and the two controller-address edge cases. Deriving the address from request
  headers would let a caller influence where other machines are told to connect.
- **Alternatives considered**: `Jenkins.getRootUrlFromRequest()` as a fallback (rejected for the reason above).

## R21. Maintainer actions on agents

- **Decision**: Disconnect, remove and *Keep* are actions on the pool (`/agent-pools/<pool>/agents/<name>/…`,
  `remove-pool-agent`). Each checks maintainer status, then checks the registry (R7) for that exact pool, and
  only then performs the node operation inside `ACL.as2(ACL.SYSTEM2)`, recording the acting user in the offline
  cause and the Activity. Maintainers receive no `Computer.*` permission.
- **Rationale**: FR-038 says maintainer rights are scoped to current members and grant nothing else; granting
  `Computer.DELETE` through an ACL would also open the node's own delete URL and depend on the authorization
  strategy in use.
- **Alternatives considered**: A custom node ACL (rejected, as above).

## R22. User interface

- **Decision**: Jelly views using the existing layout tags (`l:layout`, `l:app-bar`, `l:tabBar`/`l:tab`,
  `jenkins-table`, `l:copyButton`, `f:` form tags), all with `escape-by-default='true'`; each tab is its own URL.
  Texts go in `Messages.properties` / per-view `.properties` (English only; translations follow the normal
  community process). The token value is shown once on the response page of the create action and is never put
  in a URL. No new JavaScript bundle is planned; if a view needs script it follows `src/main/js/pages/*` with no
  inline script, in line with core's Content-Security-Policy work.
- **Rationale**: Matches `jenkins.agents.CloudSet` and `hudson.model.ComputerSet` views; keeps untrusted text
  rendered as plain text (FR-034).
- **Alternatives considered**: A single-page client-side UI (rejected: unlike the rest of core).

## R23. Remote API and CLI

- **Decision**: `AgentPools` and `AgentPool` are `@ExportedBean`s served by `hudson.model.Api` at
  `/agent-pools/api/…` and `/agent-pools/<pool>/api/…`. Exported getters are written for the API: they apply the
  viewer-dependent redaction themselves, the Bootstrap data always carries the placeholder, and no exported type
  has a field holding a token value or hook secret. CLI commands are `CLICommand` extensions whose names derive
  from their class names, calling the same model methods as the pages.
- **Rationale**: FR-051, FR-052, SC-006. Dedicated export types make "never includes a secret" a property of the
  types rather than of careful filtering.
- **Alternatives considered**: Exporting the persistent classes directly (rejected: one new `@Exported` on a
  persistent field could leak).

## R24. Documentation (FR-057)

- **Decision**: Ship the user documentation in the product: a `help` page under Agent Pools with sections
  "Permitted labels", "Permitted hook destinations" and "Migrating from the Swarm plugin" (mapping `-labels`,
  `-name`, `-executors` to the enrollment body), plus inline field help files. The system property is described
  in the same page and in Javadoc. Text for the public documentation site is prepared from the same content when
  the change is proposed upstream.
- **Rationale**: The public documentation site is a separate repository; this repository's convention for
  user-facing help is `help-*.html` and Jelly help pages next to the feature.
- **Alternatives considered**: Markdown under `docs/` (rejected: not where this repository keeps user help).

## R25. Testing approach

- **Decision**: JUnit 5 with `@WithJenkins` / `JenkinsRule` in the `test` module for enrollment, access rules,
  CLI (`CLICommandInvoker`), remote API, hook behaviour (a local HTTP server on loopback) and concurrency
  (300 parallel requests against the ceiling and a single-use token); plain JUnit 5 in `core` for pure logic
  (name normalisation, label matcher, destination matcher, token hashing, request parsing). Each "must be
  refused" statement in the spec gets a negative test on every route it names.
- **Rationale**: Repository convention (`test/src/test/java/hudson/cli/*CommandTest.java`,
  `test/src/test/java/jenkins/agents/`), and SC-005/SC-006 are phrased as "100% of attempts fail in testing".
- **Alternatives considered**: Acceptance Test Harness tests (out of this repository; can follow separately).

---

## Risks carried forward

| Risk | Where it comes from | Handling |
|---|---|---|
| A node's inbound secret depends only on its name, so whoever enrolled as `X` still knows `X`'s secret after the agent is removed; a later hand-made node named `X` would accept it. | Existing behaviour of core, declared out of scope in the spec's assumptions. | Not changed here. Documented for administrators; recommended follow-up outside this feature. |
| Labels referenced only by jobs are not protected by the name check (R13). | No cheap index in core. | Documented; administrators reserve such labels through permitted labels. |
| Users holding `Computer.CONFIGURE` can edit a pool agent's labels directly. | Existing node permission, unchanged (FR-036). | Labels are recomputed on the next enrollment; administrator documentation notes it. |
| Utilization history is lost on restart (R18). | In-memory sampling. | Accepted for v1; counters persist. |
| The spec's thirteen departures from the PRD have not been confirmed by the PRD owners. | Spec assumptions. | The plan implements the spec as written; none of the departures is relaxed. |
