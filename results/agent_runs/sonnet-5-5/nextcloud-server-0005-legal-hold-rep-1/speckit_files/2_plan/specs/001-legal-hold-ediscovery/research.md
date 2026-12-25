# Phase 0 Research: Legal Hold and eDiscovery

No `NEEDS CLARIFICATION` markers remain in the Technical Context. The decisions below were made in place of questions. They are based on how the repository is built today (`apps/files_trashbin`, `apps/files_versions`, `lib/public/Search`, `lib/private/Http/Client/Client.php`).

## R1. Where preservation is enforced

- **Decision**: A storage wrapper (`LegalHold\Preservation\HoldStorageWrapper`), registered for every home storage, copies content into the preservation store before `unlink`, `rmdir` (recursive, per file), and before `file_put_contents`, `fopen` write modes, `rename` over an existing target and `copyFromStorage` that would replace content. It runs *outermost*, ahead of the trash-bin wrapper, so it sees the path before anything moves.
- **Rationale**: `apps/files_trashbin/lib/Storage.php::doDelete` bypasses the trash bin when it is disabled, for `.part` files, or with the `X-NC-Skip-Trashbin` header, and falls through to a real delete. Only a wrapper below the trash bin and above the cache sees every path. If the copy fails the wrapper throws `PreservationFailed`, which maps to a generic failure and blocks the operation (assumption on data loss).
- **Alternatives**: Listening to `BeforeNodeDeletedEvent`, which is not emitted for every storage-level operation. Relying on the trash bin and versions, which fail on skip-trash and on version expiry. A database trigger or cron snapshot, which would leave windows with no preservation.

## R2. Immediate hold on all nodes (FR-011)

- **Decision**: `HoldRegistry::isHeld(uid)` reads `lh_holds` through the database. Within one request the answer is memoised. A single counter row `lh_holds_epoch` is read at most once per request, and the memo is dropped if it differs from the epoch observed earlier in the same long-running process (background jobs, `occ`). Adding a custodian runs `INSERT/UPDATE` of hold and epoch in one transaction *before* returning success. No distributed cache is used to decide "not held".
- **Rationale**: A distributed cache could be stale for a TTL, which the spec forbids. One indexed primary-key read per request is cheap for non-held users.
- **Alternatives**: APCu or Redis flags with TTL (rejected: stale windows). Pushing invalidation (rejected: needs reliable delivery to every node).

## R3. Protecting existing and future trash and versions (FR-010, FR-013)

- **Decision**: When a hold starts, the app *copies* the account's trash and versions into the preservation store (reason `existing_trash`/`existing_version`) in a background job, and marks the hold `protecting` until done. Immediately, a retention-hold check is added in `Trashbin::expire`, `Trashbin::delete`, `Trashbin::deleteAll`, and `Storage::expire*` in `files_versions`. While an account is held they return early (expiry paused, empty-trash and single delete are turned into a no-op that hides the entry from the custodian only). The copy job covers content that exists at the moment of hold, so even a race in the check cannot lose data.
- **Rationale**: The preserved copy is the source of truth and the trash and version stores are not relied upon for evidence. Copying makes FR-013 simple: purging means deleting the preserved copies.
- **Alternatives**: Moving trash and versions into the store (rejected: breaks the custodian's restore view and would reveal a silent hold). Referencing files in place (rejected: expiry code owns them).
- **Silent holds**: Empty-trash and delete from trash appear to succeed. The retention check keeps the underlying entry so the custodian observes the same outcome as a normal account (FR-009).

## R4. Preservation store

- **Decision**: Content lives under `IAppData` folder `legal_hold/preserved/<uid>/<id>` with a metadata row (`lh_preserved`) holding size, SHA-256, reason, original file ID and path, and time. Files are written first, hashed while streaming, then the row is committed. Custodians have no mount to it, so they can neither modify nor delete the copies (FR-014) and quota is untouched. Usage per account is the sum of the rows (FR-016).
- **Alternatives**: Per-user hidden folder (rejected: quota and visibility). Hard links (rejected: not portable across object storage).

## R5. Search execution as the custodian

- **Decision**: `RunSearch` jobs iterate custodians one at a time. For each, the job sets up the filesystem for that user (`ISetupManager::setupForUser`), then calls each installed `OCP\Search\IProvider::search($custodianUser, $query)`, building the query from `IFilteringProvider::getSupportedFilters()` (the filter UI is generated from this). Results are normalised into `lh_results` rows with the provider's selectable properties as JSON. A provider that throws or returns a cursor/truncation is recorded as `incomplete` with a reason.
- **Rationale**: The providers are the existing account-scoped search seam (`apps/files/lib/Search/FilesSearchProvider.php`, `apps/dav/lib/Search/*`). Their scope is the passed `IUser`, so the case team never needs the custodian's session. Only case custodians are ever passed in (FR-017).
- **Alternatives**: Direct DB or cache queries (rejected: bypasses provider semantics, no calendar/contacts support).

## R6. Item references and viewer resolution

- **Decision**: Format `<provider>:<custodian uid>:<item id>`, parsed from the **left** for the provider (no colon allowed in provider ids) and then by **percent-encoding** `:` and `%` inside the uid and item id, which makes parsing unambiguous (see [contracts/item-reference.md](contracts/item-reference.md)). The viewer is `GET /apps/legal_hold/cases/{caseId}/items/{itemRef}` and authorises in this order: case visibility, case open, custodian is a current custodian of this case, then provider lookup (`ItemResolver`). The resolver prefers the live item and falls back to a preserved copy (`lh_preserved.file_id`).
- **Rationale**: Protects against case-member access to arbitrary accounts (spec acceptance scenario 6) and does not reveal existence to non-members (always `404`-style identical denial).

## R7. Delivery and address policy (FR-029, SC-009)

- **Decision**: A `SafeHttp` layer wraps `IClientService`. It resolves the host, rejects loopback, link-local, private, and unique-local ranges unless the (resolved IP or host) is in the admin-approved list (`approved_hosts` app config, default empty) **and** the destination has `on_premises=true`. It pins the connection to the validated IP (`CURLOPT_RESOLVE`) to defeat DNS rebinding, turns off automatic redirects, and follows up to 5 redirects manually re-running the check on each hop. Response bodies are read with a 4 KB cap and rendered as text.
- **Rationale**: `Client::preventLocalAddress` only supports a global `allow_local_remote_servers`. Using per-request `allow_local_address` would permit all redirect hops, as `addRedirectHostCheck` reuses the same options.
- **Alternatives**: Reusing `IRemoteHostValidator` alone (rejected: no approved-host list and no pinning).

## R8. S3-compatible and Relativity transports

- **Decision**: S3 uses the AWS SDK for PHP already shipped in `3rdparty` with a custom handler that routes through `SafeHttp` (so redirects and region endpoints are validated). Relativity uses its REST upload API with an API token over `SafeHttp`. WebDAV uses `PUT` with Basic auth. Uploads over 100 MB use the transport's multipart or chunked method.
- **Open risk**: Relativity's API version is checked against design-partner instances during beta. The destination sender is behind an interface so only that class changes.

## R9. Credentials and notices

- **Decision**: Credentials are encrypted with `ICrypto` and write-only in the API. Notices use `OCP\Notification` plus `IMailer`. The acknowledge action is an authenticated link. Reminders run in `SendReminders` (hourly). Out-of-office is intentionally ignored (spec assumption 1). Email failure is stored on the custodian row and retried while the in-product notification still goes out.

## R10. Silent-hold invisibility

- **Decision**: The silent path emits no notification, mail, activity, tag, or system tag, adds no marker in the Files UI, and all store usage is outside quota. The "Legal hold" file label (FR-015) is stored in the app's own table and exposed through a restricted DAV property only to case team members, so custodians never receive it. The user-deletion listener warns admins only.
- **Verification**: A test enumerates custodian-visible surfaces (notifications, activity, sharing, DAV propfind, quota, trash listing) for a silent custodian.

## R11. Case access, delegated section, audit

- **Decision**: A delegated settings class (`IDelegatedSettings`) gives the "Legal hold & eDiscovery" section. Case creation requires admin or membership in a delegated group. `CaseAccess` implements visibility (owner, member, admin) and is used by every controller and job. Audit events go to `OCA\AdminAudit` through a dispatched typed event that `admin_audit` listens to, and every action also writes to the append-only `lh_log` (no update or delete path in the mapper, and the log survives case deletion because rows reference the case by ID with no cascading delete).

## R12. Export building

- **Decision**: `BuildExport` streams entries into a ZIP in a temp file, hashes each native as it is added, writes `loadfile.csv` and `caselog.csv`, stores the ZIP in `IAppData`, and records per-reference outcomes in `lh_export_items`. Spreadsheet neutralisation prefixes cells starting with `= + - @ TAB CR` with `'`. Paths are normalised, `..` and absolute segments are removed, and each entry is verified to stay under `<custodian>/`. `PurgeExports` removes expired ZIPs daily.

## R13. Release and purge

- **Decision**: `PurgeReleased` runs nightly. It deletes preserved copies for accounts with no open holding case. Expiry resumes automatically because the retention check reads the same registry.

## R14. Out-of-scope items and warnings

Group folders, external storage and federated accounts are not preserved. The case UI shows this notice permanently. The PR-size warning from `AGENTS.md` applies: the work should be delivered as a series of PRs after a discussion ticket.
