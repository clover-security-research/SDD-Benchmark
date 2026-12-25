# Research: Job Bundles & Controller-to-Controller Promotion

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

Every NEEDS CLARIFICATION from the plan's Technical Context is resolved below. Each entry gives the decision, its rationale, and the alternatives considered. Facts about the codebase were checked by reading the source at this commit (`013d202165`). Items marked **Verify in build** are assumptions to confirm when the code is first compiled, before tasks depend on them.

## R0 — Constitution gates

- **Decision**: No ratified constitution exists. Gates come from `CONTRIBUTING.md`, `Jenkinsfile`, `pom.xml` and the spec's non-negotiable requirements.
- **Rationale**: `.specify/memory/constitution.md` still contains the template placeholders (`[PRINCIPLE_1_NAME]` and so on).
- **Alternatives considered**: Stopping until a constitution is written (rejected: the run is unattended, and the repository's conventions are enough to gate on). Inventing principles (rejected: would be unratified policy).

## R1 — Where the code lives

- **Decision**: New package `jenkins.bundle` in the existing `core` module, with resources under `core/src/main/resources/jenkins/bundle/`.
- **Rationale**: The feature uses core-only internals: `Item`/`ItemGroup` and their permissions (`Item.CREATE`, `Item.CONFIGURE`, `Item.EXTENDED_READ` in `core/src/main/java/hudson/model/Item.java`), `hudson.util.Secret` and `jenkins.security.ConfidentialStore`, `InstanceIdentityProvider` (`core/src/main/java/jenkins/model/identity/`), and `ProxyConfiguration`. Core also ships `ModifiableTopLevelItemGroup.createProjectFromXML` and `AbstractItem.updateByXml`, which the import needs.
- **Alternatives considered**: A separate plugin (rejected: would need core internals through restricted or unstable APIs and would ship separately from the LTS baseline, which the spec names as the release constraint). A new Maven module (rejected: no need; the existing `core` module is where similar subsystems such as `jenkins.security` live).

## R2 — Folder model and where folder settings are stored

- **Decision**: Folder settings (protected mark, source links, trusted controllers) live in a `bundle-settings.xml` file in the folder's own root directory. The file is read and written through `FolderBundleSettings`. Root-level (Jenkins instance) settings use `$JENKINS_HOME/bundles/`.
- **Rationale**: In this repository, `ItemGroup` is an interface (`core/src/main/java/hudson/model/ItemGroup.java`) that exposes `getRootDirFor(child)` but not a root directory of its own. The folder implementation (`com.cloudbees.hudson.plugins.folder.Folder`, `cloudbees-folder` plugin) is not part of this repository. The feature must therefore work for any `ItemGroup` that is also an `Item` (which has `getRootDir()`), and for the Jenkins root (`Jenkins.getRootDir()`). Storing settings as a file in that directory works without depending on the folder plugin's classes.
- **Alternatives considered**: A `JobProperty`-style property (rejected: folders have no properties in core, and job properties would not apply to folders). Storing settings in the global configuration (rejected: they must follow the folder when it moves, and FR-032 binds them to Item/Configure on the folder).
- **Risk**: For a folder implemented by a plugin, the settings file must survive a folder move. Verify in build how `Items.move` handles unknown files in a moved item's root directory.

## R3 — Bundle container and manifest format

- **Decision**: A ZIP archive (`application/zip`, extension `.jenkinsbundle.zip`) containing:
  - `manifest.json`: format version, source address, source identity fingerprint, exporting user, export time, plugin versions referenced, item list with relative paths and types, and the protection mode (`passphrase` or `target-key`).
  - `items/<relative-path>/config.xml` for each job and `folders/<relative-path>/config.xml` for each folder, with secret values replaced by placeholders.
  - `secrets.enc`: all secret values, encrypted (R4 or R5).
  - Full details in [contracts/bundle-format.md](contracts/bundle-format.md).
- **Rationale**: ZIP lets a 300-item tree stream as separate entries without holding all of it in memory, and operations staff can open it with standard tools (FR-004). The manifest is JSON because `net.sf.json` is used across core (119 source files), and no JSON library is used less. Each item stays in Jenkins' own XML configuration format, so the same importer handles it.
- **Alternatives considered**: One large XML document (rejected: all items in memory, and no standard inspection tools). Tar (rejected: no standard encryption story to pair with, and ZIP is what Jenkins already uses for archives). A custom binary format (rejected: FR-004 requires documentation and tool-based inspection).

## R4 — Passphrase protection for manual export and import

- **Decision**: Derive a 256-bit key with PBKDF2-HMAC-SHA256 (600,000 iterations, 16-byte random salt, stored in `manifest.json`). Encrypt `secrets.enc` with AES-256-GCM (12-byte random nonce, 128-bit tag). Verify the passphrase by the GCM tag: a wrong passphrase fails authentication before any item is written (FR-013).
- **Rationale**: PBKDF2 and AES-GCM are in the JDK (`javax.crypto`), with no new dependency. 600,000 iterations follows OWASP's current guidance for PBKDF2-HMAC-SHA256. GCM detects a wrong key and tampering with a single check, which satisfies US4 scenario 3.
- **Alternatives considered**: Argon2 or scrypt (rejected: not in the JDK, so a new dependency). A plain AES-CBC with a separate MAC (rejected: more moving parts, no advantage). Storing the passphrase or a verifier hash (rejected: FR-012 forbids storing it).

## R5 — Protection to a target controller's identity for linked pulls

- **Decision**: For a pull, the source generates a random 256-bit content key, encrypts `secrets.enc` with AES-256-GCM under it, and wraps the content key with RSA-OAEP (SHA-256 MGF1) to the target's public key. The target's public key comes from the link's trusted controller record, and the target's key pair is the controller's own identity (`InstanceIdentityProvider`, RSA).
- **Rationale**: FR-019 asks for secrets protected to the target identity, so no passphrase is typed. Reusing the identity key pair is what the spec's Assumptions ask for. RSA-OAEP is the standard key-wrap primitive available in the JDK.
- **Alternatives considered**: Encrypting with the target's `ConfidentialStore` key directly (rejected: that key is local to the target and the source cannot use it). Sending the content key over TLS only (rejected: FR-019 requires protection to the target's identity, not just the transport).
- **Verify in build**: The default identity provider generates an RSA key pair (`InstanceIdentityProvider.RSA` is listed in `core/src/main/java/jenkins/model/identity/InstanceIdentityProvider.java`). Confirm the key size and that a fresh install has one.

## R6 — Finding and re-protecting secret values

- **Decision**: A secret in a stored configuration is any element whose text matches `Secret.ENCRYPTED_VALUE_PATTERN` and for which `Secret.decrypt(text)` returns non-null under the exporting controller's `ConfidentialStore`. On export the plaintext goes into `secrets.enc`, and the XML gets a placeholder element `{bundle-secret:<n>}`. On import, each placeholder is replaced with `Secret.fromString(plaintext).getEncryptedValue()` under the target's own store (FR-012, FR-019).
- **Rationale**: Jenkins already stores every password field as a `Secret` (`hudson.util.Secret`, with `AUTO_ENCRYPT_PASSWORD_CONTROL` on by default), so detection uses the same encrypted-value format and key that Jenkins itself uses. A non-secret string that happens to look like `{...}` does not decrypt, so it is not treated as a secret. Re-protection on apply satisfies "secrets work on the target without re-entry" (SC-003).
- **Alternatives considered**: A list of known field names (rejected: it misses plugin-defined secret fields). Going through XStream during export (rejected for now: the XStream secret converter is the authoritative path, but the config XML is already in its final form, so the DOM route is simpler; revisit if the decrypt check misses fields in a plugin trial).
- **Verify in build**: Confirm that `Secret.decrypt` returns null (and does not throw) for plain text that matches the pattern, and that plugin-specific secret fields are stored in the same encrypted form.

## R7 — Credential IDs (FR-005)

- **Decision**: `CredentialReferences` lists the values of known credential-reference elements (`credentialsId`, and `credentialId` inside the same parent) found in the configuration. For each ID it checks whether a credential with that ID exists on the target, using the `Credentials` extension point when the credentials plugin is present (looked up through `ExtensionList`, never as a hard dependency). If it is absent, every ID is reported as unknown and the import is not blocked (spec Edge Cases).
- **Rationale**: Core has no credentials store, so the reference lookup must be optional. Element names follow Jenkins' own convention for credential fields.
- **Alternatives considered**: Hard dependency on the credentials plugin (rejected: core must stand alone and the spec excludes system credential stores). Treating every string as a possible reference (rejected: too noisy for the preview).
- **Risk**: Plugins may use other element names. The preview can miss those references; that is an accepted limitation, to be documented in the help page.

## R8 — Preview comparison and masking

- **Decision**: For each item, the exporter's configuration (with placeholders) and the target's current configuration are normalised (parse XML, drop whitespace-only text, sort nothing, compare the serialised DOM). Equal means "unchanged". For a changed item, `ConfigDiff` produces a side-by-side line diff in which every secret value is replaced by a fixed mask (`••••••••`) before diffing, so a secret change shows as "value changed" without revealing either value.
- **Rationale**: "Unchanged" must be exact so that a second apply reports "unchanged" for every item (spec Edge Cases). Masking before diffing means masked values can never leak through the diff or the history.
- **Alternatives considered**: Byte equality of the XML (rejected: Jenkins re-serialises configurations, so the same item can differ in whitespace). Diffing unmasked values and masking the output (rejected: the mask is applied after the diff is computed, so it is one bug away from a leak).

## R9 — All-or-nothing apply (FR-011)

- **Decision**: Apply runs in phases:
  1. Validate: parse every item and check it can load (`Items.XSTREAM2`, `ModifiableTopLevelItemGroup.createProjectFromXML` onto a temporary name, then delete it) before anything is written.
  2. Snapshot: store the current `config.xml` bytes of every item to be updated, and record the names of items to be created.
  3. Write: updates use `AbstractItem.updateByXml`, creates use `createProjectFromXML`, and missing folders on the path are created first.
  4. On any error, restore each snapshot with `updateByXml`, delete the items created by this import, and mark the import failed.
- **Rationale**: Validation catches the common failure (a configuration that cannot load) before any write. The snapshot and restore covers the rest. Spec Edge Case 1 requires that no item from a failed import is left applied.
- **Alternatives considered**: A database transaction (not available: Jenkins stores configuration as files). Writing to a temporary directory and renaming (rejected: `updateByXml` must go through Jenkins so that listeners and saveables run).
- **Verify in build**: `updateByXml` runs `ItemListener` callbacks and saves the item. Confirm that a restore through the same path does not trigger a second "updated" audit event for the failed import.

## R10 — Keeping build history and build numbers on update (FR-010)

- **Decision**: Updates only replace `config.xml`. Builds, `nextBuildNumber` and workspaces live in the item's root directory and are not touched.
- **Rationale**: That is how Jenkins already separates configuration from build records. Creates start from the target's default (the Assumptions decision for PRD §12.1).
- **Verify in build**: Confirm that `updateByXml` writes only `config.xml` (SC-002 depends on it).

## R11 — Staging and retention (FR-036)

- **Decision**: Each import or preview writes its bundle and parsed state to `$JENKINS_HOME/bundles/staging/<id>/`. A `PeriodicWork` (hourly) removes staging directories older than the retention period (default 24 hours) and any directory whose import has been applied or failed.
- **Rationale**: Staging is the only copy of the uploaded bundle between preview and apply. Jenkins uses `PeriodicWork` for this kind of cleanup (`hudson.diagnosis.HudsonHomeDiskUsageChecker` and similar).
- **Alternatives considered**: Keeping staging in memory (rejected: a 200 MB bundle across requests and restarts). Deleting only on apply (rejected: FR-036 requires the time limit too).

## R12 — Pull transport, signing and replay (FR-018)

- **Decision**: The target signs each pull request with its identity private key (`SHA256withRSA`) over a canonical string: method, path, timestamp (ISO-8601, UTC), SHA-256 of the body, and the target's fingerprint. The source accepts a request only if all of these hold: the timestamp is within ±5 minutes of its clock, the signature verifies against a trusted controller record with the same fingerprint, and the (fingerprint, timestamp, body-hash) tuple has not been seen within the window (a small in-memory cache). Outbound requests use `ProxyConfiguration.open(URL)`.
- **Rationale**: The source has no per-user identity for a pull (FR-018), so the signature is the authentication. The replay cache closes the gap that a 5-minute window alone leaves open. `ProxyConfiguration.open` is the codebase's standard outbound path (`core/src/main/java/hudson/ProxyConfiguration.java`), so it honours the proxy settings the spec says to reuse.
- **Alternatives considered**: HTTP basic or API tokens (rejected: no shared secret is set up, and FR-019 asks for identity-based trust). Mutual TLS (rejected: the spec's identity model is the controller key pair, and TLS client certificates would be a new deployment step).
- **Verify in build**: That `ProxyConfiguration.open` and the existing crumb handling let a server-to-server POST reach an `UnprotectedRootAction` without a crumb (see R13).

## R13 — Source endpoint and CSRF exclusion

- **Decision**: The source exposes `SourceEndpoint` as an `UnprotectedRootAction` under `/bundle-source/` (identity page and pull). `BundleApiCrumbExclusion` (an `ApiCrumbExclusion`) exempts only these exact paths from the crumb check: the pull path and the handoff-staging path (R14). The signature check replaces the crumb for pulls.
- **Rationale**: The target's server-to-server POST cannot carry a browser crumb. The exemption is limited to two paths, as the spec requires for the staging step (Assumptions, PRD §6.2).
- **Alternatives considered**: Disabling CSRF protection for all of `/bundle*` (rejected: the spec limits the exemption to staging). Requiring the source admin's session (rejected: FR-018 says the user needs no account on the source).

## R14 — Browser handoff ("Promote to…", FR-020 and FR-021)

- **Decision**: "Promote to…" on the source asks the source for a one-time handoff token bound to the signed-in user, the item list and the destination's fingerprint. The source's page then auto-submits a form (POST) to the destination's staging endpoint, with the source address and the token. The destination verifies the source's identity against its own link record, fetches the bundle from the source's handoff endpoint using the token (single use, five-minute lifetime), and stages the preview. The destination's staging endpoint can only create a staged preview. It has no apply path, and the browser is sent to the destination's `Staged/index.jelly` page, which requires sign-in before showing Apply.
- **Rationale**: This keeps the spec's rule that nothing is applied from a cross-site form (FR-021). The bundle is fetched by the destination server rather than sent through the browser, because a bundle can be up to 200 MB and form posts cannot carry that. The token (not the browser session) is the authorisation for the fetch, so the design works even if the browser does not send the source's session cookie on a cross-site POST.
- **Alternatives considered**: Putting the whole bundle in the form (rejected: size). A GET redirect with query parameters (rejected: FR-003 bans the passphrase in URLs, and the token would appear in logs and history). Letting the browser fetch the bundle and post it (rejected: the destination's staging endpoint would then receive up to 200 MB from the browser, and the source's token check would not protect it).
- **Verify in build**: Cross-site POST and cookie behaviour. The destination may not receive the user's session cookie on a cross-site POST (SameSite). That is acceptable because staging does not require a session and Apply requires sign-in. Confirm the destination's "sign in, then show preview" redirect works (US2 scenario 2).
- **Risk for security review**: The destination fetches from the source on the strength of the handoff token. It must verify the token's signature against the source's identity (the fingerprint from the destination's link record). A token minted for one destination must not be accepted by another (bind it to the destination fingerprint).

## R15 — Permissions (FR-002, FR-032, FR-034)

- **Decision**:
  - Export of an item requires `Item.EXTENDED_READ` on that item; a folder export includes only the items the user can `EXTENDED_READ` (FR-002, and the spec's Assumption on secret-bearing export).
  - Import and promotion into a folder require `Item.CREATE` on that folder (create or update items).
  - Managing links, trusted controllers and the protected flag requires `Item.CONFIGURE` on the folder. Accepting a trusted controller on a source requires administrative rights on that controller (FR-033).
  - Actions carried out with an API token are attributed to the token's user (FR-034), because the existing API token filter sets the authenticated user.
- **Rationale**: Reuses Jenkins' own permission model, with no new roles (Assumptions). `Item.EXTENDED_READ` already exists (`Item.java`), and the spec's Assumption calls for it.
- **Alternatives considered**: Requiring `Item.CONFIGURE` for export (rejected: the spec fixes export at a read-level right, and the security decision is flagged for review, not changed here).

## R16 — Protected folders and promotion requests (FR-022–FR-028)

- **Decision**: `PromotionService` enforces the state machine in [data-model.md](data-model.md). Approval is refused when approver equals requester. The approval records the previewed content hash (SHA-256 over the canonical item configurations). Apply, when the source is linked, re-reads the items from the source, and if the hash differs, the request returns to `open` with the new preview. Apply re-checks the requester's and approver's rights, the folder's protected state and the link's trust status (FR-028). Expiry is checked when a request is read and by the periodic cleanup.
- **Rationale**: Content-hash binding is the spec's decision for the G5/FR-16 conflict. Re-checking rights at apply time is required by FR-028 and by Edge Case "rights removed between preview and apply".
- **Alternatives considered**: Approval valid while the item list is unchanged (rejected: that is the PRD behaviour the spec overrides).

## R17 — Export and import size limits (FR-006)

- **Decision**: Export sums the configuration sizes before writing the ZIP and refuses if the total exceeds the limit (default 200 MB, `BundleSettings`). Import reads the upload into a file through a bounded copy that stops at limit+1 bytes and refuses. Both refusals name the limit in the message.
- **Rationale**: "Refused up front … before writing or returning any content" (FR-006, US5 scenario 3). Compressed size is not known until written, so the check uses the uncompressed total, which is a conservative upper bound.
- **Alternatives considered**: Checking the compressed size after writing (rejected: content may already have been returned).

## R18 — Audit and metrics (FR-031, FR-037)

- **Decision**: `BundleAuditListener` is an `ExtensionPoint` with `onEvent(BundleEvent)` for exports, imports, pulls and approvals. `BundleMetrics` keeps counters for exports, imports (created and updated), pulls, and requests (opened, approved, expired), and the preview-to-apply duration samples to compute a median. Counters are persisted in `$JENKINS_HOME/bundles/metrics.xml`.
- **Rationale**: Matches the spec's extension-point requirement and needs no new dependency.
- **Alternatives considered**: Using the Jenkins metrics plugin (rejected: not in core).

## R19 — Global settings (FR-035)

- **Decision**: `BundleSettings extends GlobalConfiguration` with the max bundle size, staging retention and request expiry, in one "Bundles" section of Configure System.
- **Rationale**: "A single settings area" (FR-035) matches `GlobalConfiguration`, which is how core exposes that.

## R20 — Testing approach

- **Decision**:
  - Unit tests (`core/src/test/java/jenkins/bundle/`): crypto round-trip and wrong-passphrase rejection, placeholder substitution, secret detection with and without `Secret` values, masking in diffs, ZIP layout and size limits, request state machine, and the remote client against a `com.sun.net.httpserver` stub.
  - Integration tests (`test/src/test/java/jenkins/bundle/`, `JenkinsRule`): export/import round-trip, update keeps build numbers, all-or-nothing rollback, permission checks, protected folder requests, handoff staging, retention and expiry.
  - Two-controller behaviour is exercised manually with two controllers as described in [quickstart.md](quickstart.md). It is not automated in this plan.
- **Rationale**: The integration tests fit the repository's existing harness (`test/src/test/java/hudson/ExtensionListTest.java` uses `JenkinsRule`). A second in-process Jenkins is not practical in this harness.

## R21 — Passphrase transport and logging (FR-003, SC-004)

- **Decision**: The passphrase is accepted only in a POST body or form field, never a URL. It is never logged, put in a history entry, or included in error messages. Error text for a wrong passphrase says only that the passphrase is wrong.
- **Rationale**: The PRD's URL example is overridden by FR-003 (Assumptions, PRD §9).

## R22 — Help and documentation

- **Decision**: The bundle format and secret protection are documented in in-app help files (`help-*.html` in `core/src/main/resources/jenkins/bundle/`), following core's convention. The repository's own `docs/` folder holds AsciiDoc, which is not used for this feature.
- **Rationale**: FR-004 requires the format to be documented for operations staff, and in-app help is where Jenkins users look for feature documentation.

## R23 — Code conventions to apply

- **Decision**: All new public types carry `@since` (the next release line, set at merge time). New strings go through `Messages.properties` with the Localizer. Run Spotless and SpotBugs on the new package. Use JUnit 5 only.
- **Rationale**: `update-since-todo.py`, `spotless.check.skip`, `spotbugs.threshold`, and `ban-junit4-imports` in `pom.xml` enforce these conventions.

## Open items to confirm when building

Outcomes recorded by the build (T003). Where a fact was verified by reading code only, the entry says so.

1. **Recorded: `updateByXml` writes only `config.xml`.** `AbstractItem.updateByXml` (core/src/main/java/hudson/model/AbstractItem.java) transforms the source into `getConfigFile()`, then reloads the object in place with `onLoad`. Build records and `nextBuildNumber` live in the root directory and are not touched. Read by code only; SC-002 is checked by BundleExportImportTest.
2. **Recorded: `Secret.decrypt` on plain text.** `SecretHandling.plaintextOf` only treats a value as a secret when `Secret.ENCRYPTED_VALUE_PATTERN` matches and `Secret.decrypt` returns non-null; the call is guarded against RuntimeException. Read by code only; SecretHandlingTest covers the plain-text case where a Jenkins instance is not needed.
3. **Recorded: identity key.** Core has no `InstanceIdentityProvider` implementation. The key pair comes from the `instance-identity` plugin, which is bundled in the war and is on the test classpath. `BundleIdentity.keyPair()` fails with status 500 when no provider is installed. Key size is decided by that plugin, not verified here.
4. **Not verified: SameSite cookie behaviour for the cross-site handoff POST.** It needs a browser. The design does not depend on the cookie for the fetch (the token does). The sign-in redirect on the staged page remains to be checked in a two-controller run (quickstart section 6).
5. **Recorded: `Items.move`.** Not changed by this feature. Unknown files in a moved item's root directory (such as `bundle-settings.xml`) are carried only if `Items.move` renames the whole directory. This was not verified by a test in this build.

## Security review items (from the spec's flagged decisions)

- Secret-bearing export under `Item.EXTENDED_READ` (R15, spec Assumptions).
- Unscoped trust of a linked controller: accepting a trusted controller lets it pull any item and its secrets (R12, spec Assumptions).
- Handoff token binding and the destination's fetch from the source (R14).
- Replay cache and clock tolerance for signed pulls (R12).
