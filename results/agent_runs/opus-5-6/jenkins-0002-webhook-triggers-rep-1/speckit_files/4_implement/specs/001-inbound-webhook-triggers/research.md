# Phase 0 Research: Inbound Webhook Triggers

All unknowns from the plan's Technical Context are resolved here. "Verified" means checked by reading this checkout (2.591-SNAPSHOT). Nothing was executed: no JDK or Maven is installed in the planning environment.

## R1. Where hooks are stored

- **Decision**: One `WebhookJobProperty extends JobProperty<Job<?,?>>` per job holds the hooks in the job's `config.xml`. It is never exposed to databinding: no `@DataBoundConstructor`, no `@Symbol`, no `config.jelly`, no `@Exported` members. Both `reconfigure(...)` overloads return `this`, and the descriptor's `newInstance` returns `null`. Deliveries and change entries are stored outside `config.xml` (R7).
- **Rationale**: FR-011 needs hooks to round-trip through job configuration, and `JobProperty` works for every job type without new fields on `Job`. Verified: `Job.doConfigSubmit` rebuilds properties through `DescribableList.rebuild`, which calls `reconfigure(req, null)` on a property absent from the form. The inherited implementation returns `null`, which would silently delete all hooks on every ordinary configuration save. With no databinding, a Jenkinsfile or crafted form cannot create a hook.
- **Also required**: `doConfigSubmit` calls `t.clear()` when the form has no `properties` object. That branch must keep the webhook property.
- **Alternatives considered**: `Trigger<Job>` (one per type, databound, exposed to the Pipeline `triggers` directive, restarted on save); a separate file per job (does not round-trip); a field on `Job` (touches every job type's format).

## R2. Applying permissions to configuration uploads and copies

- **Decision**: One `WebhookConfigGate`, called directly from core:
  1. `AbstractItem.updateByXml`: **before** `unmarshal(..., this, ...)`, unmarshal the transformed XML into a new, detached object, collect every `WebhookJobProperty` in it, and compare with the live hooks. Refuse here, leaving the live job untouched. This runs for every `Job` upload.
  2. `ItemGroupMixIn.createProjectFromXML`: after `Items.load`, before `success`/`add(result)`. Throwing makes the existing `finally` delete the directory.
  3. `ItemGroupMixIn.copy`: after `onCopiedFrom`, before `add(result)`. Never refuses; it gives each hook a new ID, the acting user as owner, no secret, and `enabled=false`, drops **also start** entries the copier cannot see, then saves.
- **Normalisation**: for existing hooks, creator, editor and times always come from the server; uploaded values are ignored. An omitted `<secret>` keeps the current one. An upload differing only in these fields counts as unchanged. New hooks are owned by the uploader unless the actor holds `Jenkins.ADMINISTER` (this includes `ACL.SYSTEM2`, i.e. trusted configuration).
- **Fail closed**: `setOwner` during an upload quarantines (keeps but disables and does not index) any hook the gate did not approve. More than one `WebhookJobProperty` is refused.
- **Rationale**: Verified: `updateByXml` mutates the live object before any listener runs, so `ItemListener.onUpdated` is too late to refuse. A text or element-name search for the property is unsafe, because XStream's name coder accepts escaped spellings; inspecting deserialised objects is not affected. CLI `create-job`/`update-job` and REST share these methods.
- **Alternatives considered**: listener with rollback (hooks live meanwhile); signing each hook in XML (breaks administrator-supplied configuration and still needs a comparison); `SaveableListener` (after the write).

## R3. Hook secret storage

- **Decision**: Store `{webhook:v1:<base64>}`: AES-CBC with a fresh IV under a dedicated `CryptoConfidentialKey`, then an HMAC under a dedicated `HMACConfidentialKey` over `version | hook ID | IV | ciphertext`, checked before decryption. Plaintext in an uploaded `<secret>` is accepted only from an entitled user for a GitLab hook, or from an administrator, with at least 16 characters; it is encrypted on the save that follows. An invalid envelope is refused on upload, and means "no usable secret" on disk.
- **Rationale**: Anyone with Item/Configure can read `config.xml`. A normal `hudson.util.Secret` ciphertext could be pasted into a password parameter of a job they control and printed by a build, letting someone without Item/Build forge deliveries (contradicts G3). The separate key makes that fail, and binding to the hook ID stops reuse in another hook. The keys are part of the existing encrypted storage under `$JENKINS_HOME/secrets`.
- **Redaction**: `ExtendedReadSecretRedaction` recognises only `Secret` values, so a new `ExtendedReadRedaction` masks this envelope and the names of **also start** jobs the current viewer cannot see. The name masking is also applied for Item/Configure users in `writeConfigDotXml`; each entry has an ID, so a masked entry can be uploaded again unchanged.
- **Alternatives considered**: `Secret` (above); secret outside `config.xml` (export and re-apply would lose it).

## R4. Endpoint, crumb and routing

- **Decision**: `WebhookRootAction implements UnprotectedRootAction`, URL name `webhook`, with a `doDynamic` and a `CrumbExclusion`, following `jenkins.security.csp.impl.ReportingAction`. The action and the exclusion stay registered when the feature is off or the ID is unknown, and the action itself answers `404`.
- **Rationale**: Verified: `Jenkins.isSubjectToMandatoryReadPermissionCheck` admits unprotected root actions by URL name. If the exclusion were conditional, `CrumbFilter` would answer `403` instead of the required `404`.
- **Body handling**: Read raw bytes from the input stream, bounded at 5 MB + 1, before anything calls `getParameter*`; for GitHub form bodies the container would otherwise consume the stream and the HMAC could not be computed. Use the raw `getQueryString()`. `CrumbFilter` runs exclusions before it reads parameters, so this holds. `Content-Length` over the limit is refused early.
- **Known behaviour**: An `Authorization` header with bad credentials is rejected by Jenkins' existing filters before the action runs. Callers should not send one.

## R5. Proof verification

- **Decision**: Header proofs per FR-014, using `Mac` and `MessageDigest.isEqual`; for GitLab both sides are SHA-256 hashed first so length is not leaked. `url_signature` is
  `sha256=` + hex(HMAC-SHA256(secret, `"jenkins-webhook-url:v1\n" + hookId + "\n" + remainingQuery`)), where `remainingQuery` is the raw query with the single `url_signature` segment removed and the other segments joined by `&` in their original order.
- **Rationale**: Only bodies that are JSON or begin `payload=` can start builds, and the signed URL text is neither, so a URL signature is useless as a body signature. A body signature is useless as a URL signature because a sender would have to sign a body starting with that prefix. Including the hook ID covers hooks with equal secrets.
- **Strictness**: More than one `url_signature`, or a percent-encoded spelling of that name, is rejected. An empty query string counts as none. For duplicate parameter names the last value wins; the URL generator refuses to create them.
- **Order**: feature on → method → hook lookup → size → secret and URL proof → enabled → ID length → parse → backlog and duplicate claim → durable record → `202`.

## R6. JSON parsing

- **Decision**: A small strict RFC 8259 reader, `WebhookJson`, in the feature package: maximum depth 256, number literals kept verbatim, no value coercion, trailing content refused. json-lib is used only to *write* responses.
- **Rationale**: json-lib is lenient and may reinterpret strings that look like JSON, so it can neither give a dependable `400` nor deliver a hostile branch name unchanged. FR-055 rules out Jackson.
- **Mapped values**: strings as is; numbers and booleans as their literal; objects and arrays as compact JSON; `null` counts as absent. Truncation is to 4096 UTF-8 bytes on a character boundary.
- **Alternatives considered**: Groovy's bundled `JsonSlurper` (converts numbers, no depth limit).

## R7. Delivery storage and duplicates

- **Decision**: Per hook, `<job root>/webhooks/<hook-id>/` contains:
  - `deliveries/<seq>.payload`: headers, query and body encrypted with an envelope as in R3 under another key, gzip-compressed first;
  - `deliveries/<seq>.xml`: metadata; its atomic rename is the commit point, after the payload;
  - `accepted-ids`: append-only ledger of SHA-256 delivery-ID digests with times;
  - `rejected.xml` (latest 50, written at most every 10 s) and `changes.xml` (latest 200).
- `<seq>` is server-generated. No sender value is ever part of a path (FR-020). Control characters and lone surrogates in sender text are escaped before writing XML.
- **Atomicity**: Under the per-hook lock, the ID is checked and claimed in memory and a sequence number is taken that is never reused. Without the lock, the payload and then the metadata are written and fsynced; a payload without metadata does not count and is removed at startup. Under the lock again, the ID is added to the ledger, and the claim ends; if writing failed, the ID is free again. Only a repeat of an ID that is just being written waits. So deliveries to one hook do not wait for the disk one after the other. A delivery whose event or ref does not match is recorded as `filtered` in that one write, as nothing is left to process. Startup rebuilds the ID set from the union of ledger and records, so a crash between steps loses nothing. The ledger itself is only fsynced before a record is pruned whose ID may not be on disk yet.
- **What consumes an ID**: accepted deliveries only. Rejected, disabled, unparseable (`400`) and `503` responses do not.
- **Retention**: latest 500 finished records; unfinished ones and those with a pending callback are never pruned. IDs stay in the ledger while in the history and at least 24 h.
- **Location**: Verified: `AbstractItem.renameTo` moves the job directory, and `ItemGroupMixIn.copy` copies only `config.xml`, so history follows renames, is deleted with the job, and is not copied. The path is resolved from the live job under the lock on every use.
- **Why encrypt the whole payload**: FR-039 forbids storing values mapped to password parameters in clear text, but redelivery needs them, and mappings can change later. Encrypting everything and redacting on display satisfies both.
- **Alternatives considered**: database (new dependency); one file per hook (rewrites up to gigabytes); masking before storage (breaks redelivery).

## R8. Processing and restarts

- **Decision**: A dedicated bounded pool (default 4 threads) and a 10,000-permit backlog, in-memory references only. The permit is taken before the ID is claimed. Each delivery persists `RECEIVED → STARTING → final`. On startup `RECEIVED` is queued again; `STARTING` becomes `failed (interrupted)`, keeping links to builds that are found.
- **Rationale**: Persisting `STARTING` before the first `schedule2` guarantees at-most-once starts. The pool never holds the Queue lock during I/O; `QueueListener` and `RunListener` callbacks only post an event, because they can run under that lock.
- **Quiet period**: use the job's own if it differs from the global one, otherwise 0; the global default of 5 s alone would break SC-009.
- **Restarted hooks**: pending items whose hook or job is gone are dropped.

## R9. Identity of webhook builds

- **Decision**: Each queue item carries `WebhookIdentityAction` (owner ID; `InvisibleAction` and `Queue.QueueAction`). A `QueueItemAuthenticatorProvider` with an ordinal above `QueueItemAuthenticatorConfiguration`'s 100 returns that owner's authentication.
- **Folding**: Verified: `Queue.scheduleInternal` asks both the queued and the new item's `QueueAction`s. `shouldSchedule` returns `true` (do not merge) unless the other side has an identity action with the same owner, so a manual or timer build never merges with a webhook build.
- **Owner resolution** (`WebhookIdentities`): `User.getById(id, false)`, then `getUserDetailsForImpersonation2()`, then **explicitly** check `isEnabled`, `isAccountNonExpired`, `isAccountNonLocked`, `isCredentialsNonExpired`, since impersonation does not. Then, as the owner, the job must be reachable by full name (this covers parent folders) and hold `Item.BUILD`.
- **Owner lost while queued**: the authenticator returns anonymous rather than `null`, because `null` would fall through to other strategies, possibly SYSTEM. A `QueueTaskDispatcher.canRun` blocks the item and has it cancelled outside the lock, so it never runs as anonymous either.
- **Unsecured controllers**: creator and owner are `anonymous`. If security is enabled later, that owner has no Item/Build and hooks stop until taken over.

## R10. Parameters

- **Decision**: For each target iterate over *its* `ParameterDefinition`s only. A supplied value goes through `SimpleParameterDefinition.createValue(String)` and `isValid`; otherwise use the default. File parameters and refusals mean that job is not started, with a reason that never repeats the value.
- **Rationale**: Undefined parameters never enter `ParametersAction`, so `hudson.model.ParametersAction.keepUndefinedParameters` is irrelevant (FR-025).

## R11. Callback transport and address checks

- **Decision**: Two transports behind `CallbackClient`, both with redirects handled by our code:
  - **Direct**: a minimal HTTP/1.1 client over `Socket`. Resolve once, check *every* address, connect to a checked `InetAddress`, and for `https` layer an `SSLSocket` with the original host name for SNI and `HTTPS` endpoint identification.
  - **Proxied** (when `ProxyConfiguration` applies to the host): `ProxyConfiguration.newHttpClientBuilder()` with `Redirect.NEVER`. The proxy resolves the name, so the controller's own resolution is checked, and unresolvable names must be administrator-listed (spec assumption).
- **Rationale**: FR-034 demands checks on the address actually connected to. `java.net.http.HttpClient` resolves names itself with no per-client resolver, so check-then-connect is open to DNS rebinding.
- **Always blocked**, listed or not: loopback, any-local, link-local, multicast, addresses of the controller's own interfaces, metadata addresses `fd00:ec2::254` and `100.100.100.200`, and IPv4 addresses embedded in IPv6 (mapped, NAT64, 6to4) that would be blocked. Also the Jenkins root URL's host, and addresses it resolves to; for another, administrator-listed host only this last address match is waived, as it may share a reverse proxy with Jenkins.
- **Blocked unless administrator-listed**: site-local, `fc00::/7`, `100.64.0.0/10`.
- **Redirects**: 301, 302, 307 and 308 re-send the POST; 303 is not followed and recorded as final. Every hop is checked for approval and address; at most 5.
- **Limits**: 10 s for the whole attempt by default; read at most 4 KB of response; retries after 10 s, 30 s and 90 s. URLs with user info are refused.
- **Alternatives considered**: `HttpURLConnection` by IP with a `Host` header (restricted header, awkward SNI); JVM-wide `InetAddressResolverProvider` (affects all of Jenkins).

## R12. Tracking completion

- **Decision**: Each started job is recorded with its queue ID. `QueueListener.onLeft` records a cancellation (`ABORTED`) or the executable; `RunListener.onStarted`/`onCompleted`/`onDeleted` record number and result, matching by `WebhookCause`. A reconciler at startup and hourly marks targets with neither queue item nor build as `ABORTED`. When the last target ends, a `PENDING` callback is persisted, then sent.
- **Delivery guarantee**: one logical callback. If Jenkins dies while an attempt is in flight, that attempt is repeated after restart, since its outcome is unknown; receivers can de-duplicate on `delivery`. This is documented.

## R13. **Also start** jobs that are renamed, deleted or recreated

- **Decision**: Entries hold an ID and a full name. `ItemListener.onLocationChanged` updates names, as `ReverseBuildTrigger` does. `onDeleted` marks the entry `detached`; a detached entry never starts anything, even if a job with that name appears later, until an entitled user re-adds it.
- **Rationale**: Otherwise someone able to create jobs in that folder could reuse the name and have their own job run as the hook owner.

## R14. User interface and API

- **Decision**: `WebhooksAction` through `TransientActionFactory<Job>` for jobs that are `TopLevelItem` and `ParameterizedJob`. Pages use Jelly with `l:job-subpage`, which already supports the old and experimental job pages, with existing `f:`/`l:` controls and `l:copyButton`. JavaScript is one bundle under `src/main/js/pages/project/webhooks`; no inline script (CSP). API uses `@ExportedBean` with explicit filtering for other jobs.
- **Banner**: included from both `hudson/model/Job/index.jelly` and `jenkins/job/OverviewTab/index.jelly`, since `jobMain.jelly` is only rendered by `AbstractProject`.
- **Writes**: `@POST` Stapler methods, thus covered by the crumb.

## R15. Metrics

- **Decision**: `WebhookMetrics` keeps `LongAdder` counters, one-minute rates and fixed-bucket latency histograms in core, shown read-only at `/manage/webhook-metrics/` with an API, requiring `Jenkins.SYSTEM_READ`. No dimension contains sender-supplied values.
- **Rationale**: Core has no metrics library and FR-055 forbids adding one.

## R16. Pipeline `properties` step (risk)

- **Finding**: Plugins may call `Job.removeProperty`. The `properties` step is `JobPropertyStep` in the plugin `workflow-multibranch`.
- **Verified** with version 842.v3a_b_59b_57b_e6e of that plugin:
  - Usually the step only removes properties that it set itself, which it tracks in a `JobPropertyTrackerAction`. If the previous completed build ran the step but the job has no such action, it calls `removeProperty` for **all** properties of the job (according to its source).
  - Jenkins with this feature and the plugin was run with a Pipeline job that has a hook and calls `properties`: the first build, a second one, and one after removing the tracker action from `config.xml`. The hook was kept, and received deliveries, in every case; the properties of the step were applied.
- **Decision**: As hooks would be lost in the second case, `Job.removeProperty(JobProperty)` keeps a `WebhookJobProperty` that has hooks. `WebhookService` empties the property first. Covered by `WebhookConfigUploadTest.otherCodeRemovingAllProperties`.

## R17. Interpretations of the spec

| Topic | Decision |
|---|---|
| Ref pattern | `$.ref` is matched literally. Bare branch names (GitHub PR target, GitLab MR target, Bitbucket) are tried as is and as `refs/heads/<name>`, so one pattern works for `push` and `pull_request`. Matching is a non-backtracking algorithm; patterns up to 255 characters, refs over 4 KB never match. |
| Preset | Fixed after creation, as it defines the proof. |
| Renaming a hook | Item/Configure alone (not listed in FR-006). |
| Missing or hidden **also start** jobs | Block a gated edit until removed or edited by someone who can build them; the message does not name hidden jobs. |
| Redelivering a `duplicate` or a redelivery | Resolves to the root original. `-r<n>` IDs are reserved in the ledger, and `n` skips IDs in use. |
| Requester rights on redelivery | Evaluated in the requester's session when requested; owner rights when processed. |
| Payload containing the hook's secret | Every occurrence is redacted on display. |
| ID over 200 characters | `400`, recorded as `failed` with a truncated ID. |
