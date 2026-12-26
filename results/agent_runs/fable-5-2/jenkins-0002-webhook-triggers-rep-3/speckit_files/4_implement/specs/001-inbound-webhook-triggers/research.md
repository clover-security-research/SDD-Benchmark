# Phase 0 Research: Inbound Webhook Triggers

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Nobody was available to answer questions. Every item below was decided from the specification and from reading this repository; none is left as NEEDS CLARIFICATION. Items marked **Confirm** are the ones the product manager / engineering lead / security officer should look at first.

Repository facts each decision relies on are cited as `path:symbol`.

---

## R1. Where the feature lives

- **Decision**: Implement in Jenkins core (`core` module) in a new package `jenkins.webhooks`, with views under `core/src/main/resources/jenkins/webhooks/`, unit tests in `core/src/test/java/jenkins/webhooks/` and `JenkinsRule` tests in `test/src/test/java/jenkins/webhooks/`.
- **Rationale**: The spec requires the feature for "every job of any type" and names core concepts (job configuration, "Trigger builds remotely", CLI, remote API). New core code goes in `jenkins.*` packages; `hudson.*` is legacy. Using only public extension points (`JobProperty`, `TransientActionFactory`, `UnprotectedRootAction`, `CrumbExclusion`, `ItemListener`, `RunListener`, `QueueListener`, `CLICommand`, `ManagementLink`) keeps the change additive: no existing core class changes behaviour.
- **Alternatives considered**: A plugin (rejected: the user asked for this repository, and FR-053 edits core help text); adding fields to `hudson.model.Job` (rejected: `JobProperty` already serialises into every job type's `config.xml`, including Pipeline jobs).

## R2. Language, build, dependencies

- **Decision**: Java 21 (the build matrix in `Jenkinsfile` is JDK 21 and 25; `CONTRIBUTING.md` requires 21 or 25), Maven multi-module build, Stapler + Jelly for HTTP and views, XStream (`XmlFile`) for persistence, `net.sf.json` for JSON, `java.net.http` through `hudson.ProxyConfiguration.newHttpClientBuilder()` for callbacks. **No new third-party dependency** (spec assumption).
- **Rationale**: All are already used by core. A JSONPath library is not needed: FR-025 asks only for root, named fields and list positions, which is a ~100-line evaluator over `net.sf.json`.
- **Alternatives considered**: Jayway JsonPath (new dependency, far larger expression language than specified, larger attack surface); Jackson (not a core dependency).

## R3. How hooks are stored, and who is trusted to define them (FR-008, FR-010, FR-011, FR-013, FR-049)

This is the central design decision.

- **Facts**:
  - Job configuration can be replaced wholesale by anyone with Item/Configure through `AbstractItem.updateByXml` (POST `config.xml`, CLI `update-job`), and created by anyone with Item/Create through `ItemGroupMixIn.createProjectFromXML` and `ItemGroupMixIn.copy`. In `updateByXml` the live object is mutated by XStream **before** any listener runs, and `ItemListener` callbacks cannot veto (exceptions are swallowed).
  - `ItemListener.onUpdated/onCreated/onCopied/onDeleted/onLocationChanged` are fired synchronously on the submitting thread, so `Jenkins.getAuthentication2()` there is the submitter.
- **Decision**: Two representations with different trust.
  1. **`WebhookJobProperty`** (a `JobProperty<Job<?,?>>`) holds the hook definitions inside the job's `config.xml`. It is the import/export representation (FR-049). It is **never** read when a delivery is processed.
  2. **`WebhookRegistry`** (controller-owned, under `$JENKINS_HOME/webhooks/`) holds, per hook ID, the **accepted** definition, the owning job, the owner, the secret-change time and the change log. Only the registry is consulted by the receiver, dispatcher, redeliver and callback code. Only code in `jenkins.webhooks` writes it, and only after the permission checks below.
  3. **`WebhookReconciler`** (an `ItemListener`) compares a job's property with the registry after every configuration route and, acting as the submitter, either accepts each difference into the registry or undoes it in the property, then saves the job so that `config.xml` equals the accepted state. UI, CLI and REST management actions go through the same `WebhookRegistry.apply(job, change, actor)` method, so there is one enforcement point.
- **Reconciliation rules** (actor = submitting user; `SYSTEM` is treated as "no user" except at startup, see below):

  | Incoming hook vs registry | Result |
  |---|---|
  | Hook ID known for this job, definition identical, owner field equals stored owner | No change. |
  | Hook ID known for this job, definition differs | An **edit** by the actor: requires Build on every job in the resulting also-start list (FR-010). If allowed: accepted, owner unchanged (FR-011), change log `edited` with changed field names. If not allowed: the property entry is reverted to the accepted definition and a refusal notice is recorded for the job. Exception: the only difference is `enabled: true → false` → accepted with Configure alone. |
  | Hook ID known for this job, owner field differs from stored owner | Treated as **take ownership** by the actor (FR-008): same Build check; if allowed owner := actor and logged, otherwise reverted. A submitter can therefore only ever make *themselves* owner. |
  | Hook ID unknown, or known for a **different** job, or secret envelope not valid for this ID (R4) | A **create** by the actor: new hook ID if the ID is taken elsewhere, new generated secret unless the envelope is valid for this unused ID on this controller, owner := actor, created/edited fields set by the system. If the actor lacks Build on an also-start job the hook is stored **disabled** (a disabled hook cannot start builds; enabling it later is checked). |
  | Hook present in registry, absent from property | A **delete** (Configure only): registry entry and delivery history removed. |
  | More than 20 hooks, or a definition that fails validation | Excess/invalid new hooks dropped from the property; invalid edits reverted; refusal notice recorded. |
  | Job copied (`onCopied`) | Every hook in the copy is a create by the copying user with new ID and new secret (FR-013). |
  | Actor is anonymous or `SYSTEM` outside startup | New hooks are stored disabled with no owner (they start nothing until someone takes ownership); edits are reverted. |

  System-maintained fields in the submitted XML (`owner`, `createdBy`, `createdAt`, `lastEditedBy`, `lastEditedAt`, `secretChangedAt`, change log) are always overwritten from the registry.
- **Startup and reload from disk**: on load the registry file is the authority. A hook found in a job's `config.xml` whose ID is not in the registry, or whose definition digest differs from the accepted one, is **inactive** (shown with a warning "not accepted — re-save or take ownership") and starts nothing. This closes the window between `config.xml` being written and reconciliation finishing (a crash there would otherwise leave a forged owner on disk), covers `reload-job`/"Reload configuration from disk", and makes a job directory copied between controllers inert, which also satisfies "a hook ID MUST never be active on two jobs".
- **Form route**: hooks are not edited in the job's configure form (they have their own pages). `WebhookJobProperty.reconfigure(req, form)` returns `this`, so `Job.doConfigSubmit` → `DescribableList.rebuild` (which calls `reconfigure(req, null)` for properties absent from the form) preserves the property unchanged.
- **Rationale**: Enforcement cannot depend on vetoing a save (no veto exists) nor on trusting fields in a document the submitter wrote. Making the runtime read only the registry means a forged or half-reconciled `config.xml` has no effect at any instant.
- **Alternatives considered**:
  - *Hooks only in the registry, not in `config.xml`*: simplest and safest, but violates FR-049 (round-trip through job configuration).
  - *Trust `config.xml`, fix it up in a listener*: leaves a window where a forged owner is live, and a permanent hole if the controller stops in that window.
  - *Add a veto hook to `AbstractItem.updateByXml`*: changes core behaviour for all item types and still does not cover creation, copy and reload.
- **Confirm**: refused changes arriving by XML/CLI cannot return an error to the caller (the save itself succeeds for the rest of the configuration); they are surfaced as a notice on the job's Webhooks page and a `WARNING` log line without secrets.

## R4. Secret generation, storage and comparison (FR-003, FR-004, FR-017)

- **Facts**: `hudson.util.Secret` ciphertext is portable between any `Secret` fields on the same controller. A user with Item/Configure can read ciphertext from `config.xml` and paste it into a field whose value a build can print (for example a password parameter default). `ExtendedReadSecretRedaction` only protects Extended Read users. HMAC verification needs the plaintext, so the secret cannot be stored hashed.
- **Decision**:
  - Generate 32 random bytes from `SecureRandom`, shown as 64 hex characters. User-supplied GitLab secrets: ≥ 20 characters, ≤ 255, printable ASCII.
  - Store the secret in a **hook-bound envelope** instead of `Secret`: `webhook-v1:<base64(iv ‖ AES-CBC ciphertext ‖ HMAC-SHA256 tag)>`, encrypted with a dedicated `CryptoConfidentialKey(WebhookSecret.class, "enc")` and authenticated with a dedicated `HMACConfidentialKey(WebhookSecret.class, "mac")` over `hookId ‖ iv ‖ ciphertext` (encrypt-then-MAC, both primitives already in `jenkins.security`). The envelope only decrypts for its own hook ID inside `jenkins.webhooks`; pasted anywhere else it is just an opaque string, and a foreign value pasted into a hook is rejected (→ new secret generated).
  - Add an `ExtendedReadRedaction` that blanks the envelope for Extended Read exports, matching what core does for `Secret`.
  - Verification: compute HMAC-SHA256 over the exact bytes read from the request and compare with `MessageDigest.isEqual`; GitLab token compared the same way on UTF-8 bytes. Signature header parsing accepts only `sha256=` followed by 64 hex characters.
  - The plaintext exists only in the response to create/regenerate (HTML page, CLI stdout) with `Cache-Control: no-store`; it is never put in the session, a redirect, a log record, an exception message, `toString()`, a cause, a delivery or a callback.
- **Rationale**: Without binding, a teammate with Configure but without Build on an also-start job could recover the secret and forge deliveries that run on the owner's authority, defeating FR-010.
- **Alternatives considered**: `Secret` (portable ciphertext, see above); storing the secret only in the registry (breaks FR-049 "hooks, secrets and owners are preserved" on round-trip); AES-GCM with associated data (no existing `ConfidentialKey` helper; CBC + HMAC from existing keys is equivalent here).

## R5. Hook ID and URL (FR-002, FR-016)

- **Decision**: 128 random bits as 32 lower-case hex characters. The receiver accepts only `^[0-9a-f]{32}$` before any lookup or filesystem use. URL: `<root>/webhook/<id>/`, served by `WebhookReceiver implements UnprotectedRootAction` (`getUrlName() = "webhook"`), which bypasses the login requirement the same way `HealthCheckAction` and `WhoAmI` do.
- **CSRF**: `WebhookCrumbExclusion extends CrumbExclusion` exempts exactly `POST /webhook/<32 hex>/` (FR-015). All management endpoints live under `job/…/webhooks/` and `manage/webhooks/`, are annotated `@POST`/`@RequirePOST`, and are not matched by the exclusion.
- **Alternatives considered**: UUID (fine, but hex-only makes the path check trivial); putting the receiver under the job URL (would leak job paths to senders and break on rename, against the "job renamed or moved: hooks keep their URL" edge case).

## R6. Receive path and answer codes (FR-016 – FR-022, SC-006)

- **Decision** — order of checks, each ending the request:
  1. Feature off → `404`.
  2. Hook ID malformed or not in registry → `404`, nothing recorded.
  3. Method not `POST` → `405`.
  4. `Content-Length` > 5 MiB → `413` without reading; otherwise read at most 5 MiB + 1 byte; over → `413`, nothing stored.
  5. Secret proof missing or wrong → `403`; a metadata-only rejected attempt is recorded (R9).
  6. Hook disabled → record `disabled`, `202`.
  7. Under the hook's lock: delivery ID already in the hook's authenticated history → record `duplicate`, `202`.
  8. Reserve a backlog slot; none free → `503` with `Retry-After`, the ID claim is released and nothing is recorded.
  9. Persist the delivery (`pending`), enqueue, `202` with `{"delivery":"<id>"}`.
- **Details**: body accepted as `application/json`, or `application/x-www-form-urlencoded` with a `payload` field for the GitHub preset; the signature is always over the raw bytes. JSON parsing, event extraction for Generic hooks (`$.event`), filtering, mapping and build start happen on worker threads (FR-019). Provider delivery IDs are accepted if 1–128 printable ASCII characters, otherwise a generated ID is used and the fact noted; delivery IDs are never used as file names. Source address is `request.getRemoteAddr()` and is display-only (FR-022).
- **Rationale**: Secret before enabled switch (FR-018). Duplicate and disabled outcomes need no worker, so they cannot be lost to a full backlog. `503` before persisting means "accepted" always implies "durably recorded and will be processed".
- **Alternatives considered**: Rate-limiting unauthenticated callers (out of scope per spec; storage is already bounded by R9).

## R7. Processing workers and restart safety (FR-019, FR-050, SC-009)

- **Decision**: `WebhookDispatcher` owns a `ThreadPoolExecutor` (daemon threads named `Webhook delivery #n`, running as `ACL.SYSTEM2` and impersonating only inside `BuildStarter`), core size = admin setting (default 4, resized live with `setCorePoolSize/setMaximumPoolSize`), and a slot semaphore bounding the backlog (default 1 000, tunable through `SystemProperties` `jenkins.webhooks.WebhookDispatcher.backlogSize`).
  Each delivery file records a state: `pending → processing → done`, and per target job `not-started → starting → queued(queueId) | skipped(reason)`. State is written before each step.
  On startup (an `@Initializer(after = JOB_CONFIG_ADAPTED)`), `pending` deliveries are re-enqueued; a job found in `starting` (the controller stopped between "about to schedule" and "scheduled") is recorded as `failed: interrupted by restart` and **not** retried.
- **Rationale**: "None lost" is met by persisting before answering; "none run twice" by choosing at-most-once for the one ambiguous step. The provider or a user can redeliver.
- **Alternatives considered**: Reusing `jenkins.util.Timer` (shared, unbounded queue, not resizable per feature); at-least-once restart (could double-run a deployment, against goal G6).

## R8. Starting builds and build identity (FR-007, FR-012, FR-027, FR-029, FR-030, FR-045)

- **Facts**: Core runs builds as `SYSTEM` unless a `QueueItemAuthenticator` is configured (`jenkins.security.QueueItemAuthenticatorConfiguration`). **Build Now** schedules with a `Cause.UserIdCause` for the current user; the commonly used "run as the user who triggered the build" authenticator reads that standard cause.
- **Decision**: For each target job (own job first, then also-start entries, de-duplicated by resolved item):
  1. Resolve the owner: `User.getById(ownerId, false)`; null → skip "owner no longer exists". `user.getUserDetailsForImpersonation2()`; `UsernameNotFoundException`, or details that are disabled / locked / expired → skip "owner account inactive". Build the owner `Authentication` with `user.impersonate2()`.
  2. Resolve the job with `Jenkins.getItemByFullName` **as the owner**; not found, not a `ParameterizedJobMixIn.ParameterizedJob`, not `isBuildable()`, or owner lacks `Item.BUILD` → skip with the reason. For a redelivery additionally require `Item.BUILD` for the redelivering user (FR-045).
  3. Build parameter values only through the job's own `ParametersDefinitionProperty`: for each defined `SimpleParameterDefinition` with a supplied value, `createValue(String)`; if the definition rejects the value the job is skipped with the reason; unsupplied parameters take `getDefaultParameterValue()`; supplied names the job does not define are dropped (FR-027).
  4. Inside `try (ACLContext c = ACL.as2(ownerAuth))`, call `ParameterizedJobMixIn.scheduleBuild2(job, -1, new CauseAction(new WebhookCause(...), new Cause.UserIdCause()), parametersAction, new WebhookDeliveryAction(hookId, deliverySeq))`. `new UserIdCause()` captures the impersonated owner, exactly what **Build Now** records.
- **The feature does not register a `QueueItemAuthenticator`** and `WebhookCause`/`WebhookDeliveryAction` carry no identity that anything in this feature reads back to make an authorization decision. The controller's configured policy decides what the build runs as, from the same standard cause it would see for a manual build (FR-012). `ownerId` comes only from the registry (R3), never from a delivery.
- **`WebhookCause`** short description: "Started by webhook *name* (delivery *id*) from *source IP*", plus "redelivered by *user*" for redeliveries (FR-030). All interpolated values are escaped in `description.jelly`.
- **Rationale**: Checking `Item.BUILD` as the owner at processing time implements FR-007; adding nothing beyond what **Build Now** adds implements FR-012.
- **Alternatives considered**: A `QueueItemAuthenticator` that makes the build run as the hook owner (overrides administrator policy; identity derived from an action stored on the build would be forgeable — both ruled out by the spec); scheduling as `SYSTEM` with only a webhook cause (a "run as triggering user" policy would then see no user, which is not "exactly as Build Now").
- **Note**: a redelivery is still attributed to the hook owner; the redelivering user is named in the cause and must independently hold Build.

## R9. Delivery history storage (FR-038 – FR-042)

- **Decision**: Files under `$JENKINS_HOME/webhooks/<hookId>/`, independent of the job's path so rename/move needs no file moves (FR-042); the directory is deleted in `ItemListener.onDeleted` (including jobs inside a deleted folder) and when a hook is deleted.
  - `hook.xml` — accepted definition, owner, change log (R3).
  - `deliveries/<seq>.xml` + `deliveries/<seq>.body` — one authenticated delivery; `seq` is a per-hook monotonically increasing number and is the only identifier used in file names and management URLs. Bodies are kept out of the XML and are streamed, not held in memory, when displayed.
  - `rejected.xml` — ring of the last 100 metadata-only rejected attempts, kept in memory and flushed at most once every few seconds.
  - Trimming to the configured history size (default 500) happens after each insert; deliveries still `pending`/`processing` or awaiting a callback are not trimmed.
  - An in-memory per-hook index (delivery ID → seq, built lazily from the XML files) serves duplicate detection and listing.
  - Writes use `XmlFile`/`AtomicFileWriter`; XStream classes are plain data holders with no `readResolve` side effects.
- **Redaction before storage** (FR-039): values of `X-Hub-Signature`, `X-Hub-Signature-256`, `X-Gitlab-Token`, `X-Jenkins-Signature` (all four regardless of preset), `Authorization`, `Proxy-Authorization` and `Cookie` are replaced by `redacted — signature valid` / `redacted`. Header names are matched case-insensitively.
- **Rejected attempts** (FR-040): time, source address, claimed event and delivery ID from headers only, each truncated to 128 characters and stripped of control characters, and the reason. No body, no other headers, not indexed for duplicates.
- **Sensitive parameters**: a mapped value whose target parameter is a `PasswordParameterDefinition` (or whose `ParameterValue.isSensitive()`) on any target job is persisted as a mask, not as the value.
- **Rationale**: Matches how core persists everything else (XML under `JENKINS_HOME`), survives restart, bounded per hook.
- **Alternatives considered**: Storing under the job directory (must move on rename, and build-directory tooling may touch it); an embedded database (new dependency).
- **Confirm**: worst-case disk per hook is history size × 5 MiB (2.5 GiB at defaults) and only authenticated senders can fill it; no total-bytes cap is specified, so none is added.

## R10. Filtering and mapping (FR-023 – FR-028)

- **Decision**:
  - Preset definitions (signature header, event header, delivery ID header, event list, ref extraction, default mappings) are an enum `WebhookPreset`; details in [contracts/delivery-endpoint.md](./contracts/delivery-endpoint.md).
  - `PayloadPath`: grammar `$` ( `.name` | `['name']` | `[n]` )*; anything else is a validation error when the hook is saved. Scalars map to their string form, objects/arrays to compact JSON, missing/null to "unset". Values are truncated to 4 096 UTF-8 bytes on a character boundary and the truncation noted.
  - Ref pattern: glob where `?` is one character, `*` any run without `/`, `**` any run including `/`; compiled to a `java.util.regex.Pattern` with everything else quoted, length ≤ 256.
  - URL parameters: only names in the hook's allow-list; first value wins; they override body-mapped values; others are listed on the delivery as ignored. `callback_url` is honoured from the URL only if the allow-list contains it.
  - `callback_url` is a reserved mapping target and never becomes a build parameter.
- **Alternatives considered**: `java.nio` `PathMatcher` globs (platform-dependent separators and `{}`/`[]` syntax beyond the spec); regular expressions for refs (spec says glob; user-supplied regex invites catastrophic backtracking).

## R11. Linking deliveries to builds; callback trigger (FR-033, FR-038, edge cases)

- **Decision**: `scheduleBuild2` returns the `Queue.Item` (an existing one if the queue merged the request). The delivery records `(job full name, queue item ID)`. `WebhookDeliveryAction implements FoldableAction` so a merged item carries the references of every delivery that led to it ("both deliveries link to it"). A `QueueListener` (`onLeft`, cancelled) and a `RunListener` (`onStarted`, `onFinalized`) update the delivery: build number, then result. A delivery's builds are complete when each target is finished, cancelled in the queue, or was never started. The listener treats the action only as a pointer and updates a delivery only if that delivery already lists the same job and queue ID.
- **Alternatives considered**: Polling queue/build state (slow, wasteful); waiting on `QueueTaskFuture` (holds a thread per delivery and does not survive restart).

## R12. Result callback (FR-033 – FR-037, SC-010, SC-011)

- **Decision**:
  - Address selection per FR-034 by `CallbackScope`: both addresses parsed with `java.net.URI`, must be absolute `http`/`https`, no user-info, no fragment; the per-delivery address is normalised and rejected if its raw path contains `..` segments, encoded slashes/dots or backslashes; it must equal the configured scheme, host (case-insensitive) and effective port, and its path must equal the configured path or continue it at a `/` boundary.
  - Sent by `CallbackSender` on a small scheduled executor (not the delivery workers) with `ProxyConfiguration.newHttpClientBuilder().followRedirects(HttpClient.Redirect.NEVER)`; connect and request timeout = admin setting (default 10 s). Redirects are followed manually, at most 5, only to the same scheme/host/port and only if the target also passes the administrator's allow-list; otherwise the outcome records "redirect to another host not followed".
  - Retries: up to 3 after the first attempt, on connection failure/timeout or 5xx, after 2 s, 10 s and 30 s.
  - Body: JSON summary; headers `Content-Type: application/json`, `X-Jenkins-Delivery`, `X-Jenkins-Signature: sha256=<HMAC-SHA256(body, hook secret)>`. See [contracts/result-callback.md](./contracts/result-callback.md). Job names in the summary are those the hook started on the owner's authority; no headers, parameter values or secret.
  - Outcome stored: address, HTTP status or error class, latency, attempts, first 4 096 bytes of the answer (decoded leniently, rendered as text).
  - Administrator allow-list: entries are `scheme://host[:port][/path-prefix]`; when non-empty every callback address (checked when a hook is saved **and** again when sending, and for each redirect hop) must fall under an entry by the same rule as above.
  - Restart: state `pending → sending → sent|failed` is persisted. A delivery found in `sending` after restart is recorded as `unknown (interrupted by restart)` and not resent; `pending` ones whose builds have finished are sent.
- **Rationale**: Exactly-once delivery to a remote system is not achievable; the spec's "exactly one POST" is met by never sending a second logical callback, retries only after a definite failure.
- **Alternatives considered**: `HttpClient.Redirect.NORMAL` (follows cross-host redirects); the delivery worker pool (a slow destination would stall deliveries).
- **Confirm**: with the default "unrestricted" allow-list, a job owner can point a hook's callback at any address the controller can reach and Item/Read users see the first 4 KB of the answer. The spec accepts this default (FR-050); administrators on networks with sensitive internal services should set the allow-list, and the settings page says so.

## R13. User interface (FR-001, FR-005, FR-006, FR-009, FR-014, FR-041)

- **Decision**: `WebhooksAction` contributed to every `Job` by a `TransientActionFactory<Job>`; shown when the feature is on and the viewer has Item/Read. Jelly views using existing layout tags (`l:layout`, `l:tabBar`, `l:copyButton`, `f:form`, `jenkins-table`), no inline script (CSP), new behaviour as adjuncts/ES modules under `src/main/js` only if needed.
  - Pages: hook list; add hook; hook page (owner, status, warnings, change log, Generic example request); edit; "secret shown once" page; Deliveries tab with expandable rows.
  - Every Stapler web method does its own check: `Item.READ` for views, `Item.CONFIGURE` (+ Build on also-start per FR-010) for changes, `Item.BUILD` for redeliver; all changes are `@POST`.
  - All sender-supplied text is rendered through Jelly with `escape-by-default='true'` and never with `<j:out>`; bodies and callback answers are shown in `<pre>` as text. JSON pretty-printing, if any, is done server-side on text.
  - Job names: an also-start entry or started build is shown by name and link only if `Jenkins.getItemByFullName(name)` resolves for the **viewer**; otherwise a neutral "a job you cannot see" entry, identical for "no permission" and "does not exist" (FR-014). `doCheck*` form validation follows the same rule so it is not an existence oracle.
- **Alternatives considered**: Putting hooks in the job configure form (the secret-shown-once and per-action permission rules do not fit a single Save button); `jenkins.model.Tab` (a new, build-page-specific abstraction; not needed).

## R14. Remote API and CLI (FR-047, FR-048)

- **Decision**: `@ExportedBean` on the action, hook view and delivery view objects — *view* objects built per request for the current user, so redaction, masking and job-name hiding are applied once and shared by HTML, `api/json|xml` and CLI. The secret has no getter on any exported or Jelly-reachable type. CLI commands as `CLICommand` extensions in `jenkins.webhooks.cli`: `list-webhooks`, `create-webhook`, `delete-webhook`, `redeliver-webhook`, calling the same `WebhookRegistry`/`WebhooksAction` methods as the UI. See [contracts/management-api.md](./contracts/management-api.md) and [contracts/cli.md](./contracts/cli.md).
- **Alternatives considered**: Exporting the domain objects directly (too easy to leak a field later).

## R15. Administration, feature switch, observability (FR-050, FR-051, FR-054)

- **Facts**: `Functions.getSortedDescriptorsForGlobalConfig…` shows global configuration sections to users with `Jenkins.SYSTEM_READ` regardless of the section's own permission, so the main "System" page cannot satisfy "non-administrators cannot see".
- **Decision**: `WebhookSettings` is a `GlobalConfiguration` with data-bound setters (so configuration-as-code can manage it) but **no** section on the System page; it is shown and edited only on a `ManagementLink` page `manage/webhooks` whose `getRequiredPermission()` is `Jenkins.ADMINISTER`. Fields: `enabled` (default true), `workers` (1–64, default 4), `historySize` (1–10 000, default 500), `callbackTimeoutSeconds` (1–120, default 10), `allowedCallbackDestinations` (default empty = unrestricted). Changes apply immediately. A system property `jenkins.webhooks.WebhookSettings.DISABLED=true` forces the feature off regardless of the saved setting (escape hatch).
  - Feature off: receiver answers 404 for everything; `TransientActionFactory` returns nothing; management URLs, API and CLI commands answer "not found"/"no such command"; workers and callback sender do not run; "Convert to webhook" is hidden.
  - Observability: `WebhookStatistics` keeps in-memory per-minute counters for the last 60 minutes — deliveries by outcome, answer-time histogram, backlog depth, delivery-to-build-start time, callback success/failure — shown on the same admin page and exported at `manage/webhooks/api/json` (Administer only). Core has no metrics library; plugins can read the exported bean.
- **Alternatives considered**: A section on the System page (visible to System Read); a new metrics dependency.

## R16. Migration from "Trigger builds remotely" (FR-052, FR-053)

- **Decision**: On the job's Webhooks page, when the job is a `ParameterizedJob` whose `getAuthToken()` is non-null and the viewer has Item/Configure, show **Convert to webhook** (`@POST`): creates a Generic hook named after the job with a new generated secret (shown once), owner = the acting user, event `trigger`. The `BuildAuthorizationToken` and its behaviour are untouched. `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly` help text gains a pointer to Webhooks (English; translations follow the normal process).
- **Alternatives considered**: Reusing the legacy token as the secret (rejected in the spec).

## R17. Testing approach

- **Decision**: JUnit 5.
  - `core/src/test/java/jenkins/webhooks/`: pure unit tests — `PayloadPath`, ref glob, signature verification (including wrong length, wrong prefix, timing-safe path), `CallbackScope`, header redaction, secret envelope (wrong hook ID, tampering, foreign `Secret` ciphertext).
  - `test/src/test/java/jenkins/webhooks/`: `@WithJenkins` + `JenkinsRule` with `MockAuthorizationStrategy` and a dummy security realm — one test class per user story, plus a permission matrix test (SC-003) that drives every management route (HTML form posts, `config.xml` POST, `createItem` with XML, copy, CLI, redeliver) as owner / teammate / reader / anonymous; restart tests with `JenkinsSessionExtension`; callback tests against a local `com.sun.net.httpserver.HttpServer` (same-host scope, cross-host redirect, 5xx retry); concurrency test for duplicates (SC-007).
  - Throughput (SC-006) is checked with a JMH benchmark alongside the existing ones in `test/src/test/java/benchmarks/`; it is informative, not a build gate.
- **Rationale**: Mirrors `test/src/test/java/hudson/model/BuildAuthorizationTokenTest.java` and the CLI tests in `test/src/test/java/hudson/cli/`.

## R18. Repository conventions that apply

- `@Restricted(NoExternalUse.class)` on everything not intended as plugin API; the only intended API is `WebhookCause` (read-only getters) — marked `@since TODO` per `update-since-todo.py`.
- Localisable text in `Messages.properties` / per-view `.properties`; help in `help-*.html`.
- Spotless, Checkstyle (`src/checkstyle`), SpotBugs (`Max`/`Medium`) must pass: `mvn -pl core,test -am verify` equivalents listed in [quickstart.md](./quickstart.md).
- Loggers named after the class; no secret, header value or body content at any level.

## R19. Smaller decisions

| Topic | Decision |
|---|---|
| Also-start entries | Stored as absolute full names; resolved at delivery time as the owner. Not rewritten when the target is renamed (the entry then reports "does not exist"). Max 50 entries. |
| Redelivery ID | `<root original ID>-r<n>`, `n` the smallest unused positive integer for that original; a redelivery of a redelivery references the root original. |
| Redeliver precondition | Refused if the original's receive time is earlier than the hook's `secretChangedAt` (FR-046), if the original is not an authenticated delivery, or if its body file has been trimmed. Subject to the same backlog limit. |
| Hook name | 1–100 characters, trimmed, unique within the job (case-insensitive). |
| Events | ≥ 1; for non-Generic presets must be from the preset list; Generic free text ≤ 100 characters each, default `trigger`. |
| Mapping rows / URL parameter names | ≤ 50 rows; names match `[A-Za-z_][A-Za-z0-9_.-]{0,127}`. |
| Overall callback result | Worst of the builds' results by `Result` ordering; a build cancelled in the queue counts as `NOT_BUILT`. |
| Unknown-user backends | If the security realm cannot say whether the owner exists (`UserMayOrMayNotExistException2`), core's standard impersonation fallback (last known authorities) is used, as for API tokens; the Build permission check still applies. |
