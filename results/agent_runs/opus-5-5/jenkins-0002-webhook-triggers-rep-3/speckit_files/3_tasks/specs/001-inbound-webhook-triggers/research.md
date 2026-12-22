# Research: Inbound Webhook Triggers

**Feature**: `001-inbound-webhook-triggers` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

The Technical Context had no open NEEDS CLARIFICATION items after inspecting the repository; the questions below
are the design unknowns that had to be resolved before Phase 1. No stakeholder was available, so each decision was
made from the spec, the existing core code and Jenkins security practice. Repository facts are cited by path.

---

## R-1 Where the feature lives

- **Decision**: New package `jenkins.webhooks` in the `core` module (sub-packages `receive`, `process`, `history`, `callback`, `metrics`, `cli`).
- **Rationale**: The feature replaces a core feature ("Trigger builds remotely", `core/src/main/java/hudson/model/BuildAuthorizationToken.java`) and must be on every job without installing plugins; the spec lists "no new runtime libraries" and a system property `jenkins.webhooks.enabled`. Core already provides every needed building block.
- **Alternatives considered**: A detached/bundled plugin (would not satisfy "first-class on every job", adds plugin lifecycle and split-plugin handling); a new Maven module in this repository (no precedent for feature modules in core; extra build wiring for no benefit).

## R-2 Receive endpoint, CSRF and the 404/403 surface

- **Decision**: `WebhookRootAction implements UnprotectedRootAction` with `getUrlName() = "webhook"`; `getDynamic(hookId)` returns a per-request handler whose `doIndex` is annotated `@POST` (other methods → 405). `WebhookCrumbExclusion extends CrumbExclusion` exempts exactly `/webhook/` paths. When `WebhookFeature.isEnabled()` is false, `getUrlName()` returns `null` (action not routed → 404). Unknown hook IDs → 404 with an empty body, generated before reading the body. Content-Length > 5 MB → 413 before reading; chunked bodies are read through a counting stream that aborts at 5 MB + 1 byte → 413.
- **Rationale**: Same pattern as `jenkins/security/ResourceDomainRootAction.java` and `hudson/cli/CliCrumbExclusion.java`. Returning `null` from `getUrlName()` hides the endpoint consistently. Hook IDs are 160-bit random, so 403-vs-404 does not enable enumeration.
- **Alternatives considered**: A servlet `Filter` (bypasses Stapler conventions); routing under `job/<name>/webhook` (requires Overall/Read and job Read for anonymous, and leaks job names into provider config).

## R-3 Authentication schemes

- **Decision** (`SignatureVerifier`):
  - GitHub: `X-Hub-Signature-256: sha256=<hex>` = HMAC-SHA256(secret, raw body).
  - Bitbucket Cloud: `X-Hub-Signature: sha256=<hex>` same computation.
  - GitLab: `X-Gitlab-Token` equals secret (UTF-8 bytes compared).
  - Generic: `X-Jenkins-Signature: sha256=<hex>` = HMAC-SHA256(secret, `T + "\n" + Q + "\n" + B`) where `T` is the `X-Jenkins-Timestamp` value (Unix seconds) or the empty string if the header is absent, `Q` is the raw query string exactly as received (without `?`, empty if none) and `B` the raw body bytes. If the hook has `requireTimestamp`, a missing timestamp or one outside ±300 s of controller time → 403 `rejected` ("timestamp outside allowed window").
  - All comparisons use `MessageDigest.isEqual` on fixed-length byte arrays (hex decoded; malformed hex → reject). Authentication runs before the enabled check (FR-017).
- **Rationale**: Exactly the provider schemes named in FR-017; the newline-joined canonical form is unambiguous (timestamp has no newline, query string cannot contain a raw newline) and is easy to reproduce with `openssl dgst` (shown on the Generic example page, FR-053).
- **Alternatives considered**: Signing a canonical sorted query (harder for scripts, no benefit); including the path in the Generic signature (path already selects the secret).

## R-4 Payload parsing

- **Decision**: Parse JSON with `groovy.json.JsonSlurper` (strict `JsonParserType.CHAR_BUFFER`, UTF-8), yielding `Map`/`List`/`String`/`Number`/`Boolean`/`null`. GitHub `application/x-www-form-urlencoded` bodies: take the `payload` form field (URL-decoded) and parse it as JSON. Anything else, or a parse error → outcome `failed` "body is not valid JSON". Non-string mapped values are rendered with `groovy.json.JsonOutput.toJson` (compact). An empty body for Generic is treated as `{}`.
- **Rationale**: Groovy is already a core runtime dependency; `JsonSlurper` is a correct JSON parser. Core's `json-lib` (`net.sf.json`) is unsuitable for untrusted payloads because it re-interprets string values that look like JSON arrays/objects and has `"null"` string quirks, which would corrupt mapped values.
- **Alternatives considered**: `json-lib` (quirks above); adding Jackson/Gson (violates "no new runtime libraries"); hand-written parser (more code to secure).

## R-5 Payload path language

- **Decision**: Own `JsonPath` evaluator supporting `$`, `.name`, `[n]`, `['name']` (with `\'` and `\\` escapes), validated at save time (form validation `doCheckPath`). Missing segment → "path not found" (parameter falls back to default, FR-030/US3-2). Values truncated to 4096 UTF-8 bytes on a code-point boundary with a "truncated" note.
- **Rationale**: The spec fixes the subset; a ~150-line parser avoids a dependency and wildcard/filter features that could be expensive on 5 MB payloads.
- **Alternatives considered**: Jayway JsonPath (new dependency, larger surface).

## R-6 Where hook definitions are stored

- **Decision**: A hidden `WebhookJobProperty extends JobProperty<Job<?, ?>>` holding `List<Webhook>`; it has **no** `config.jelly` and overrides `reconfigure(StaplerRequest2, JSONObject)` to return `this` so `Job.doConfigSubmit` (which rebuilds properties via `DescribableList.rebuild`, `hudson/model/Job.java` ~L1420) keeps it. Secrets are `hudson.util.Secret` (encrypted in `config.xml`). Job DSL/CasC see `Webhook` via `@DataBoundConstructor`/`@DataBoundSetter` and `@Symbol("webhooks")` on the property descriptor. Created/edited metadata and the change history (FR-007) are **not** in `config.xml`; they live in a sidecar `hook-history.xml` so they cannot be forged by an import.
- **Rationale**: FR-049 requires hooks to round-trip in job configuration with the secret encrypted at rest. Keeping them off the main config form makes the Webhooks pages the single editing UI (with its own ownership rules).
- **Alternatives considered**: Global store keyed by job (breaks config.xml round-trip, rename handling); visible property on the configure page (would let a generic config save bypass hook-specific rules and display/round-trip secrets in forms).

## R-7 Enforcing ownership on every configuration channel (FR-009 … FR-012)

- **Decision**:
  1. `WebhookRegistry` keeps, per hook ID, the **validated** state: job full name, owner, and an *execution fingerprint* (SHA-256 over events, ref pattern, mappings, also-start, callback URL, allowed destinations, enabled, preset, secret ciphertext). It is rebuilt from disk at startup (`@Initializer(after = InitMilestone.JOB_CONFIG_ADAPTED)`), which is trusted.
  2. **Webhooks UI / CLI / REST** edits go through `OwnershipGuard.apply(job, before, after, actingUser)`: if any execution field changed and the actor is not the owner → owner := actor (history "ownership changed"); then FR-010 check (resulting owner holds `Item.BUILD` on the job and on each resolvable also-start job) → refuse with message naming job + permission.
  3. **XML channels** (`config.xml` POST, `update-job`, create-from-XML, copy, Job DSL, CasC) all run inside `Items.runWhileUpdatingByXml`/`callWhileUpdatingByXml` (`hudson/model/AbstractItem.java` L951-976, `hudson/model/ItemGroupMixIn.java` L235-308). `WebhookJobProperty.setOwner(job)` detects `Items.currentlyUpdatingByXml()` and normalizes **before** `configXmlFile.write`: for each hook, compare with the registry: (a) hook ID registered to a *different* job, or (b) item is a copy → new ID, new secret, owner := submitter, disabled; (c) new ID → owner := submitter; (d) known ID, execution fingerprint unchanged → owner := registry owner (submitted owner ignored); (e) fingerprint changed → owner := submitter. A submitter holding `Jenkins.ADMINISTER` (including `ACL.SYSTEM2`, used by CasC and typical Job DSL seeds) keeps the submitted owner. If the resulting owner fails the FR-010 check the hook is saved **disabled** with a history entry naming the job and missing permission (an XML import cannot be vetoed mid-load without corrupting the item). Then the registry is updated.
  4. At processing time the processor uses the registry's owner and refuses (`failed`, "hook configuration not validated") if the hook's current fingerprint differs from the registry's — closing any window between in-memory change and normalization.
  5. `ItemListener.onCopied` additionally forces every hook of the copy disabled (FR-012) even when no collision occurred.
- **Rationale**: Covers all channels with one rule set; relies only on existing core hooks; the registry gives an authoritative owner even if some future channel bypasses normalization.
- **Alternatives considered**: Trusting the owner element in XML (forgeable, violates G3); storing owners outside `config.xml` (breaks "hooks identical after round-trip"); vetoing XML imports via exception in `readResolve` (leaves item half-loaded).

## R-8 Run-time identity and build cause (FR-013 … FR-015)

- **Decision**: `WebhookCause extends Cause.UserIdCause` (constructor `UserIdCause(String userId)` exists, `hudson/model/Cause.java` L452+), adding hook name, hook ID, delivery ID and source IP; `getShortDescription()` = "Started by webhook *name* (delivery *id*) on behalf of *user* from *ip*". The feature installs **no** `QueueItemAuthenticator`; the run-time identity is whatever the administrator's `QueueItemAuthenticatorConfiguration` yields (e.g. Authorize Project's "user who triggered the build" reads `UserIdCause`). Authorization check (`TargetAuthorizer`): `User.getById(id, false)` exists; `user.impersonate2()` succeeds (throws for deleted/disabled accounts in the security realm); `job.getACL().hasPermission2(auth, Item.BUILD)`; failing targets are skipped with e.g. "owner `alice` lacks Build on `svc-billing`".
- **Rationale**: Identical semantics to **Build Now**, satisfying FR-014 without overriding admin policy.
- **Alternatives considered**: A built-in authenticator ranked first (PRD §7.2; rejected in spec Assumptions); plain `Cause.RemoteCause` (loses user attribution).

## R-9 Masking and what is persisted

- **Decision**: `HeaderMasker` masks **before** writing to disk: header names (case-insensitive) `X-Gitlab-Token`, `Authorization`, `Proxy-Authorization`, `Cookie`, `X-Hub-Signature`, `X-Hub-Signature-256`, `X-Jenkins-Signature`, any header whose value contains the hook secret; query parameter `token` (and `callback_url` is shown, not masked). Masked values are stored as `"****"` plus a `verified` boolean for credential headers. Rejected attempts store only header *names*, body size, IP, time, reason.
- **Rationale**: Never storing the secret (GitLab token) or signatures in plaintext keeps them out of backups and API output; satisfies FR-041 for UI and REST uniformly.
- **Alternatives considered**: Mask at render time (raw secrets would sit on disk and could leak via other paths).

## R-10 Duplicate detection (FR-025, FR-026)

- **Decision**: `DuplicateRegister` per hook: an in-memory `ConcurrentHashMap<String, Long>` (delivery ID → accepted epoch ms), loaded lazily from `<job root>/webhooks/<hook-id>/delivery-ids.log` (append-only lines `epochMillis<TAB>id`). The claim is `putIfAbsent` in the request thread **after** authentication and **before** the 202; the line is appended and flushed together with the inbox write. A daily `AsyncPeriodicWork` compacts entries older than 8 days (retention ≥ 7 days). Redeliveries (`<id>-r<n>`) bypass the check. Generated IDs (no header) are UUIDs, never duplicates. Duplicate copies are still answered `202` and recorded `duplicate`.
- **Rationale**: Atomic across concurrent copies (US7-2), covers in-flight deliveries (US7-1), independent of visible history size (US7-3). Per hook (edge case).
- **Alternatives considered**: Scanning stored history (misses in-flight and trimmed deliveries — the PRD's bug).
- **Residual risk**: replay of a captured signed body under a new delivery ID is accepted (spec); Generic hooks can require a signed timestamp.

## R-11 Durable intake and exactly-once processing (FR-020, FR-024)

- **Decision**: `DeliveryInbox` writes each accepted delivery (masked headers, raw query string, raw body, source IP, verification result — never the secret or signatures) to `$JENKINS_HOME/webhooks/inbox/<seq>-<hookId>.xml` via `AtomicFileWriter` (fsync) before answering 202; capacity check `> 10,000` files/in-memory count → 503 + `Retry-After: 30`. Workers take entries from an in-memory `LinkedBlockingQueue` mirrored by the directory. Processing writes the delivery record with state `PROCESSING` and, before scheduling each target, checks for an existing queue item or recent build carrying `WebhookDeliveryAction(hookId, deliveryId)`; it schedules only missing targets, records final outcome, then deletes the inbox file. On startup (`@Initializer(after = InitMilestone.JOB_CONFIG_ADAPTED)` + after queue load) the inbox is re-enqueued.
- **Rationale**: Exactly once across crashes between scheduling and bookkeeping, with no database. The queue (`queue.xml`) persists actions, so the marker survives restarts.
- **Alternatives considered**: In-memory queue only (loses deliveries on restart); processing synchronously in the request thread (violates FR-020/SC-002).

## R-12 Worker pool

- **Decision**: `ThreadPoolExecutor` with `WebhookConfiguration.workerCount` (default 4, 1–64) daemon threads named `Webhook delivery processor #n`, using `NamingThreadFactory`/`ExceptionCatchingThreadFactory`; processing runs as `ACL.SYSTEM2` for lookups, with all permission decisions made explicitly by `TargetAuthorizer` against the acting user. Resized live when the setting changes.
- **Rationale**: Matches core thread factory conventions (`hudson.util.NamingThreadFactory`), bounded concurrency.
- **Alternatives considered**: `jenkins.util.Timer` shared pool (would compete with core periodic work).

## R-13 Scheduling builds

- **Decision**: `ParameterizedJobMixIn.scheduleBuild2(job, 0, actions…)` with `CauseAction(WebhookCause)`, `ParametersAction` (if parameterized), and `WebhookDeliveryAction implements Queue.QueueAction` whose `shouldSchedule` returns `true` unless the other item carries the *same* delivery marker — so different deliveries never fold into one queue item (each gets its own build and callback accounting), while the same delivery cannot schedule twice. Quiet period 0 (SC-003). Disabled/unbuildable jobs → skipped "job is disabled". Also-start names resolved with `Jenkins.getItemByFullName(name, Job.class)` → missing → skipped "job not found".
- **Rationale**: Uses the standard scheduling path (respects queue, `QueueDecisionHandler`s, throttling plugins).
- **Alternatives considered**: `Queue.schedule2` directly (bypasses job-type specifics); allowing folding (would break per-delivery callback results).

## R-14 Building parameters (FR-023, FR-030 … FR-032)

- **Decision**: For each target job with a `ParametersDefinitionProperty`: for each definition, if a value is mapped (query-string override first, Generic only), and the definition is a `SimpleParameterDefinition`, use `createValue(String)`; if it throws `IllegalArgumentException` (e.g. choice not allowed) use the default and note "value rejected by parameter definition"; non-simple definitions → default with note. Unmapped definitions → `getDefaultParameterValue()`. Names the job does not define are dropped (FR-031). The reserved target `callback_url` and the query parameter `callback_url` (Generic) are never parameters. Non-Generic query parameters are recorded as ignored.
- **Rationale**: Same behaviour as `buildWithParameters` and the CLI `build -p`.
- **Alternatives considered**: Injecting undeclared parameters (security-sensitive, disallowed since SECURITY-170).

## R-15 UI placement and secret display

- **Decision**: `TransientActionFactory<Job>` adds `WebhooksAction` (`job/<name>/webhooks/`, icon `symbol-webhook`/`symbol-link`) to every `ParameterizedJob` when the feature is on and the user has `Item.READ`; "Deliveries" is a tab/sub-page `webhooks/deliveries` (all hooks) and `webhooks/<hook-id>/deliveries/` (one hook). Creating a hook or regenerating a secret is a `@POST` whose response *renders* the secret page directly (with `l:copyButton`) instead of redirecting — the secret is never retrievable by any GET. Banner "Convert to webhook" via `ConvertTokenAction/jobMain.jelly` when `getAuthToken() != null` and the user has `Item.CONFIGURE`. Global settings via `WebhookConfiguration/config.jelly` on **Manage Jenkins → System**.
- **Rationale**: Standard core extension points; one-time display without storing plaintext secrets in sessions.
- **Alternatives considered**: Session flash storage of the secret (plaintext in memory/session, survives navigation).

## R-16 Callback tracking (FR-034, FR-039)

- **Decision**: When a delivery schedules ≥ 1 build and resolves a callback URL, a `PendingCallback` (delivery, URL, list of targets with queue item ID / run external ID) is persisted to `$JENKINS_HOME/webhooks/callbacks/<uuid>.xml`. `CallbackTracker` (`RunListener.onFinalized`, `QueueListener.onLeft` for cancelled items → `NOT_BUILT`) marks targets complete; when all are complete it hands off to `CallbackSender`. At startup it reconciles: runs not building → result; queue items gone without a run carrying the marker → `NOT_BUILT`. Overall result = worst `Result` (`Result.combine`).
- **Rationale**: Exactly one POST per delivery, robust across restarts and cancellations.
- **Alternatives considered**: Polling builds periodically (latency, load).

## R-17 Callback destination policy and sending (FR-036 … FR-038)

- **Decision**: `CallbackUrlPolicy.check(url, hook)`: scheme `http|https`; `(scheme, host, effectivePort)` equals the hook's configured callback URL or one of its allowed destinations (`scheme://host[:port]` entries, validated on save); if the admin allow-list (hosts, optional `*.suffix`) is non-empty the host must also match it; every resolved `InetAddress` must not be link-local (`169.254/16`, `fe80::/10`) unless the admin enables it. `CallbackSender` uses `ProxyConfiguration.newHttpClientBuilder()` (`hudson/ProxyConfiguration.java` L389) with `followRedirects(NEVER)`, connect/request timeout = configured (default 10 s); follows at most 3 redirects manually, re-running the policy on each `Location` (not allowed → stop, record status + "redirect not followed"); retries on 5xx / I/O errors up to 3 times at 10 s, 30 s, 90 s via `jenkins.util.Timer`; stores final status, latency, first 4096 bytes of body (UTF-8, lossy). Header `User-Agent: Jenkins-Webhook/<version>`, `Content-Type: application/json`, `X-Jenkins-Delivery`, plus `X-Jenkins-Signature` (HMAC of body with the hook secret) so receivers can authenticate the callback.
- **Rationale**: Prevents SSRF beyond owner-approved destinations; reuses Jenkins proxy settings.
- **Residual risk**: DNS rebinding between check and connect (java.net.http re-resolves); mitigated by hostname-based owner allow-list; documented.
- **Alternatives considered**: `URLConnection` (worse redirect control); auto-follow redirects (SSRF bypass).

## R-18 Metrics (FR-054)

- **Decision**: `WebhookMetrics` (`@ExportedBean`, `LongAdder` counters and 1-minute/5-minute sliding windows) exposing deliveries/min by outcome, accept-latency percentiles (p50/p99 from a fixed-bucket histogram), waiting deliveries (inbox size), delivery→build-start latency (measured at `RunListener.onStarted` via the marker), callback success rate. Served at `manage/webhooks/api/json` (requires `Jenkins.SYSTEM_READ`), rendered on a small Manage Jenkins page, and logged at `FINE`. A metrics plugin can bridge the getters.
- **Rationale**: Core has no metrics registry (no Dropwizard in `core/pom.xml`); an exported bean follows core API conventions with no new dependency.
- **Alternatives considered**: Adding Dropwizard/Micrometer registry to core (new runtime dependency; `micrometer-observation` is present only transitively for Spring).

## R-19 Lifecycle: rename, move, delete, copy, hook limit

- **Decision**: Sidecar data under `<job root>/webhooks/<hook-id>/` moves with the job directory on rename/move; `onLocationChanged` updates the registry. `onDeleted` drops registry entries, pending inbox entries are discarded at processing time (hook unknown → dropped silently), pending callbacks still sent. Deleting a hook removes its sidecar directory and registry entry (URL → 404). Hook limit 20: UI/CLI/REST refuse the 21st hook with a clear message; XML channels cannot be vetoed mid-load (R-7), so hooks beyond the 20th are kept but forced **disabled** with history note "exceeds the limit of 20 webhooks per job" and a warning on the Webhooks page; enabling them is refused until others are deleted (documented in contracts/configuration.md).
- **Rationale**: Uses Jenkins' own directory moves; no global index to repair.
- **Alternatives considered**: Global history store keyed by hook ID (would need rename bookkeeping and orphan cleanup).

## R-20 Migration from "Trigger builds remotely" and Generic example (FR-052, FR-053)

- **Decision**: `ConvertTokenAction.doConvert` (`@POST`, `Item.CONFIGURE`) creates a Generic hook named "Converted from remote trigger token", secret = `Secret.fromString(job.getAuthToken().getToken())`, owner = actor, events `[trigger]`, then applies FR-010 check; the old `authToken` is not touched. The hook page shows a warning to regenerate. Generic hook pages render a `curl` + `openssl dgst -sha256 -hmac` example (secret shown as `$WEBHOOK_SECRET`).
- **Rationale**: Exactly the spec behaviour; old option keeps working.
- **Alternatives considered**: Removing the token on conversion (spec forbids).

## R-21 Rejected-attempt flood control

- **Decision**: `RejectedAttemptLog` per hook: ring buffer of the last 100 summaries in `rejected.xml`; at most 10 stored per hook per minute, excess increments a `suppressedCount` shown in the UI; writes are coalesced (saved at most once per 5 s). Rejected attempts never touch the accepted-delivery history or the duplicate register.
- **Rationale**: Bounds disk and CPU for unauthenticated traffic (edge case).

## R-22 Secret and ID generation

- **Decision**: Hook ID = 20 random bytes from `SecureRandom`, lowercase hex (40 chars). Generated secret = 32 random bytes, base64url without padding (43 chars). GitLab user-supplied secrets: 16–255 printable ASCII characters. Converted tokens are exempt from the minimum (with the regenerate warning).
- **Rationale**: ≥ 160 bits of entropy for unguessable URLs and secrets; base64url is copy/paste and header safe.

## R-23 Feature flag and global configuration

- **Decision**: `WebhookFeature.isEnabled()` = `SystemProperties.getBoolean("jenkins.webhooks.enabled", true)`, evaluated on each request. When off: endpoint 404, actions/pages/CLI commands hidden or failing with "webhooks are disabled", stored hooks untouched, inbox not processed (kept until re-enabled). `WebhookConfiguration extends GlobalConfiguration` (`@Symbol("webhooks")`, category Unclassified → **Manage Jenkins → System**): `workerCount` 1–64 (4), `historySize` 10–10,000 (500), `callbackTimeoutSeconds` 1–120 (10), `callbackAllowedHosts` (list, empty = no instance restriction), `allowLinkLocalCallbacks` (false). Requires `Jenkins.ADMINISTER` to change (standard).
- **Rationale**: FR-050, FR-051; CasC compatible through `@Symbol` and data-bound setters.

## R-24 Testing strategy

- **Decision**: Unit tests for pure logic in `core/src/test/java/jenkins/webhooks/**`; integration tests in `test/src/test/java/jenkins/webhooks/**` (one class per user story, plus `WebhookSecurityTest` for the US2 matrix and `WebhookRestartTest` using `JenkinsSessionExtension` for FR-024/FR-039/FR-042). HTTP deliveries signed in-test; callback receiver via `com.sun.net.httpserver.HttpServer` on loopback with `allowLinkLocalCallbacks` irrelevant (loopback is not link-local). Concurrency test for US7-2 fires N parallel identical deliveries. Performance check for SC-002 is a non-CI manual benchmark documented in quickstart.
- **Rationale**: Mirrors existing `test/src/test/java/jenkins/**` conventions (`@WithJenkins`, JUnit 5).
