# Research: Inbound Webhook Triggers

No `NEEDS CLARIFICATION` items remain. Decisions below were made autonomously.

## R1. Where hooks are stored
- **Decision**: A `WebhookJobProperty` (JobProperty) in `config.xml`; created on demand when the first hook is added.
- **Rationale**: FR-031 requires config.xml/`update-job`/CasC round-trip; `Secret` fields are encrypted by XStream automatically. Works for every `Job` type.
- **Alternatives**: Separate XML file per job (not covered by `update-job`); global store (breaks job copy/move/rename).

## R2. Webhooks page for every job type
- **Decision**: `TransientActionFactory<Job>` supplying `WebhookJobAction`, with permission checks per request.
- **Rationale**: The property is absent until used, so the link cannot rely on it. FR-001 says every job type.
- **Alternatives**: `JobProperty.getJobActions` (only for jobs that already have it).

## R3. Receiving endpoint
- **Decision**: `UnprotectedRootAction` with URL name `webhook`, plus a `CrumbExclusion` for `/webhook/`. Authentication is the hook secret only; the request is never run under a user. Body read with a hard 5 MB limit (reject on `Content-Length` and while streaming).
- **Rationale**: Same pattern as other unauthenticated endpoints. Reading the raw bytes first allows HMAC over the raw body for form-encoded GitHub payloads.
- **Alternatives**: A `Job`-scoped URL (leaks job names, needs anonymous Item/Read handling).

## R4. Signature and secret handling
- **Decision**: `MessageDigest.isEqual` over computed vs supplied bytes (HMAC-SHA256 via `javax.crypto.Mac`); GitLab token compared the same way. Same 403 for missing and wrong secret; same 404 only for unknown IDs. Hook IDs are 128-bit random (`SecureRandom`, hex).
- **Rationale**: FR-006, FR-011a, SC-003.

## R5. Atomic duplicate claim and storage
- **Decision**: Per-hook lock (`ConcurrentHashMap<hookId, Object>` striped) around "check index, write `received` delivery file, add ID to in-memory index". Index is rebuilt from the delivery files at startup. Pruning removes oldest files and index entries under the same lock. Redelivery IDs `<orig>-r<n>` are never treated as duplicates of the original.
- **Rationale**: FR-016, SC-004; atomic file writes give SC-006.
- **Alternatives**: DB (none in core); relying on queue de-dup (loses across restarts).

## R6. Background processing and restart recovery
- **Decision**: Bounded `ThreadPoolExecutor` (worker count from settings, queue of 1,000; full queue returns 503 *before* the delivery is stored). On startup, `received` deliveries are re-enqueued; a `processing` marker plus recorded started builds ensures none is started twice (a delivery with recorded builds is marked `triggered`, never restarted).
- **Rationale**: FR-008, edge cases on queue and restart.

## R7. Running builds as the owner, with permission checks
- **Decision**: `ACL.as2(owner)` per job; check `Item.BUILD` on the job (and `Item.READ` for existence) before scheduling; scheduling is done through `ParameterizedJobMixIn.scheduleBuild2` with `WebhookCause` and `ParametersAction`. A missing or unauthorized owner records a per-job skip and never falls back to SYSTEM. Redelivery uses the acting user's authentication and requires `Item.CONFIGURE` + `Item.BUILD`.
- **Rationale**: FR-004, FR-023a, FR-025, SC-003.

## R8. Preventing privilege widening by non-owners
- **Decision**: On save by a non-owner, compare old and new also-start lists and mapping targets; any added or altered also-start job the *editor* cannot `Item.BUILD`, or any also-start change at all by a non-owner (stricter, simpler reading of FR-026), is rejected with a message telling the editor to "Take ownership" first. Events, ref pattern, mapping and callback changes by non-owners are allowed and logged.
- **Rationale**: Stricter option removes edge ambiguity ("otherwise could cause"). Recorded as an assumption.

## R9. Metrics
- **Decision**: Register Micrometer meters through the metrics facility already in core if one is exposed, else a small `WebhookMetrics` using `io.micrometer` already in the dependency tree; exposure to Prometheus/Metrics plugins is by their own binders. Names: `jenkins.webhook.deliveries{outcome}`, `.accept.latency`, `.queue.depth`, `.start.latency`, `.callback{result}`.
- **Open point for implementation**: confirm the exact registry bean when coding; fallback is JMX-free in-memory counters with a `Describable` monitor.

## R10. JSONPath
- **Decision**: Own minimal parser for `$`, `.name`, `[n]`, `['name']`; no filters/wildcards. Invalid expressions are rejected at save time; not-found yields unset/default.
- **Alternatives**: Jayway (new dependency, unsupported syntax would be a surprise).

## R11. Callback
- **Decision**: `CallbackCoordinator` (RunListener `onCompleted`/`onFinalized`) tracks pending builds per delivery; when the last finishes it enqueues one send. HTTP via `ProxyConfiguration.open`, manual redirect following (max 5) revalidating the destination at **each hop and after DNS resolution**; timeouts from settings; 3 attempts with back-off 1 s/5 s/25 s on 5xx/IO errors; response capped at 4 KB. Default policy blocks loopback, link-local, site-local metadata (169.254.169.254, fd00:ec2::254) ranges; admin setting adds allow/deny lists. Stored response text is escaped by Jelly and has credential-looking values masked.
- **Rationale**: FR-017..FR-020, FR-027; checking after resolution prevents DNS-rebinding.
- **Pending callbacks across restart**: persisted on the delivery; resumed on startup.

## R12. Masking
- **Decision**: Mask at write time (credential headers stored as `***`) so nothing sensitive is on disk or in exports; masking list is a constant set plus any header containing `token`/`secret`/`signature`/`authorization`/`cookie`.
- **Rationale**: FR-024, SC-009.

## R13. Reading deliveries
- **Decision**: Deliveries view/API require `Item.READ` and `Item.BUILD`; hook list and change log require `Item.READ`.

## R14. Presets and events
- **Decision**: `WebhookPreset` enum holds header names, event header, delivery-ID header, ref path, default mappings and event lists (GitHub: push, pull_request, create, release, ...; GitLab: Push Hook, Merge Request Hook, ...; Bitbucket Cloud: repo:push, pullrequest:created, ...).

## R15. Request throttling
- **Decision**: Body cap + bounded queue + rejected-record cap (small body, counted in history, plus a per-hook rejected-record rate limit of 10/s to avoid disk churn); no global per-IP limiter in v1.
- **Rationale**: FR-011a, FR-029.

## R16. Disabling and migration
- **Decision**: System property `jenkins.webhook.WebhookRootAction.DISABLED` (hide links, pages, endpoint returns 404). Convert banner added to `BuildAuthorizationToken/config.jelly`; conversion is a POST on the job action requiring `Item.CONFIGURE`.
- **Started-by text**: `WebhookCause extends Cause` with its own `description.jelly`; Pipeline views use `Cause.getShortDescription`.
