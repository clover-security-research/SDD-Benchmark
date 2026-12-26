# Research: Inbound Webhook Triggers

Findings come from reading this repository (`2.591-SNAPSHOT`). Points marked **verify** could not be run, because no JDK was available, and need an early test.

## R1. Where hooks are stored

- **Decision**: A `WebhookProperty extends JobProperty` holds immutable `Webhook` objects in `config.xml`. Pages come from a `TransientActionFactory<Job>`, so they appear before a job has any hook. The feature applies to a `ParameterizedJob` whose parent is a `ModifiableTopLevelItemGroup`.
- **Rationale**: Hooks must be part of the job's configuration (FR-050). `DescribableList.rebuild` calls `reconfigure(req, null)` for a `ReconfigurableDescribable` that is missing from the form, so returning `this` keeps hooks through unrelated edits. The parent check excludes matrix configurations and is expected to exclude generated branch jobs, whose users cannot configure them (**verify** with the Multibranch plugin).
- **Alternatives considered**: A `Trigger` subclass: a job holds one per type, its form is replaced on every save, and it can be created from Pipeline. A central file: hooks would not move or be exported with the job.

## R2. Secret storage

- **Decision**: The secret is stored in `<job root>/webhooks/<hook-id>/secret.xml` as a `hudson.util.Secret`. It is never written to `config.xml`. A submitted hook may contain a plaintext `<secret>` only for GitLab (at least 16 characters), which is moved to that file. For other presets a submitted secret is refused with an explanation.
- **Rationale**: `writeConfigDotXml` gives users with Item/Configure the encrypted value of every `Secret`. Pasting that value into, for example, a password parameter lets a build print it. A teammate without build authority could then sign deliveries, defeating FR-005. Copying a job copies only `config.xml`, so copies have no secret, exactly as the spec requires.
- **Consequence**: A hook created from configuration as code needs its secret generated once on its page, or a GitLab secret supplied. Restoring only `config.xml` loses the secret, and the hook then rejects deliveries, as in the "Empty secret" edge case.
- **Alternatives considered**: `Secret` in `config.xml`: see above. A dedicated encryption key bound to the hook ID: it closes the paste route, but adds a second secret format with its own integrity rules for little gain.

## R3. Configuration submissions

**Finding**: `AbstractItem.updateByXml` calls `Items.XSTREAM2.unmarshal(..., this, null, true)`, which changes the live job before any check could run. `ItemGroupMixIn.createProjectFromXML` writes the file and then loads it, deleting the directory on failure. `update-job`, `create-job` and tools such as Job DSL use these methods.

- **Decision for updates**: Before unmarshalling, `WebhookConfigSubmission.prepare(job, xml)`:
  1. finds the submitted hook element and deserializes only that;
  2. matches hooks to existing ones by ID and restores owner, creation and edit details from the existing hook;
  3. compares the remaining fields. Unchanged hooks are not checked further (FR-050);
  4. applies `WebhookService` rules to added and changed hooks. Removing a hook, or only disabling it, needs Item/Configure alone;
  5. throws if anything fails, before the job is touched.

  The approved property is held in a `ThreadLocal` context. While that context is active, `WebhookProperty.ConverterImpl` **ignores the XML and returns the approved object**, or an empty property if none was approved. Alternative XML spellings (`class` attributes, escaped names) therefore gain nothing.
- **Decision for creation**: The same steps run after `Items.load` and before `add`, inside the existing `try`, because permissions on the new job can only be evaluated once it exists. The converter yields unapproved hooks as inert data that is not registered.
- **IDs**: A new hook may keep a well-formed submitted ID that is not in use, so URLs stay stable for configuration as code. Otherwise a new ID is generated and the hook starts disabled. IDs must match `[0-9a-f]{32}`, because they are used in paths.
- **Owner**: Ignored unless the submitter has Overall/Administer, in which case it must name an existing user and not `SYSTEM`, `anonymous` or `unknown`. A new hook submitted as `SYSTEM` (for example Job DSL at startup) without an owner is refused, because `SYSTEM` must never own a hook.
- **Export**: `writeConfigDotXml` sets a viewer context. In it, **also start** entries the viewer cannot read are written as `<hiddenJob>` tokens (an HMAC of hook ID and job name). On submission a token resolves only against that hook's existing entries. For viewers without Item/Configure, user-info and query are removed from the callback URL. Saves to disk are unaffected.
- **Copies**: `ItemListener.onCopied` gives each hook a new ID, disables it, sets the copying user as owner and records the creation. If that user lacks Item/Configure on the source, a callback URL containing user-info or a query is dropped.
- **Alternatives considered**: Validate in `onLoad` and reload from disk on failure: leaves a window with unapproved hooks in a live job. Drop hooks from exports: violates FR-050.

## R4. Running builds as the owner

**Finding**: `Queue.Item.authenticate2` asks each `QueueItemAuthenticatorProvider` in order. The administrator-configured provider has ordinal 100. Actions passed to the queue are copied to the build, and plugins may copy them again when replaying. `CauseAction` folds into existing items.

- **Decision**: A `WebhookQueueAction` carries the owner, the delivery references, and the ID and enqueue time of the one queue item it belongs to.
  - **Binding**: The processor calls `Queue.withLock(...)` around `schedule2` and then binds the action. The lock is reentrant and held throughout, so the item cannot start unbound.
  - **Granting**: A provider with an ordinal above 100 returns the owner's authentication only if the bound ID and enqueue time equal those of the item being asked about. The time guards against queue IDs restarting after a lost `queue.xml`.
  - **Copies**: A `QueueDecisionHandler` removes any already bound `WebhookQueueAction` from a new request. `schedule2` passes handlers a mutable copy of the list.
  - **Merging**: The action implements `QueueAction.shouldSchedule`, returning `true` (keep separate) unless the other request has a webhook action with the same owner. The queue asks both sides, so webhook and ordinary requests never merge. When two webhook requests do merge, `foldIntoExisting` adds the delivery reference only.
  - **Owner disappears while queued**: Return `Jenkins.ANONYMOUS2`.
- **Rationale**: FR-010 rules out deriving identity from anything that can be copied.
- **Alternatives considered**: Identity from the cause: copied by replays. `ACL.as2(owner)` around scheduling: does not affect the build's own identity. A `ThreadLocal` and `QueueListener`: works, but the queue lock is simpler.

## R5. Owner and build authority checks

- **Decision for owners**: Find the user with `User.getById(id, false)`, get `getUserDetailsForImpersonation2()`, require all four `UserDetails` account flags (enabled, non-locked, non-expired, credentials non-expired), then `impersonate(details)`. Under that identity the job must be visible, and Item/Read and Item/Build must be held. Any exception means the job is not started.
- **Rationale**: `impersonate2()` alone does not look at the account flags, and FR-009 excludes owners who cannot sign in. Realms that cannot look users up fall back to minimum or last-known authorities, as for API tokens.
- **Anonymous**: With security disabled, or where anonymous really has the permissions, the owner is recorded as `anonymous` and runs as `Jenkins.ANONYMOUS2`.
- **Decision for editors**: Build authority is evaluated for the current user on the resulting hook. An **also start** name that does not resolve counts as "cannot build", so missing and hidden jobs give the same refusal.

## R6. Receiving requests

- **Decision**: An `UnprotectedRootAction` with URL name `webhook` and a nested `CrumbExclusion`, following `jenkins.security.csp.impl.ReportingAction`. The exclusion matches only `^/webhook/[0-9a-f]{32}/?$`.
- **Rationale**: `isSubjectToMandatoryReadPermissionCheck` lets such actions through on controllers without anonymous read. `CrumbFilter` normalizes the path by default, and the anchored pattern stays safe even if that is switched off.
- **Order of checks**: See [receiver.md](./contracts/receiver.md). Unknown hooks are answered before the body is read. A slot in the processing queue is reserved before reading, which also limits how many bodies are held in memory.
- **Known limitation**: `BasicHeaderProcessor` runs earlier, so a request with an invalid `Authorization: Basic` header is answered `401` by Jenkins itself. Documented for senders.
- **Raw body**: Read from the input stream through commons-io `BoundedInputStream`. `CrumbFilter` runs exclusions before it reads parameters. **Verify** with an end-to-end form-encoded test.

## R7. Signatures

- **Body**: HMAC-SHA256 with the secret's UTF-8 bytes, compared with `MessageDigest.isEqual` on decoded 32-byte values. For GitLab, SHA-256 digests of both tokens are compared, so length is not revealed. The proof header must occur exactly once. A hook with no secret still performs a comparison against random bytes and always fails.
- **URL**: `urlKey = HMAC(secret, "jenkins-webhook-url-key-v1")`, then `signature = HMAC(urlKey, hookId + "\n" + canonicalQuery)`. The canonical query is the decoded name-value pairs, sorted by name and percent-encoded again. Repeated names or invalid encoding are rejected.
- **Rationale**: A derived key keeps URL and body signatures from standing in for each other (FR-014). Including the hook ID prevents reuse on another hook that has the same GitLab secret. Signing decoded pairs tolerates proxies that change encoding or order.
- **A URL signature is not proof on its own**. The body proof is always required.
- **Alternatives considered**: `HMAC(secret, query)`: a sender's signed body could equal a query. Signing the raw query: breaks when a proxy re-encodes it.

## R8. JSON parsing and paths

- **Decision**: Parse with `groovy.json.JsonSlurperClassic`, already available through `groovy-all`, after a linear scan that rejects nesting deeper than 200. `JsonPath` is a small hand-written parser for `$`, `.name`, `[n]` and `['name']`. Output is still produced with json-lib or Stapler's exporter.
- **Rationale**: json-lib, used elsewhere in core, is lenient and can reinterpret string values that look like JSON, so a ref named `[x]` might not survive. Mapped values must be exact. The depth scan prevents stack overflow in the recursive parser. **Verify** strictness, trailing content and string fidelity in the first unit tests. If they fail, write a small strict reader rather than add a library.
- **Value rules**: Strings are used as they are, numbers and booleans as plain text, objects and arrays as compact JSON. `null` counts as missing. Truncation is to 4096 UTF-8 bytes on a character boundary.
- **Mapping order**: Several mappings may name the same parameter, and the first path found wins. This lets one GitHub hook serve both `push` and `pull_request`.

## R9. Delivery storage

- **Decision**: One directory per hook, with records named by a server-side sequence number. A small metadata file and a separate encrypted content file are written with `AtomicFileWriter`, and `202` is sent only after both are committed. Layout in [data-model.md](./data-model.md).
- **Encryption**: Content (headers, query, body, mapped values, delivery-supplied callback URL) is encrypted with a `CryptoConfidentialKey`.
- **Rationale**: FR-034 requires sensitive values to be encrypted wherever stored, but they are identified only by mapping, which happens after storage. Encrypting everything removes that gap and lets Redeliver use the original values.
- **Redaction before storage**: Exactly the headers in FR-033, matched case-insensitively and for every preset, plus the URL signature. Any other header or query value that contains the hook's secret is also redacted (SC-007).
- **Masking when shown**: Mapping runs for *every* accepted delivery with a readable body, including filtered and disabled ones, to find sensitive values. The view combines those names with parameters that are sensitive now. If any apply, the body is shown as re-serialized JSON with every scalar containing a sensitive value masked, and says so. Content of a delivery still being processed is not shown.
- **Eviction**: After each accept, remove the oldest finished records beyond the history size, then the oldest finished *content* beyond 200 MB. Records waiting for processing, builds or a callback are never evicted.
- **Rejected attempts**: A 100-entry ring in memory, written at most every 10 seconds and at shutdown, so a flood causes neither unbounded storage nor constant disk writes. Claimed event and ID are cut to 200 characters.
- **Renames**: Paths are resolved from the live job for every operation. Parent directories are created only when a hook is created. If the path has vanished, it is resolved again and retried once.
- **Alternatives considered**: An embedded database: new library. One append-only log: awkward to evict and update.

## R10. Duplicates and crash recovery

- **Decision**: `DeliveryClaims` keeps append-only files per hook, sharded by the first byte of `SHA-256(delivery ID)`. Processing holds a lock for that hook and ID while it:
  1. looks for a live claim, and records `duplicate` if found;
  2. filters and maps, releasing the lock if nothing should start;
  3. appends `STARTING` and forces it to disk;
  4. schedules the builds;
  5. appends `STARTED`, or `RELEASED` if no build started.
- **Rationale**: A simultaneous copy waits for the first one's real outcome, so it is not called a duplicate of a delivery that started nothing (FR-028). Sharding keeps lookups small without holding 72 hours of IDs in memory.
- **After a restart**: A `received` delivery with no claim is processed. One with its own `STARTING` claim becomes `failed` ("Jenkins restarted while starting builds"), and the claim becomes `STARTED`.
- **Expiry**: Claims older than 72 hours are ignored, and removed when a shard is rewritten.
- **Redelivery IDs**: `<root original>-r<n>` with the lowest `n` that has neither a record nor a claim, chosen under the hook lock.
- **Alternatives considered**: Searching the history: evicted too early. One claim file per ID: millions of small files.

## R11. Processing

- **Decision**: A `ThreadPoolExecutor` sized by the administrator setting, with a queue of 10,000 entries (system property `jenkins.webhooks.queueCapacity`). When it is full, or Jenkins is terminating, senders get `503`. Workers run as `SYSTEM` and switch to the owner only for permission checks and scheduling. At startup, waiting deliveries are queued again after jobs and the build queue are loaded.
- **Quiet period**: The job's own (`-1`), as for other triggers.
- **Parameters**: For each `ParameterDefinition` of the job, use the supplied value through `SimpleParameterDefinition.createValue(String)` and `isValid`, or else its default. `scheduleBuild2` adds defaults only when no `ParametersAction` is passed, so they must be filled in here. A supplied value for a definition that cannot be created from text, or one that fails validation, means that job is not started. The reason names the parameter, not the value.

## R12. Tracking builds and sending callbacks

- **Decision**: Store the queue item ID for each started job. `RunListener.onStarted` and `onFinalized` match on `Run.getQueueId()` **and** a correctly bound `WebhookQueueAction`, so replays are not counted. `QueueListener.onLeft` with `isCancelled()` records `ABORTED` with no number. A startup pass checks unfinished entries against the queue and recorded builds, and an entry found in neither becomes `ABORTED`.
- **HTTP**: `ProxyConfiguration.newHttpClientBuilder()` with redirects set to `NEVER`. Up to 5 redirects are followed by hand, with the allow-list checked before each request. 301, 302, 307 and 308 repeat the `POST`. 303 is followed with `GET`.
- **Allow-list**: Exact, case-insensitive host with an optional port. Without a port, only 80 for `http` and 443 for `https` match. There are no wildcards. The parsed `URI` that was checked is the same object that is requested.
- **User-info in a callback URL**: Removed from the request URI and sent as Basic authentication to the original host only, never after a redirect to another origin.
- **Retries**: After 10 s, 60 s and 300 s, on connection errors, timeouts and 5xx. Attempt count and next time are stored, so retries survive a restart. A crash during sending can cause a repeat, so delivery is at least once, and receivers should use `delivery` to recognise repeats.
- **Alternatives considered**: `HttpClient.Redirect.NORMAL`: follows before we can check. Blocking private address ranges: administrators explicitly want internal portals.

## R13. Metrics

- **Decision**: In-memory counters and fixed-bucket histograms in `WebhookMetrics`, shown on a **Webhooks** management page with JSON at `/manage/webhooks/api/json`. Overall/Administer only.
- **Rationale**: Core has no metrics library and none may be added. Values reset on restart, and the page shows since when they were collected.

## R14. User interface

- **Decision**: Server-rendered Jelly using the existing layout components (`app-bar`, tables, cards, `f:` form controls), with separate script files because of core's Content Security Policy. Secrets are rendered only in the response to the `POST` that created them, with `Cache-Control: no-store`.
- **Banner**: Added to `Job/index.jelly` and the experimental job overview, as well as the Webhooks page, because `jobMain.jelly` is included only by `AbstractProject`.
- **Conversion**: Creates a Generic hook with event `trigger` and default mappings. The old token is neither read nor copied. Instructions explain how to replace `buildWithParameters` arguments with a signed URL.
