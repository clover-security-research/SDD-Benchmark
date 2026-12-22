# Research: Inbound Webhook Triggers

**Feature**: `001-inbound-webhook-triggers` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions, so every open point below was decided here using the spec, the PRD
goals G1–G6 and the existing Jenkins core code. Each entry follows *Decision / Rationale / Alternatives considered*.

---

## R1. Where the feature lives (core vs. plugin)

- **Decision**: Implement in Jenkins core, new package `jenkins.webhooks` in `core/` (Java), with Jelly views and
  `Messages.properties` under `core/src/main/resources/jenkins/webhooks/`, and tests in `test/` (JenkinsRule) and
  `core/src/test/java/jenkins/webhooks/` (pure unit tests).
- **Rationale**: The spec requires "every job type" to have Webhooks, integration with "Trigger builds remotely"
  (core `BuildAuthorizationToken`), a system property switch `jenkins.webhooks.enabled`, CLI commands and no new
  runtime dependencies. The user instruction is to build it in this repository with its existing structure.
- **Alternatives considered**: A separate plugin (rejected: not this repository, and the conversion banner and help
  changes touch core); placing classes in `hudson.*` (rejected: new core features use `jenkins.*`).

## R2. Storage of hook configuration

- **Decision**: A `WebhooksJobProperty extends JobProperty<Job<?, ?>>` holds the job's hooks and is persisted in
  the job's `config.xml` via XStream (`Items.XSTREAM2`). Its descriptor applies to all `Job` types. It overrides
  `reconfigure(StaplerRequest2, JSONObject)` to return `this`, so that saving the normal job configure form never
  drops or alters hooks. Hooks are edited only on the **Webhooks** pages, CLI and XML submissions.
- **Rationale**: FR-043 requires hooks to be part of the job configuration so export/import, `update-job`, Job DSL
  and Configuration-as-Code round-trip them. `JobProperty` is the standard, type-agnostic way to attach data to
  any `Job` and is already handled by `Job.getProperty`, copy, rename and `ExtendedReadSecretRedaction`.
- **Alternatives considered**: A side file `webhooks.xml` in the job directory (rejected: not round-tripped by
  config.xml tools); a field on `Job` (rejected: invasive; `JobProperty` exists for this).

## R3. Secrets

- **Decision**: Secrets are `hudson.util.Secret` fields (encrypted at rest, serialized as `{AQAA…}`). Generated
  secrets are 32 bytes from `SecureRandom`, hex-encoded (64 characters). GitLab hooks may take a pasted secret
  (minimum 16 characters). The plaintext is returned only in the HTTP response / CLI output of the create and
  regenerate actions and shown once on a one-time result page; it is never `@Exported`.
- **Rationale**: FR-009/FR-010. `ExtendedReadSecretRedaction` already masks `Secret`-encrypted values in
  `config.xml` for Item/ExtendedRead users (US9 scenario 5), so no new redaction code is needed.
- **Alternatives considered**: Storing secrets as credentials in the Credentials plugin (rejected: plugin, not
  core); hashing secrets (rejected: HMAC verification needs the key itself).

## R4. Hook IDs and URL

- **Decision**: Hook ID = 20 random bytes from `SecureRandom`, base64url without padding (27 characters).
  Endpoint: `POST {rootURL}/webhook/{hookId}/` handled by `WebhookRootAction implements UnprotectedRootAction`
  (`getUrlName()` = `"webhook"`, `null` when the feature is disabled so Stapler answers `404`).
  `WebhookCrumbExclusion extends CrumbExclusion` exempts `/webhook/` paths only.
- **Rationale**: FR-011 (no login, no crumb), FR-013 (`404` for unknown IDs), US7 example `…/webhook/<id>/?ENV=…`.
  Pattern copied from `jenkins.security.csp.impl.ReportingAction` and its `CrumbExclusionImpl`.
- **Alternatives considered**: URL under the job (`/job/x/webhook`) (rejected: hook URLs must survive rename/move,
  and anonymous users usually lack Item/Read so job URLs 404 for them).
- **URL collision check (T003)**: No network access to the update center was available during implementation, so an
  exhaustive scan of every plugin's root actions was not possible. The well-known webhook receivers all use other
  root URLs: GitHub (`github-webhook`), Generic Webhook Trigger (`generic-webhook-trigger`), Bitbucket
  (`bitbucket-hook`, `bitbucket-scmsource-hook`), Gogs (`gogs-webhook`), Gitea (`gitea-webhook`), GitLab
  (`project/…` under the job), Multibranch Scan Webhook Trigger (`multibranch-webhook-trigger`). No known plugin
  registers `webhook`. Result: no collision found; the changelog entry must still call out the new `/webhook/` root
  URL so that a plugin owning it can be detected before release.
- **Implementation note**: the feature switch hides `WebhookRootAction` with an `ExtensionFilter` (same effect as
  `getUrlName() == null`). `WebhookCrumbExclusion` stays registered while the feature is disabled, so a `POST` to
  `/webhook/<id>/` answers `404` instead of a crumb error.

## R5. Hook lookup by ID

- **Decision**: `HookRegistry` (`@Extension`) keeps an in-memory `ConcurrentHashMap<hookId, jobFullName>`.
  It is built by an `ItemListener.onLoaded()` scan and maintained through `onCreated`, `onUpdated`, `onCopied`,
  `onLocationChanged` and `onDeleted`, plus direct updates from the Webhooks UI/CLI. Lookups resolve the job with
  `ACL.as2(ACL.SYSTEM2)` and then re-check that the hook still exists in the job's property.
- **Rationale**: O(1) lookup for SC-002 (p99 ack < 200 ms at 50/s); rename/move keep working (edge case).
- **Alternatives considered**: Scanning all jobs on each request (rejected: ~1,400 jobs at Kestrel).

## R6. Authentication of deliveries

- **Decision**: Read the raw body (bounded at 5 MB + 1 byte, `413` if exceeded, using `BoundedInputStream` as in
  `ReportingAction`). Never call `req.getParameter` before verification (it would consume the form body).
  Verification per preset (FR-012) with `javax.crypto.Mac` `HmacSHA256`; GitLab compares the token. All
  comparisons use `MessageDigest.isEqual` on byte arrays (constant time). Generic signed material is
  `rawQueryString + "\n" + rawBody` where `rawQueryString` is `req.getQueryString()` exactly as received (empty
  string if absent). GitHub form-encoded bodies (`application/x-www-form-urlencoded`, `payload=`) are verified over
  the raw bytes, then the `payload` field is URL-decoded by our own parser.
- **Order**: hook lookup (`404`) → size check (`413`, recorded as `rejected` without body) → authentication (`403`) → enabled check (`202` + `disabled`) →
  duplicate check (`202` + `duplicate`) → enqueue (`202`, or `503` if full). FR-018 is satisfied.
- **Rationale**: FR-011–FR-018, edge cases "Constant-time comparison" and "Secret checked before disabled state".
  `HmacSHA256` is FIPS-140 approved, so it works with `jenkins.security.FIPS140` mode.
- **Alternatives considered**: Comparing hex strings with `equals` (rejected: timing leak).

## R7. Delivery persistence and history

- **Decision**: Per job, under the job's root directory: `webhooks/<hookId>/deliveries/` and
  `webhooks/<hookId>/rejected/`. Each delivery is one `XmlFile` (`<seq>.xml`, metadata, redacted headers, mapped
  parameters, outcome, callback record) plus, for non-rejected deliveries, a gzip body file `<seq>.body.gz`.
  `seq` is a per-hook monotonically increasing number stored in `webhooks/<hookId>/state.xml`. A per-hook
  `DeliveryLog` keeps an in-memory index (delivery ID → seq, content fingerprint → seq, outcome) loaded lazily and
  pruned to the configured history size (default 500; rejected: 100), deleting the oldest files.
  The `received` record is written synchronously before answering `202`.
- **Rationale**: FR-034, FR-039, FR-040, US3-6. Using the job root directory means history moves with the job on
  rename/move and is deleted with the job (edge cases). One file per delivery keeps writes small (SC-002) and
  pruning cheap. `XmlFile` is the existing persistence mechanism; gzip keeps 5 MB bodies affordable.
- **Alternatives considered**: One big XML per hook (rejected: rewrite cost on every delivery); a database
  (rejected: Jenkins core has none); keeping history in memory only (rejected: FR-039).

## R8. Duplicate detection (G6)

- **Decision**: Within a per-hook lock (`ReentrantLock` in `DeliveryLog`), after successful authentication:
  if the index contains a non-`rejected` delivery with the same delivery ID, or the same *content fingerprint*,
  record `duplicate` with reason; otherwise record `received`. The fingerprint is SHA-256 over
  `presetId + "\n" + signedMaterial` (body for GitHub/Bitbucket/GitLab, query + newline + body for Generic).
  Rejected deliveries are never indexed. Redeliveries bypass the check and get ID `<original>-r<n>`.
  The window is the retained history (500 by default).
- **Rationale**: FR-024/FR-025 and US4 (including in-flight and fresh-ID replays). Because the signature is a
  deterministic HMAC of the signed material with the hook's secret, "same signature over same material" is
  equivalent to "same signed material" for one hook. For GitLab (token, not a signature), the body is used.
- **Alternatives considered**: Only delivery IDs (rejected by the spec); time-window dedup (rejected:
  unpredictable).

## R9. Asynchronous dispatch

- **Decision**: `DeliveryDispatcher` (`@Extension`) owns a `ThreadPoolExecutor` with the configured worker count
  (default 4), a `LinkedBlockingQueue` of capacity 10,000, named daemon threads, wrapped so tasks run as
  `ACL.SYSTEM2` for lookups. When `offer` fails: answer `503` with `Retry-After: 30` and record `failed`
  ("controller busy"). On startup (`@Initializer(after = InitMilestone.JOB_CONFIG_ADAPTED)`), every delivery
  still in `received` is marked `interrupted`.
- **Rationale**: FR-014, edge cases "Dispatcher queue full" and "Restart during processing", FR-045 worker count.
- **Alternatives considered**: `jenkins.util.Timer` shared pool (rejected: no back-pressure, shared with core
  periodic work); processing inline (rejected: SC-002).

## R10. Running builds as the hook owner (G3, FR-005)

- **Decision**: The dispatcher impersonates the owner (`User.getById(owner, false)` →
  `impersonate2()`; missing user → `failed` "hook owner `x` no longer exists") and checks
  `job.hasPermission2(ownerAuth, Item.BUILD)` for each target. Each scheduled queue item carries an invisible
  `WebhookAuthorizationAction(userId)`. A core `QueueItemAuthenticatorProvider` extension
  (`WebhookQueueItemAuthenticatorProvider`) contributes an authenticator that returns that user's authentication
  for items with this action, so the build runs as the owner regardless of the instance's
  `QueueItemAuthenticatorConfiguration`. Redeliveries use the redelivering user's ID instead.
- **Rationale**: "Credentials, SCM access and downstream build steps MUST behave as if the owner had pressed
  Build Now" requires the *build* to carry the owner's authentication, not only the scheduling check.
  `QueueItemAuthenticatorProvider` is the existing extension point for this (`Queue`/`Tasks.getAuthenticationOf2`).
- **Alternatives considered**: Only checking permission at schedule time (rejected: builds would run as SYSTEM
  by default, letting a hook reach credentials its owner cannot).
- **Note**: Queue items coalesce with identical pending items; the `WebhookCause` per delivery and distinct
  `ParametersAction` values keep separate deliveries separate as today. Each `CauseAction` is merged when the
  queue folds identical items; the callback tracker follows the resulting build through `Queue.Item.getFuture()`.

## R11. Ownership rules for UI/CLI edits and for configuration submissions (FR-007, FR-043, US6-5)

- **Decision (UI/CLI)**: `Hook.applyEdit(newValues, actingUser)` computes the changed fields. If any
  *ownership-relevant* field changes (preset, secret, events, refPattern, mappings, alsoStart, callbackUrl,
  allowedCallbackPrefixes), it requires Item/Build for the acting user on the hook's job and every job in the
  resulting also-start list (missing or unreadable job → refused naming the job), then sets owner = acting user and
  appends a history entry `edited by B: refPattern; ownership moved from A to B`. Enable/disable/rename change no
  owner.
- **Decision (XML submissions)**: Each hook carries a `seal`: HMAC-SHA256 (core `HMACConfidentialKey`
  `jenkins.webhooks.HookSeal`) over a canonical encoding of the hook ID, every ownership-relevant field, a SHA-256
  digest of the plaintext secret, and the owner (the job name is excluded so rename/move keep seals valid). Only Jenkins writes valid seals.
  When a job's configuration is loaded while `Items.currentlyUpdatingByXml()` is true (POST `config.xml`,
  `update-job`, `create-job`, `createItem` with XML, Job DSL, JCasC job definitions, reload), `WebhooksJobProperty`
  checks each hook:
  - seal valid → keep as is (unchanged round-trip, US9-4);
  - seal invalid/missing and the current authentication is `ACL.SYSTEM2` or holds Overall/Administer → keep the
    submitted owner and reseal;
  - otherwise → owner := submitter, reseal, history entry, and the FR-007 Item/Build checks apply. The also-start
    check happens while unmarshalling (`readResolve`) and throws, so the whole submission fails with a message
    naming the job (same behavior as any invalid `config.xml`, nothing is written to disk). The check of the
    hook's own job happens in `setOwner(job)`; if the submitter lacks Item/Build there, the hook is saved
    **disabled** with a history entry and a hook-page warning, because `AbstractItem.updateByXml` cannot be rolled
    back at that point. Delivery-time permission checks (FR-026/027) make this safe in any case.
  - New hook IDs that collide with another job's hook are replaced by new IDs and new secrets (copy semantics).
- **Rationale**: The submitted XML is attacker-controlled for Item/Configure users; only a server-side MAC proves
  that ownership-relevant fields and the owner were last written by Jenkins under the existing rules.
  `AbstractItem.updateByXml` and `ItemGroupMixIn.createProjectFromXML` both use `Items.runWhileUpdatingByXml`.
- **Alternatives considered**: Comparing with the previous in-memory property (rejected: not available for
  `create-job`/`createItem`; `updateByXml` unmarshals into the same object); ignoring owner in XML entirely
  (rejected: US9-4 requires admin round-trip of owners).

## R12. Job copy, rename, delete

- **Decision**: `ItemListener.onCopied(src, item)`: replace every hook with a new ID, new secret, owner = current
  user, `enabled = false`, new history `created (copied from <src>/<hook>)`, then save. The new secrets are not
  displayed (the user regenerates to see one). Rename/move need no data change (registry updated). Delete removes
  registry entries; files go with the job directory.
- **Rationale**: Edge cases "Job copied / renamed / deleted", FR-044.
- **Alternatives considered**: Show secrets of the copied hooks once (rejected: the copy is disabled and must be
  reviewed; **Regenerate secret** is the explicit path).

## R13. Filtering: events and refs

- **Decision**: Each `HookPreset` (enum with strategy methods) defines its event header, delivery-ID header,
  signature scheme, ref extraction paths, default mappings and known events:
  - GitHub: `push`, `pull_request`, `pull_request_review`, `release`, `create`, `delete`, `workflow_dispatch`,
    `issue_comment`, `ping`.
  - GitLab: `Push Hook`, `Tag Push Hook`, `Merge Request Hook`, `Release Hook`, `Pipeline Hook`, `Note Hook`.
  - Bitbucket Cloud: `repo:push`, `pullrequest:created`, `pullrequest:updated`, `pullrequest:fulfilled`,
    `pullrequest:rejected`, `pullrequest:comment_created`.
  - Generic: free text, comma or newline separated; empty event list for Generic means "all events".
  Ref glob: own small translator to regex — `**` matches any characters including `/`, `*` any except `/`, `?`
  one character except `/`, everything else literal. Empty pattern = match all. A missing ref with a non-empty
  pattern = `filtered` ("no ref in payload").
- **Rationale**: FR-019/FR-020; deterministic, OS-independent (unlike `PathMatcher`).
- **Alternatives considered**: Ant `SelectorUtils` (rejected: path-separator semantics and implicit
  normalization); regex patterns (rejected: spec says glob).

## R14. Payload path syntax and JSON parsing

- **Decision**: Parse JSON with `net.sf.json` (json-lib, already in core). Implement `PayloadPath`, a tiny
  parser/evaluator supporting `$`, `.name`, `[n]`, `['name']` (with `\'` escape). Scalars are rendered with
  `toString()`; objects/arrays as compact JSON; `null` as empty string. Missing → "not found". Values truncated at
  4096 UTF-8 bytes (on a code-point boundary) and flagged. Path syntax is validated on save (`FormValidation`).
- **Rationale**: FR-021, "No new runtime dependencies".
- **Alternatives considered**: Jayway JsonPath (rejected: new dependency); Jackson (not exposed to core for this).

## R15. Parameters and query string

- **Decision**: Mapped values form a `Map<String,String>`. For Generic hooks, each query parameter (decoded with
  UTF-8) overrides the mapped value of the same name; `callback_url` in the query string sets the delivery callback
  URL. For each target job, only parameters defined in its `ParametersDefinitionProperty` are kept; each is turned
  into a value with `ParameterDefinition.createValue(String)` when available (string-like definitions), otherwise
  skipped with a note; undefined parameters are dropped (FR-023). Defaults fill the rest (existing
  `ParameterizedJobMixIn.scheduleBuild2` behavior, by passing a complete `ParametersAction` built from defaults
  plus mapped values). Non-parameterized jobs get no parameters.
- **Rationale**: FR-017, FR-022, FR-023, US2-4/6, US7-1/3.
- **Note**: `ParameterDefinition.createValue(String)` is the existing path used by `buildWithParameters` and the
  CLI `build -p`, so behaviour matches existing parameterized builds.

## R16. Callbacks

- **Decision**: `CallbackTracker` (`@Extension`) records, per delivery with ≥ 1 started build, the pending set of
  queue item IDs / builds in `webhooks/<hookId>/callbacks/<seq>.xml`. It listens with `RunListener.onFinalized`
  and `QueueListener.onLeft` (cancelled items). When every target is final it computes the worst `Result`
  (cancelled-in-queue counts as `ABORTED`, `NOT_BUILT` ranked per `Result` ordinal) and submits a
  `CallbackSender` task. On startup it reconciles pending callbacks against build results (builds that finished
  while down → send now).
  `CallbackSender` uses `ProxyConfiguration.newHttpClientBuilder()` with `followRedirects(NEVER)`, a per-request
  timeout (default 10 s), and handles redirects manually (max 5), checking each target against the hook's allowed
  prefixes and the destination policy. Retries: up to 3 more attempts after 5xx/connection errors with delays of
  2 s, 8 s, 30 s scheduled on `jenkins.util.Timer`. Destination policy: scheme `http`/`https` only; resolve the
  host with `InetAddress.getAllByName` and refuse if any address is loopback, link-local (includes
  169.254.169.254), any-local, or in the metadata set (`fd00:ec2::254`, `100.100.100.200`,
  `metadata.google.internal`) unless the admin setting allows it. Response excerpt: first 4096 bytes, decoded as
  UTF-8 with replacement.
- **Allowed prefixes**: Prefix match is done on the normalized URI (`URI.normalize()`, lowercase scheme/host,
  default port removed); a prefix without path is treated as `scheme://host[:port]/` so `https://a.com` does not
  match `https://a.com.evil.net`.
- **Rationale**: FR-029–FR-033, US7-4…9.
- **Residual risk**: DNS rebinding between the check and the connection is possible when no proxy is used.
  Mitigation: allowed prefixes are configured by job owners; documented in help.
- **Alternatives considered**: Sending callbacks from the build (rejected: builds may be Pipelines in sandbox);
  `URLConnection` (rejected: `ProxyConfiguration` recommends `HttpClient`).

## R17. Web UI technology

- **Decision**: Jelly views using the existing `l:layout`, `l:app-bar`, `f:form`, `f:entry`, `f:repeatableProperty`
  style, Design Library components and `Messages.properties` localization; delivery detail expansion uses
  `<details>` elements with server-rendered escaped content (`<pre>` with Jelly default escaping), plus a small
  ES module under `src/main/js/pages/webhooks/` only for "copy to clipboard" (existing `l:copyButton` covers this,
  so no new JS is planned). Actions: `WebhooksAction` (`/job/x/webhooks/`) and `DeliveriesAction`
  (`/job/x/deliveries/`) contributed via `TransientActionFactory<Job>`; hidden (`getIconFileName()` / `getUrlName()`
  return `null`) when the feature is disabled or the user lacks Item/Read.
- **Rationale**: FR-001, FR-034–FR-036; core conventions (escape-by-default Jelly, CSP compatibility: no inline
  scripts).
- **Alternatives considered**: React/Handlebars page (rejected: core pages of this kind are Jelly).

## R18. Conversion banner for "Trigger builds remotely"

- **Decision**: Add an optional include in `core/src/main/resources/hudson/model/Job/index.jelly` (next to
  `jobpropertysummaries.jelly`) rendering `WebhooksAction/conversionBanner.jelly` when the job is a
  `ParameterizedJob` with a non-null `getAuthToken()` and the user holds Item/Configure and Item/Build.
  `POST /job/x/webhooks/convert` (`@RequirePOST`) creates the Generic hook and shows the one-time secret page with
  a reminder. Update `war/src/main/webapp/help/project-config/triggerRemotely.html` (English; other locales get a
  link sentence only where trivially translatable) and `BuildAuthorizationToken/config.jelly` help text to point
  to Webhooks (FR-048).
- **Rationale**: FR-047, FR-048; works for both freestyle and Pipeline jobs because both use `Job/index.jelly`.

## R19. Administration settings and feature switch

- **Decision**: `WebhookGlobalConfiguration extends GlobalConfiguration` (`@Symbol("webhooks")`, category
  `GlobalConfigurationCategory.Unclassified`), fields: `workerCount` (1–64, default 4), `historySize` (10–10,000,
  default 500), `rejectedHistorySize` (10–10,000, default 100), `callbackTimeoutSeconds` (1–120, default 10),
  `allowPrivateCallbackDestinations` (default false). JCasC picks it up through the `@Symbol`. Feature switch:
  `SystemProperties.getBoolean("jenkins.webhooks.enabled", true)` read once at startup into
  `WebhookFeature.isEnabled()`; when false the root action, actions, CLI commands (`CLICommand` that throws a
  "no such command"-like error / not registered via `ExtensionFilter`), API and global configuration section are
  hidden; data is kept.
- **Rationale**: FR-045, FR-046.

## R20. Metrics (FR-049)

- **Decision**: `WebhookMetrics` (`@Extension`) keeps in-memory counters and sliding one-minute windows:
  deliveries per minute by outcome, acknowledgement latency (p50/p99 over the last 1,024 samples), pending queue
  depth, delivery-to-build-start time (from `received` to `Run.getStartTimeInMillis()` via
  `RunListener.onStarted`), and callback success rate. Exposed as `@ExportedBean` at
  `/manage/webhooks/api/json` (Overall/Administer, `ManagementLink` without menu entry or under the existing
  "Status Information" category) and logged at `FINE`. A metrics plugin can read the same bean.
- **Rationale**: Core has no metrics library and the spec forbids new runtime dependencies.
- **Alternatives considered**: Micrometer/Dropwizard (rejected: new dependency); JMX MBean (possible later).

## R21. Webhook cause and source address

- **Decision**: `WebhookCause extends Cause` storing hook ID, hook name (at delivery time), delivery ID, source
  address and job full name; `getShortDescription()` = "Started by webhook {name} (delivery {id}) from {addr}";
  `description.jelly` links to `/job/<job>/deliveries/<hookId>/<seq>/`. Source address = `req.getRemoteAddr()`,
  which already reflects Jetty's forwarded-request customizer configuration.
- **Rationale**: FR-028, assumption "Source address".

## R22. CLI and REST

- **Decision**: CLI commands as `@Extension CLICommand` subclasses in `jenkins.webhooks.cli`:
  `list-webhooks`, `create-webhook`, `delete-webhook`, `redeliver-webhook`. REST via Stapler `@ExportedBean`:
  `/job/x/webhooks/api/json` (hooks without secrets), `/job/x/deliveries/api/json?depth=1` (deliveries with detail).
  Redeliver: `POST /job/x/deliveries/<hookId>/<seq>/redeliver` (`@RequirePOST`, crumb or API token as usual).
- **Rationale**: FR-041, FR-042, FR-038.

## R23. Testing approach

- **Decision**: JUnit 5 (`@WithJenkins`/`JenkinsRule`) integration tests in `test/src/test/java/jenkins/webhooks/`
  driving real HTTP requests via `JenkinsRule.createWebClient()` / `java.net.http.HttpClient` against
  `j.getURL()`; `MockAuthorizationStrategy` for permission matrices; `JenkinsSessionExtension` for restart
  scenarios (FR-039, SC-009); an embedded callback receiver using the JDK `com.sun.net.httpserver.HttpServer`
  with `allowPrivateCallbackDestinations=true` in tests. Pure unit tests (`PayloadPath`, `RefGlob`, signature
  verification, prefix matching, destination policy, seal) in `core/src/test/java/jenkins/webhooks/`.
  Frontend: no new JS, so no Vitest tests. Load check for SC-002 as a non-CI JMH-free smoke test (`@Disabled` by
  default, documented in quickstart).
- **Rationale**: Existing repository testing conventions.

## Implementation decisions (recorded during `/speckit-implement`)

Nobody was available to confirm these; each is the most conservative reading of the spec and contracts.

- **XML submission rules run in `WebhooksJobProperty.setOwner`, not in `Hook.readResolve`** (T067). XStream's robust
  collection converter swallows exceptions thrown from `readResolve` and silently drops the element, so a refused
  hook would vanish instead of failing the submission. The checks therefore run when the unmarshalled property is
  attached to its job while `Items.currentlyUpdatingByXml()`. On refusal every hook without a valid seal is made
  inert in memory (disabled, owner := submitter) and a `hudson.model.Failure` is thrown, which aborts
  `updateByXml` before anything is written to disk.
- **A delivery refused with "controller busy" is not indexed for duplicate detection**, so the provider's automatic
  retry with the same delivery ID is processed normally instead of being reported as a duplicate.
- **An empty request body is treated as `{}`** (no payload values; filters needing a ref see "no ref in payload").
- **History entries carry an optional `note`**, used for "created (copied from `<job>`)".
- **Field help for the hook forms** is served by `WebhooksAction.doHelp` (`help/<field>`) from
  `HookPage/help-<field>.html`, because hooks are not `Describable` and cannot use descriptor help URLs.
- **Callback HTTP requests run on a dedicated cached thread pool**; retry delays are scheduled on `jenkins.util.Timer`
  so no thread sleeps between attempts. A redirect to a disallowed URL ends with state `FAILED` and the error
  "redirect to disallowed URL"; `REFUSED` is reserved for destinations refused before any request is sent.
- **Pending-callback reconciliation** is scheduled from an initializer after `JOB_CONFIG_ADAPTED` (an initializer
  after `COMPLETED` blocks Jenkins startup), and runs asynchronously on `jenkins.util.Timer`.
- **`deliveries/api/json`**: deliveries are not exported inline, so `depth=0` returns summary rows and `depth=1`
  the full detail, as in contracts/rest-api.md.
- **Translations**: the new sentence in the "Trigger builds remotely" help is translated for German and French only;
  other locales fall back to English, as usual for new strings.
- **Owner lookup** requires the owner's user record to exist (`User.getById(id, false)`); users who log in or use an
  API token always have one.
