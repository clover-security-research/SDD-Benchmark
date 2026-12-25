# Research: Inbound Webhook Triggers

Findings come from this repository (Jenkins 2.591) and from provider documentation read on 2026-12-25. Nothing was tested against live provider webhooks.

## R1. Where the endpoint lives

- **Decision**: A new servlet filter, `WebhookFilter`, registered in `core/src/main/resources/META-INF/web-fragment.xml` after `uncaught-exception-filter` and before `authentication-filter`. It handles only `/webhook/<hook-id>` with an optional trailing slash.
- **Rationale**: FR-012 says credentials sent with the call must be ignored. `BasicHeaderProcessor` answers `401` to a bad `Authorization` header before any root action or plugin filter runs. Running earlier also means that no crumb exclusion is needed and no session is touched. The body reaches the filter unread.
- **Alternatives considered**:
  - `UnprotectedRootAction` with `CrumbExclusion`, as `ReportingAction` does: runs after authentication.
  - `HttpServletFilter` extension point: runs in `plugins-filter`, also after authentication and the crumb check.

## R2. Where hooks are stored

- **Decision**: `WebhookJobProperty extends JobProperty<Job<?, ?>>`, with no `@DataBoundConstructor` and no `@Symbol`. `reconfigure` returns the existing instance, so saving the normal configuration form neither changes nor drops hooks.
- **Rationale**: `Job` already persists, loads and exports properties for all job types, including Pipeline. `DescribableList.rebuild` calls `reconfigure(req, null)` when the form has no entry. Without data binding, a Jenkinsfile `properties([...])` step cannot create hooks, which would bypass Item/Configure. Job DSL can still use its raw XML block, which goes through `updateByXml`.
- **Eligible jobs**: `job instanceof ParameterizedJobMixIn.ParameterizedJob` and its parent is a `DirectlyModifiableTopLevelItemGroup`. The second condition excludes generated children such as Multibranch branch jobs, as the spec assumes, without depending on plugins.
- **Alternatives considered**: A `Trigger` (not available for all jobs, and editable from Pipeline); a separate file per job (would not round-trip in `config.xml`, FR-049).

## R3. Enforcing permissions on `config.xml`

- **Decision**: Two layers that share `WebhookPermissions`.
  1. `AbstractItem.updateByXml` unmarshals the submission into a detached object and calls `WebhookSubmissionCheck` before changing `this`. A violation throws `AccessDeniedException`.
  2. `WebhookJobProperty.setOwner`, while `Items.currentlyUpdatingByXml()` is true, compares against `WebhookRegistry` and corrects owner, ID and audit fields. A changed hook that would still violate the rules is disabled.
- **Rationale**: `updateByXml` unmarshals directly over the live job, so throwing later would leave a modified job in memory. The second layer covers create, copy and concurrent updates. During creation it may throw, because `createProjectFromXML` deletes the new directory on failure.
- **Notes**:
  - The first layer runs only if the job has hooks or the XML mentions the property. The second layer catches anything else.
  - `SYSTEM` counts as an administrator, as elsewhere in Jenkins. A hook submitted by `SYSTEM` without an owner has none; it starts nothing until someone takes ownership.
  - Both layers stay active when the feature is switched off.
- **Alternatives considered**: Inspecting the XML text with DOM only (XStream `class` and `reference` attributes can defeat it); `ItemListener.onUpdated` (runs after the change is saved).

## R4. Hook IDs, secrets, copies

- **Decision**:
  - IDs are 128 random bits, base64url (22 characters). Secrets are `jwh_` followed by 256 random bits in base64url. Both use `SecureRandom`.
  - Secrets are `hudson.util.Secret` fields, so existing encryption and `ExtendedReadSecretRedaction` apply.
  - A submitted secret is accepted only in generated form, or for GitLab at 16 characters or more. A missing, redacted or undecryptable value keeps the current secret on an existing hook. On a new hook it is replaced by a new secret and the hook is disabled.
  - Copied hooks get a new ID and secret, belong to the copier and are disabled. The result is saved immediately.
- **Rationale**: An encrypted secret from another controller cannot be decrypted, and `Secret.fromString` would silently treat the ciphertext as the secret itself.
- **Duplicate IDs found at startup** (for example after a crash during copy): the job that has a state directory for that ID keeps it. Others get a new ID and are disabled.

## R5. Signatures

- **Decision**: HMAC-SHA256 with the JDK `Mac`, over the raw body, compared as bytes with `MessageDigest.isEqual`. The GitLab token is compared the same way after hashing both sides, so that length does not leak. An empty secret always fails.
- **Rationale**: Matches GitHub and Bitbucket Cloud documentation, including their published test vectors.
- **Not included**: GitLab 19 introduced a signing token (`webhook-signature`). FR-013 and FR-014 allow only `X-Gitlab-Token`, so it is left as a follow-up.

## R6. Query-string signature

- **Decision**: The last query parameter is `jenkins_signature=sha256=<hex>`. The HMAC-SHA256 uses the hook's secret over the UTF-8 text `jenkins-webhook-query-v1`, a newline, and the raw query string before `&jenkins_signature`. The parameter must appear exactly once and last. A body that starts with `jenkins-webhook-query-v1` and a newline is refused.
- **Rationale**: The fixed prefix and the body rule make body and query signatures impossible to interchange. Senders can compute it with one `openssl` call. Signing the raw text avoids disagreements over encoding.
- **Alternatives considered**: A derived key (harder for senders); signing sorted parameters (error-prone).

## R7. Provider headers

| Preset | Event | Delivery ID, first present wins | Notes |
|---|---|---|---|
| GitHub | `X-GitHub-Event` | `X-GitHub-Delivery` | Same ID on manual redelivery. GitHub does not retry automatically. 10 s timeout |
| GitLab | `X-Gitlab-Event` | `webhook-id`, `Idempotency-Key`, `X-Gitlab-Event-UUID` | See below. 10 s timeout on GitLab.com |
| Bitbucket Cloud | `X-Event-Key` | `X-Request-UUID` | Up to two further attempts on 5xx. Stability of the ID across attempts is **not documented** |
| Generic | body `event`, default `trigger` | `X-Jenkins-Delivery` | |

- **GitLab decision**: GitLab documents `Idempotency-Key` (17.4+) and `webhook-id` (19.0+) as "consistent across webhook retries". It documents that recursive webhooks *share* `X-Gitlab-Event-UUID`. Using the UUID first, as FR-019 states, could drop real events. It remains the fallback for older versions.
- **Bitbucket consequence**: If the ID changes between attempts, a retry after a `503` is harmless, because nothing was accepted. A retry after a lost `202` could start a second build. This cannot be detected and should be noted in the hook page help.
- **Useful side effect**: Answering `202` for filtered and disabled deliveries prevents GitLab from disabling the hook, which it does after repeated 4xx or 5xx answers.

Sources: [GitHub best practices](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks), [GitHub validation](https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries), [GitLab webhooks](https://docs.gitlab.com/user/project/integrations/webhooks/), [Bitbucket payloads](https://support.atlassian.com/bitbucket-cloud/docs/event-payloads/), [Bitbucket webhooks](https://support.atlassian.com/bitbucket-cloud/docs/manage-webhooks/), [Bitbucket troubleshooting](https://support.atlassian.com/bitbucket-cloud/kb/troubleshoot-webhooks/).

## R8. Reading JSON

- **Decision**: A small strict RFC 8259 reader, limited to 100 levels, that keeps the source offsets of each value and the original text of numbers.
- **Rationale**: FR-042 requires masking a sensitive value at its source in the body, which needs offsets. Commit IDs, large numbers and strings such as `null` or `[x]` must arrive unchanged.
- **Alternatives considered**: `json-lib`, already in core, changes such strings and recurses without a limit. Jackson and json-path are excluded by core's Enforcer rules.

## R9. Refs, defaults and special events

- **Decision**: The preset tables are in [delivery-endpoint.md](./contracts/delivery-endpoint.md#presets). A preset default is stored as a mapping with no path and is resolved per event, because a push and a pull request keep these values in different places.
- **Patterns**: `SelectorUtils.matchPath` from Ant, already used in core, with `/` as separator and case-sensitive. It is tried on the full ref and on the short name.
- **Bitbucket pushes with several changes**: the first change whose ref matches is used for filtering and defaults. One delivery starts each job at most once.
- **Deletions**: a push that deletes a ref is `filtered` with the reason "ref was deleted".
- **`ping`**: always `filtered`.

## R10. Parameters

- **Decision**: Values are converted with `SimpleParameterDefinition.createValue(String)` followed by `isValid`. A rejected value skips that target job with a reason. A supplied value for another parameter type, such as a file, also skips the target. Parameters without a supplied value use the job's default.
- **Rationale**: This is the path that `buildWithParameters` uses for simple types. `createValue(CLICommand, …)` for file parameters expects a CLI connection.
- **Limits**: Values are cut to 4 KB of UTF-8 without splitting a character, and the cut is recorded.
- **Repeated query names**: the first value is used.

## R11. Starting builds

- **Decision**: `Queue.schedule2` with a `ParametersAction`, a `CauseAction(WebhookCause)` and a `WebhookBuildAction`. The delay is 0 when the job uses the global quiet period, otherwise the job's own.
- **Owner check**: load the user without creating it, call `getUserDetailsForImpersonation2`, require an enabled and unlocked account, then look up each target *as the owner* and check Item/Build. The lookup covers visibility and the explicit check covers permission.
- **Limitation**: Some security realms cannot look up other users. Jenkins then falls back to the groups from the user's last login, so removal of an account may go unnoticed. The hook page help must say so.
- **Security disabled**: there are no identities, so hooks have no owner and builds run as usual. If security is enabled later, those hooks start nothing until someone takes ownership. With security on, anonymous users cannot own hooks.

## R12. Running as the owner

- **Decision**: `WebhookBuildAction` records hook, delivery and owner ID when the item is queued. A `QueueItemAuthenticatorProvider` with the highest ordinal (the configured ones use 100) returns that owner's authentication. It also applies to sub-tasks through `getOwnerExecutable()`. If the owner cannot be impersonated, it returns `ANONYMOUS`, never `null`, because `null` would fall back to `SYSTEM`.
- **Merging**: `WebhookBuildAction` implements `Queue.QueueAction` and `FoldableAction`. Items merge only if both have the same owner. When they merge, the action keeps links to both deliveries.
- **Rationale**: Without this, a webhook delivery could merge into a queued item that runs as someone else, violating FR-026.

## R13. Duplicates

- **Decision**: Per hook, an in-memory map of claims being stored plus a persistent set of seen IDs. A claim is a `putIfAbsent`. A second copy waits for the first to be stored. If storing fails, the second copy takes the claim.
- **Storage**: one append-only file per day, holding the first 16 bytes of the SHA-256 of the delivery ID and the time. Files are removed after 8 days, which guarantees at least 7. Loaded on the first delivery to a hook.
- **Order**: the delivery is written first, and it contains its ID. At load, the set is rebuilt from the day files *and* the stored deliveries, so a crash between both writes loses nothing. A delivery is pruned only after its day file has been synced.
- **Memory**: about 64 bytes per ID, or 45 MB at 100,000 deliveries a day for 7 days.
- **Alternatives considered**: One marker file per ID (hundreds of thousands of small files); searching the visible history (fails FR-029).

## R14. Delivery storage

- **Decision**: `<job root>/webhooks/<hook-id>/` with one directory per delivery, named by a Jenkins-generated sortable key. Files are written to a temporary name, synced and moved into place. Layout: [data-model.md](./data-model.md#files).
- **Rationale**: Being inside the job directory, history moves with a renamed job, is deleted with it (FR-046), and is not included in copies. Names never contain sender input.
- **Encryption**: body and query are encrypted with a `CryptoConfidentialKey`. They must be stored before Jenkins knows which values are sensitive, so encrypting all of them is the only safe order.
- **Pruning**: history beyond the limit is removed, except for deliveries still being processed or awaiting builds or callback.
- **Rejected calls**: a 100-entry ring in memory, flushed at most every 5 seconds, so unauthenticated traffic cannot cause a write per request. Entries may be lost in a crash, which the spec allows because they are not acknowledged.

## R15. Tracking completion

- **Decision**: `QueueListener.onLeft` detects cancelled items and `RunListener` records builds at start and at `onFinalized`. Results are copied into the delivery, so later deletion of a build does not matter. The overall result uses `Result.combine`. A cancelled item is `NOT_BUILT` with a null build number.
- **Retries**: attempts and the next attempt time are saved. Back-off is 5 s, 30 s and 2 min. After a crash during a request, Jenkins retries because it cannot know whether the receiver got it. Receivers can recognise a repeat by `X-Jenkins-Delivery`.

## R16. Callback destinations

- **Decision**: An internal HTTP/1.1 client. For each hop it:
  1. checks scheme and allowed host,
  2. resolves the name once,
  3. refuses if *any* resulting address is forbidden,
  4. connects to one of those checked addresses,
  5. for HTTPS, performs TLS on that socket with SNI and hostname verification against the original name.
- **Rationale**: The JDK clients resolve the name again on connecting and offer no hook, so a DNS change could defeat the check.
- **Always refused**: loopback, unspecified, link-local, multicast, broadcast, and the metadata addresses `169.254.169.254`, `fd00:ec2::254`, `100.100.100.200` and `168.63.129.16`.
- **Refused unless the host is approved**: RFC 1918, `100.64.0.0/10`, `198.18.0.0/15`, `fc00::/7`, `fec0::/10`. IPv4 addresses embedded in IPv6 (mapped, compatible, NAT64, 6to4) are unwrapped first.
- **Redirects**: at most 3. HTTPS to HTTP is refused. 301, 302, 307 and 308 repeat the `POST`; 303 is followed with `GET`. URL credentials are sent only to their own origin.
- **Proxy**: uses `ProxyConfiguration` and its exclusions. Jenkins resolves and checks the name, then asks the proxy to `CONNECT` to the checked address. If Jenkins cannot resolve the name, the callback is refused, since the address cannot be checked. The proxy's own address is exempt because an administrator set it.
- **Alternatives considered**: `HttpClient` with a check beforehand (open to DNS rebinding); connecting it to an IP address (breaks certificate checks and needs a JVM-wide restricted-header flag).

## R17. Redaction and masking

- **Decision**:
  - The headers in FR-041 and `jenkins_signature` are replaced before storage, for every preset. Any other header or query value equal to the hook's secret is replaced too.
  - Values for sensitive parameters are stored as `Secret`. A value is sensitive if any target job's definition produces a `ParameterValue` with `isSensitive()`.
  - Body and query are masked when displayed: at the mapped path or query name, and at any other scalar equal to a sensitive value. Values of 4 characters or more are also masked inside longer text, in raw, JSON-escaped and URL-encoded form.
  - Sensitivity is the union of what was recorded at processing and what the job and hook define now.
  - If sensitive mappings exist but the body cannot be parsed, or has not been processed, the body is withheld with an explanation.
- **Rationale**: Masking on display lets redelivery use the original value and covers parameters that become sensitive later.

## R18. Converting remote triggers

- **Decision**: `WebhooksAction` contributes a `jobMain.jelly` banner, which core includes on job pages, and the Webhooks page shows the same notice. Removing the old option deletes the top-level `authToken` element and applies the result with `updateByXml`.
- **Rationale**: Neither `ParameterizedJob` nor `AbstractProject` has a public way to clear the token, and Pipeline jobs live in a plugin. `updateByXml` clears omitted fields and works for both.

## R19. Metrics and settings

- **Decision**: In-memory counters for the last 60 minutes, shown on a Manage Jenkins page with a JSON API at `manage/webhooks/api/json`, readable with Overall/SystemRead. Settings are a `GlobalConfiguration` requiring Overall/Administer.
- **Rationale**: Core has no metrics library, and adding one is excluded.
- **System properties**: `jenkins.webhooks.enabled` (default `true`) and `jenkins.webhooks.backlog` (default 1000, not in the UI).

## R20. User interface

- **Decision**: `WebhooksAction extends Tab`, added by a `TransientActionFactory<Job>` and rendered with `l:job-subpage`. It works in both the current and the experimental job page. Dialogs and the one-time secret use a webpack bundle and existing components such as `l:copyButton`.
- **One-time secret**: returned once in the JSON answer to the creating `POST`, with `Cache-Control: no-store`, as API tokens do. It is never rendered by a page.
