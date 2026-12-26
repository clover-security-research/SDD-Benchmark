# Research: Job Bundles & Controller-to-Controller Promotion

Each entry records a decision, why it was made and what was rejected. Paths are relative to the repository root.
Items marked **To verify** could not be confirmed from this repository and have a named test in [quickstart.md](quickstart.md).

## R1. Where the code lives

**Decision**: In `core`, package `jenkins.promotion`. It handles folders only through core types: `AbstractItem`, `ItemGroup` and `ModifiableTopLevelItemGroup`. Integration tests go in `test`, which already has `cloudbees-folder`, `credentials`, `instance-identity`, `matrix-auth` and `RealJenkinsExtension`.

- Without the Folders plugin, export and root import still work. Source links and protection need a folder, so they do not appear.
- Without an identity (`InstanceIdentityProvider.RSA.getKeyPair() == null`), linking and **Promote to…** are disabled with an explanation. File export and import still work, and the manifest omits the fingerprint.

**Rationale**: The feature must be built in this repository. Core already owns `config.xml` handling, `ExtendedReadRedaction` and the identity API (whose key types are `@Restricted(NoExternalUse)`).

**Alternatives**: A separate plugin would suit the feature's size, but this repository has no plugin modules. Adding a core dependency on Folders would create a cycle.

## R2. Storing folder settings and history

**Decision**: Use sidecar files in the item's root directory, never `config.xml`:

- `<folder root>/promotion.xml`: source links, protected flag, protection log
- `<item root>/promotion-history/<id>/`: history entries

**Rationale**: FR-021 then holds by construction, because bundles contain only `config.xml`. A hand-made `config.xml` POST cannot clear protection either. The files follow the item through renames, moves and deletes, because Jenkins moves or deletes the whole directory.

**Alternatives**: A `FolderProperty` would need the Folders plugin and would sit in `config.xml`. A central map keyed by full name would have to track every rename.

## R3. Finding secrets in a configuration

**Decision**: Serialise the live item with `Items.XSTREAM2` (as `AbstractItem.writeConfigDotXml` does), then pass it through one SAX filter, `SecretExtractor`, that examines every element text and attribute value:

| Value | Treatment |
|---|---|
| Whole value decrypts with `Secret.decrypt` | Blanked, and recorded by locator with its plain text |
| Ciphertext that decrypts, embedded in longer text | Embedded part removed; reported as omitted |
| Whole value looks like `{base64}` of at least 24 characters but does not decrypt (for example `SecretBytes`) | Blanked; reported as omitted |

A **locator** is the element path with sibling indexes, for example `/project/builders/hudson.tasks.Shell[2]/token`, with `/@name` for attributes.

For users without Item/Configure, all secrets are omitted, then every `ExtendedReadRedaction` runs. Any value a redaction changes is blanked and reported. If a redaction changes the document structure, the item is left out and reported. The literal `********` never enters a bundle, where it could be imported as a real password.

**Rationale**: This uses the same detection as Jenkins' own masking. Reading the raw file instead could expose secrets that were stored in plain text and not yet re-saved.

**Alternatives**: Reflection over `Secret` fields misses plugin converters. Inline placeholder tokens could collide with real configuration text.

## R4. Bundle encryption

**Decision**: One `secrets.enc` entry per item that has secrets, encrypted with AES-256-GCM and a fresh 96-bit nonce. The authenticated data covers the format version, bundle ID, item path and SHA-256 of that item's `config.xml`. The content key depends on the protection scheme:

- `passphrase`: PBKDF2-HMAC-SHA256, 600,000 iterations, 32-byte salt. The derived key is used directly (FR-005).
- `controller`: a random key wrapped with RSA-OAEP (SHA-256, MGF1-SHA-256) for the target's identity key. The OAEP label binds the bundle ID, target fingerprint, destination folder and expiry.

Format version 1 fixes the iteration count. Any other value is refused, which prevents a hostile bundle from demanding unlimited CPU time.

**Rationale**: Moving a secret, or editing the configuration around it, breaks decryption, so a captured bundle cannot be rewritten to print its secrets. Encrypting per item keeps memory bounded. All algorithms are in the JDK and FIPS-approved.

**Consequence**: A bundle containing secrets cannot be edited by hand. One without secrets can, if its hashes are updated.

**Alternatives**: One encrypted file for all secrets needs memory in proportion to their total size. An ephemeral key exchange cannot serve **Promote to…**, where the target has sent nothing.

## R5. Secrets while staged

**Decision**: Decrypt during import, then immediately re-encrypt each value with this controller's `Secret` key. The passphrase is held in a `char[]`, used once and cleared. Staged files contain only locally encrypted values.

Add `Secret.fromPlainText(String)`, restricted to core. `Secret.fromString` first tries to *decrypt* its input, so a transported value that resembles local ciphertext would be misread.

A bundle whose `config.xml` already contains a value this controller can decrypt is refused. It can only be ciphertext copied from this controller.

**Rationale**: FR-007 forbids storing the passphrase, yet requests must wait up to 7 days (FR-049).

## R6. Secrets omitted from an update

**Decision**: Take the target's current value at the same locator. In a repeated group, prefer the sibling whose non-secret content is identical, then the same index. If neither exists, leave the field blank. The preview lists every field with "kept from target" or "blank".

**Rationale**: FR-016 and the edge cases require this. Listing it lets a reviewer notice a kept secret whose surrounding settings changed.

## R7. Folder credential stores

**Decision**: `BundleContentFilter`, a Beta extension point, names classes whose elements never travel. Core supplies the Folders plugin's `FolderCredentialsProvider$FolderCredentialsProperty`. Elements are matched by resolved element name *and* `class` attribute. They are removed on export and on import. When an existing folder is updated, its current element is put back.

**Rationale**: `updateByXml` clears fields missing from the new XML, so leaving the element out would wipe the store (FR-009).

**To verify**: the exact serialised class name, against `cloudbees-folder` in the test module.

## R8. Previewing without side effects

**Decision**: Preview never unmarshals incoming XML. It resolves the root element to a class with the XStream mapper, finds its `TopLevelItemDescriptor`, and checks `isApplicableIn`, `hasCreatePermission2`, `ProjectNamingStrategy.checkName` and `Jenkins.checkGoodName`. Anything found only on loading appears during apply and causes a rollback.

Checks for items inside a folder the bundle will create use the nearest existing ancestor, so a bundle cannot grant its importer permissions by including them. Core's own checks then run again during apply.

Three rules stop the preview from becoming a way to discover hidden data:

1. An existing item the user cannot see gives a generic "cannot be created here", as `Items.verifyItemDoesNotAlreadyExist` does.
2. Whether a secret matches the target's value is shown only with Item/Configure on that item. Otherwise a user could test guesses. Others see "not compared". This narrows FR-017 to satisfy SC-006.
3. "Unchanged" is shown only when the user may view the existing item, and may compare its secrets if it has any. Otherwise the row reads "update".

## R9. Credential, label and plugin warnings

**Decision**:

- **Plugins**: compare `plugin="id@version"` attributes with the plugin manager.
- **Labels**: parse `assignedNode` and warn when no node matches.
- **Credentials**: a Beta extension point, `CredentialReferenceChecker`, receives values of `credentialsId` and `*CredentialsId` elements. Core's implementation calls the Credentials plugin reflectively through the uber class loader, since core cannot depend on it. IDs are looked up only for users with Item/ExtendedRead on the destination. Otherwise, or without the plugin, the preview says "not checked".

**Limit**: IDs inside Pipeline scripts are not detected. The documentation says so.

**Alternatives**: Waiting for the Credentials plugin to implement the extension point leaves FR-016 unmet at release.

## R10. All-or-nothing apply

**Decision**: A journalled transaction under one controller-wide lock.

1. Check authentication, permissions, protection and target digests again under the lock.
2. Write a journal and a byte copy of every `config.xml` to be replaced, then force them to disk.
3. Apply parents before children as the acting user: `createProjectFromXML` for new items, `updateByXml` for existing ones. Check each item's digest again just before changing it.
4. Mark the journal `COMMITTED` with an atomic rename, write history, delete the journal.

**Rollback while running** acts as SYSTEM in reverse order. It deletes created items, and restores updated ones with `updateByXml` followed by a byte-for-byte rewrite of the original file. `AbstractItem.load()` is not used, because it does not clear fields that are missing from the old file.

**Rollback after a crash** runs in an `@Initializer(after = EXTENSIONS_AUGMENTED, before = SYSTEM_CONFIG_ADAPTED)`. It works on files only, and `Jenkins.loadTasks` loads jobs after `SYSTEM_CONFIG_ADAPTED`. A `COMMITTED` journal has its history completed instead. Journals carry a process ID so that a configuration reload does not touch a running import.

A `QueueTaskDispatcher` stops builds of affected items until commit. If rollback itself fails, those items stay blocked and an `AdministrativeMonitor` names them.

**Limits**: `ItemListener` events reach plugins before commit. Rollback sends the matching update and delete events, but cannot recall messages already sent to outside systems. Hand edits do not take the import lock, so a very small window remains between the digest check and the update.

**Alternatives**: Swapping directories on disk and reloading would skip core's permission and listener behaviour. Per-folder locks add deadlock risk for little gain, because applies are short and rare.

## R11. Acting user and script approval

**Decision**: Apply runs as the importer or approver, never as SYSTEM. Work on background threads uses the captured `Authentication`. Anonymous and SYSTEM are refused, and the user must resolve to a `User`. On controllers with security disabled, importing is therefore unavailable.

`PromotionContext.isApplying()` (Beta) lets plugins recognise an import and decline implicit approval.

**To verify**: that Script Security does not approve a script when an *administrator* loads it through XML. This is a release gate for FR-014. If it fails, the script plugin must honour `isApplying()` before the feature ships.

## R12. Exact approval

**Decision**: Every preview has a digest: a keyed hash (`HMACConfidentialKey`) over the destination, each row's path and action, incoming content including secret values, and target state. Apply and approve must send it. A mismatch returns 409 with the new preview.

The hash uses decrypted values, because ciphertext differs on every pull. It is keyed so that nobody can test guesses against it.

Approval of a linked request pulls again, rebuilds the preview and compares digests. Any difference returns the request to open.

## R13. Controller requests

**Decision**: `POST /promotion-exchange/list` and `/pull` on an `UnprotectedRootAction`. JSON bodies are signed with SHA256withRSA by the target's identity key, with a fixed prefix so that signatures cannot be reused elsewhere. Responses are signed over the request's digest and the body's SHA-256. See [contracts/controller-exchange.md](contracts/controller-exchange.md).

- **Fingerprints** are SHA-256 of the encoded public key. The one on `/instance-identity/` comes from remoting's `KeyUtils`, so its hash is not controlled by this repository and should not be a trust anchor. The promotion pages display the SHA-256 form.
- **Single-use values** are recorded on disk before the answer is sent, so a restart cannot reopen the replay window.
- **Refusals** are identical in status and body. The source logs the real reason. The target can still suggest a clock problem by reading the `Date` header.
- **Exposures** follow renames and are removed on deletion through `ItemListener`. Otherwise a new folder reusing an old name would become exposed.

**Request-forgery protection**: These two paths need a `CrumbExclusion`, because the caller has no session. They ignore cookies and any signed-in user; only the signature grants access. FR-041 is read as concerning requests that act with a user's authority.

**Alternatives**: A shared token must be stored and rotated on both sides. Mutual TLS often does not survive reverse proxies.

## R14. Connecting to a source safely

**Decision**: `SourceTransport`, with two implementations:

- **Direct**: resolve the host, refuse if any address is forbidden, then connect to that exact address. TLS is layered on the socket with SNI and hostname checks for the original name. It speaks a small subset of HTTP/1.1 (GET and POST, `Connection: close`, fixed-length or chunked bodies).
- **Proxy**: when Jenkins' proxy applies to the host, use `ProxyConfiguration.newHttpClientBuilder()` with redirects off. The proxy chooses the address, so the host must be on the administrator's allowed list.

Forbidden: loopback, any-local, link-local, multicast, and metadata addresses (`169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`), including IPv6 forms that embed them. Private ranges are allowed because most controllers live there. URLs with user information and HTTPS-to-HTTP redirects are refused.

Redirects are followed one at a time, up to 5, only for GET. The final base address is saved when the owner confirms the link and is used for POST. If a POST is later redirected, the user is told to test the link again.

**Rationale**: `java.net.http.HttpClient` cannot report or pin the address it contacts. Checking first and letting it resolve again leaves a DNS-rebinding gap, which FR-029 rules out.

**Alternatives**: Relying on the JVM's DNS cache is configurable and can expire between calls. Apache HttpClient would be a large new core dependency.

## R15. Promote to…: browser handoff

**Decision**: The source page opens `<target>/<folder>/promotion/receive` in a new window. That page tells its opener it is ready, the source page passes the bundle with `postMessage` to the target's exact origin, and the receiving page uploads it to its own `receive` endpoint with the target's crumb. The endpoint can only stage a preview.

**Rationale**: `JettySameSiteCookieSetup` sets session cookies to `SameSite=Lax`, so a cross-site form POST arrives without the user's session whenever the controllers are on different sites. Opening the page is a normal navigation and does carry it. As a benefit, **no user-facing request-forgery exemption is needed**, which is stricter than FR-041 allows. Another web page can still message the receiving page, but can achieve no more than a preview (FR-040). A user who is not signed in signs in on the target and retries; the target has stored nothing.

**Opener policy**: Jenkins pages send `Cross-Origin-Opener-Policy: same-origin`, which would cut the link between the two windows. The *Promote to…* page sends `same-origin-allow-popups` and the receiving page sends `unsafe-none`. Every other page keeps `same-origin` (checked by `HandoffTest.openerPolicy`). The login page is one of them, so users sign in to the target first.

**Limits**: Some single sign-on pages cut the link to the opener. The receiving page then explains this and offers the ordinary upload form. Staged previews are capped at 20 per user, oldest removed first, so another page cannot fill the disk.

**Alternatives**: The PRD's cross-site form POST fails for the reason above. Echoing the upload back for a same-site resubmit would let anonymous users make the controller return large responses.

## R16. Large bundles

**Decision**:

- Write exports item by item to a temporary file, then stream it. At most two exports or pulls build at once.
- Read bundles with `ZipFile` from a staged file, so only the central directory defines entries. Count bytes actually expanded, not declared sizes. Never use an entry name as a file name.
- Load previews in pages, and compute each diff on request.
- Run applies on a dedicated executor. HTTP waits up to 30 seconds, then returns `202` with a status address.
- Parse uploads with `MultipartFormDataParser` and explicit limits.

The compressed limit (200 MB), expanded limit (1 GB) and item limit (5,000) also apply to exports. One `config.xml` may be at most 50 MB.

## R17. Configuration diffs

**Decision**: A small line-based Myers diff in `jenkins.promotion.diff`, rendered by Jelly. Beyond 20,000 lines the change is shown as whole-block replacement.

**Rationale**: Core has no diff library, and the diff must be computed after server-side masking.

## R18. Hostile XML

**Decision**: Reject any document type declaration. Parse with external entities off and secure processing on, using SAX because Jenkins writes XML 1.1. Entry names must be relative, use `/`, and have segments that pass `Jenkins.checkGoodName` without surrounding spaces. Duplicates are detected ignoring case, as `Jenkins` looks items up that way. A target item whose name differs only in case blocks the row.

## R19. CLI passphrases

**Decision**: `-passphrase-stdin` reads the first line of standard input. For import, the rest of the input is the bundle. There is no option that takes the passphrase itself.

**Rationale**: Commands run on the server and see only the client's input stream. They cannot read local files or hide typed input, so a true prompt is impossible without a new client. FR-007 permits standard input.

## R20. Counters, audit and documentation

**Decision**:

- `PromotionStatistics` keeps persisted counters and the last 1,000 preview-to-apply times, shown to administrators. Core's `Telemetry` is not used, because it sends data to the Jenkins project.
- Pulls are appended to monthly JSON Lines files under `$JENKINS_HOME/promotion/pulls/`.
- `PromotionListener` (Beta) is called through `Listeners.notify`.
- Documentation goes in `docs/*.adoc`, matching `docs/MAINTAINERS.adoc`, for later publication on jenkins.io.
