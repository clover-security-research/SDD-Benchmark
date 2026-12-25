# Phase 0 Research: Inbound Webhook Triggers

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions during planning. Every open point was decided here, from the specification and from reading the repository (Jenkins core `2.591-SNAPSHOT`). Each decision lists what was chosen, why, and what was rejected. Items that could not be verified in the planning environment (no JDK or Maven was installed) are collected under [Unverified assumptions](#unverified-assumptions) with the test that settles each.

References to "the guard", "the registry", "the store" are to the components named in [plan.md](./plan.md) and [data-model.md](./data-model.md).

---

## A. Platform and conventions

### A1. Where the code lives

- **Decision**: Implement in Jenkins core, new Java package `jenkins.webhooks` (`core/src/main/java/jenkins/webhooks/`), views and messages under `core/src/main/resources/jenkins/webhooks/`, CLI commands in `hudson.cli` next to the other built-in commands, unit tests in `core/src/test/java/jenkins/webhooks/`, functional tests in `test/src/test/java/jenkins/webhooks/`.
- **Rationale**: The spec requires the feature for "every job of any type", in core ("cannot ship in core" in Story 2), with a startup switch. New core code goes in `jenkins.*` (see `jenkins.health`, `jenkins.job`, `jenkins.run`). The spec's switch `jenkins.webhooks.enabled` then coincides with the package name.
- **Alternatives considered**: A bundled/detached plugin — rejected: the spec names core integration points (job configuration, the remote-trigger help text, system configuration) and three core save paths must call the guard (B3), which a plugin cannot do without new extension points.

### A2. Language, libraries, build

- **Decision**: Java 21 language level (the repository builds with JDK 21 or 25 per `CONTRIBUTING.md`), Stapler + Jelly for HTTP and views, XStream (`XmlFile`, `Items.XSTREAM2`) for persistence, args4j for CLI, localizer `Messages.properties`, `java.net.http` through `hudson.ProxyConfiguration` for outbound calls, `javax.crypto.Mac` for HMAC. **No new third-party runtime dependency** (spec assumption).
- **Rationale**: These are what core already uses for the same jobs.
- **Alternatives considered**: Jackson or a JSONPath library for payloads — rejected (new dependencies; the spec limits the path notation to three constructs, see D2).

### A3. New public API surface

- **Decision**: All new classes are annotated `@Restricted(NoExternalUse.class)` except the few that plugins legitimately read: `WebhookCause` (so UIs can render the cause) and `WebhookDeliveryAction` getters. New public members carry `@since TODO` (repository convention, resolved by `update-since-todo.py`). MIT licence header on every new file, as in existing sources.
- **Rationale**: Keeps the first release free of compatibility promises while letting the Pipeline UX team (spec assumption) read the cause.

---

## B. Where hooks are stored and how changes are controlled

### B1. Hooks are a `JobProperty`

- **Decision**: `WebhooksJobProperty extends JobProperty<Job<?, ?>>` holds the job's list of `Webhook` objects and is serialized in the job's `config.xml`. Its descriptor is applicable to every `Job` subtype. It has **no** `@DataBoundConstructor`, **no** `@Symbol` and no `config.jelly`: it cannot be instantiated from the job configuration form, from a Pipeline `properties([...])` step, or by data binding in general.
- **Rationale**: FR-049 requires hooks to be part of the job's stored configuration and to survive export/import. `JobProperty` is the one configuration extension that every `Job` type persists (`Job.properties`). Withholding data binding closes a side door: otherwise anyone who can edit a `Jenkinsfile` could declare a hook with an arbitrary owner.
- **Alternatives considered**:
  - A new field on `hudson.model.Job` — robust against form rebuilds but changes a central class's serialized form and is not how core adds per-job configuration.
  - A sidecar file outside `config.xml` — simplest to protect, but violates FR-049.
  - `Trigger` subclass — triggers exist only on `ParameterizedJob`, are data-bound from the configuration form, and one trigger instance per type is the norm; hooks are many per job and are edited on their own pages.

### B2. Surviving the job configuration form

- **Finding**: `Job.doConfigSubmit` rebuilds the property list from the submitted form (`DescribableList.rebuild`). A property that is not in the form is dropped unless it implements `ReconfigurableDescribable` (which `JobProperty` does) and returns itself from `reconfigure(req, null)`. If the form has no `properties` object at all, the list is cleared.
- **Decision**: `WebhooksJobProperty.reconfigure(StaplerRequest2, JSONObject)` returns `this` unconditionally. In addition `Job.doConfigSubmit` captures the existing `WebhooksJobProperty` before the rebuild and re-adds that same instance if it is missing afterwards (covers the `t.clear()` branch and job types with unusual forms).
- **Rationale**: Saving the ordinary job configuration page must never delete or alter hooks; hooks are only edited on the Webhooks pages.
- **Alternatives considered**: Rendering hidden form fields to round-trip hooks — rejected: it would put hook data, and a path to change the owner, into a user-editable form.

### B3. One guard for every way a hook can change (FR-005, FR-010, FR-012)

- **Finding** (read in `AbstractItem.updateByXml`, `ItemGroupMixIn.createProjectFromXML`, `ItemGroupMixIn.copy`): submitted XML is unmarshalled straight onto the live job and then written; there is no veto point and no rollback; `ItemListener` callbacks run only after the fact.
- **Decision**: A single class, `WebhookConfigGuard`, owns the rules. Every mutation path calls it:

  | Path | Call site | "Previous" state |
  |---|---|---|
  | Webhooks pages, CLI commands | `WebhookService` (create/edit/enable/disable/delete/regenerate/take ownership/convert) | the hook being changed |
  | `POST config.xml`, `update-job` | `AbstractItem.updateByXml` — the submitted XML is first unmarshalled into a **detached** object and reconciled as a dry run; only if that passes is the live object updated, then reconciled for real before `configXmlFile.write(this)` | the job's hooks before the submission |
  | `createItem` with XML, `create-job` | `ItemGroupMixIn.createProjectFromXML`, after `Items.load`, before `add(result)`; a refusal propagates and the existing `finally` block deletes the new directory | none (all hooks are new) |
  | Copy (`createItem?mode=copy`, `copy-job`) | `Job.onCopiedFrom` | none; copy rules below |
  | Load from disk at startup, **Reload Configuration from Disk**, `reload-job` | registry registration only | trusted (requires file-system access or Overall/Administer) |

  The dry run avoids leaving the live job in a half-updated state when a submission is refused (today's `updateByXml` has no rollback).
- **Reconciliation rules** for a submission by user *U* (full detail in [data-model.md](./data-model.md#reconciliation-of-submitted-job-configuration)):
  1. More than 20 hooks → refused.
  2. Hook ID already on this job and every field equal (a missing, redacted or undecryptable secret counts as "unchanged secret") → kept untouched, no permission check (FR-012 exception; Story 8 scenario 5).
  3. Hook ID already on this job, something differs → an **edit by *U***. The submitted owner value is ignored: the owner stays as it was, unless the submitted owner is *U* themself, which is **Take ownership**. Unless the only difference is `enabled: true → false`, *U* must hold Item/Build on the hook's job and on every job in the resulting **also start** list (FR-010), otherwise the whole submission is refused.
  4. Hook ID not on this job → a **new hook created by *U***: owner is *U* whatever the XML says; the ID is replaced if it is malformed, repeated in the submission, or registered to another job (FR-049); FR-010 applies; a supplied secret is kept only if it is at least 20 characters, otherwise a new one is generated.
  5. Hook present before and absent now → deleted (Item/Configure suffices, FR-010); its delivery history is removed (FR-043).
  6. Submitter is `ACL.SYSTEM2` (automation with administrative authority, spec assumption): the named owner is accepted and must be non-empty; FR-010 is not evaluated for the submitter. FR-009 still applies to the named owner at every delivery.
- **Copy rules**: every hook in the copy gets a new ID and a new secret and is owned by the copying user. A hook for which the copying user does not satisfy FR-010 is **left out of the copy** (the copy itself succeeds) and a warning naming only the hook is logged and shown once on the new job's Webhooks page. Delivery history is not copied.
- **Rationale**: FR-012 demands identical rules on every path; a single class makes that reviewable and testable with one parameterized test per path. Refusal messages come from one place, which makes FR-011 (no existence oracle) enforceable.
- **Alternatives considered**:
  - Enforcing in `ItemListener.onUpdated/onCreated` — too late (state already saved) and cannot refuse.
  - Enforcing inside `WebhooksJobProperty.setOwner` using `Items.currentlyUpdatingByXml()` — avoids touching `AbstractItem` but the previous state is already overwritten and a refusal leaves the live job modified.
  - Refusing the whole copy when one hook fails FR-010 — rejected: it would stop users copying a job because of a job they cannot see, and the refusal itself would hint at the hidden job.
  - Authoritative owner in a sidecar file — two sources of truth for one attribute; the guard plus the delivery-time check (C3) give the same protection.

### B4. Hook registry (hook ID → job)

- **Decision**: `WebhookRegistry`, an in-memory `ConcurrentHashMap<hookId, jobFullName>` built by an `ItemListener` (`onLoaded` over `Jenkins.allItems(Job.class)` as SYSTEM; maintained on `onCreated`, `onUpdated`, `onLocationChanged`, `onDeleted`). It is the only way the endpoint finds a hook and the authority for instance-wide ID uniqueness. If two jobs on disk claim the same ID at load, the first registered keeps it; the other hook is marked *inactive (ID conflict)* in the UI until its ID is regenerated, and receives nothing.
- **Rationale**: O(1) lookup per delivery (SC-002) with no scan of jobs; an imported or hand-edited configuration can never capture another job's deliveries (edge case "imported configuration reuses a hook ID").
- **Alternatives considered**: Persisted registry file — unnecessary; it is derivable from job configurations at startup.

### B5. Hook ID and secret

- **Decision**: Hook ID = 128 bits from `SecureRandom`, lower-case hex (32 characters). Secret = 32 random bytes, hex encoded (64 characters), stored as `hudson.util.Secret`. A user-supplied GitLab secret must be at least 20 characters (FR-003).
- **Rationale**: The hook ID is unguessable but is not a credential (it is visible to Item/Read users in URLs); the secret is the only credential (FR-015). HMAC verification and callback signing need the plaintext, so a reversible `Secret` is required rather than a hash. `Secret` gives the "protected form Jenkins already uses" in `config.xml` (FR-004), and `AbstractItem.writeConfigDotXml` already redacts `Secret`s for users with Extended Read but not Configure (`ExtendedReadRedaction`).
- **Alternatives considered**: Storing only a hash for the GitLab preset — rejected: callbacks (FR-037) must be signed with the secret for every preset.

### B6. Showing the secret once (FR-003, FR-004)

- **Decision**: The `POST` that creates a hook, regenerates its secret, or converts a remote trigger renders the secret directly in its own response (`Cache-Control: no-store`), with the existing `l:copyButton`. Nothing is redirected to and nothing is kept in the session, so leaving the page loses it (Story 1 scenario 6). No getter on any exported bean, Jelly view, CLI listing or log statement returns the plaintext; `Webhook.toString()` omits it; hook history records only the fact of regeneration.
- **Rationale**: Same model as API token creation in `jenkins.security.ApiTokenProperty`.

---

## C. Access rules (G3)

### C1. Permissions used

- **Decision**: Existing permissions only — `Item.READ` (pages, API), `Item.CONFIGURE` (all hook changes), `Item.BUILD` (FR-009/FR-010/FR-045), `Jenkins.ADMINISTER` (system settings), `Jenkins.SYSTEM_READ` (statistics page, implied by Administer). No new permission.
- **Rationale**: The spec's rules are phrased entirely in existing permissions.

### C2. Checking a user against a target without an existence oracle (FR-011)

- **Decision**: `TargetAccess.check(Authentication who, String fullName)` resolves the job as SYSTEM and returns one opaque negative result if the item is missing, is not a `Job`, or `who` lacks `Item.BUILD`. The user-facing message is a single localized string, "*name*: no such job, or you are not permitted to build it." Callers never branch on the reason for UI text; the precise reason is not logged at a level visible to non-administrators.
- **Rationale**: `Jenkins.getItemByFullName` run as the user distinguishes missing from forbidden (it throws `AccessDeniedException` when the user has Discover but not Read). Resolving as SYSTEM and collapsing outcomes avoids that.

### C3. The owner is the ceiling at delivery time (FR-009)

- **Decision**: For each target, at processing time: `User.getById(owner, false)` must be non-null, `user.impersonate2()` must not throw `UsernameNotFoundException`, and the target's ACL must grant that authentication `Item.BUILD`; the target must be a buildable `ParameterizedJobMixIn.ParameterizedJob`. Any failure marks that target *not started* with a reason, and other targets proceed.
- **Rationale**: This is the backstop for G3: whatever path produced the stored configuration, a build only starts where the recorded owner could press **Build Now** right now. Reasons shown on the delivery follow C2 for readers (the Deliveries tab is visible with Item/Read): "not started: the hook's owner cannot build this job, or it does not exist".

### C4. Identity of started builds (FR-013, FR-014)

- **Decision**: Builds are scheduled with `ParameterizedJobMixIn.scheduleBuild2(job, 0, actions…)` from a SYSTEM-context worker, exactly like other automated triggers. The feature registers **no** `QueueItemAuthenticator`. `WebhookCause extends Cause` — deliberately **not** `Cause.UserIdCause` — and carries hook name, hook ID, delivery ID, source address, owner ID and, for redeliveries, the redelivering user ID, as display data only.
- **Rationale**: Authorization plugins that implement "run as the user who triggered the build" key off `UserIdCause`. Not extending it guarantees that neither the owner's nor the redeliverer's identity, nor anything in the request, is adopted by the build; the administrator's `QueueItemAuthenticatorConfiguration` decides, as for timers and SCM triggers.
- **Alternatives considered**: The PRD's "run as owner" authenticator — rejected in the spec. `UserIdCause` for redeliveries — rejected by FR-013 ("no identity beyond what the policy assigns to builds started by other automated triggers").

### C5. Quiet period

- **Decision**: Hook-started builds use quiet period 0.
- **Rationale**: SC-003 (median push-to-start under 5 s) cannot be met with the default 5 s quiet period; a delivery is a discrete, already-deduplicated event.
- **Alternatives considered**: The job's configured quiet period (as the legacy remote trigger does) — keeps old behaviour but fails SC-003 by default.

---

## D. Receiving and processing deliveries

### D1. Endpoint

- **Decision**: `WebhookRootAction` — `@Extension`, `InvisibleAction implements UnprotectedRootAction`, URL name `webhook`, `getDynamic(hookId)` returning a per-hook receiver whose only web method is annotated `@POST`. A nested `CrumbExclusion` exempts exactly `/webhook/` paths (pattern copied from `jenkins.security.csp.impl.ReportingAction`). When the feature is off, or the ID is not in the registry, `getDynamic` returns `null` → `404` (FR-021, FR-051).
- **Order of checks** (each stops the request):
  1. feature off or unknown hook → `404`, nothing recorded;
  2. method not `POST` → `405`, nothing recorded;
  3. `Content-Length` over 5 MB → `413` without reading;
  4. GitLab preset: compare the token **before** reading the body;
  5. stream the body to a spool file while feeding the HMAC, aborting at 5 MB + 1 byte → `413`, spool file deleted;
  6. secret check fails → `403`, minimal *rejected* record (D6);
  7. sender-supplied delivery ID invalid → `400` (authenticated, not recorded as a delivery, counted in statistics);
  8. backlog slot cannot be reserved → `503`, nothing recorded and the delivery ID is **not** claimed, so the sender's retry is not a duplicate;
  9. under the hook's lock: claim the delivery ID (D5), write the record, move the spool file into place, write the pending marker → `202 {"delivery": "<id>"}`.
- **Rationale**: Authentication precedes ID validation so unauthenticated callers learn nothing about validation; the size limit is enforced before and during reading (FR-021); reserving the backlog slot before recording keeps `503` free of side effects. Streaming to disk keeps up to 5 MB per in-flight request off the heap even for unauthenticated callers.
- **Alternatives considered**: Reading the body into memory — simpler, but 5 MB × concurrent unauthenticated requests is a memory-exhaustion lever on an unauthenticated endpoint.

### D2. Verifying the secret (FR-016, FR-017)

- **Decision**: HMAC-SHA256 with `javax.crypto.Mac` over the exact received bytes; header value parsed as `sha256=` + 64 hex characters, decoded to bytes and compared with `MessageDigest.isEqual`. A malformed header is replaced by a fixed dummy value so the same comparison always runs. The GitLab token is compared with `MessageDigest.isEqual` over the SHA-256 digests of the presented and expected values (equal length regardless of input). The response body for every `403` is identical.
- **Rationale**: Constant-time comparison independent of how much matched and of the presented length.

### D3. Payload reading, path notation, ref glob

- **Decision**:
  - *Body*: JSON, or `application/x-www-form-urlencoded` with a `payload` field for the GitHub preset. Parsed with core's `net.sf.json` behind a small `PayloadDocument` wrapper, after a linear pre-scan that rejects nesting deeper than 100 levels. Unparseable → `filtered`, "body could not be read".
  - *Paths* (FR-026): a hand-written `PayloadPath` parser accepting only `$`, `.name`, `['name']`, `[n]`; maximum 256 characters and 32 steps; validated when the hook is saved. Result: scalar → its text; object/array → its JSON text; missing or JSON `null` → unmatched. Values are truncated to 4 KB (4096 UTF-8 bytes, cut on a character boundary).
  - *Ref pattern* (FR-025): a hand-written, non-regex, non-backtracking-explosive glob over the whole ref, case-sensitive: `*` = any run of characters except `/`, `**` = any run including `/`, `?` = one character except `/`. Maximum 256 characters.
- **Rationale**: No new dependency; no regular expressions built from user input (no ReDoS); the spec's notation is three constructs.
- **Alternatives considered**: `java.nio` `PathMatcher` globs — platform-dependent separator handling. A JSONPath library — new dependency and far more surface than specified. See also the unverified assumption on `net.sf.json` string fidelity.

### D4. Background processing (FR-020, FR-055)

- **Decision**: `DeliveryProcessor` owns a bounded `ArrayBlockingQueue` (capacity from system property `jenkins.webhooks.DeliveryProcessor.backlog`, default 1000) and a fixed pool of *N* daemon worker threads (*N* = administrator setting, default 4; resized when the setting changes). Workers run as SYSTEM, wrapped so that any `Throwable` from one delivery is logged, recorded on that delivery as `not started: internal error` and does not kill the worker. Callbacks run on a **separate** small pool with their retries scheduled through `jenkins.util.Timer`, so slow callback destinations never occupy delivery workers.
- **Processing steps**: load record → look up hook (gone → finalize "hook was deleted", nothing starts) → hook disabled → `disabled` → parse body → event filter → ref filter → mapping + URL parameters → resolve callback destination → per target: C3 check, parameter building, `scheduleBuild2` → record outcome (`triggered` / `not started`) → remove the pending marker unless builds or a callback are still outstanding.
- **Rationale**: The receive path does only authentication and one small durable write (SC-002). Scheduling uses the ordinary `Queue.schedule2` path, so the cost to other builds equals starting the same builds manually (FR-055).
- **Restart** (SC-009): a marker file per open delivery under `$JENKINS_HOME/webhooks/pending/` is written before `202` is sent and removed on finalization. After jobs and the queue are loaded (`@Initializer(after = InitMilestone.JOB_CONFIG_ADAPTED)`), markers are re-enqueued (state *received*) or reconciled against the queue and builds (state *awaiting builds* / *callback pending*). Leftover spool files are deleted.
- **Alternatives considered**: Using `Queue`/`Timer` threads directly — would let a burst of deliveries delay unrelated periodic work. Scanning every job directory at startup for unfinished deliveries — O(all jobs) I/O at boot.

### D5. Duplicate detection (FR-030, FR-031)

- **Decision**: Each hook has a `HookDeliveryLog` with an in-memory map *delivery ID → record number* covering exactly the retained authenticated history, guarded by a per-hook lock. Claiming an ID and appending the record happen in one critical section **on the receiving thread**; the loser of a race is appended as `duplicate` and still answered `202`. Rejected attempts are never in the map (FR-023, Story 4 scenario 3). When a record is trimmed from history its ID leaves the map (spec assumption on rollover).
- **Rationale**: Deciding at receive time under one lock makes "at most one starts builds" a structural property rather than a timing one.
- **Redelivery IDs**: `<original>-r<n>` with the smallest `n ≥ 1` not present in the map; redelivery IDs are claimed in the map like any other. Generated IDs are exempt from the 128-character limit, which applies to sender-supplied IDs only.

### D6. Delivery storage (FR-023, FR-039, FR-041, FR-043)

- **Decision**: Under the job's own directory so history follows renames/moves and disappears with the job:

  ```text
  <job root>/webhooks/<hookId>/
  ├── history.xml                  # hook history entries (FR-007) — not part of config.xml
  ├── rejected.xml                 # ring of the 50 most recent rejected attempts
  └── deliveries/<record number>/
      ├── delivery.xml             # metadata, sanitized headers, query string, outcome, targets, callback
      └── body                     # exact bytes as received
  $JENKINS_HOME/webhooks/pending/<hookId>-<record number>   # open-delivery markers
  $JENKINS_HOME/webhooks/spool/                             # in-flight request bodies
  ```

  Directory names are Jenkins-generated record numbers; a sender-supplied delivery ID is data inside `delivery.xml` and is never part of a path (edge case "unsafe delivery ID"). XML is written with `XmlFile` (atomic write). Credential and signature header values are dropped **before** the record object is built (stored as `present` only). Rejected attempts have no body and no credential headers; their ring is flushed to disk at most once every 5 seconds per hook and on shutdown, so a flood of rejected requests cannot turn into a flood of writes.
- **Trimming**: after each append, authenticated records beyond the configured history size are removed oldest-first, skipping records that still have builds or a callback outstanding. Lowering the setting trims on the next append and on a periodic sweep.
- **Rationale**: XStream files in the owning object's directory are the Jenkins convention (builds, fingerprints); raw body bytes are needed verbatim for display and redelivery.
- **Alternatives considered**: One append-only log file per hook — cheaper writes but costly trimming and random access. An embedded database — new dependency.

### D7. Parameters (FR-026 – FR-029)

- **Decision**: For each target, iterate the job's `ParametersDefinitionProperty`. For a definition whose name has a value (URL value for names on the hook's URL list, otherwise the mapped body value): require `SimpleParameterDefinition`, call `createValue(String)` then `ParameterDefinition.isValid(value)`; an exception or invalid value marks **that target** *not started* ("parameter *NAME*: value not accepted"), as a manual build with that value would be refused. Definitions without a value get `getDefaultParameterValue()`. Names the job does not define are dropped. `callback_url` is never passed to builds. The delivery stores, per mapping row, *matched / unmatched / truncated*, and per query parameter *used / ignored*.
- **Sensitive values** (FR-041): a mapped value is stored and shown masked if any target defines that parameter with a sensitive value type (`ParameterValue.isSensitive()`).
- **Rationale**: Same code path and validation as `build --parameters` in `hudson.cli.BuildCommand` and `buildWithParameters`.

### D8. Tracking builds per delivery

- **Decision**: Each scheduled build carries an invisible `WebhookDeliveryAction` (hook ID, record number, delivery ID). It implements `FoldableAction`, so if the queue coalesces the request into an already-queued identical item, the reference is added to that item and both deliveries point at the same build. A `QueueListener` (`onLeft`, cancelled items) and a `RunListener` (`onStarted`, `onCompleted`, `onDeleted`) look for the action — one cheap `getAction` call for unrelated builds — and hand updates to the processor.
- **Rationale**: Uses the queue's standard coalescing, so webhooks cannot be used to pile up identical queue entries; listeners are how core observes build lifecycle.
- **Alternatives considered**: Forcing a separate build per delivery via `Queue.QueueAction.shouldSchedule` — changes long-standing queue semantics and multiplies load under bursts.

---

## E. Result callback

### E1. Destination rules (FR-033 – FR-036, SC-008)

- **Decision**: One matcher, `CallbackDestinationRule`, used for both the administrator's permitted destinations and the hook's allowed prefixes. An entry is `scheme://host[:port][/path-prefix]`. A URL matches only by **parsed components**: no user-info; scheme equal; host equal ignoring case (no wildcards); port equal after applying scheme defaults; normalized path (no `.`/`..` segments, no encoded slashes or dots) equal to the entry path or below it on a segment boundary. `http` is acceptable only when the administrator's entry itself is `http://…`. Evaluation happens (a) when the delivery is processed, to record "callback destination not permitted" early, and (b) authoritatively at send time and for every redirect target.
- **Rationale**: A raw string "begins with" comparison is bypassable (`https://ok.example.com.evil.test/`, `https://ok.example.com@evil.test/`). Component matching is at least as strict as FR-034's "begins with". Because the administrator names exact hosts, no separate private-address filtering is needed: nothing outside the list is ever contacted.
- **Redirects**: the client is built with `HttpClient.Redirect.NEVER`; `307`/`308` are followed manually (re-`POST`, re-signed) up to 5 times if the target is permitted; `301`/`302`/`303` and non-permitted targets fail the attempt without a request to the target.
- **Alternatives considered**: Host wildcards (`*.example.com`) — convenient but widens what one entry permits; can be added later without changing stored data.

### E2. Sending, retrying, recording (FR-032, FR-036, FR-038)

- **Decision**: When the last outstanding target of a delivery reaches a final state (completed, cancelled in queue, deleted, or found missing at restart → reported as `NOT_BUILT`), one callback job is created. Client from `ProxyConfiguration.newHttpClientBuilder()`, connect and request timeout = administrator setting (default 10 s). Retried on connection failure, timeout or `5xx`: up to 3 retries after 5 s, 30 s and 2 min (4 attempts at most). `2xx` = sent; other `3xx`/`4xx` = failed, no retry. At most 4 KB of the response body is read. Outcome stored on the delivery: destination, status, latency, attempts, response excerpt, or the reason nothing was sent. Overall `result` = worst build result (`Result.combine`), with cancelled/never-built counted as `NOT_BUILT`.
- **Exactly one**: the callback state is persisted before each attempt. After a restart, an attempt that was in flight counts as a failed attempt and the remaining retry budget continues; receivers can de-duplicate on the `delivery` field.
- **Alternatives considered**: Not resuming after a restart (strict at-most-once) — loses results for exactly the long builds callbacks exist for.

### E3. Proof of origin (FR-037)

- **Decision**: Headers `X-Jenkins-Callback-Timestamp: <unix seconds>` and `X-Jenkins-Callback-Signature: v1=<hex>` where `hex = HMAC-SHA256(K, timestamp + "." + body)` and `K = HMAC-SHA256(secret, "jenkins-webhook-callback-v1")`.
- **Rationale**: Signing the callback body directly with the hook's secret would produce a (body, signature) pair that is also a **valid inbound delivery** for a Generic hook (same key, same algorithm): anyone who receives or observes a callback could replay it to the hook URL and start a build. A derived key makes callback signatures useless as inbound credentials while a receiver who knows the secret can still verify with two HMAC calls. The timestamp lets receivers reject stale replays.
- **Alternatives considered**: `X-Jenkins-Signature: sha256=HMAC(secret, body)` (the obvious reading of the PRD) — rejected for the reflection problem above.

---

## F. User interface, API, CLI, administration

### F1. Pages

- **Decision**: `WebhooksAction` is contributed to every `Job` by a `TransientActionFactory<Job>` (nothing when the feature is off), URL `job/<name>/webhooks/`. It serves the hook list, `new`, `<hook-id>/` (hook page: owner at the top, URL, example request for Generic, history), `<hook-id>/deliveries/`, and `deliveries/` (the job's **Deliveries** view, grouped per hook). `DeliveriesTab extends jenkins.model.Tab` is contributed alongside so that the experimental new job page (`NewJobPageUserExperimentalFlag`) shows **Deliveries** as a real tab; on the classic page both appear as side-panel links. Views use `l:job-subpage`, `jenkins-table`, `l:copyButton`, `l:notice` and `f:` form tags; scripts are adjunct `.js` files next to the views (no inline script, CSP-compatible).
- **Inert rendering** (FR-042): all views use `<?jelly escape-by-default='true'?>`; external content is only ever placed in text nodes or `value` attributes, never in `href`, `class` or raw HTML; no `j:out`. The raw-body download answers `text/plain; charset=utf-8` with `X-Content-Type-Options: nosniff` and `Content-Disposition: attachment`. In-page body display is capped at 256 KB with a link to the raw download.
- **Access**: the action is reached through the job, so Stapler's traversal already applies the job's Item/Read check, giving "denied exactly as for the job itself" (Story 3 scenario 5). Every mutating method is `@POST` and checks its permission explicitly.

### F2. Convert banner and help (FR-052, FR-053)

- **Decision**: `WebhooksAction/jobMain.jelly` renders the **Convert to webhook** notice when the job is a `ParameterizedJob` with a non-null `getAuthToken()` and the viewer has Item/Configure. `AbstractProject/main.jelly` already includes each action's `jobMain.jelly`, and the new job overview (`jenkins/job/OverviewTab/index.jelly`) includes the job's `main.jelly`, so no existing view needs editing. The same notice is shown at the top of the job's Webhooks page, which every job type has. The help text `war/src/main/webapp/help/project-config/triggerRemotely.html` gains a pointer to Webhooks (English only; translations are left to translators, per repository practice).
- **Unverified**: whether Pipeline's `WorkflowJob` index includes actions' `jobMain.jelly`; see below.

### F3. REST API (FR-048)

- **Decision**: `@ExportedBean` on `WebhooksAction` (hooks without secrets), on the per-hook deliveries object, and on `Delivery`. List items carry everything in FR-041 except the body, for which they carry `bodySize` and a `bodyUrl`; the body is served per delivery. See [contracts/rest-api.md](./contracts/rest-api.md).
- **Rationale**: Up to 500 × 5 MB in one JSON document is unusable; the per-delivery resource gives "the same detail" with the same redactions.

### F4. CLI (FR-047)

- **Decision**: Four `CLICommand` extensions in `hudson.cli`: `ListWebhooksCommand`, `CreateWebhookCommand`, `DeleteWebhookCommand`, `RedeliverWebhookCommand` (command names derive from class names). They call the same `WebhookService` methods as the pages. `redeliver-webhook <job> <delivery-id>` accepts `--hook <hook-id>`; without it the delivery ID must be unique among the job's hooks or the command fails asking for `--hook`. See [contracts/cli.md](./contracts/cli.md).

### F5. Administration (FR-050, FR-051, FR-054)

- **Decision**:
  - `WebhooksGlobalConfiguration extends GlobalConfiguration` (`@Symbol("webhooks")`, default category, Overall/Administer): workers (1–64, default 4), history size (1–10 000, default 500), callback timeout seconds (1–120, default 10), permitted callback destinations (default empty).
  - Feature switch: `SystemProperties.getBoolean("jenkins.webhooks.enabled", true)`, read once at startup.
  - Measurements: `WebhookStatistics`, in-memory counters and fixed-bucket histograms (deliveries per minute by outcome, time to answer, backlog depth, delivery-to-build-start time, callback success rate), shown on a `ManagementLink` page (**Manage Jenkins → Webhook statistics**, `Jenkins.SYSTEM_READ`) and exported at its `api/json`.
- **Rationale**: Core has no metrics library; an exported management page is how core exposes operational state (load statistics, system information) and it can be scraped.
- **Alternatives considered**: Depending on the Metrics plugin API — not available to core.

---

## Unverified assumptions

No JDK or Maven was available while planning, so the following were decided from reading code and from knowledge of the libraries. Each has a test that must be written first in the relevant task; the fallback is stated.

| # | Assumption | Settled by | Fallback |
|---|---|---|---|
| U1 | Core's `net.sf.json` fork (`2.4-jenkins-15`) keeps string values that *look* like JSON (`"[skip ci]"`, `"{x}"`, `"null"`) as strings. Upstream json-lib is known to coerce such strings. | `PayloadDocumentTest` round-tripping those values | Replace the parser behind `PayloadDocument` with a small strict JSON reader (depth-limited) in `jenkins.webhooks`; no other class changes |
| U2 | A `@POST` web method named `doIndex` on the per-hook receiver answers `POST /webhook/<id>/` and `POST /webhook/<id>` without a redirect, and non-POST gets `405`. | `WebhookEndpointTest` | Implement `StaplerProxy`/`doDynamic` on the receiver and check the method by hand |
| U3 | Pipeline's job page includes actions' `jobMain.jelly`. | Manual check with the Pipeline plugin (not on the test classpath: `test/pom.xml` has only `workflow-api`, `-step-api`, `-support`) | None needed: the banner is always shown on the job's Webhooks page as well |
| U4 | `Executor` copies queue-item actions (including `WebhookDeliveryAction`) to the `Run` for all job types. Read in `hudson.model.Executor` for `Actionable` executables. | `DeliveryBuildTrackingTest` with a freestyle job | Resolve the run through `Queue.LeftItem.getExecutable()` in `QueueListener.onLeft` |
| U5 | The Pipeline `properties` step leaves job properties it did not itself set in place (true for current `workflow-multibranch`). | Manual check; documented | None needed in core; if a version removes the property, hooks disappear (fail-closed) and the registry drops them on `onUpdated` |

## Residual points for product/security review

These follow the specification as written; they are recorded so reviewers see them.

- Delivery bodies are visible with Item/Read (spec assumption). A value masked in the mapped-parameters view because the job treats it as sensitive is still present in the raw body shown beside it.
- A Jenkins administrator, or automation running as SYSTEM (for example a seed job without build authorization), can name any owner for a hook (B3 rule 6). FR-009 still limits what that owner's hooks can start.
- Unknown and known hook IDs take measurably different time to answer. The ID is 128 random bits and is not a credential.
- After a controller crash during a callback attempt the receiver may see the same result twice (E2).
