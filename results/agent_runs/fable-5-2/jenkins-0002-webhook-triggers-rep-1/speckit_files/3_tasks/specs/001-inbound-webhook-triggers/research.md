# Phase 0 Research: Inbound Webhook Triggers

**Feature**: `001-inbound-webhook-triggers` | **Date**: 2026-12-24

Nobody was available to answer questions, so every open point below was decided here. Items
marked **Confirm** are decisions a maintainer should look at before or during implementation;
none of them blocks task generation.

Findings about the code base were taken from this checkout (Jenkins core, `2.x` weekly line,
Java 21/25, Maven multi-module: `core`, `cli`, `war`, `test`, frontend sources in `src/main/js`
and `src/main/scss`).

---

## R1. Where the feature lives

- **Decision**: Implement in Jenkins core, in a new package `jenkins.webhook` (`core/src/main/java`),
  with Jelly views and `Messages.properties` under `core/src/main/resources/jenkins/webhook/`,
  unit tests in `core/src/test/java/jenkins/webhook/` and `JenkinsRule` integration tests in
  `test/src/test/java/jenkins/webhook/`.
- **Rationale**: The request is to build it in this repository with its conventions. New core code
  goes into `jenkins.*` packages (not `hudson.*`); controller-dependent tests live in the `test`
  module. The feature replaces a core capability ("Trigger builds remotely",
  `hudson.model.BuildAuthorizationToken`) and has to apply to every `Job` type.
- **Alternatives considered**: A plugin (outside this repository; contradicts the request).
  Spreading classes over existing packages such as `hudson.triggers` (harder to restrict with
  `@Restricted(NoExternalUse.class)` and to review as one unit).

## R2. Dependencies

- **Decision**: No new runtime dependency. Use what core already ships: Stapler (routing, Jelly,
  `@ExportedBean`), XStream via `XmlFile` (persistence), `hudson.util.Secret`, `javax.crypto.Mac`
  (`HmacSHA256`), `java.security.MessageDigest.isEqual`, json-lib (`net.sf.json`),
  `java.net.http.HttpClient` through `ProxyConfiguration.newHttpClientBuilder()`,
  `jenkins.util.Timer`, args4j (CLI).
- **Rationale**: Spec assumption "No new runtime dependencies are added to core".
- **Alternatives considered**: Jackson or a JSONPath library (new dependencies; the path syntax
  in FR-028 is four productions and is cheaper to implement than to import).

## R3. Hook storage, and who is trusted to say who the owner is

This is the central design decision, because FR-008 puts hooks into the job's `config.xml`, and
`config.xml` can be written by anyone with Item/Configure (`POST job/x/config.xml`,
`update-job`, `create-job`, `createItem`, copy).

- **Decision**: Two records per hook, with a fixed order of authority.
  1. **Sealed record** (authoritative): `$JENKINS_HOME/webhooks/<hookId>/hook.xml`, written only
     by `jenkins.webhook.WebhookManager`. It holds the complete hook configuration, the job it is
     bound to (full name), the owner, the time of the last secret regeneration and the audit
     history. Receiving, processing, redelivery, callbacks and every permission decision read
     **only** this record.
  2. **Portable copy**: a `WebhookJobProperty` (a `JobProperty<Job<?, ?>>`) in the job's
     `config.xml`, holding the same hook configuration (secret as `hudson.util.Secret`), so that
     export and import carry hooks (FR-008). It never carries the audit history.
  - UI, CLI and REST changes go through `WebhookManager`, which validates, writes the sealed
    record, then updates the property and saves the job.
  - Changes arriving as XML (`updateByXml`, `createProjectFromXML`, copy — all of which load
    under `Items.currentlyUpdatingByXml()`) are **reconciled** in
    `WebhookJobProperty.setOwner(job)`: each incoming hook is compared with its sealed record and
    the differences are validated as an edit made by the current user (`Jenkins.getAuthentication2()`).
    Violations restore the property from the sealed records and abort the operation with a
    `hudson.model.Failure`. Accepted differences are *staged* and committed to the sealed records
    by an `ItemListener` (`onUpdated`, `onCreated`, `onCopied`), which only fires when the
    surrounding operation succeeded. Staged hooks are inert until committed.
  - Anything that changes the property without going through either path (a plugin calling
    `removeProperty`, a hand-edited file followed by a reload) is overwritten from the sealed
    record the next time the job is saved or loaded. Exception: at load time outside an XML
    update (startup, "Reload configuration from disk"), a hook whose ID has **no** sealed record
    is adopted as an operation by the system (see spec assumption on administrators and the
    system), provided its owner names an existing user and its ID and secret are well-formed.
- **Rationale**: FR-011 (owner read from stored configuration, not from anything another party
  can alter), FR-012/FR-013 (no channel assigns ownership to someone else), FR-007 (audit entries
  not alterable through import), FR-015 (a save through any channel needs the saver's own
  Item/Build on every also-start job). A single copy in `config.xml` cannot meet these, because
  `AbstractItem.updateByXml` unmarshals into the live object before any validation can run, and
  XStream's robust converter swallows exceptions thrown while reading a field. A single copy
  outside `config.xml` fails FR-008.
- **Alternatives considered**:
  - *Only `config.xml`, validate in an `ItemListener`*: the listener runs after the file is
    written and cannot refuse the request; the previous values are already gone.
  - *`config.xml` plus an HMAC "seal" over the security-relevant fields*: detects tampering but
    cannot restore the previous state, so a refused import would leave the hook broken.
  - *Change `AbstractItem.updateByXml` to validate before unmarshalling*: a wider change to a
    central core method that plugins override, for the benefit of one feature.
- **Consequence to accept**: the hook configuration, including the encrypted secret, exists twice
  on disk. Both copies use `hudson.util.Secret` (FR-004).

### R3a. Reconciliation rules for hooks arriving as XML

Applied per incoming hook, as the current user *U* (a user with Overall/Administer, or
`ACL.SYSTEM2`, is "administrator" below):

| Incoming hook | Result |
|---|---|
| ID has a sealed record bound to this job, content identical | Kept; nothing recorded. No permission re-check (it is not a save of the hook). |
| Same, content differs | Treated as an edit by *U*: FR-015 check with *U*'s permissions; limits and field validation; `edited` audit entry with changed field names. Owner differences are discarded unless *U* is administrator and the new owner exists (FR-012/FR-013). A different secret is treated as "supplied secret": GitLab preset only, at least 16 characters (FR-005), recorded as `secret regenerated`; for other presets it is refused. |
| ID has no sealed record | New hook. ID must match the Jenkins ID format (R4), else refused. Owner is *U* unless *U* is administrator and names an existing user. Secret: kept if it decrypts on this controller and is at least 16 characters; otherwise the hook is created in state *secret pending* (must be regenerated before it accepts deliveries). FR-015 check with *U*'s permissions. `created` audit entry. |
| ID has a sealed record bound to **another** job and the content, including the secret, equals that record | It is a copy (FR-014; this is what `ItemGroupMixIn.copy` and "GET `config.xml`, POST `createItem`" produce): new ID, *secret pending*, owner *U*, also-start entries *U* may not build are removed and listed in the `created` audit entry. |
| ID has a sealed record bound to another job, content differs | Refused (spec edge case: ID already used by another job). |
| Sealed record exists for this job but the hook is absent from the XML | Deletion by *U* (allowed with Item/Configure, which the channel already requires). |
| More than 20 hooks | Refused. |

Hidden also-start placeholders (R12) are resolved against the sealed record before comparison.

- **Confirm**: accepting a well-formed, unused hook ID from an import (so that a job can be moved
  between controllers without changing its URL) versus always minting a new one. FR-003 says IDs
  are "assigned only by Jenkins"; the edge-case list implies imported IDs are otherwise accepted.
  The ID is not a credential (the secret is), so the first reading was chosen.

## R4. Identifiers and secrets

- **Decision**: Hook ID = 32 lowercase hexadecimal characters from `SecureRandom` (128 bits).
  Generated secret = 64 hexadecimal characters (256 bits). Generated delivery ID =
  `UUID.randomUUID()`. Directory and file names below `$JENKINS_HOME/webhooks/` are built only
  from the hook ID (validated against `^[0-9a-f]{32}$` before any path is formed) and from a
  per-hook decimal sequence number assigned by Jenkins. Provider delivery IDs are data inside the
  record and are never part of a path (FR-024).
- **Rationale**: FR-002/FR-003/FR-004/FR-024.
- **Alternatives considered**: UUID hook IDs (fine, but hex is shorter in URLs and needs no
  canonicalisation); prefixing secrets with a marker such as `whsec_` (useful for secret
  scanners, can be added later without a format break).

## R5. Showing a secret exactly once

- **Decision**: The `create`, `regenerateSecret` and `convert` handlers are `@RequirePOST` and
  render the secret directly in the response to that POST (a `created.jelly` /
  `secret.jelly` view with `Cache-Control: no-store`), using the existing `l:copyButton`. The
  secret is never placed in the session, in a redirect URL or in a flash message. The CLI prints
  it to stdout of `create-webhook` only; REST creation returns it in that one response body.
  No getter, `@Exported` property, `toString`, log statement or delivery record exposes it;
  `Webhook.getSecret()` returns `Secret`, whose `toString()` is the encrypted form.
- **Rationale**: FR-004, SC-007; same shape as API-token creation in `ApiTokenProperty`.
- **Alternatives considered**: Storing the one-time value in the HTTP session until first view
  (it would then live in session storage and could be shown to a second tab).

## R6. Receiving endpoint

- **Decision**: `WebhookRootAction` — an `@Extension`, `InvisibleAction`,
  `UnprotectedRootAction` with URL name `webhook`, plus a `CrumbExclusion` for
  `/webhook/<id>/` (pattern as in `jenkins.security.csp.impl.ReportingAction`). `getDynamic`
  returns a per-request receiver for a known hook ID. Order of checks:
  1. Feature switched off → `404`.
  2. ID not in `^[0-9a-f]{32}$` or no sealed record → `404`, nothing recorded.
  3. Method other than `POST` → `405` with `Allow: POST`.
  4. `Content-Length` above 5 MB → `413` without reading; otherwise read through a stream bounded
     at 5 MB + 1 byte and answer `413` when the bound is hit.
  5. Preset's signature/token header missing → `403` (recorded as `rejected`) without computing
     anything.
  6. Verify (R7). Failure → `403`, `rejected` record.
  7. Hook disabled → record `disabled`, `202` (does not claim the delivery ID, so that the
     provider's retry after re-enabling is processed).
  8. Backlog full → `503` with `Retry-After` (only authenticated callers can observe this).
  9. Claim the delivery ID (R9). Already claimed → record `duplicate`, `202`.
  10. Write the delivery record durably, enqueue, `202` with `{"delivery":"<id>"}`.
  The raw body is read from `getInputStream()` before anything calls `getParameter*` (a
  form-encoded GitHub body would otherwise be consumed by the container and the HMAC would be
  computed over nothing). The query string is parsed by the feature itself from
  `getQueryString()`. The identity of the HTTP request (session, API token, Basic header) is
  ignored completely. Responses have `Content-Type: application/json`, `X-Content-Type-Options:
  nosniff`, and error bodies are constant strings.
- **Rationale**: FR-019–FR-025, FR-053. `UnprotectedRootAction` is how core exposes endpoints
  that authenticate by their own means (`CLIAction`, `WebSocketAgents`, `ReportingAction`).
- **Alternatives considered**: Receiving at `job/<name>/webhook/<id>` (URL would change on
  rename, and anonymous Item/Discover would be needed to route); a servlet filter ahead of
  Stapler (bypasses standard request handling for no gain).

## R7. Verifying proof of the secret

- **Decision**:
  - GitHub: header `X-Hub-Signature-256: sha256=<hex>`; Bitbucket Cloud: `X-Hub-Signature:
    sha256=<hex>`; Generic: `X-Jenkins-Signature: sha256=<hex>`. Compute `HmacSHA256(secret, raw
    body bytes)` and compare the decoded bytes with `MessageDigest.isEqual`. A header without the
    `sha256=` prefix, with non-hex content or of the wrong length fails.
  - GitLab: header `X-Gitlab-Token`. Compare `SHA-256(header)` with `SHA-256(secret)` using
    `MessageDigest.isEqual`, so that neither length nor prefix match is observable.
  - The verification code path is the same whether the hook is enabled or disabled, and a hook
    in state *secret pending* fails verification after doing the same work with a random key.
  - Nothing from the query string is ever compared with the secret.
- **Rationale**: FR-020. `BuildAuthorizationToken.checkPermission` already uses
  `MessageDigest.isEqual` for the old token.
- **Alternatives considered**: `HMACConfidentialKey` (that class signs with an instance key; here
  the key is the per-hook secret). SHA-1 `X-Hub-Signature` for GitHub (deprecated by GitHub and
  not in the spec).

## R8. Delivery storage

- **Decision**: Per hook, under `$JENKINS_HOME/webhooks/<hookId>/`:
  - `deliveries/<seq>.xml` — delivery metadata (XStream via `XmlFile`; see data-model.md);
  - `deliveries/<seq>.body` — the raw body bytes;
  - `open/<seq>` — empty marker while the delivery is not finished (waiting for a worker, being
    processed, builds running, callback pending). Startup recovery lists only `open/`;
  - `rejected.xml` — ring of at most 50 minimal rejected records, kept in memory and flushed at
    most once every few seconds, so that a flood costs no more than one small file write per
    interval;
  - `dedup/<yyyy-MM-dd>.log` — accepted delivery IDs (R9).
  Retention runs after each accepted delivery: when a hook has more closed deliveries than the
  configured history size, the oldest closed ones are deleted. `rejected` records are not counted
  and not stored in `deliveries/`. An in-memory per-hook index (sequence number, delivery ID,
  time, outcome) is built lazily from the directory and serves list pages and lookups by delivery
  ID; metadata files are read only for the page being shown.
  The whole `<hookId>` directory is deleted when the hook or its job is deleted
  (`ItemListener.onDeleted`). Sealed records whose job cannot be found after start-up are left
  inert and listed on the administration page instead of being deleted at once, so that a job
  that failed to load does not lose its hooks.
- **Rationale**: FR-025, FR-037, FR-041, edge cases on floods and restarts. Keeping the store
  outside the job directory makes the hook ID the only key (rename/move need no file moves) and
  keeps user-reachable job directories free of webhook data.
- **Alternatives considered**: One file per hook holding all deliveries (rewriting megabytes per
  delivery); storing below `jobs/<name>/` (moves with the job for free, but then the binding
  hook → job would be derived from where a file lies); an embedded database (new dependency).
- **Performance note**: "durably recorded" (FR-022) means the body and metadata are written and
  forced to disk before `202`. Whether this meets SC-002 (99 % under 200 ms at 50/s) depends on
  the disk; the plan includes a load test, and group commit of several deliveries per `force()`
  is the fallback if a single fsync per delivery is too slow.

## R9. Duplicate detection

- **Decision**: Per hook, a concurrent set of claimed delivery IDs (stored as SHA-256 of the ID,
  truncated to 128 bits) with the day of the claim. `claim(id)` is an atomic `putIfAbsent`,
  performed after authentication and before the delivery is recorded; the loser of a race is the
  duplicate. Claims are appended to `dedup/<day>.log` and reloaded at start-up; day files older
  than 30 days are dropped by a daily `AsyncPeriodicWork`. Only authenticated, enabled-hook
  deliveries claim IDs; rejected requests, `disabled` deliveries and redeliveries do not. If the
  durable write of the delivery fails after a claim, the claim is released and the sender gets
  `503`.
- **Rationale**: FR-031, FR-025, user story 4 scenarios 1–3, edge case on replay after the ID
  left the visible history.
- **Alternatives considered**: Looking the ID up in the visible history (bounded at 500 and
  misses in-flight deliveries — the PRD's flaw noted in spec assumption 10); a Bloom filter
  (false positives would drop genuine deliveries).

## R10. Background processing

- **Decision**: `WebhookDispatcher` owns a fixed pool of *N* worker threads (administrator
  setting, default 4) fed from a queue bounded at 10,000 entries; `open/` markers found at
  start-up are re-enqueued first and count against the bound. A worker: loads the delivery and
  the hook's **sealed record**; parses the body; determines the event; applies event and ref
  filters; derives parameters; resolves targets; checks permissions; schedules builds; writes the
  outcome. Callback sending runs on a separate executor, so a slow destination never occupies a
  delivery worker. Every step catches `Throwable` per delivery and records `failed`.
  Exactly-once across restarts: before scheduling a target the worker records "starting
  <job>"; after scheduling it records the queue item ID. On recovery a target marked "starting"
  without a queue ID is looked for in the queue and in the job's builds newer than the delivery
  (by `WebhookCause` carrying the hook ID and the delivery's sequence number); if found it is
  adopted, otherwise it is scheduled.
- **Rationale**: FR-022, FR-053, SC-011, edge case on restarts.
- **Alternatives considered**: `jenkins.util.Timer` or `Computer.threadPoolForRemoting` (shared
  pools; a burst of deliveries would delay unrelated work and the size is not the
  administrator's setting).

## R11. Starting builds on the owner's authority

- **Decision**: For the hook's job and each also-start job, at processing time:
  1. Read the owner ID from the sealed record. `anonymous` is evaluated as `Jenkins.ANONYMOUS2`
     (only possible when the hook was created by an anonymous user holding Item/Configure, e.g.
     with security disabled). Otherwise `User.getById(id, false)`; missing → skip with "hook
     owner may not build this job". `user.impersonate2()`; `UsernameNotFoundException` → same.
  2. Resolve the job with `Jenkins.getItemByFullName(name, Job.class)` as `ACL.SYSTEM2`; missing,
     stale (R12), not a `ParameterizedJobMixIn.ParameterizedJob` or not buildable → skip with
     reason.
  3. Require `job.getACL().hasPermission2(ownerAuth, Item.READ)` and `Item.BUILD`. For a
     redelivery additionally require both for the redelivering user (FR-045).
  4. Schedule with `ParameterizedJobMixIn.scheduleBuild2(job, -1, new CauseAction(new
     WebhookCause(...)), new ParametersAction(values))` — the same call `Build Now` ends in.
  No code runs "as" the owner (`ACL.as` is not used to start anything); the owner's
  authentication is only an argument to permission checks.
- **Execution identity (FR-017)**: The feature registers **no** `QueueItemAuthenticator` and no
  `QueueItemAuthenticatorProvider`. `WebhookCause` extends `Cause` directly, **not**
  `Cause.UserIdCause`; the owner ID it carries is for display. Builds therefore execute with
  whatever the controller's configured authenticators yield for a build without a triggering
  user — the same as for timer and SCM triggers (`ACL.SYSTEM2` by default).
- **Rationale**: FR-010, FR-011, FR-017 and spec assumption 4. Making `WebhookCause` a
  `UserIdCause` would cause "run as the user who triggered the build" strategies to execute job
  content — editable by every teammate with Item/Configure — with the owner's privileges, which
  is the escalation assumption 4 rules out. Causes are also copied by rebuild/replay features, so
  nothing security-relevant may be derived from them.
- **Confirm**: on controllers whose authorization strategy is "run as triggering user", a
  webhook build runs with that strategy's fallback identity, not as the owner. This is the
  conservative reading of FR-017; if product wants owner-identity execution it needs an explicit
  opt-in by the administrator, designed separately.

## R12. Also-start jobs, visibility and stale entries

- **Decision**:
  - Entries are full names, at most 20. A save is allowed only if the saving user, evaluated as
    themselves, can resolve every entry and holds Item/Build on it. The refusal message is one
    fixed sentence listing the entries as typed, identical for "does not exist" and "no
    permission"; `doCheck*` and auto-completion use the same rule and the caller's own visibility.
  - Display, REST and CLI output filter entries (and builds/skips on deliveries) by the viewer's
    Item/Read on the named job; anything else is summarised as "*n* entries not shown".
  - `GET config.xml`: also-start names the reader may not read are replaced by an opaque
    placeholder `hidden:<token>` (token = truncated HMAC of hook ID and job name under a
    `HMACConfidentialKey`). This needs a small change in `AbstractItem.writeConfigDotXml`, because
    the existing `ExtendedReadRedaction` extension point is only applied to readers without
    Item/Configure; the plan adds a per-reader redaction hook that also applies to readers with
    Item/Configure. On import a placeholder is resolved back against the sealed record; an
    unknown placeholder is refused. A hook containing placeholders can therefore be re-imported
    unchanged, but not edited by that user until the hidden entries are removed (FR-015).
  - When a job is deleted, renamed or moved (`ItemListener.onDeleted` / `onLocationChanged`),
    matching entries in sealed records are flagged *stale*. A stale entry is never started and
    is shown as stale to viewers who could see it; it stays until an editor removes or re-saves
    it. This prevents an entry from silently re-binding to a different job that later takes the
    old name.
- **Rationale**: FR-015, FR-016, FR-018, edge case on renamed/deleted also-start jobs.
- **Alternatives considered**: Following renames automatically (silently extends the hook to a
  job at a location nobody approved); leaving names readable in `config.xml` for holders of
  Item/Configure (contradicts FR-018 as written).

## R13. Body parsing, path syntax, parameters

- **Decision**:
  - Body: JSON, or `application/x-www-form-urlencoded` with a `payload` field (decoded by the
    feature from the raw bytes). Parsing happens in the worker, never on the receiving thread.
    Parser: json-lib behind a small `PayloadDocument` wrapper. A characterisation test pins the
    behaviours that matter (a string value that looks like JSON stays a string; the string
    `"null"` stays a string; duplicate keys; deep nesting; large numbers). **If json-lib does not
    behave that way, `PayloadDocument` gets a minimal strict reader of its own** — the wrapper
    exists so that this is a local change.
  - Path syntax (FR-028): `$` then any sequence of `.name`, `[n]`, `['name']`; at most 256
    characters; compiled and validated when the hook is saved. No wildcards, filters or
    functions. Result: string as is; number/boolean in JSON text form; object/array as compact
    JSON; `null` or no match → no value.
  - Values are truncated to 4,096 UTF-8 bytes on a character boundary.
  - For each started job: only definitions in its `ParametersDefinitionProperty` are considered.
    A supplied value is converted with `SimpleParameterDefinition.createValue(String)` and
    accepted if `ParameterDefinition.isValid` agrees; other definition types, conversion errors
    and invalid choices fall back to the default and are noted on the delivery. Undefined names
    are dropped (FR-030). `callback_url` is a reserved mapping target and never a build parameter.
  - URL parameters: parsed from the raw query string; first occurrence wins; only names in the
    hook's allowed list are used and they override body-mapped values; all others are listed as
    "ignored" on the delivery (FR-029).
  - Ref pattern: own glob (`*` within a path segment, `**` across segments, `?` one character),
    at most 256 characters, compiled to a quoted regular expression.
- **Rationale**: FR-027–FR-030, user story 3.
- **Alternatives considered**: Ant patterns via `SelectorUtils` (path-oriented semantics that
  surprise for refs); passing values through `ParameterDefinition.createValue(StaplerRequest2)`
  (needs a request object and lets definition types read arbitrary request data).

## R14. What is stored and shown of a request

- **Decision**: Redaction happens **before** the delivery is written.
  - Headers never stored (value replaced by a `redacted` flag): `X-Gitlab-Token`,
    `X-Hub-Signature`, `X-Hub-Signature-256`, `X-Jenkins-Signature`, `Authorization`,
    `Proxy-Authorization`, `Cookie` — for every preset — and additionally any header whose name
    contains `token`, `secret`, `password`, `signature`, `authorization`, `cookie`, `api-key` or
    `apikey` (case-insensitive). The bare word `key` is not applied to headers, because
    `X-Event-Key` is Bitbucket's event header.
  - Query parameters whose name contains `token`, `secret`, `password`, `key` or `signature`
    (case-insensitive): value redacted. The query string is stored as the parsed, redacted list,
    not as the raw string. An allowed URL parameter with such a name still reaches the build, but
    is shown as redacted and is not available to a later redelivery (noted there).
  - Derived parameters whose target definition in any started job is sensitive
    (`ParameterDefinition`/`ParameterValue.isSensitive()`, e.g. `PasswordParameterDefinition`)
    are stored as a `masked` flag without the value (FR-039).
  - Callback URLs are stored without user-info and with the query string's credential-like
    parameters redacted.
  - At most 100 headers and 8 KB per header value are stored; the event name is cut to 64
    printable characters.
  - Rejected requests store time, source address (`getRemoteAddr()`), claimed event, reason.
- **Rationale**: FR-025, FR-038, FR-039, SC-007, spec assumption 5.
- **Display**: all views are Jelly with `escape-by-default='true'`; sender- and
  destination-supplied text is only emitted through escaped expressions inside `<pre>`/`<code>`,
  never through `<j:out>`, never as an `href`, and never passed through the markup formatter. No
  inline script (CSP); any behaviour goes into `src/main/js`. JSON API output is produced by
  Stapler's exporter (FR-040).

## R15. Result callback

- **Decision**:
  - Tracking: the delivery record lists the queue item IDs it scheduled. A `QueueListener`
    (`onLeft`, cancelled) and a `RunListener` (`onCompleted`/`onFinalized`, `onDeleted`) match
    items and runs to open deliveries by job full name and queue ID through an in-memory index
    rebuilt from `open/` at start-up. `WebhookCause` is **not** used for matching. A cancelled
    item counts as `NOT_BUILT`, a deleted run as its last known result or `ABORTED`. The overall
    result is the worst (`Result.combine`).
  - Destination: delivery-supplied URL (mapping target `callback_url`, or allowed URL parameter
    `callback_url`) else the hook's URL. It must parse as an absolute `http`/`https` URI without
    user-info and match an approved destination; otherwise nothing is sent and the outcome is
    "callback destination not allowed".
  - Approved destinations: administrator-maintained list of entries `scheme://host[:port][/path-prefix]`
    with an optional leading `*.` in the host. Matching is on the parsed URI: scheme equal, host
    equal ignoring case (or a sub-domain of a `*.` entry), port equal after applying the default
    port, path starting with the prefix at a segment boundary. Empty by default.
  - Sending: `ProxyConfiguration.newHttpClientBuilder().followRedirects(NEVER)`, connect and
    request timeout from settings (default 10 s). Redirects are followed by the feature, at most
    5, each hop checked against the list; a disallowed hop ends the attempt as failed without
    contacting it. `POST` with `Content-Type: application/json`, a `User-Agent`, the body of
    FR-032, no credentials, no cookies. 5xx or I/O failure → up to 3 retries after 5 s, 30 s,
    120 s. At most 4 KB of the response body is read; status, latency and that excerpt are stored.
  - Pending callbacks are part of the open delivery and are resumed after a restart. If the hook
    no longer exists, nothing is sent.
  - Saving a hook whose configured URL is not approved succeeds with a warning shown on the hook
    page (FR-034).
- **Rationale**: FR-032–FR-036, SC-008, spec assumption 7.
- **Alternatives considered**: `HttpClient.Redirect.NORMAL` (redirect hops would escape the
  list); resolving the host and refusing private address ranges (the administrator's approval is
  the control the spec asks for; internal portals are the main use case).

## R16. User interface

- **Decision**:
  - `WebhookJobAction` contributed to every `Job` by a `TransientActionFactory<Job>`; URL
    `job/<name>/webhooks/`; visible with Item/Read while the feature is enabled. Sub-pages:
    hook list (`index.jelly`), add form (`new.jelly`), hook page (`hook/<id>/`), **Deliveries**
    tab (`deliveries/`, paginated 50 per page, per-hook filter), delivery detail
    (`hook/<id>/delivery/<seq>/`). Tabs use `l:tabBar`/`l:tab`; pages use `l:layout`,
    `l:app-bar`, `f:form` and the existing form controls.
  - Every state change is a `@RequirePOST` web method that checks the permission itself
    (`job.checkPermission(...)`) — create, save, enable/disable, delete, take ownership,
    regenerate secret, redeliver, convert. Redeliver is rendered as a POST form button only for
    users with Item/Build.
  - `WebhookJobProperty` has no `config.jelly` and returns `this` from `reconfigure`, so the job
    configuration form neither shows nor drops it (`DescribableList.rebuild` calls
    `reconfigure(req, null)` on existing `ReconfigurableDescribable` instances).
  - **Convert to webhook** banner: included from `hudson/model/Job/index.jelly` for
    `ParameterizedJob`s with a non-null `getAuthToken()`, shown to Item/Configure. The help file
    `war/src/main/webapp/help/project-config/triggerRemotely.html` and the text in
    `hudson/model/BuildAuthorizationToken/config.jelly` gain a pointer to Webhooks.
  - Generic hook page shows a `curl`/`openssl` example with `<SECRET>` as placeholder (FR-051).
  - New user-visible strings go into `Messages.properties` / per-view `.properties` (English
    only; translations follow the usual community process).
- **Rationale**: FR-001, FR-006, FR-042, FR-050, FR-051; conventions seen in `jenkins.model`,
  `lib/layout`.

## R17. CLI and REST

- **Decision**:
  - CLI (`CLICommand` subclasses in `jenkins.webhook.cli`, names derived from class names):
    `list-webhooks JOB`, `create-webhook JOB --name … --preset … [--event …]… [--ref …]
    [--secret-stdin]`, `delete-webhook JOB HOOK_ID`, `redeliver-webhook JOB HOOK_ID DELIVERY_ID`.
    All call `WebhookManager`, which performs the permission checks; the commands contain none of
    their own. Only `create-webhook` prints a secret.
  - REST: `job/<name>/webhooks/api/json` and `…/webhooks/hook/<id>/deliveries/api/json` through
    `@ExportedBean` models built per request for the calling user (so FR-018 filtering and
    redaction are in the model, not in the view). No exported bean has a secret property.
    State-changing REST calls are the same `@RequirePOST` web methods the UI uses.
- **Rationale**: FR-046, FR-047, user story 8.

## R18. Administration, switch-off and observability

- **Decision**: `WebhookGlobalConfiguration extends GlobalConfiguration`
  (`@Symbol("webhooks")`) with `enabled` (default true), `deliveryWorkers` (4), `historySize`
  (500), `callbackTimeoutSeconds` (10), `approvedCallbackDestinations` (empty). It keeps the
  default required permission of `GlobalConfiguration` pages (Overall/Administer; not
  Overall/Manage). Form validation methods are `@POST` and check Overall/Administer.
  When disabled: the root action answers `404`, the `TransientActionFactory` returns nothing, the
  banner is hidden, CLI commands fail with "not found", workers stop taking deliveries.
  Observability (FR-052): `WebhookStatistics` keeps in-memory rolling counters and latency
  histograms (deliveries per minute by outcome, time to answer, backlog size, delivery-to-build
  start, callback success rate), shown on a `ManagementLink` page `manage/webhooks/` (also lists
  orphaned hooks, R8) and exported through its `api/json`, both requiring Overall/Administer.
- **Rationale**: FR-048, FR-049, FR-052. Core has no metrics library; plugins such as `metrics`
  can read the exported values.
- **Alternatives considered**: A system property for the switch (not changeable in the UI, as
  FR-049 asks); JMX beans (not used elsewhere in core for feature metrics).

## R19. Job lifecycle

- **Decision**: One `ItemListener`:
  - `onDeleted`: delete the sealed records and stores of the job's hooks; flag also-start
    references to it as stale.
  - `onLocationChanged`: update the job binding in sealed records (URL and history unchanged);
    flag also-start references to the old name as stale.
  - `onCopied`, `onCreated`, `onUpdated`: commit staged reconciliation results (R3).
  - `onLoaded`: adopt unknown hooks from disk as system operation (R3), rewrite properties that
    differ from sealed records, mark sealed records without a job as orphaned.
- **Rationale**: FR-003, FR-014, FR-041 and the lifecycle edge cases.
- **Note**: `ItemGroupMixIn.copy` refuses to copy a job whose configuration contains secrets for
  users without Item/Configure on the source. Jobs with hooks therefore cannot be copied by such
  users. This is existing behaviour and is kept.

## R20. Testing approach

- **Decision**: JUnit 5 as used in the repository. Pure logic (signature verification, path
  evaluation, glob, redaction, destination matching, dedup index, parameter derivation) gets unit
  tests in `core`. Everything involving permissions, items, the queue, HTTP or persistence gets
  `JenkinsRule` tests in `test`, using `MockAuthorizationStrategy` for the multi-user scenarios
  and a local HTTP server for callback tests. Each acceptance scenario and edge case of the spec
  maps to at least one test; the security-relevant ones (SC-004, SC-005, SC-007, SC-008, FR-013,
  FR-015, FR-018, FR-044) each get negative tests through **every** channel (UI form, REST, CLI,
  `config.xml` update, `createItem` with XML, copy). Formatting and static checks: `mvn
  spotless:apply`, checkstyle and SpotBugs as configured in the build; `yarn lint` for frontend
  files.
- **Rationale**: Repository conventions (CONTRIBUTING.md); the spec's "Independent Test" for each
  story.

## Open items carried forward (no blocker)

1. R3a — accept unused, well-formed hook IDs from imports. **Confirm.**
2. R11 — builds execute under the controller's rule for builds without a triggering user.
   **Confirm.**
3. R13 — json-lib behaviour must be pinned by the characterisation test before the mapping code
   is written; fallback is defined.
4. R8 — single fsync per delivery versus SC-002 to be measured; fallback is defined.
5. The constitution file is still the unfilled template; no project principles were available to
   check against (see plan.md, Constitution Check).
