# Phase 0 Research: Job Bundles & Controller-to-Controller Promotion

Findings come from reading this checkout (core `2.591-SNAPSHOT`). Statements about plugins that are not in this repository were confirmed against the plugin sources, in the versions of `test/pom.xml` where present.

## R1. Where the feature lives

- **Decision**: In Jenkins core, new package `jenkins.promotion`. It works with core abstractions only: `AbstractItem`, `ItemGroup`, `ModifiableTopLevelItemGroup`. "Folder" in code means an `AbstractItem` that is also a `ModifiableTopLevelItemGroup`; the Folder plugin's `Folder` satisfies this. No new Maven module or dependency.
- **Rationale**: This repository is core, and `cloudbees-folder`, `credentials`, `matrix-auth` and `instance-identity` are test-scope dependencies of `test/`, so real folders can be tested without core depending on them.
- **Behaviour without plugins**:

| Missing | Effect |
|---|---|
| Folder plugin | Export, root import by administrators, inspect and history work. Links, protection and requests have nothing to attach to and are not shown. |
| `instance-identity` (`InstanceIdentityProvider.RSA` returns null) | File bundles work, with an empty source fingerprint. Link features are hidden and their endpoints refuse. |
| Credentials plugin | Every referenced credential ID is reported as not available. |

- **Alternatives**: a separate plugin (outside this repository); a core dependency on the Folder plugin (inverts the dependency direction).

## R2. Folder promotion settings

- **Decision**: Store sources and the protected flag in `promotion.xml` in the folder's root directory, not as a folder property in `config.xml`.
- **Rationale**: FR-007 then holds by construction: export reads only `config.xml` and import writes only `config.xml`. Settings also follow renames and are deleted with the folder.
- **Alternatives**: a folder property, which needs stripping on export, splicing on import, and a compile dependency on the Folder plugin.
- **Note**: The root is not a folder, so it cannot be protected or hold sources. Root imports are for administrators.

## R3. Reading configuration and secrets on export

- **Decision**: Serialise with `Items.XSTREAM2.toXMLUTF8`, as `AbstractItem.writeConfigDotXml` does, then parse to DOM with `XMLUtils.parse`.
  - *With Item/Configure, or a linked pull in scope*: each text or attribute value that matches `Secret.ENCRYPTED_VALUE_PATTERN` **and** decrypts with `Secret.decrypt` becomes a secret placeholder. Its plaintext goes to the secrets section.
  - *Otherwise*: the same values become withheld markers. `ExtendedReadRedaction.applyAll` then runs on the result, and any text it changes also becomes a withheld marker. If a redaction changes the document structure, that item is omitted (fail closed).
  - A braced value that looks like Jenkins ciphertext but does not decrypt is withheld in both cases. Source ciphertext never leaves the source.
- **Rationale**: Core already defines who sees secrets (`writeConfigDotXml`) and what counts as one (`ExtendedReadSecretRedaction`). Requiring decryption avoids false matches, because the pattern also matches ordinary words.
- **Alternatives**: copying the file from disk (may hold legacy plaintext and differs from what *config.xml* shows by hand); walking Java objects for `Secret` fields (breaks on plugin-specific converters).

## R4. Bundle encryption

- **Decision**: Every secret is encrypted with AES-256-GCM, a fresh 96-bit nonce and a 128-bit tag. The bundle key is either:
  - *passphrase mode*: PBKDF2-HMAC-SHA256, exactly 600,000 iterations, fresh 16-byte salt; or
  - *recipient mode*: a random 256-bit key wrapped for the target's identity key with RSA-OAEP (SHA-256, MGF1-SHA-256).
- Additional authenticated data is the bundle ID, SHA-256 of the exact manifest bytes, item path, field path and secret index. The manifest holds the SHA-256 of every configuration.
- **Rationale**: Editing any configuration, moving a secret or swapping manifests makes decryption fail. This matters because an attacker could otherwise leave the ciphertext alone and change the URL beside it. The iteration count is fixed, not read from the bundle, so a hostile bundle cannot demand unbounded CPU. All primitives come from the JDK and are FIPS-approved; the 14-character minimum matches core's FIPS handling.
- **Limit**: A bundle without secrets has no key, so its hashes detect corruption but not deliberate editing. It is untrusted input anyway (FR-018), and its origin is labelled unverified.
- **Recipient-mode restriction**: The target accepts recipient mode only inside a verified signed response, never as an uploaded file. Otherwise a user of one folder could have the controller decrypt a bundle meant for another.
- **Alternatives**: encrypting the whole zip (inspection without a passphrase becomes impossible, against FR-008); a separate key pair for encryption (needs another key exchange; protocol labels already separate the two uses).

## R5. Keeping withheld secrets on update

- **Decision**: For a withheld marker on an update, copy the target's value only if the element path matches **and** every repeated ancestor has the same identifying child (`name`, `id` or `key`). If it cannot be matched with certainty, leave it empty and flag it.
- **Rationale**: Matching by position alone could put the password of one parameter into another after a reorder.

## R6. Applying changes

- **Decision**: Use the paths Jenkins uses by hand, running as the acting user: `ModifiableTopLevelItemGroup.createProjectFromXML` and `AbstractItem.updateByXml(Source)`.
- **Rationale**: These enforce Create and Configure, `checkCreatePermission`, `isApplicableIn`, the naming strategy, `checkGoodName`, safe XML and the class filter. They also set `Items.currentlyUpdatingByXml()`, which plugins use for script and run-as checks. Never applying as `SYSTEM2` is what satisfies FR-012. `updateByXml` updates the live object and leaves `builds/`, `nextBuildNumber` and the workspace alone.
- **Pitfalls found**:
  - `updateByXml` changes the live object before it can fail. Restoring the file alone is not enough; rollback must also reload the earlier XML into the object.
  - `updateByXml` is not `synchronized`. The baseline is therefore re-checked immediately before each write. A by-hand `config.xml` POST in the remaining instant behaves as two such POSTs do today.
  - `createProjectFromXML` on a type the acting user may not create throws *after* loading, and cleans up after itself.
  - Item names are case-insensitive in Jenkins, so duplicate checks must be too.
- **Alternatives**: writing files and calling `Jenkins.reload()` (heavy, and bypasses every check).

## R7. All-or-nothing, including restart

- **Decision**: A write-ahead journal in `$JENKINS_HOME/promotion/journal/<id>/` holds before-images and the list of directories to be created. It is forced to disk before the first change. An atomic rename of its state file to `committed` is the commit point.
  - *Failure while running*: roll back in reverse order as `SYSTEM2`. The user may lack Item/Delete, so the rollback cannot run as them.
  - *Restart*: `@Initializer(after = SYSTEM_CONFIG_LOADED, before = SYSTEM_CONFIG_ADAPTED)` restores uncommitted journals on disk.
- **Rationale**: `Jenkins.loadTasks` makes every "Loading item" task require `SYSTEM_CONFIG_ADAPTED`, so recovery is guaranteed to finish before any item loads. If recovery fails, startup stops with the journal path and instructions: running with half an import would break FR-017.
- **Builds during an apply**: a `QueueTaskDispatcher.canRun` blocks builds of affected items until commit or rollback. New items cannot start a build that is then rolled back. Running builds are unaffected.
- **Concurrency**: one controller-wide apply lock. Applies take seconds, and a later overlapping one fails its baseline check and is previewed again. Per-item locks would add deadlock risk for little gain.
- **Execution**: applies run synchronously in the request or CLI thread. The transaction completes even if the client disconnects.

## R8. Credentials held in folders

- **Decision**: Remove the folder credentials property (`com.cloudbees.hudson.plugins.folder.properties.FolderCredentialsProvider$FolderCredentialsProperty`, confirmed) on export. On import, refuse any configuration containing it, identified by unescaped element name, `class` or `resolves-to`. On update, splice the target's current element back in.
- XStream uses XPath references (`ReferenceByXPathMarshallingStrategy`). If any `reference` in the document points into or past the removed element, block the item instead of corrupting it.
- The list of such elements is an extension point, `PromotionConfigFilter`, so other plugins can add their own.

## R9. Unavailable credentials, labels and plugins in the preview

- **Decision**:
  - *Credentials*: collect values of elements named `credentialsId` or ending in `CredentialsId`. Check them through extension point `CredentialAvailability`. Core ships an implementation that calls the credentials plugin's `CredentialsProvider.listCredentialsInItemGroup(Class, ItemGroup, Authentication, List<DomainRequirement>, CredentialsMatcher)` reflectively through `uberClassLoader`. It returns a `ListBoxModel` whose values are the IDs.
  - *Labels*: `assignedNode` parsed with `Label.parseExpression`, checked for matching nodes.
  - *Plugins*: `plugin="name@version"` attributes against `PluginManager`.
- **Rationale**: Core cannot link to the credentials plugin, but FR-013 has to work without waiting for another repository. Only IDs already named by the bundle are answered, so this does not list credentials.
- **Limit**: IDs and labels inside pipeline scripts are text and are not analysed. The documentation says so.

## R10. Handing off from the source (Story 5)

- **Decision**: **Promote to…** does not post the bundle across sites. The source builds the bundle with the user's permissions, holds it for 10 minutes under a random one-time ticket, and sends the browser to `GET <target folder>/promotion/receive?link=…&ticket=…`. The target then fetches the bundle from the source in a signed `handoff` request.
- **Rationale**:
  - `JettySameSiteCookieSetup` sets session cookies to `SameSite=Lax` by default. A cross-site POST arrives without the session, so a signed-in user would look anonymous and Story 5 would fail. Lax cookies *are* sent on a top-level GET.
  - No `CrumbExclusion` is needed. A cross-site POST to `promotion/import` gets the normal 403, which meets FR-020 in the strictest way.
  - Signing in works: the URL survives the login redirect, and no bundle is kept for an anonymous visitor.
  - The origin is verified, unlike an uploaded file.
- The page uses `ClientHttpRedirect`, because CSP `form-action 'self'` blocks redirects to another host after a form submission.
- The ticket is useless to others: it is single use and needs a request signed by the linked target.
- **Difference from the spec's assumption 4**: that note expects the import address to accept cross-site submissions. This design removes the need. The target must reach the source, which a link already requires.
- **Alternative**: a crumb-exempt POST that only stages. Rejected for the cookie reason above, and because it weakens CSRF protection.

## R11. Signed requests between controllers

- **Decision**: The request is a JSON document, base64url-encoded in a header and signed as sent with `SHA256withRSA` by the identity key. The receiver verifies the bytes *before* parsing. Contract: [controller-protocol.md](./contracts/controller-protocol.md).
- **Rationale**: Signing raw bytes avoids canonicalisation mistakes. `GET` is kept as the spec requires.
- **Header size**: servers commonly cap headers at 8 KB, so the encoded document is limited to 5,500 characters. Above that, the user is told to select a parent folder.
- **Replay**: used nonces are written to disk before the request is served. An in-memory cache would forget them on restart inside the 5-minute window. Only validly signed requests reach the store, so outsiders cannot fill it.
- **Uniform refusal**: every rejection returns the same 403 and body. The target compares the response's `Date` header with its own clock to suggest clock difference as a cause.
- **Responses**: the bundle is built to a temporary file first, so its SHA-256 can be signed together with the request digest and sent as a header. This also makes truncation detectable.

## R12. Link identity

- **Decision**: Adding a source creates a random link ID on the target. The source administrator accepts a *link request* text (root URL, fingerprint, folder, link ID). The source fetches the target's identity itself and compares fingerprints. Every signed request carries the link ID and the folder path, and both must match.
- **Rationale**: With the path alone, someone who recreated a deleted folder of the same name would inherit its access.
- Accepted scope is a list of item full names, updated through `ItemListener.onLocationChanged` and removed on deletion. An item recreated at the same path is not exposed.
- **Fingerprint**: SHA-256 over the encoded public key, and the full key is pinned. The value from remoting's `KeyUtils.fingerprint`, already shown on `/instance-identity/`, is displayed next to it so that both sides can compare.
- **Identity source**: the `X-Instance-Identity` response header, sent with Jenkins UI pages (`IdentityRootAction` documents this). The header comes from a `PageDecorator`, so every page that uses `l:layout`, the sign-in page included, has it. The address asked is `/instance-identity/`, an `UnprotectedRootAction` that signed-out callers can open. The fallback is the PEM key on `/instance-identity/`, parsed from at most 64 KB and never displayed.

## R13. Safe outbound requests

- **Decision**: `OutboundAddressPolicy` allows only `http` and `https`, applies the allowed-hosts list, resolves the host and refuses if **any** address is loopback, any-local, link-local, multicast or a known metadata address, including IPv4 addresses embedded in IPv6.
  - *Identity check*: a small direct client, `IdentityProbe`, connects a socket to the exact address that was checked. TLS verifies the original host name. It handles at most 5 redirects itself and re-checks each one.
  - *Signed requests*: `ProxyConfiguration.newHttpClientBuilder()` with redirects disabled, after the same policy check.
  - *Behind a proxy*: the proxy resolves names. If the controller cannot resolve the host itself, it is refused unless an administrator has listed it in the allowed hosts.
- **Rationale**: `java.net.http.HttpClient` resolves the name again when connecting and offers no hook, so an attacker's DNS can answer differently the second time (DNS rebinding). The probe closes this where users can enter any URL. Signed requests go only to a confirmed identity, and an unverifiable response is dropped without showing its content, so a rebind there gains nothing.
- **Tests**: test controllers run on loopback. System property `jenkins.promotion.OutboundAddressPolicy.allowLoopback` (default false) permits it for tests.

## R14. What "exactly the reviewed content" means

- **Decision**: After decryption, compute a content digest over sorted items: path, type, configuration with placeholders, withheld fields, and an HMAC of each secret. The HMAC key is an `HMACConfidentialKey` on the target.
- **Rationale**: Each pull is encrypted freshly, so ciphertexts always differ. The keyed HMAC detects a changed secret without storing something that could be guessed offline. Export time and source plugin versions are not included, so they do not void approvals.
- Approval names a `previewId`, never just the request. The page, API and CLI all pass it, so nobody can approve content they were not shown.

## R15. What viewers may learn from a preview

- **Decision**: Render previews per viewer from one stored comparison.

| Viewer's permission on the target item | Sees |
|---|---|
| None | "Name is not available" and nothing else |
| Item/Read | Row is "update (current configuration not visible)", incoming side only |
| Item/ExtendedRead | Redacted diff; "secrets not compared" |
| Item/Configure | Diff plus whether each secret differs |

- **Rationale**: "Unchanged" is itself an answer. Without this rule a user could test guesses of a hidden configuration or password by uploading bundles.

## R16. Address conflict with another plugin

- **Finding**: The promoted-builds plugin uses `promotion` as the URL of its project and build actions (confirmed). `Actionable.getDynamic` returns the first match, so it could hide ours on jobs that use it.
- **Decision**: Keep `promotion` as the contract. When another action on the item already claims it, UI links use the alias `job-promotion`, which is always registered. The CLI is unaffected. Folders do not have promotion processes, so import is unaffected.

## R17. User interface

- **Decision**: Jelly views with the existing `l:`, `f:` and `st:` tag libraries, one webpack entry `pages/promotion`, and one SCSS partial. Item actions are contributed by a `TransientActionFactory<AbstractItem>`. Per-item diffs load on demand so a 312-row preview stays light. No inline scripts, as CSP requires.
- **Diff**: a line-based Myers diff in Java over normalised XML, with a work limit after which it shows whole blocks replaced. The repository has no diff library, and the same result is needed for history and the API.

## R18. Counters, audit and events

- **Decision**: `PromotionListener` extension point for audit plugins; persisted `PromotionStatistics` shown on the management page and sent through a time-limited `Telemetry` class; an append-only JSON Lines file `promotion/audit.log` for exports with secrets and for pulls. JSON escaping prevents forged log lines.
- **Rationale**: Audit records have to survive log-level changes, which ordinary loggers do not.

## R19. Command-line input

- **Decision**: Passphrases come only from standard input. With `--passphrase-stdin`, the first line is the passphrase and the rest is the bundle.
- **Rationale**: CLI commands run on the controller and receive only arguments and standard input, and arguments are visible in process lists.

## R17. Class names from the matrix-auth and authorize-project plugins

- **Finding**: Access control is in `hudson.security.AuthorizationMatrixProperty` (items), `com.cloudbees.hudson.plugins.folder.properties.AuthorizationMatrixProperty` (folders) and `org.jenkinsci.plugins.authorizeproject.AuthorizeProjectProperty`.

## R18. Decisions made during implementation

- **JSON**: an own small reader and writer, `Json`. json-lib reinterprets strings that look like JSON, which would change item names and fields that are covered by a signature.
- **Plugin types before the first load**: XStream gets the class loader for plugins only when it first loads something, and remembers types it did not find before. `LocalElements.findClass` therefore sets the class loader itself. Without this, the first import after a start would be blocked, and later loads would fail.
- **Handoff address**: the browser is sent to `/promotion/receive?folder=…` below the root of the target, which redirects to the folder after sign-in. A signed-out visitor who may not see the folder would get a 404 from Jenkins instead of the sign-in page.
- **Ciphertext as a secret**: a secret whose plaintext is itself ciphertext of this controller is refused, since Jenkins would decrypt it once more.
- **Limits**: one configuration can have at most 16 MB.
- **Ignored entries**: `promotion.xml` in a bundle is skipped without reading it, rather than refused.
- **Deleted source items**: retrieving a request again fails as a whole if one of its items is gone. The request stays open with the reason, and has to be started again without the item.
- **Protected folders that are gone**: if all protected folders of a request were deleted, Item/Configure on the destination is needed to approve it, or Overall/Administer if that is gone as well.
- **Items created since the preview**: the approver is asked to review again. They are not told that they lack a permission.
- **Changed identity**: saving a source again with another identity creates a new link ID, so that the source has to accept the link again.
- **`plugin-newer`**: the preview also mentions plugins that are newer than on the source, for information.
