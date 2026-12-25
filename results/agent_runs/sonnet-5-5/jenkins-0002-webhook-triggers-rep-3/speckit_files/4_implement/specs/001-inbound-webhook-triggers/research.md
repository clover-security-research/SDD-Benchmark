# Phase 0 Research: Inbound Webhook Triggers

Repository facts (checked in this checkout, Jenkins 2.591): `UnprotectedRootAction` and `CrumbExclusion` exist for public endpoints; `ParameterizedJobMixIn`, `Queue`, `CauseAction`, `ParametersAction` for starting builds; `hudson.util.Secret`, `ProxyConfiguration.open`, `jenkins.util.Timer`, `GlobalConfiguration`, `CLICommand`, and `TransientActionFactory` are available. There is no metrics library in core.

## R1. Where the feature lives, and how hooks are stored
- **Decision**: Core package `jenkins.webhook`. Hooks are held by a `JobProperty` (`WebhookProperty`) so they ride in `config.xml`, export/import and copy handling. Core has no Configuration-as-Code module, so CasC round-tripping relies on the existing `Describable` data-binding of the property (secret as `Secret`).
- **Rationale**: `JobProperty` exists on every `Job` type, is serialized with the job, and survives rename/move. Copy and import hooks run via `ItemListener.onCopied` and a config-load check (D10).
- **Alternatives**: A separate global store keyed by job (breaks export/import, rename, delete); a `Trigger` (only on `AbstractProject`, not Pipeline); a plugin (spec says core).

## R2. Public receiver endpoint and CSRF
- **Decision**: `WebhookRootAction implements UnprotectedRootAction`, URL name `webhook`, dynamic `getDynamic(hookId)` returning a POST-only handler. A `CrumbExclusion` for the `/webhook/` path prefix only. Hook lookup uses an in-memory index `hookId → (job full name)` rebuilt on `ItemListener` events and at load, so lookups never scan jobs on the request path.
- **Rationale**: Mirrors other unauthenticated endpoints. The secret is the credential (FR-007). Only that prefix is exempt from crumbs; all other state-changing actions keep `@POST` plus crumb (FR-029).
- **Alternatives**: Reusing the `/job/<name>/build` URL (needs login, wrong auth model); a servlet filter (bypasses Stapler routing and tests).

## R3. Identity of builds, and D1's residual risk
- **Decision**: After acceptance, processing runs `ACL.as2(owner.impersonate2())` inside a `try`/`finally`. Each target job is resolved with `Jenkins.getItemByFullName` under that identity (so invisible jobs look absent) and started only if `hasPermission(Item.BUILD)` at that moment. Failure to resolve the owner (missing, disabled, `User.get(..., false)` null, or `UsernameNotFoundException`) yields an `error` outcome. Never `ACL.SYSTEM2`.
- **Residual risk resolution**: A configure-only teammate could change the job's own pipeline/config and so run arbitrary steps under the owner's identity. Decision: accept this for same-job edits (the same exposure exists today for credentials scoped to the job and for a shared job), but add two limits: (1) any change by a non-owner to **owner-sensitive fields**, namely the also-start list, mapping and callback URL, is recorded in the change history with the editor's name (FR-036) and shown on the hook page ("last edited by X"); (2) take-ownership is the only way to change the identity, and it is visible. The plan does not add an approval workflow (out of scope per D14, and not required by the goals). It is listed in the plan as a reviewed, accepted risk.
- **Rationale**: Matches `Build Now` semantics (`Item.BUILD` under the owner's authentication).
- **Alternatives**: Run as the editor (changes identity per edit, surprising); require owner approval for edits (heavy, blocks teams, contradicts US5).

## R4. Authentication of deliveries
- **Decision**: Read the raw body once, with a hard 5 MB limit (reject on `Content-Length` and while reading, `413`). Compute HMAC-SHA256 over the raw bytes with the hook secret for GitHub, Bitbucket and Generic (`X-Hub-Signature-256`, `X-Hub-Signature`, `X-Jenkins-Signature`, each requiring the `sha256=` prefix), and compare the `X-Gitlab-Token` value, in all cases with `MessageDigest.isEqual` on equal-length digests (hash both sides first to avoid length leaks). Only the preset's own header is consulted. Secrets come from `Secret.getPlainText()` only at the moment of comparison and are never logged.
- **Rationale**: FR-007 and SC-002. Cross-preset forms must fail.
- **Alternatives**: Accepting any known header (violates US1 scenario 6).

## R5. Fast acceptance and durable background processing
- **Decision**: Acceptance path = authenticate → dedupe-reserve (atomic) → write delivery file + `pending/` marker (`AtomicFile`) → enqueue → `202`. Backlog counter capped at 10,000 (`503` with `Retry-After`); the check happens before the dedupe reservation so a refused delivery is not remembered (D6). Processing uses one shared `ExecutorService` sized by the setting, with a per-hook serial lane (a hook's deliveries run through a per-hook `ArrayDeque` drained by at most one task at a time) for ordering (D7). On startup, every delivery with a `pending/` marker is re-enqueued. A delivery's per-job "build started" results are written before the marker is removed, and each target job's start is recorded in the delivery file before the next, so a crash between start and marker removal skips already-started jobs instead of starting them again (SC-010). Worker count changes apply by replacing the pool after draining.
- **Rationale**: The acceptance path performs only local file writes, which meets 200 ms. The marker gives exactly-once-ish semantics across restart without a database.
- **Alternatives**: In-memory queue (loses deliveries); a database (not in core); one global FIFO (violates the intent of D7 by blocking unrelated hooks).

## R6. Duplicate detection (FR-017, D9)
- **Decision**: Per-hook `seen-ids` file mapping ID → timestamp, held in memory as a `ConcurrentHashMap` with `putIfAbsent` as the atomic reservation, appended to the file on acceptance, and pruned of entries older than 7 days (and rewritten) on a timer. `rejected` deliveries never enter it. Redeliveries use IDs `<orig>-r<n>` and bypass it.
- **Rationale**: Atomic under concurrency, survives restart, independent of the 500-entry display limit.

## R7. Delivery storage and limits
- **Decision**: One XML file per accepted delivery (`<receivedMillis>-<id>.xml`) via `XmlFile`/`XStream2` (body stored as UTF-8 text, or Base64 if not valid UTF-8). A separate `rejected/` ring (default cap 100 per hook, metadata only) so floods cannot evict accepted history or fill disk (D4, FR-027). Trimming to the history size runs after each write. Header redaction is applied before the first write (FR-024): secret/signature headers, `Authorization`, `Cookie`, `Proxy-Authorization`.
- **Rationale**: Same persistence style as builds. Per-delivery files allow O(1) append and bounded trim.
- **Alternatives**: One growing file per hook (rewrite cost, corruption risk).

## R8. Parameter mapping and starting builds
- **Decision**: `PayloadPath` is a small hand-written parser for the restricted grammar (`$`, `.name`, `[n]`, `["name"]`) over the `JSONObject`/`JSONArray` tree that core already uses. Values are stringified and truncated to 4 KB. Query values override mapped values. Parameters are turned into a `ParametersAction` filtered to the target job's `ParameterDefinition` names (drop others, per-job). Builds start through `ParameterizedJobMixIn.scheduleBuild2` with `CauseAction(new WebhookCause(...))`; non-parameterized jobs start with parameters dropped. `callback_url` is extracted but never passed as a build parameter unless the job defines it.
- **Rationale**: Reuses existing queue logic, quiet period, and permission checks. GitHub `payload=` form bodies are decoded before mapping, but the HMAC uses the raw bytes.

## R9. Event, ref and delivery-ID extraction
- **Decision**: Table-driven in `Preset`: header names for event and delivery ID; ref extractors (GitHub/GitLab push `ref`; GitLab merge request `object_attributes.target_branch`; Bitbucket Cloud `push.changes[0].new.name`; Generic `ref`); default mappings `BRANCH`, `GIT_SHA` (GitHub `after`/`head_commit.id`; others by analogous fields), `SENDER`. Ref globs use a small self-contained `*`/`**`/`?` matcher, which keeps it unit-testable. Generated delivery IDs use `UUID.randomUUID()`.
- **Rationale**: Presets differ only by data, so a table keeps G1.

## R10. Callbacks (FR-023, FR-030–033, D11)
- **Decision**: `CallbackDispatcher` registers a `RunListener<Run>` plus a `Queue` cancellation listener to tick off each started build; when the last one completes, it sends one `POST` through `ProxyConfiguration.open`/`HttpClient` with manual redirect handling (max 5 hops, each re-validated by `CallbackPolicy`). `CallbackPolicy` allows http/https only; a sender-supplied URL must equal the scheme+host+port of the hook's configured URL or match an admin allow-list; resolved addresses must not be loopback, link-local, site-local or other non-routable unless the admin allow-list says so; the resolved IP is checked and used for the connection (to defeat DNS rebinding). Body signed `X-Jenkins-Signature: sha256=<HMAC>` with the hook secret. Retries 3 times (1 s, 5 s, 25 s) on 5xx/IO errors on `jenkins.util.Timer`, outside the delivery workers. Pending callbacks are kept in the delivery file and resumed on restart. Response body stored, first 4 KB only.
- **Rationale**: Prevents SSRF and slow hosts affecting deliveries.
- **Alternatives**: Plain `HttpURLConnection` with auto-redirects (SSRF via redirect).

## R11. Metrics (FR-040)
- **Decision**: Core has no metrics library. `WebhookMetrics` keeps `LongAdder` counters and simple latency summaries (count/sum/max, windowed), shown on the admin settings page and served as JSON at `manage/webhook/metrics` for administrators. It is built so a metrics plugin can read it by name. No new dependency.
- **Alternatives**: Adding Dropwizard Metrics to core (large new dependency for one feature).

## R12. UI, CLI, REST
- **Decision**: `TransientActionFactory<Job>` contributes `WebhookJobAction` (`/job/x/webhooks`, with the Deliveries tab at `/job/x/webhooks/deliveries`). Forms use `<f:form>` with POST and crumbs. Secrets display once through a one-time server-side token held in the session-independent response of the create/regenerate action (rendered in the POST response, not stored). REST is `…/webhooks/api/json` (hooks) and `…/webhooks/<hook-id>/deliveries/api/json`, using `@Exported` models with the secret field simply not exported. CLI commands extend `CLICommand` and call the same service methods as the UI so permission checks are shared.
- **Rationale**: Mirrors existing `Action` plus `@ExportedBean` usage.

## R13. Legacy conversion, administration, rollout
- **Decision**: `LegacyTriggerConverter` adds an action on jobs with `authToken` set (`Job` with `BuildAuthorizationToken`). It creates a Generic hook with the old token as `Secret`, owner = current user. The conversion screen links to Regenerate secret. `WebhookFeature` reads `SystemProperties.getBoolean("jenkins.webhook.enabled", true)`. When it is off, the root action, factory and CLI commands return no/hidden instances. Settings live in `WebhookConfiguration extends GlobalConfiguration` (category Security/System, with `Jenkins.ADMINISTER`).

## R14. Copy, rename, import (D10)
- **Decision**: `ItemListener.onCopied` regenerates hook IDs and secrets (new secret is not shown; copied hooks start **disabled** so no live hook with an unknown secret exists, and the job page shows a notice). `onRenamed`/`onLocationChanged` move the webhook directory. `onDeleted` removes it. On config load or POST `config.xml`, a hook ID already registered to a different job is refused (the index in R2 detects it).
- **Alternatives**: Keep the original secret on copy (two jobs share a URL, rejected by D10).

## R15. Test strategy
- **Decision**: Security-critical paths get tests written first: wrong/cross-preset signatures, concurrent duplicate ids, read-only redeliver, owner without build permission, SSRF callback targets and redirects, secret absence in pages/API/log, restart recovery, copy/import. Concurrency tests use many threads with a latch. Restart tests use `JenkinsRule` with `RestartableJenkinsRule` (`@RealJenkinsRule` where available).
