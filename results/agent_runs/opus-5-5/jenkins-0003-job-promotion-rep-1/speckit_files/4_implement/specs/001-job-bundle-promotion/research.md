# Research: Job Bundles & Controller-to-Controller Promotion

**Feature**: `001-job-bundle-promotion` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions, so each unknown found while filling the Technical Context was decided here. Every decision is checked against the spec's FRs and against the code already in this repository. Paths are relative to the repository root.

---

## R1. Where the feature lives, and what "folder" means in Jenkins core

- **Decision**: Build the feature in Jenkins core (`core/` module, new package `jenkins.promotion` with sub-packages). Write it against the core abstractions `hudson.model.ItemGroup`, `jenkins.model.ModifiableTopLevelItemGroup` and `hudson.model.AbstractItem`, not against a specific folder class. A "folder" is any `TopLevelItem` that is also a `ModifiableTopLevelItemGroup`; for root imports it is `Jenkins` itself. Production folders come from the `cloudbees-folder` plugin (`AbstractFolder` implements `DirectlyModifiableTopLevelItemGroup`). Tests use `org.jvnet.hudson.test.MockFolder` from the test harness, which already appears in 22 tests under `test/src/test/java`.
- **Rationale**: Jenkins core ships no folder implementation, but `ModifiableTopLevelItemGroup.createProjectFromXML(String, InputStream)` and `AbstractItem.updateByXml(Source)` are already the "by hand" paths for create and update. Reusing them gives G4 (same permissions as doing it by hand) and FR-012 (builds, `nextBuildNumber` and workspace are separate from `config.xml` and stay untouched) without new mechanisms.
- **Alternatives considered**: (a) Building it as a new plugin. Rejected because the user asked for this repository, and because the feature needs core hooks: crumb handling, instance identity, `Items` loading and the CLI. (b) Building it inside `cloudbees-folder`. Rejected because root-level imports and jobs outside folders must also work, and the folder plugin is not in this repository.

## R2. Storing promotion folder settings so that imports can never change them (FR-013, FR-026, Deviation 9)

- **Decision**: Keep promotion settings (source links and the protected flag) in a separate file, `<folder rootDir>/promotion.xml`, read and written through `hudson.XmlFile` and `Items.XSTREAM2`, and owned by the core class `PromotionFolderSettings`. Root-level settings go in `$JENKINS_HOME/promotion/root.xml`. Do not store them as a folder property inside `config.xml`.
- **Rationale**: Bundles carry only `config.xml` files. A setting that is not in `config.xml` cannot be added, changed or removed by an import, whatever the bundle contains, so FR-013 holds by construction. The file moves with the folder on rename or move because it sits inside `rootDir`. Changes go through `SaveableListener.fireOnChange` so that `jobConfigHistory` and audit plugins see them (FR-026 "recorded in the folder's history"), and the same change also writes a `PromotionHistoryEntry` of kind `SETTINGS_CHANGED`.
- **Alternatives considered**: An `AbstractFolderProperty`. Rejected because it lives in `cloudbees-folder`, it is serialised inside `config.xml` (so a bundle could switch it off), and it would need a scrubber on every import.

## R3. Bundle file format

- **Decision**: A ZIP file, media type `application/vnd.jenkins.bundle+zip`, suggested extension `.jenkins-bundle.zip`, format version `1`. Entries:
  - `manifest.json`
  - `items/<seg>/config.xml`, with nested items at `items/<seg>/jobs/<seg>/config.xml`. This mirrors the on-disk `$JENKINS_HOME/jobs` layout that operators already know.
  - `secrets.json`, the secrets envelope (R5/R6).
  - `signature.json`, the source controller's signature over the digests of all other entries (R8).

  Every stored secret inside a `config.xml` is replaced by a placeholder token, `{bundle-secret:s0001}`, or `{bundle-secret-omitted:s0001}` when it was left out (FR-003). The full format is in [contracts/bundle-format.md](./contracts/bundle-format.md).
- **Rationale**: ZIP is inspectable and diffable with standard tools (FR-005). It can be written and read one entry at a time, which avoids memory proportional to bundle size (Assumption "Large exports"), and the JDK reads it with no new dependency (`java.util.zip`). The placeholder tokens contain `-` and `:`, so they can never match `Secret.ENCRYPTED_VALUE_PATTERN` (`\{?[A-Za-z0-9+/]+={0,2}}?`) and cannot be confused with a target-encrypted value.
- **Alternatives considered**: tar.gz, rejected because it has no random access or central directory to check entry counts cheaply. A single XML or JSON document, rejected because it is not streamable and has poor diffability for 312 jobs. A flat `items/0001.xml` numbering, rejected because it does not satisfy "configuration at the item's relative path" (FR-001).

## R4. Finding and protecting secrets inside configurations

- **Decision**: Export serialises each item with `Items.XSTREAM2.toXMLUTF8` (the same call as `AbstractItem.writeConfigDotXml`). It then finds secrets with the same detector that `jenkins.security.ExtendedReadSecretRedaction` uses: element text matching `Secret.ENCRYPTED_VALUE_PATTERN` for which `Secret.decrypt(..) != null`. Each match is replaced with a placeholder.
  - When the exporter holds Item/Configure on that item, the plaintext goes into the in-memory secrets map, which is encrypted before it is written to the ZIP.
  - Otherwise the value is replaced by an "omitted" placeholder, and every other `ExtendedReadRedaction` extension is also applied. The result is the same view that `config.xml` gives that user today (FR-003).

  Import replaces each placeholder with `Secret.fromString(plain).getEncryptedValue()`, which uses the target controller's key, before the XML ever reaches disk or XStream. An omitted placeholder resolves as follows: on **update**, keep the value the target item currently has at the same XPath, if there is one; on **create**, use an empty value. The preview shows this as a warning ("secret not included; existing value kept" or "secret not included; will be empty").
- **Rationale**: This uses exactly the redaction behaviour Jenkins already ships, so there is no new definition of "what a secret is", and plugins that add `ExtendedReadRedaction` keep working. Plaintext exists only in memory, inside the encrypt/decrypt calls.
- **Alternatives considered**: Exporting the encrypted values with the source key. Rejected because the target cannot decrypt them, which is the `secrets/lost-after-copy` problem itself. An XStream converter hook. Rejected because `Secret` instances are not always typed as such in custom converters, while the redaction regex is the battle-tested path.

## R5. Passphrase encryption (FR-004)

- **Decision**: `PBKDF2WithHmacSHA256`, 600,000 iterations, 16-byte random salt, 256-bit key, and `AES/GCM/NoPadding` with a 12-byte random IV and a 128-bit tag. The additional authenticated data (AAD) is the SHA-256 of `manifest.json`, so moving a secrets section to another manifest fails to decrypt. Passphrases are at least 12 characters. They are accepted only from a form field or request body, or from CLI stdin; any `passphrase` query parameter makes the request fail with 400. They are held in a `char[]` that is wiped after use, and they are never logged. A GCM tag failure is reported as "wrong passphrase" (Story 1, scenario 7). When `jenkins.security.FIPS140.useCompliantAlgorithms()` is true, the minimum length rises to 14 characters, consistent with how core handles FIPS password rules.
- **Rationale**: These are the PRD's parameters (kept in the spec) and are available in every JDK 21 or 25 provider, including FIPS providers. Binding the manifest through the AAD prevents cut-and-paste attacks between bundles.
- **Alternatives considered**: Argon2id, which is stronger but would need Bouncy Castle and is not FIPS-approved. scrypt, which is not in the JDK.

## R6. Encrypting secrets "to the target controller" for pulls, handoffs and requests (FR-021, FR-023, FR-027)

- **Decision**: Hybrid encryption to the target's RSA instance identity public key (`InstanceIdentityProvider.RSA.getPublicKey()`). A random AES-256 content key encrypts the secrets map with AES-GCM (same AAD rule as R5). The content key is wrapped with `RSA/ECB/OAEPWithSHA-256AndMGF1Padding`. The envelope records `recipient` (the target's fingerprint, `KeyUtils.fingerprint`) so that a target can say "this bundle is not for this controller".
- **Rationale**: The spec's Assumption "Identity" requires reusing the existing instance identity key pair. RSA-OAEP with SHA-256 is standard and FIPS-approved.
- **Alternatives considered**: ECDH or ECIES, rejected because the instance identity is RSA. A shared secret per link, rejected because it adds key management and needs a secret exchanged out of band.

## R7. Availability of instance identity

- **Decision**: Linked-controller features (Stories 2 and 4) need `InstanceIdentityProvider.RSA` to return a key pair. The `instance-identity` plugin is a split plugin (`core/src/main/resources/jenkins/split-plugins.txt:41`), so it is effectively always present. When it is missing, the source and link screens show "instance identity is not available", and only bundle upload and download (Story 1) works. Signing uploaded bundles is skipped in that case, and the manifest records `"signed": false`.
- **Rationale**: This degrades gracefully without failing Story 1, which needs no identity.
- **Alternatives considered**: Generating a feature-specific key pair. Rejected because it conflicts with the spec's identity assumption and would give a controller two fingerprints.

## R8. Signed target→source requests and replay protection (FR-020, Deviation 8)

- **Decision**: Requests are `POST` with a JSON body that contains `v`, `op` (`tree`, `pull` or `handoff`), `requestId` (a random UUID), `timestamp` (epoch milliseconds), `target` (fingerprint), `audienceFingerprint` (the source fingerprint the folder owner confirmed), `audienceUrl` (the source root URL), `items` (sorted), and `ticket` (handoff only). The signature is `SHA256withRSA` over the exact body bytes, sent in the header `X-Jenkins-Promotion-Signature` (base64), with `X-Jenkins-Promotion-Signer: <fingerprint>`. Signing the raw bytes avoids JSON canonicalisation bugs.

  The source rejects a request when:
  - the signer is unknown or revoked;
  - the signature is bad;
  - `|now − timestamp| > 5 min`, so a far-future timestamp is also rejected;
  - the timestamp is earlier than this controller's start time minus 5 minutes. With the in-memory replay cache this closes the replay window after a restart;
  - the `requestId` has been seen in the last 10 minutes (a bounded in-memory cache, `ConcurrentHashMap` with expiry);
  - `audienceFingerprint` is not this controller's fingerprint;
  - `audienceUrl` does not match `JenkinsLocationConfiguration.getUrl()` after normalisation (scheme and host lower-cased, trailing slash removed), when a root URL is configured;
  - any item lies outside the folders shared with that target.

  Every rejection returns a uniform `403` with a short machine code and no item data. Pull responses are bundles signed by the source (R3 `signature.json`). The target verifies that signature against the pinned public key, which gives "source identity changed" when they differ.
- **Rationale**: This covers every refusal condition in FR-020 and Story 2 scenario 7. Pinning the source key on the target and the target key on the source gives mutual authentication without TLS client certificates.
- **Alternatives considered**: mTLS, rejected because Jenkins is usually behind a reverse proxy that terminates TLS. HTTP Message Signatures (RFC 9421), rejected because it has no JDK implementation and needs more canonicalisation code. A JWT library, rejected because it would be a new dependency.

## R9. Crumb (CSRF) handling (FR-024, FR-025, Deviation 4)

- **Decision**:
  - **Target import, apply, approve and settings endpoints** use `@RequirePOST` and the normal `CrumbFilter`. They are not added to any `CrumbExclusion`. Requests authenticated with an API token are already exempt from crumbs in Jenkins, which serves scripts (FR-014). A browser cross-site POST therefore fails the crumb check and stages nothing. That is stricter than the spec's "at most stage".
  - **Source-side signed endpoints** (`/promotion-source/tree`, `/pull`, `/handoff`) get one narrow `CrumbExclusion` (`PromotionSourceCrumbExclusion`). They carry no session, they authenticate only by signature, and they never act on behalf of a browser user. `/promotion-source/identity` is a GET.
  - **Handoff (Story 4) uses no cross-site POST at all.** The source stores the encrypted bundle under a one-time ticket and redirects the browser with a **GET** to the target, `…/promotion/handoff?source=<fingerprint>&ticket=<id>`. The target, under the signed-in user's session, fetches the bundle from the source with a signed `handoff` request (R8) and stages it privately for that user. Apply is a normal crumb-protected POST.
- **Rationale**: This puts no exemption on the import endpoint (FR-024). FR-025 holds because the target only fetches tickets from sources that some folder has linked; the `source` parameter must match a pinned fingerprint. Login (scenario 4.2) works through Jenkins' existing `from=` redirect after sign-in, because the landing URL is a GET.
- **Alternatives considered**: An auto-submitting cross-site form that POSTs the bundle to the target (the PRD design). Rejected because it needs a crumb exclusion and lets any page stage content.

## R10. Outbound HTTP to sources and SSRF controls (FR-017, Deviation 6)

- **Decision**: All outbound calls go through `ProxyConfiguration.newHttpClientBuilder()`, which applies the configured proxy and no-proxy hosts, with `followRedirects(NEVER)`. The new class `PromotionHttp` then:
  - follows at most 3 redirects itself, only when scheme and host are unchanged (so HTTPS→HTTP is refused);
  - before every hop, resolves the host with `InetAddress.getAllByName` and refuses when any address is loopback, link-local (including `169.254.169.254`), any-local, multicast, IPv6 unique-local `fd00:ec2::254`, or one of the known metadata names (`metadata.google.internal`, `100.100.100.200`). This uses `isLoopbackAddress`, `isLinkLocalAddress` and similar checks;
  - checks an admin-maintained allowlist of hosts and CIDRs in `PromotionConfiguration`, which overrides the address refusal;
  - sets timeouts of 10 s to connect and 30 s per request, or 10 minutes for a pull stream.

  Failures are mapped to the categories `NOT_IDENTITY_PAGE`, `REDIRECT_OTHER_HOST`, `REDIRECT_DOWNGRADE`, `CONNECTION_REFUSED`, `TLS_ERROR`, `TIMEOUT`, `ADDRESS_NOT_ALLOWED` and `HTTP_ERROR`. The UI and JSON show only the HTTP status and the category, never the body.

  The identity endpoint is a new JSON endpoint, `GET <source>/promotion-source/identity`. It returns `{"v":1,"publicKey":…,"fingerprint":…,"rootUrl":…}`. The target also cross-checks the `X-Instance-Identity` header that core already sends.
- **Residual risk (recorded)**: DNS rebinding between the address check and `HttpClient`'s own resolution cannot be fully closed with `java.net.http` without a custom resolver. It is mitigated because responses are never shown to the user, and because only `Item/Configure` folder owners can trigger the fetch. This is noted for the security review.
- **Alternatives considered**: Reusing `ProxyConfiguration.newHttpClient()`, rejected because it follows all redirects. Making the endpoint configurable per link, rejected because it is not needed.

## R11. Staging, apply transaction and crash recovery (FR-011, FR-015, edge cases)

- **Decision**:
  - **Staging**: an upload is streamed to `$JENKINS_HOME/promotion/staging/<stagingId>/bundle.zip` through the existing commons-fileupload2 multipart support (`StaplerRequest2.getFileItem2`) or the CLI stdin. Limits are enforced while copying: max bundle bytes, then a central-directory entry count of at most 10,000, then the real inflated bytes, counted per entry and in total, capped at 10× the limit. Paths are validated (R12). Decrypted secrets are re-encrypted with a new `CryptoConfidentialKey("jenkins.promotion.staging")` and stored with the stage, so the passphrase is never kept. The stage records its owner's user ID; only the owner, or Overall/Administer, can view, apply or cancel it. A periodic job (`AsyncPeriodicWork`, hourly) deletes stages older than the retention (default 24 h).
  - **Apply**: one global `PromotionApplyLock` holds per-item-path locks in a `ConcurrentHashMap<String, ReentrantLock>`. The import takes the locks of every touched path, sorted, with `tryLock(30 s)`. A timeout fails with "item is being changed by another import" and does not interleave. Before the first write, a journal `$JENKINS_HOME/promotion/journal/<importId>/` records `state=APPLYING`, a copy of each to-be-updated `config.xml`, and the list of paths to be created. Items are applied parents first: `createProjectFromXML` for creates and `updateByXml` for updates. Both run under `ACL.as2(actingUser)`, so core does its own permission checks again in addition to ours. On any exception, rollback runs in reverse order under SYSTEM: created items are deleted, updated items get their saved `config.xml` back through `updateByXml`, and the journal is marked `ROLLED_BACK`. Success marks it `COMMITTED`, and the journal is deleted after the history is written.
  - **Crash recovery**: `@Initializer(after = InitMilestone.PLUGINS_STARTED, before = InitMilestone.JOB_LOADED)` scans journals. For any in `APPLYING`, it restores the saved `config.xml` files on disk, deletes the created item directories (those directories were created by this import, as the journal records), and writes a failed history record, which is attached after jobs load.
- **Rationale**: This reuses core's create and update paths and their permission and descriptor checks, and needs no new storage engine. Running recovery before `JOB_LOADED` means half-applied items are never loaded.
- **Alternatives considered**: Building the whole tree in a temp directory and renaming it into place. Rejected because Jenkins holds items in memory, and a directory rename bypasses item loading and listeners. Accepting a partial apply. Rejected by FR-011.

## R12. Path and name validation (FR-008)

- **Decision**: Every ZIP entry name must match `^(manifest\.json|secrets\.json|signature\.json|items/[^/]+(/jobs/[^/]+)*/config\.xml)$` after the following checks. Entries are rejected if they contain `\`, `:` (drive letters), a leading `/`, `.` or `..` segments, NUL, a directory flag with content, or a non-zero Unix symlink mode in the extra fields (`(externalAttributes >> 16) & 0170000 == 0120000`). Each segment must pass `Jenkins.checkGoodName` and the target's `ProjectNamingStrategy`. Manifest paths must match the entry set exactly, one-to-one. Extraction resolves each destination with `Path.normalize()` and asserts `startsWith(stagingDir)`.
- **Rationale**: This is defence in depth against zip-slip and keeps names consistent with the names Jenkins accepts by hand.
- **Alternatives considered**: Validating only the manifest. Rejected because entry names alone can escape the staging directory.

## R13. Preview computation and checks (FR-009, FR-006)

- **Decision**: For each manifest item, `PreviewService` does the following:
  1. **Resolves the destination**: the import folder's full name plus the relative path. It looks the item up with `Jenkins.getItemByFullName` as SYSTEM, then filters by what the user can discover. This avoids an existence oracle: an item the user cannot see is reported as "no permission" only if it blocks, using the same wording as for any other permission failure.
  2. **Classifies the row**: **create**, **update**, **unchanged** (byte-equal after the target's own canonical re-serialisation), **conflict: type differs**, **no permission** (FR-010), or **cannot import: missing plugin X**. A missing plugin is found from the `plugin="name@version"` attributes in the XML and from `Items.XSTREAM2` class resolution, through a dry unmarshal in a throwaway context that only resolves classes and does not attach the item.
  3. **Produces the diff**: a side-by-side line diff of the current target `config.xml` (redacted with `ExtendedReadRedaction`) against the incoming XML, with secrets shown as `••••`. The diff uses a small built-in Myers diff (`jenkins.promotion.diff.LineDiff`), capped at 20,000 lines per side, with a "diff too large" fallback.
  4. **Runs reference checks** through the new extension point `BundleReferenceInspector`. Core ships `PluginVersionInspector` (missing plugin is blocking, older version is a warning; Assumption 1), `LabelExpressionInspector` (an `<assignedNode>` label that matches no node and no cloud gives a warning) and `CredentialsIdInspector`. The last one collects `credentialsId` element values and asks the new extension point `CredentialsIdResolver`; with no resolver installed, it reports "credential IDs could not be checked". The `credentials` plugin is expected to contribute a resolver in a follow-up, outside this repository, and tests use a `@TestExtension`.
  5. **Checks protection**: if any destination path is at or under a folder whose `PromotionFolderSettings.protected` is true, the whole import becomes a request (FR-027, edge case "nested protected subfolder").
- **Rationale**: Core has no credentials model, so an extension point is the only clean way to meet FR-006 from core. The diff is small enough to write in house, which avoids a new dependency for about 150 lines of code.
- **Alternatives considered**: Adding `java-diff-utils`. Rejected for a small feature to avoid growing core's dependency set. A client-side JavaScript diff. Rejected because it sends full configurations to the browser, while server-side rendering keeps redaction in one place.

## R14. Folder-level permission settings in bundles (edge case "Bundle from an untrusted origin …", FR-010)

- **Decision**: Add the extension point `BundleImportGuard` with `List<BlockingReason> check(Item existingOrNull, String currentXml, String incomingXml, Authentication auth)`. Core ships `ViewChangeGuard`. When the folder's `<views>` differ and the item is a `ViewGroup`, it requires `View.CONFIGURE`, `View.CREATE` and `View.DELETE` as needed for the views added, changed or removed. Authorization plugins (for example matrix-auth's folder property) are expected to contribute a guard that requires the permission their UI requires. Core's own promotion settings are outside `config.xml` (R2), so they are never at risk.
- **Rationale**: Core cannot know plugin-specific permission properties. An extension point keeps "same as by hand" open to those plugins.
- **Alternatives considered**: Stripping all `<properties>` from folder updates. Rejected because it breaks the requirement that folder settings are updated.

## R15. Promotion requests: content fingerprint and re-check at apply (FR-027 to FR-031, Deviation 5)

- **Decision**: A request stores its own copy of the bundle (`$JENKINS_HOME/promotion/requests/<id>/bundle.zip`), with the secrets envelope re-encrypted to this controller's identity (R6), and stores the preview. The **content fingerprint** is SHA-256 over a canonical stream: the sorted `(path, sha256(config.xml with placeholders))` pairs, then the sorted `(secretId, HMAC-SHA256(k, plaintext))` pairs. `k` is a `HMACConfidentialKey("jenkins.promotion.request")`. This makes the fingerprint stable across re-encryption, while it still changes when any secret changes, and it reveals nothing about the secrets.

  Approval records `approvedFingerprint`. At apply time, for linked sources only, the controller re-pulls the same item list and compares fingerprints. If they differ, the request returns to OPEN, stores the new content, clears the approval and sets the notice `SOURCE_CHANGED`. If the source items have gone, the request moves to FAILED with the reason. If the link is revoked, the request moves to FAILED with "source link revoked".

  Self-approval is refused by comparing `User.idStrategy().equals(requesterId, approverId)`, which gives the same answer whatever the authentication method (edge case "second account or API token" refers to the same user ID).

  Expiry is enforced by `PromotionRequestExpiry` (`AsyncPeriodicWork`, every 15 minutes) and is also checked lazily at approve time.
- **Rationale**: This makes "exactly the content reviewed" (FR-029) checkable without keeping plaintext secrets.
- **Alternatives considered**: Hashing the ciphertext. Rejected because it changes on every re-encryption, which would cause false "source changed" notices. Hashing the plaintext with SHA-256. Rejected because low-entropy secrets could be guessed offline from the fingerprint, which is shown in the UI.

## R16. History and audit (FR-033, FR-034)

- **Decision**: Per-item history lives in `<item rootDir>/promotion-history/` as an index file plus one entry file per import, with the diff in `entry-<n>.diff.xml`. Retention is the last 100 entries, which is configurable. The history is exposed as a `TransientActionFactory<AbstractItem>` action `promotion-history` (Item/Read for metadata; manifest and diff require Item/ExtendedRead and are checked in the view and the API getters). The new extension point `PromotionListener` gets `onRequested`, `onApproved`, `onApplied`, `onFailed` and `onExpired`, with a `PromotionEvent` (items, acting user, requester, approver, source). Calls go through `jenkins.util.Listeners.notify`, so one failing listener does not break the others. The existing `ItemListener` and `SaveableListener` events still fire naturally from `createProjectFromXML` and `updateByXml`.
- **Rationale**: Storing history in the item directory keeps it with the item through rename and move, and core's audit-trail plugin pattern is listener-based.
- **Alternatives considered**: A central database. Rejected because Jenkins has no database.

## R17. Metrics and logging (FR-036)

- **Decision**: `PromotionStatistics` keeps `AtomicLong` counters (bundles exported, imports created, imports updated, pulls, requests opened, approved and expired) and a running preview-to-apply duration (count, sum and max). Counters are in memory and reset on restart. They are exposed read-only to administrators at `manage/promotion/api/json` and through public getters, so the `metrics` plugin can bridge them. Logging uses `java.util.logging` loggers `jenkins.promotion.*`, with FINE for import steps and signature checks. A unit test asserts that no log record contains the test passphrase or any secret plaintext.
- **Rationale**: Core has no metrics library, and this is the lightest option that the metrics plugin can still read.
- **Alternatives considered**: Adding Dropwizard Metrics to core. Rejected because it would be a new dependency.

## R18. User interface technology

- **Decision**: Server-rendered Jelly views under `core/src/main/resources/jenkins/promotion/**`, using `<l:layout>`, `<f:form>` and the design-library components already in core (cards, tables, `l:icon`, notice). Small JavaScript lives in `src/main/js/pages/promotion/` for the source tree picker and the diff toggles. It is bundled by the existing webpack config (`webpack.config.js` entry) and uses no inline scripts, to stay CSP-compatible (`jenkins.security.csp`). Strings go in `Messages.properties` and `*.properties` files for i18n.
- **Rationale**: This matches how every other core page is built.
- **Alternatives considered**: A new SPA or React UI. Rejected because there is no precedent for it in core.

## R19. CLI design (FR-002, FR-005, FR-007, FR-014, FR-032)

- **Decision**: New `CLICommand` extensions in `jenkins.promotion.cli`, registered with `@Extension`:
  - `export-bundle ITEM… [--include-secrets] [--passphrase-stdin]`, which writes the bundle to stdout.
  - `import-bundle FOLDER [--apply] [--passphrase-stdin] [--format json|text]`, which reads the bundle from stdin.
  - `bundle-inspect [--passphrase-stdin] [--show-secrets]`.
  - `list-promotion-requests FOLDER [--state S]`.
  - `approve-promotion-request FOLDER ID`.

  Because the Jenkins CLI has one stdin, `--passphrase-stdin` means that **the first line of stdin is the passphrase** and the rest is the bundle, for import and inspect. For export, stdin is the passphrase alone. Passphrases are never accepted as arguments, because arguments can appear in process lists and logs. `import-bundle` without `--apply` is a dry run: it prints the preview and stages nothing.
- **Rationale**: This meets the "body/stdin only" rule (FR-004) inside the limits of the CLI transport.
- **Alternatives considered**: `--passphrase-file`. Rejected because CLI commands run on the controller, so the file would be a controller path, which is confusing and a file-read risk.

## R20. Testing strategy

- **Decision**:
  - **Unit tests** in `core/src/test/java/jenkins/promotion/**` (JUnit 5) cover crypto round-trips and tamper detection, zip validation (slip, symlink, bomb and entry-count fixtures generated in the test), placeholder substitution, signed-request verification (expired, future, replay, wrong audience, revoked), the SSRF address classifier, the line diff, the fingerprint stability rule and the request state machine.
  - **Functional tests** in `test/src/test/java/jenkins/promotion/**` use `JenkinsRule`, `MockFolder`, `MockAuthorizationStrategy` and `JenkinsRule.WebClient` with API tokens. They cover every acceptance scenario.
  - **Two-controller tests** for Stories 2 and 4 use `RealJenkinsRule`, already used in 4 core tests, so that two controllers with distinct identities run side by side. Loopback is allowlisted through `PromotionConfiguration` in those tests.
  - **The CSRF test** POSTs without a crumb using a session cookie and asserts that nothing is staged.
  - **The restart test** uses `JenkinsSessionRule` and a fault-injection hook (`@Restricted(NoExternalUse)` static failure point) to kill apply mid-way, then asserts the restore.
  - **The performance smoke test** (SC-004) uses a 312-job generated bundle and asserts preview < 60 s and apply < 300 s. It is tagged and runs in the `all-tests` profile only.
- **Rationale**: This follows CONTRIBUTING.md (unit tests plus the `test` module) and the existing harness rules.

## R21. Permissions summary (FR-010, FR-019, FR-028, FR-037)

- **Decision**: No new `Permission` objects are added; existing permissions are reused exactly as the spec states. Export needs Item/ExtendedRead (secrets need Item/Configure per item). Import into a folder needs Item/Create on the direct parent, Item/Configure for updates, and View permissions for view changes. Root import needs Overall/Administer. Managing sources and the protected flag needs Item/Configure on the folder. Browsing and pulling need Item/Create on the folder. Approval needs Item/Configure on the protected folder plus FR-010 for every touched item, and the approver must not be the requester. Trusted targets need Overall/Administer on the source. Actions are only contributed when the permission holds (`TransientActionFactory` returns an empty list otherwise, and the views check again).
- **Rationale**: This is G4. New permissions would mean users could do something through promotion that they cannot do by hand.
