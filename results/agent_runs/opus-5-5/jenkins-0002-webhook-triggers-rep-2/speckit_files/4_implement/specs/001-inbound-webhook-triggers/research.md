# Phase 0 Research: Inbound Webhook Triggers

**Feature**: `001-inbound-webhook-triggers` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions. Every unknown in the Technical Context was resolved by reading the Jenkins core code in this checkout. Each decision is recorded below as Decision / Rationale / Alternatives considered. Code references are relative to the repository root.

---

## R1. Where the feature lives (core vs. plugin)

- **Decision**: Implement in Jenkins core (`core/` module) under a new package `jenkins.webhooks`, with tests in `test/` (JenkinsRule) and `core/src/test` (pure unit tests). No new Maven module.
- **Rationale**: The spec makes this a first-class feature of every job. It has to replace the deprecated core `BuildAuthorizationToken` and show a banner on core's job page. The feature also ships enabled by default and is controlled by a core system property (FR-046). Recent core features follow the same pattern, for example `jenkins.job.OverviewTab`, `jenkins.security.csp`, and `jenkins.management`.
- **Alternatives considered**: A bundled/detached plugin would have to be installed separately and could not touch `ParameterizedJobMixIn` help text or `AbstractItem.updateByXml`, so it was rejected. A new Maven module adds build complexity without any isolation benefit, because everything depends on `core` APIs.

## R2. Language, runtime and test stack

- **Decision**: Java 21 (the Jenkinsfile CI axes are `jdks: [21, 25]`). Server-side views use Jelly with the existing `l:`/`f:`/`t:` tag libraries, and localized strings use `Messages.properties` and `*.properties`. Any client-side behaviour goes in `src/main/js` (webpack, `yarn`), plus SCSS under `src/main/scss`. Tests use JUnit 5 (`junit-jupiter`) and Mockito in `core`, and `@WithJenkins`/`JenkinsRule` in `test/`.
- **Rationale**: These are the repository's existing languages and frameworks. The spec forbids new third-party dependencies.
- **Alternatives considered**: None. No other stack fits the repository.

## R3. Storing hooks in the job configuration (FR-044, FR-012)

- **Decision**: Store hooks in a new `WebhooksJobProperty extends JobProperty<Job<?, ?>>` that holds a `List<Webhook>`. XStream persists it in the job's `config.xml`.
  - The property has **no** `config.jelly`, and a `DescriptorVisibilityFilter` hides its descriptor from the job configure page (`Functions.getJobPropertyDescriptors(Job)` applies these filters).
  - `reconfigure(StaplerRequest2, JSONObject)` returns `this`, so `DescribableList.rebuild` (`core/src/main/java/hudson/util/DescribableList.java:171`) keeps the property when the regular **Configure** form is submitted. `rebuild` iterates the *unfiltered* `JobPropertyDescriptor.getPropertyDescriptors` list and calls `reconfigure(req, null)` on existing reconfigurable entries.
  - Small core change: in `Job.doConfigSubmit` (`core/src/main/java/hudson/model/Job.java:1421-1426`), the `jsonProperties == null` branch currently calls `t.clear()`, which would silently drop hooks. It will instead call `t.rebuild(req, new JSONObject(), …)`, so that hidden reconfigurable properties are kept.
  - The secret is a `hudson.util.Secret`. It is encrypted at rest, and `ExtendedReadSecretRedaction` masks it in `config.xml` for users without Item/Configure (FR-005).
- **Rationale**: This gives round-tripping through `config.xml` export/import, `update-job`, `create-job`, Job DSL and JCasC for free (FR-044). It applies to every `Job` type, including Pipeline from `workflow-job`, without changing those plugins. It also travels with renames and moves.
- **Alternatives considered**:
  - A separate `webhooks.xml` per job does not round-trip through `config.xml`, which FR-044 requires.
  - A `Trigger<?>` subclass only works on `ParameterizedJob`s that expose `getTriggers()`, it appears in the configure form, and its `start()` life cycle is not needed.
  - Fields on `AbstractProject` would exclude Pipeline.

## R4. Trust boundary for XML submissions and job copies (FR-010, FR-011, FR-012)

- **Decision**: A `WebhookRegistry` singleton (an `@Extension`) keeps an in-memory map `hookId → TrustedHookState {jobFullName, owner, guardedFieldsFingerprint}`. It is filled at startup by an `@Initializer(after = InitMilestone.JOBS_LOADED)` and kept current by an `ItemListener` (`onCreated`, `onUpdated`, `onDeleted`, `onLocationChanged`, `onCopied`) and by the hook UI and CLI code paths.
  - When the property's `setOwner(Job)` is called while `Items.currentlyUpdatingByXml()` is true, the property reconciles each submitted hook against the trusted state. This covers `updateByXml`, `createProjectFromXML`, job copy (`ItemGroupMixIn.copy` → `Items.callWhileUpdatingByXml`) and `AbstractItem.load()`/reload.
    1. **Hook ID already registered to a different, existing job** (a copy, or a pasted ID): give the hook a fresh ID and a fresh secret, make the submitter the owner, disable the hook, and add a history entry. This makes FR-012's copy rule always hold, and two jobs can never answer the same hook URL.
    2. **New hook, or a submitted `owner` different from the trusted owner**: keep the submitted owner only if the submitter *is* that user or has Overall/Administer. Otherwise the submitter becomes the owner.
    3. **Guarded fields changed by a non-owner** (events, ref pattern, mappings, allowed URL params, additional jobs, callback URL, callback prefixes, enabled): the submitter becomes the owner (FR-010), with a history entry naming the changed fields.
    4. **FR-011 validation** of the resulting owner against the hook's job and every additional job. On failure, throw `WebhookConfigurationException` (an `IOException`).
  - Small core change: `AbstractItem.updateByXml` (`core/src/main/java/hudson/model/AbstractItem.java:951-977`) unmarshals *into* the live object before `onLoad`. If `onLoad` throws, the in-memory job would keep the rejected state. The method gets a rollback: on `IOException` from the `onLoad` step, re-unmarshal the on-disk `config.xml` into `this`, re-run `onLoad`, then rethrow. That is a generic hardening, and the REST/CLI caller gets a 400 or CLI error that names the offending entry. `createProjectFromXML` already deletes the half-created item on failure (to be verified during implementation, with a test).
  - `ItemListener.onCopied` additionally makes sure every hook on the copy has been regenerated and disabled, in case the copy's load ran before the registry knew the source.
- **Rationale**: XStream offers no pre-validation hook. Reconciling during `onLoad` is the only place where both the submitted state and the submitting user (`Jenkins.getAuthentication2()`) are available. The registry's trusted state is needed because `currentlyUpdatingByXml` has already overwritten the previous field values. A startup load does not run inside `whileUpdatingByXml`, so disk contents are trusted at boot. That matches the general Jenkins model, where `$JENKINS_HOME` is trusted.
- **Alternatives considered**:
  - Trusting the `owner` in the XML breaks G3 (spec decision 10).
  - Refusing every XML that contains hooks for non-admins would break job-generation tools (US10).
  - Comparing against the on-disk `config.xml` inside `setOwner` does not work for reload, because disk already holds the new content.

## R5. Running builds as the hook owner / redelivering user (FR-009, FR-013)

- **Decision**: Add a `WebhookQueueItemAuthenticator` (a `QueueItemAuthenticator`), contributed by a `WebhookQueueItemAuthenticatorProvider` (a `QueueItemAuthenticatorProvider`, `@Extension(ordinal = 100)`). For any `Queue.Item` carrying a `WebhookTriggerAction`, it returns `User.getById(runAs, false).impersonate2()`. If the user cannot be resolved, it returns `Jenkins.ANONYMOUS2` (never `ACL.SYSTEM2`), so that a vanished identity never escalates. `Queue.Item.authenticate2()` (`core/src/main/java/hudson/model/Queue.java:2519`) asks the providers in ordinal order, and `Executor` runs the build under that authentication. That covers Freestyle and Pipeline.
  - Before scheduling, for each target job: `User.getById(id, false)` must exist, and `impersonate2()` must succeed (this rejects disabled users or users unknown to the security realm). Under `ACL.as2(auth)`, `Jenkins.get().getItemByFullName(name, Job.class)` must be non-null (visibility) and `job.hasPermission2(auth, Item.BUILD)` must hold, and `job` must be a buildable `ParameterizedJob`. Otherwise the job is skipped with a reason.
- **Rationale**: This is the only core mechanism that makes a build *run as* a given user without the Authorize Project plugin. Giving it a high ordinal means our identity takes precedence over a global authorize-project strategy for webhook builds only, which G3 needs ("never borrow another identity"). Falling back to anonymous when the user cannot be resolved fails closed.
- **Alternatives considered**:
  - Only checking permissions at schedule time and letting the build run as SYSTEM (the core default) gives the build itself more authority than the owner has, for example for downstream triggers and credentials, which breaks G3.
  - Requiring the Authorize Project plugin is an external dependency.

## R6. Endpoint, authentication and CSRF (FR-015 … FR-020)

- **Decision**:
  - `WebhookEndpoint implements UnprotectedRootAction` with `getUrlName() = "webhook"`. `getDynamic(hookId)` resolves through `WebhookRegistry` and returns a `HookReceiver` whose `doIndex` handles `POST`.
  - `WebhookCrumbExclusion extends CrumbExclusion` exempts paths starting with `/webhook/`. This follows the pattern of `ApiCrumbExclusion` and `CliCrumbExclusion`.
  - Unknown ID, or feature disabled → 404, before the body is read. A non-POST to a known hook → 405, not recorded.
  - The body is read through a bounded stream. If `Content-Length` > 5 MB → 413 immediately; while streaming, abort at 5 MB + 1 byte → 413.
  - Signatures are checked with `javax.crypto.Mac` (`HmacSHA256`) over the raw bytes and compared with `MessageDigest.isEqual` on the hex-decoded value. GitLab tokens are compared with `MessageDigest.isEqual` over UTF-8 bytes of equal-length SHA-256 digests, so that length differences do not leak timing.
  - Source address: `req.getRemoteAddr()`. `X-Forwarded-For` is trusted only if the servlet container is configured for it, as elsewhere in Jenkins.
- **Rationale**: These are the existing core extension points for unauthenticated endpoints. Comparing digests keeps comparisons constant-time even when lengths differ (FR-016).
- **Alternatives considered**: An `HttpServletFilter` duplicates Stapler routing. Comparing with `String.equals` is not constant-time.
- **Note (T006, checked 2026-12-13)**: No known plugin binds the root URL `/webhook/`. The webhook receivers of the widely used plugins have their own root URL names: GitHub (`/github-webhook/`), Generic Webhook Trigger (`/generic-webhook-trigger/`), GitLab (`/project/…`), Bitbucket (`/bitbucket-hook/`), Bitbucket Branch Source (`/bitbucket-scmsource-hook/`), Gitea (`/gitea-webhook/`), Gogs (`/gogs-webhook/`) and Multibranch Scan Webhook Trigger (`/multibranch-webhook-trigger/`). This check was made from these plugins' documented endpoints. A full source search of every update-center plugin could not be run from the implementation environment. If a plugin that binds `/webhook` appears, Stapler resolves root actions in extension order. The fix is to rename `WebhookEndpoint.URL_NAME`, which is the only place the segment is defined (the crumb exclusion and the hook URLs are derived from it).

## R7. Acknowledge-then-process pipeline and backlog (FR-018, edge cases, SC-002)

- **Decision**: The request thread does the following, in order:
  1. resolve the hook;
  2. read the body with the size bound;
  3. verify the signature (403 + rejected record on failure);
  4. if disabled → record `disabled`, 202;
  5. derive the delivery ID (R9);
  6. **claim** the ID atomically in the hook's `DeliveryLog`: `duplicate` → record, 202;
  7. persist a `received` record (metadata XML plus a body file);
  8. offer the delivery to `WebhookDispatcher`. This is a `ThreadPoolExecutor` with the configured worker count (default 4), an `ArrayBlockingQueue` of capacity 10,000, `NamingThreadFactory`/`DaemonThreadFactory`, and wrapped in `ErrorLoggingExecutorService`. If the queue is full, roll back the claim, delete the record, and answer **503**.
  9. answer 202 `{"delivery": id}`.

  Filtering, mapping and scheduling run on dispatcher workers. Workers run as `ACL.SYSTEM2` only to look up items, and every permission decision uses the explicit identity (R5).
- **Rationale**: Only cheap, bounded work happens before the acknowledgement: one HMAC, one small XML write and one body write. That meets the 200 ms p99 at 50 req/s target independently of the queue. Rolling back on 503 keeps the provider's retry from being treated as a duplicate.
- **Alternatives considered**:
  - `jenkins.util.Timer` is shared and unbounded, so we could not give a 503 signal.
  - Processing synchronously would make providers time out under a slow queue.

## R8. Delivery persistence, atomic duplicate detection, restart (FR-026, FR-034…FR-039, FR-033)

- **Decision**:
  - Per hook, the directory `<job rootDir>/webhooks/<hookId>/` contains:
    - `deliveries/<seq>.xml`: a `DeliveryRecord` written with `XmlFile`/`AtomicFileWriter`;
    - `deliveries/<seq>.body`: the raw body bytes, written once;
    - `rejected.xml`: a ring buffer of at most 100 `RejectedRequestRecord`s per hook, saved at most once per second (debounced);
    - `history.xml` is **not** used, because hook change history lives in `config.xml` with the hook (FR-008).

    `seq` is a per-hook monotonically increasing long. Because the files sit under the job's root directory, they move with renames and moves and are deleted with the job (FR-039). Deleting a hook deletes its directory.
  - A `DeliveryLog` per hook is loaded lazily on first use (a delivery or a page view) by scanning `deliveries/*.xml` headers into an in-memory index: `LinkedHashMap<String deliveryId, Long seq>` plus outcome. Loading at boot would cost O(jobs × 500) files.
  - `claim(deliveryId)` runs under the log's lock. It checks the index, which includes in-flight deliveries because the `received` record is indexed before dispatch, and inserts atomically. There is no race window (FR-026, SC-004). Rejected records never enter the index.
  - When a log is loaded, any `received` record whose seq is not in the current JVM's in-flight set is rewritten as `interrupted` (FR-038). Because the JVM's in-flight set is empty after a restart, this is exactly "left in `received` at startup".
  - Pruning: after each append, the oldest records beyond `historySize` are deleted (with their bodies). Pruning only touches terminal outcomes, and also runs when an administrator reduces the size.
  - A global journal `$JENKINS_HOME/webhooks/pending.xml` lists `(jobFullName, hookId, seq)` for deliveries with builds still outstanding or a callback not yet finished. In an `@Initializer(after = InitMilestone.JOB_CONFIG_ADAPTED)` (after jobs load), `PendingDeliveryRecovery` reloads it and resolves each entry. For a build that has finished → record its result. For a queue item that is gone with no run → `NOT_BUILT`. For a callback in progress → resume its retries (FR-033, SC-010). `onLocationChanged` rewrites job names in the journal.
- **Rationale**:
  - XML through `XmlFile` is how core persists everything. Using one file per delivery avoids rewriting a 500-entry file at 50 req/s, and keeping bodies separate avoids XML-escaping 5 MB.
  - Lazy loading keeps startup cost proportional to active hooks.
  - The journal avoids scanning every job's deliveries at boot.
- **Alternatives considered**:
  - One XML file per hook means O(n) rewrites under load.
  - An embedded database is a new dependency.
  - Storing under `$JENKINS_HOME/webhooks/<hookId>` would not move or delete with the job automatically.

## R9. Delivery ID validation (FR-020, edge case)

- **Decision**: Accept the provider header if it matches `^[A-Za-z0-9._-]{1,128}$`. Otherwise generate `UUID.randomUUID()` and keep the provider's value (truncated to 256 chars, rendered escaped) as `providerDeliveryId`. Redeliveries use `<original>-r<n>`, where `n` is 1 + the number of existing redeliveries of that original in the log. This is internal, so the length limit does not apply.
- **Rationale**: The IDs are safe to use in URLs and file names, and their format follows the spec.
- **Alternatives considered**: Hashing provider IDs makes them unreadable in the UI.

## R10. Payload parsing, paths, globs (FR-021 … FR-025)

- **Decision**:
  - **JSON**: use `net.sf.json` (json-lib, already used throughout core and Stapler). Before parsing, a linear pre-scan rejects nesting deeper than 256 (outcome `error`, "body nested too deeply") to avoid recursion overflow. GitHub form-encoded bodies (`application/x-www-form-urlencoded`) are decoded and the `payload` field is parsed. A parse failure after a valid signature gives outcome `error` with a parse-error reason (edge case).
  - **Path evaluator**: a hand-written `JsonPath` (about 150 LoC) supporting `$`, `.name`, `[n]` and `['name']` (with `\'` escapes). Strings are returned as is, numbers and booleans via `toString()`, objects and arrays as compact JSON, and `null`/absent as "no value". It is truncated to 4096 **bytes** (UTF-8 safe) with a `truncated` flag (FR-023).
  - **Ref glob**: `org.apache.tools.ant.types.selectors.SelectorUtils.matchPath(pattern, ref, true)`. Ant is already a core dependency (used by `FilePath`/`DirectoryScanner`). Here `*` stays within one `/` segment, `**` spans segments, and `?` matches one character.
- **Rationale**: No new dependencies (an explicit assumption in the spec). The path grammar in the spec is tiny, so a full JSONPath library is unnecessary.
- **Alternatives considered**:
  - Jackson is not on core's API classpath (it is excluded in `core/pom.xml`).
  - A Jayway JsonPath library is a new dependency.
  - `java.nio` `PathMatcher` is platform-dependent on Windows.

## R11. Building parameters and scheduling (FR-025, FR-027, edge cases)

- **Decision**: For each target `ParameterizedJob`, start from its `ParametersDefinitionProperty`:
  - for every definition, use the override value (query param > body mapping) if present and the definition is a `SimpleParameterDefinition` (`createValue(String)`); otherwise use `getDefaultParameterValue()`;
  - when `createValue` throws `IllegalArgumentException` (for example a choice not in the list), fall back to the default and record why;
  - names that the job does not define are dropped and recorded;
  - `callback_url` is reserved and never passed.

  Schedule with `Queue.getInstance().schedule2(job, job.getQuietPeriod(), List.of(new CauseAction(cause), new ParametersAction(values), new WebhookTriggerAction(...)))`.
  - `ScheduleResult.isRefused()` → skipped with reason.
  - `getItem()` covers both a created item and an existing one merged by the queue. `WebhookTriggerAction implements FoldableAction`, so a merge adds this delivery to the existing item's action, and the delivery links to that build (edge case).
- **Rationale**: This mirrors `ParameterizedJobMixIn.scheduleBuild2`/`getDefaultParametersValues`, so the builds behave like **Build with Parameters**.
- **Alternatives considered**: `ParameterizedJobMixIn.scheduleBuild2` returns a `QueueTaskFuture` but hides `ScheduleResult` and merge information.

## R12. Completion tracking and callback (FR-029 … FR-033)

- **Decision**:
  - `WebhookRunListener extends RunListener<Run<?, ?>>`: `onStarted` links queue ID → build number, and `onFinalized` records the result.
  - `WebhookQueueListener extends QueueListener`: `onLeft(LeftItem)` with `isCancelled()` → `NOT_BUILT`.
  - Both find deliveries through the `WebhookTriggerAction` on the item or run. That action is persisted in `build.xml`, so the link survives restarts.
  - When every build of a delivery is terminal, `CallbackSender` runs. Its overall result is `Result.combine` over the builds, which uses Jenkins' ordinal order and so yields the worst result.
  - **Destination** (FR-030): the delivery-supplied URL is used if its scheme is `http`/`https` and it starts with an allowed prefix; otherwise the hook's configured URL; otherwise none (the outcome is recorded as "no callback destination").
  - **HTTP**: `ProxyConfiguration.newHttpClientBuilder().followRedirects(HttpClient.Redirect.NEVER).connectTimeout(timeout)`. On `HttpRequest`, use `.timeout(timeout)`, `Content-Type: application/json`, and `User-Agent: Jenkins-Webhooks/<version>`.
  - **Redirects** (FR-031): 301/302/303/307/308 are followed manually, at most 5 hops, and only if the `Location` (resolved against the current URL) is the configured callback URL or starts with an allowed prefix. Otherwise stop and record "redirect to non-allowed destination". 303 switches to GET without a body; 301/302 keep POST, matching what users expect from webhooks.
  - **Retries**: on 5xx or `IOException`, retry after 1 s, 5 s and 25 s, scheduled on `jenkins.util.Timer.get()` so no thread is blocked.
  - **Stored outcome**: destination, status or error, latency, and the response body capped at 4 KB (read through a bounded `BodySubscriber`). The callback state (`PENDING`/`IN_PROGRESS`/`DONE`) is persisted in the record and in the journal (FR-033).
- **Rationale**: `ProxyConfiguration` honours Jenkins' proxy settings. Following redirects manually is the only way to enforce the allowlist per hop.
- **Alternatives considered**: `HttpURLConnection` with `ProxyConfiguration.open` is deprecated in core.

## R13. Redaction (FR-036, FR-037, SC-007)

- **Decision**: Before persisting, `DeliveryRedactor` replaces with the marker `[redacted]`:
  - the values of the headers `X-Gitlab-Token`, `X-Hub-Signature`, `X-Hub-Signature-256`, `X-Jenkins-Signature`, `Authorization`, `Proxy-Authorization` and `Cookie` (case-insensitive);
  - the `token` query parameter;
  - any header or query value equal to the plain secret (constant-time compare).

  The body is not redacted (spec assumption: payloads are visible to Item/Read). Rejected records never store header values or the body.
- **Rationale**: The values are redacted before they reach disk, so no view can leak them.
- **Alternatives considered**: Redacting at render time would leave secrets on disk and in backups.

## R14. UI structure (FR-001, FR-006, FR-034, FR-035, FR-047)

- **Decision**:
  - `WebhooksTabFactory extends TransientActionFactory<Job>` (following `jenkins.job.OverviewTabFactory`) contributes `WebhooksTab extends jenkins.model.Tab` (url `webhooks`, icon `symbol-webhook` added to the symbol set, or `symbol-link` if a new symbol is out of scope). It is contributed only for `ParameterizedJob`s when the feature is enabled and the user has Item/Read. Inside the tab are the sub-pages **Hooks** (list, add) and **Deliveries** (per-hook tables).
  - Hook pages are `WebhooksTab/<hookId>/` with `configure`, `regenerateSecret`, `takeOwnership`, `delete`, and `enable`/`disable` as `@POST` + `@RequirePOST` methods that check Item/Configure. Delivery detail is at `…/deliveries/<deliveryId>/` with `redeliver` (`@POST`, Item/Build).
  - One-time secret display: after create, regenerate or convert, the plain secret is put in the HTTP session under a single-use key and the browser is redirected to `…/<hookId>/secret`. That page reads and removes it, shows it with `<l:copyButton>`, and sends `Cache-Control: no-store`. It is never put in a URL.
  - The Generic hook page renders a `curl` + `openssl dgst -sha256 -hmac` example (FR-006).
  - **Convert to webhook** banner: a Jelly fragment included in the job main page through a `TransientActionFactory`-contributed action with `jobMain.jelly`, shown when `getAuthToken() != null` and the user has Item/Configure. `BuildAuthorizationToken/config.jelly` help files point to Webhooks (FR-048).
  - Build cause rendering: `WebhookCause/description.jelly`.
- **Rationale**: Reuses the job-tab mechanism that already exists in this checkout (`Job.getJobTabs()`), along with core's design-library components and Stapler's POST/permission annotations.
- **Alternatives considered**: A sidebar-only action is less discoverable, and the spec calls it a tab.

## R15. Instance settings, feature flag, metrics (FR-045, FR-046, FR-049)

- **Decision**:
  - **Settings**: `WebhookGlobalConfiguration extends GlobalConfiguration` (`@Symbol("webhooks")`, so JCasC works) with `workers` (1–64, default 4), `historySize` (10–10,000, default 500) and `callbackTimeoutSeconds` (1–120, default 10). It requires Overall/Administer (the default `GlobalConfiguration` permission). Changing the worker count resizes the pool (`setCorePoolSize`/`setMaximumPoolSize`). Reducing the history size triggers pruning on each log's next access.
  - **Feature flag**: `static final boolean ENABLED = SystemProperties.getBoolean("jenkins.webhooks.enabled", true)`. When false, a `WebhooksExtensionFilter extends ExtensionFilter` drops every `jenkins.webhooks.*` extension (endpoint, tab factory, CLI commands, listeners, dispatcher, crumb exclusion, global configuration, authenticator provider) **except** `WebhooksJobProperty.DescriptorImpl`. That descriptor must stay so jobs that contain the property still load and `Job.getProperties()` works; configured hooks therefore persist and come back when the flag is turned on again.
  - **Metrics**: core has no metrics library, and the Metrics plugin is external. `WebhookMetrics` keeps in-memory counters: deliveries per outcome in one-minute buckets for the last 60 minutes, acknowledgement-latency and delivery-to-build-start reservoirs (last 1,024 samples, p50/p95/p99), backlog depth (`queue.size()`), and callback success/failure counts. They are exposed as an `@ExportedBean` at `/manage/webhooks/api/json` (Overall/SystemRead) and on a "Webhooks" `ManagementLink` page. A plugin can bridge them to Dropwizard or Prometheus without core changes.
- **Rationale**: This meets FR-049 without new dependencies, and follows how core exposes statistics (`LoadStatistics`, `/computer/api`).
- **Alternatives considered**:
  - Adding Dropwizard metrics to core is a new dependency.
  - JMX MBeans are less accessible to the target operators.

## R16. CLI (FR-042)

- **Decision**: Four `CLICommand` extensions in `jenkins.webhooks.cli`:
  - `list-webhooks <job>` (Item/Read; table of id, name, preset, enabled, owner, URL);
  - `create-webhook <job> --preset github|gitlab|bitbucket-cloud|generic --name N [--event E]… [--ref-pattern P] [--disabled]` (Item/Configure; prints the hook ID, URL and secret once on stdout);
  - `delete-webhook <job> <hook-id>` (Item/Configure);
  - `redeliver-webhook <job> <delivery-id> [--hook <hook-id>]` (Item/Build; `--hook` is required only when the delivery ID exists in more than one hook of the job).

  They use args4j `@Argument`/`@Option` like `hudson.cli.BuildCommand`, and return non-zero exit codes for permission (6) and argument (3) errors according to the `CLICommand` conventions.
- **Rationale**: This follows the existing CLI conventions and the spec's command names. `--hook` resolves an ambiguity the spec leaves open: delivery IDs are only unique per hook.
- **Alternatives considered**: Requiring `<hook-id>` always would deviate from the spec's signature.

## R17. Remaining spec ambiguities decided here

| Topic | Decision | Rationale |
|---|---|---|
| Job types offering Webhooks (FR-001 "every job type") | Every `Job` that implements `ParameterizedJobMixIn.ParameterizedJob` (Freestyle, Pipeline, Matrix, Maven, …). Jobs without a queue-schedulable `ParameterizedJob` cannot be started by a build trigger at all. | You can only build what **Build Now** can build (G3). |
| Jobs inside Multibranch / Organization Folders | The tab is shown, but changes are subject to Item/Configure as usual. The branch source may rewrite `config.xml` properties, which is documented as out of scope (spec non-goal). | Non-goal; no core knowledge of computed folders. |
| GET/HEAD on a valid hook URL | `405 Method Not Allowed`, not recorded. | Recording would let anyone write to the history (spec decision 8 rationale). |
| Rejected allowance size | 100 per hook (ring buffer); time window displayed. | Bounded; separate from the 500 authenticated entries (FR-037). |
| Additional-jobs visibility for readers (FR-028) | Entries the viewer cannot see render as "a job you cannot access" (the count is kept). The API omits the name and sets `"hidden": true`. | Learning the count is harmless; the name is protected. |
| Event list per preset | GitHub: `push`, `pull_request`, `release`, `workflow_dispatch`, `create`, `delete`, `tag` (via `create`), `ping`. GitLab: `Push Hook`, `Tag Push Hook`, `Merge Request Hook`, `Release Hook`, `Pipeline Hook`. Bitbucket Cloud: `repo:push`, `pullrequest:created`, `pullrequest:updated`, `pullrequest:fulfilled`. Generic: free text. | Mirrors the providers' documentation; extended only through code. |
| Default mappings | GitHub: `BRANCH←$.ref`, `GIT_SHA←$.after`, `SENDER←$.sender.login`. GitLab: `BRANCH←$.ref`, `GIT_SHA←$.checkout_sha`, `SENDER←$.user_username`. Bitbucket: `BRANCH←$.push.changes[0].new.name`, `GIT_SHA←$.push.changes[0].new.target.hash`, `SENDER←$.actor.nickname`. Generic: `BRANCH←$.ref`, `GIT_SHA←$.sha`, `SENDER←$.sender`, `callback_url←$.callback_url`. | Spec example uses `$.head_commit.id`, but `$.after` is present on every GitHub push, including deletes. Users can edit the mappings. |
| Hook ID format | 32 lowercase hex chars from `SecureRandom` (128 bits). | Unguessable (spec assumption about 404 vs 403). |
| Secret format | 32 bytes from `SecureRandom`, Base64URL without padding (43 chars). | Strong; safe in provider UIs. |
| Quiet period | The job's quiet period applies, as with other triggers. | Consistent with SCM triggers; allows queue merging. |

All Technical Context unknowns are resolved. No `NEEDS CLARIFICATION` remains.
