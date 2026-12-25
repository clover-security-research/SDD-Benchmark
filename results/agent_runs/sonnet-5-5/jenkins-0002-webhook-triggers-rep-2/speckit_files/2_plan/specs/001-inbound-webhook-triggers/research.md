# Phase 0 Research: Inbound Webhook Triggers

No `NEEDS CLARIFICATION` remained in the spec. These decisions settle the technical choices left open. The constitution is an unfilled template, so none of them is constrained by it.

## D1. Where the code lives
- **Decision**: New package `jenkins.webhooks` in `core`. CLI commands go in `hudson.cli`.
- **Rationale**: The feature needs `Queue`, `ACL`, `Job` and `Secret` internals. Core features such as `jenkins.health` and `jenkins.security.csp` are structured this way. FR-066 forbids new dependencies, and a plugin would not satisfy "every job type" and the LTS-baseline goal.
- **Alternatives**: A bundled plugin (extra module, split releases). Extending the `hudson.triggers` package (it is a different concept: polling triggers).

## D2. Storing hooks so `config.xml` round-trips them (FR-052)
- **Decision**: A `WebhookJobProperty` (`JobProperty<Job<?,?>>`, applicable to all jobs) holds the hook list: id, name, preset, `Secret`, events, ref pattern, mappings, also-start, callback URL, enabled. Its `JobPropertyDescriptor.newInstance` returns the job's existing property, so the generic configure form does not wipe it. Hook management uses dedicated pages and POST actions.
- **Rationale**: Job DSL, Configuration-as-Code and `config.xml` import already handle `JobProperty`. `Secret` gives encryption for free.
- **Alternatives**: A separate XML file under the job directory (invisible to export/import, which violates FR-052). A `Trigger` (only `ParameterizedJob`s, not every job type).

## D3. Owner is not part of `config.xml` (FR-042, Story 5.5)
- **Decision**: The owner is kept in `<jobDir>/webhooks/state.xml` (owner, activity log, pending callbacks), keyed by hook ID. The property's XStream form has no owner field, and any `owner` element in imported XML is ignored. A hook ID that appears in the configuration without a state entry (imported, DSL, CasC) is adopted by an `ItemListener.onCreated/onUpdated` hook. If the acting authentication is a real user with Build on the job, that user becomes owner. Otherwise the hook starts with **no owner** and is treated as disabled-with-reason until someone uses Take ownership. `HookOwnership` is the single class that writes the owner, and only from "current user takes ownership" and "creator at create".
- **Rationale**: Closing the gap structurally is stronger than validating each input path. Nothing a caller supplies can name another user.
- **Alternatives**: Validate the owner on every save path (UI, CLI, REST, DSL, CasC each separately, which is easy to miss one). A signed owner field (key management for no benefit).

## D4. Running builds as the owner (FR-040/041, Story 5)
- **Decision**: A worker resolves `User.getById(owner, false)` and confirms it still exists with the active `SecurityRealm` (`loadUserByUsername2`). It then runs `ACL.as2(user.impersonate2())`. Inside that context it resolves each target through `Jenkins.get().getItemByFullName(name, Job.class)` (so visibility is enforced), checks `Item.BUILD` and schedules. A missing user, a failed lookup or a missing permission skips that job with a generic reason. There is no fallback identity.
- **Rationale**: This is exactly the `Build Now` permission check, evaluated at delivery time. It reuses the pattern in `SafeTimerTask` and `ACL.as2`.
- **Alternatives**: Cache permission at hook save (stale, violates Story 5.3). Run as SYSTEM (breaks G3).

## D5. Starting builds with parameters
- **Decision**: Build `ParametersAction` from the job's `ParametersDefinitionProperty` definition names only. Mapped values and query values are applied to names the job defines and the rest are dropped. Then call `ParameterizedJobMixIn.scheduleBuild2`/`Queue.schedule2` with `CauseAction(new WebhookCause(...))`. Non-parameterised jobs get a plain schedule.
- **Rationale**: This matches the "parameters not defined by a target job are dropped" rule and keeps queue lock time to an ordinary schedule (FR-063).
- **Alternatives**: Passing arbitrary parameters (unsafe: it would bypass the job's declared inputs).

## D6. The cause (FR-065)
- **Decision**: `WebhookCause extends Cause` with hook name, delivery ID, source IP and the owner's user ID. A localized `getShortDescription` renders "Started by webhook *name* (delivery *id*) from *source IP*", and the standard `description.jelly` renders it.
- **Rationale**: Needs no change to pipeline views, which render any `Cause`.

## D7. Secrets and redaction (FR-003, SC-009)
- **Decision**:
  - Secrets live only as `Secret` in config.
  - The one-time value is returned in the POST response of create/regenerate/convert and is never put in a URL, a session or a log.
  - Stored delivery headers pass a deny-list at **write** time (`X-Hub-Signature*`, `X-Gitlab-Token`, `X-Jenkins-Signature`, and `Authorization`/`Cookie` as defence in depth), so nothing sensitive is on disk. A second deny-list pass on **read** protects against older data.
  - The UI, REST and CLI all go through one `DeliveryView` DTO.
- **Rationale**: Storing nothing is stronger than redacting on read, and it is consistent with the spec's "need not be retained".
- **Alternatives**: Redact only at render time (a single missed path leaks).

## D8. Receiving without a session (FR-016) and speed (FR-017)
- **Decision**:
  - `WebhookRootAction implements UnprotectedRootAction` at `webhook`.
  - A `CrumbExclusion` exempts `/webhook/`.
  - The hook-ID to job index is a `ConcurrentHashMap` kept current by `ItemListener` and `Saveable` events and rebuilt at `InitMilestone.JOB_CONFIG_ADJUSTED`.
  - The receiver reads at most 5 MB + 1 byte (`413` beyond that), computes the HMAC, performs a constant-time compare (`MessageDigest.isEqual`), writes a small `received` record and enqueues.
  - Unknown hook returns `404`. Bad signature returns `403` with an empty body. Neither response gives any detail on jobs or users.
- **Rationale**: No Jenkins permission lookups on the hot path.

## D9. Queue, workers, restart recovery (FR-060, edge cases)
- **Decision**:
  - A `ThreadPoolExecutor` with `ArrayBlockingQueue(10000)` and the configured worker count, wrapped with `ContextResettingExecutorService`/`ErrorLoggingExecutorService`.
  - `offer()` failure gives `503` with `Retry-After` and removes the `received` record, so a retry is not a duplicate.
  - Worker count changes recreate the pool through a settings listener.
  - Each delivery file has a state: `received` → `processing` → final outcome.
  - At startup `received` records are re-enqueued. `processing` records are marked `interrupted` unless the builds already recorded are non-empty, so builds are never started twice.
- **Rationale**: The state is persisted before scheduling and the started builds are recorded right after.
- **Alternatives**: An in-memory queue only (loses accepted deliveries on restart).

## D10. Atomic duplicate detection (FR-025, Story 7)
- **Decision**:
  - Each hook has a `ConcurrentHashMap<String,Boolean>` of accepted IDs, bounded to the history size.
  - The worker calls `putIfAbsent` (a "claim") **after** the signature check has passed and before any build is scheduled. The loser records `duplicate`.
  - The map is rebuilt from stored deliveries at load, so rejected records (kept in a separate store) never take part.
  - An ID evicted from history is forgotten.
- **Rationale**: One atomic operation, no global lock.

## D11. Bounded history and flood protection (FR-035/038, flooding edge case)
- **Decision**:
  - Per-hook ring buffer with one XML file per delivery, named by a monotonic sequence number. Trimming deletes the oldest file when the count exceeds the limit, and trimming is serialized per hook.
  - Rejected and unknown-hook attempts go to `rejected/` (cap 50, no body). Unknown-hook attempts are not stored, only counted in metrics.
  - A listing reads only a lightweight header per file.
- **Alternatives**: A single XML list rewritten on every delivery (O(n) writes, contention).

## D12. JSONPath subset, glob, mapping (FR-021/022)
- **Decision**:
  - `JsonPathSubset` is a small recursive-descent parser over `$`, `.name`, `[n]`, `['name']`, evaluated against `net.sf.json` objects. It is validated at save time with the error shown in the form.
  - Glob matching converts `*`, `**` and `?` to an anchored regex with quoting, and does not accept user regex syntax, so there is no ReDoS.
  - Values are truncated to 4 KB (by characters, after string conversion).
- **Rationale**: `com.jayway.jsonpath` is excluded in `core/pom.xml` and FR-066 forbids a new dependency.

## D13. Callbacks (Story 6, FR-030..034)
- **Decision**:
  - `CallbackRunListener` (`onCompleted`, `onDeleted`) updates the delivery's pending-build set in `state.xml`. The last completion triggers one `CallbackService.send`.
  - The state is persisted, so after a restart pending callbacks are re-evaluated: builds that are no longer running count as complete, and aborted ones count as `ABORTED`.
  - URL selection: a delivery-supplied URL is accepted only if the scheme is http/https and scheme, host and port are equal to the hook's configured callback URL. Otherwise fall back to the configured URL or skip, and record why.
  - HTTP uses `ProxyConfiguration.open` with `setInstanceFollowRedirects(false)` and manual redirect handling that applies the origin rule per hop (max 5). The timeout is read from settings (default 10 s). Retries: 3 attempts with 1 s, 4 s and 16 s back-off on 5xx/IOException, none on 4xx. The first 4 KB of the response is stored.
  - Sending runs on `jenkins.util.Timer`, not on workers.
- **Rationale**: The origin rule closes the SSRF gap structurally.

## D14. UI, CLI, REST (Stories 1, 3, 9)
- **Decision**:
  - `WebhookJobAction` is created through `TransientActionFactory<Job>` (visible on the Read-permission sidebar) and serves the `webhooks` and `deliveries` pages. Both are Jelly views with `app-bar`/layout components, per existing job pages.
  - Mutating methods use `@RequirePOST` and explicit `checkPermission` (Configure, plus Build for ownership and redelivery).
  - JSON uses `@GET`-style methods with `JsonHttpResponse`, or `api/json` through `@ExportedBean` DTOs that never carry secrets.
  - CLI commands extend `CLICommand` (`@Extension`) and use `Job.checkPermission`.
- **Alternatives**: Putting hooks on the existing Configure page (cannot show a one-time secret or per-hook history).

## D15. Admin settings, kill switch, metrics (Story 10, FR-060/061/064)
- **Decision**:
  - `WebhookSettings extends GlobalConfiguration` (`workers` 1–64, `historySize` 10–10,000, `callbackTimeoutSeconds` 1–120), with `doCheck*` validation and `Jenkins.ADMINISTER`.
  - The kill switch is the system property `jenkins.webhooks.WebhookRootAction.enabled` (default `true`), read through `SystemProperties.getBoolean`. When false the factory returns no actions, the commands are hidden and the root action 404s.
  - Metrics are an in-memory `WebhookMetrics` (counters by outcome per minute bucket, latency histogram, queue depth, start latency, callback success). They are exposed to administrators as JSON at `/manage/webhooks/metrics`. No metrics library exists in core, and a plugin can read the same counters.
- **Alternatives**: Adding a metrics dependency (forbidden by FR-066).

## D16. Convert to webhook (Story 8)
- **Decision**: `ConvertRemoteTokenAction` appears on jobs where `getAuthToken() != null` for users with Configure. It is `@RequirePOST` and requires Build. It creates a Generic hook with the token as secret and the user as owner, and the old token is left untouched. A response panel offers Regenerate secret. The old trigger's help text links to Webhooks.
