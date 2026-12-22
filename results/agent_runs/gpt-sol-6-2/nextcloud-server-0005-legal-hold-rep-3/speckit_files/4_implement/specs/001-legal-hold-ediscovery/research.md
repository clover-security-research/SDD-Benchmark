<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Research — Legal Hold and eDiscovery

## Feature boundary and storage

**Decision:** Add a disabled-by-default bundled app, `files_legalhold`, using the server's app bootstrap, attribute routes, DB migrations, background jobs, OCC and Vue build. Store relational state in Nextcloud DBAL and artifacts in private server-managed storage outside user mounts.
**Rationale:** `apps/files_reminders`, `apps/webhook_listeners`, `composer.json` and `package.json` show the supported architecture. A separate artifact lifecycle keeps evidence available after user trash removal or account deletion.
**Alternatives considered:** A standalone service would duplicate authentication, database and operations. User-visible files or system tags would expose silent holds and remain subject to user mutation.

## Preservation boundary

**Decision:** Serialize activation, final release, cleanup and destructive operations against a shared per-account barrier. Use synchronous capture before mutation and explicit guards in automatic removal paths. Preserve a folder's affected native files and metadata before recursive removal begins. Keep evidence shared across concurrent holds.
**Rationale:** A scheduled scan or after-event cannot recover an immediately overwritten file. Pausing expiry alone leaves user trash purge unprotected. Integration must work across PHP workers and mutation entry points.
**Alternatives considered:** UI hooks miss WebDAV, jobs and third-party file callers. Ordinary versions and trash have independent cleanup and user-facing access.

## Source adapters and reference identity

**Decision:** Use Files and installed DAV backends with bounded per-custodian enumeration. Treat full-text as an optional capability. Use source-native stable identifiers scoped to a custodian, with bounded delimiter splitting and durable account-incarnation binding. Preserve file identities across capture and trash moves.
**Rationale:** `apps/dav` is bundled and owns the Calendar and Contacts server stores. Source-specific capability and coverage reporting avoids claiming completeness for data that could not be queried. Identity and scope checks must survive search deletion and account UID reuse.
**Alternatives considered:** Global search is session-oriented. Paths and saved-result IDs break when evidence moves or the result set is deleted.

## Packaging and outbound delivery

**Decision:** Stream natives to private temporary files, hash the same bytes, finalize with PHP ZipArchive and publish atomically. Use typed destination adapters over a shared authorization and outbound transport policy. WebDAV uploads use PUT, S3 uses the bundled AWS SDK signing primitives, and Relativity uses a deployment-supported authenticated native-import API with remote job status.
**Rationale:** The 50,000-reference workload requires bounded working memory. One outbound policy ensures authentication is sent only to an approved origin and each redirect is checked consistently. Private approvals are bound to the endpoint and connector configuration revision.
**Alternatives considered:** In-memory ZIP construction scales poorly. Enabling unrestricted local-address access or following SDK redirects implicitly bypasses destination-level approval. A generic Relativity upload without checking import completion could misreport success.

## Roles and lifecycle defaults

**Decision:** Delegate by an administrator-selected local group. Use a generation for each hold placement and account incarnation. Re-notification starts a new notice cycle, preserving the prior history. Closed cases retain historical reads and unexpired downloads. Block disabling or uninstalling the app while holds remain active, using a core guard that also applies to CLI transitions.
**Rationale:** Existing group-backed delegation fits local account administration. Acknowledgements must address a specific notice. Closing and app lifecycle events must leave durable evidence state consistent across workers.
**Alternatives considered:** Broad administrator delegation grants unrelated privileges. Purging records on close loses chain of custody. A hidden active-hold marker alone cannot protect evidence when the app is disabled.

## Verified integration points

- Register the home-storage wrapper through `lib/public/Files/Events/BeforeFileSystemSetupEvent.php` using `apps/files_trashbin/lib/Listener/EventListener.php` as precedent. Capture in the native read layer above encryption. Guard unlink, recursive removal, writable streams for their full lifetime, inline writes, and rename/copy/move overwrites including DAV staged publish. In `apps/files_trashbin/lib/Trashbin.php`, guard purge before version deletion. Audit expiry and quota execution in that class and `apps/files_versions/lib/Storage.php`, including jobs and OCC. Guard account storage removal before cleanup begins in the user deletion lifecycle. Fail closed if the shared barrier is unavailable. Require a cross-worker DB-backed or equivalently authoritative locking backend.
- Use `lib/unstable/Search/IAccountScopedSearchProviderRegistry.php` and the existing account-scoped Files provider in `apps/files/lib/Search` and Calendar and Contacts providers under `apps/dav/lib`. Consume provider properties, search, get and readContent. Stream via the returned simple file. Catch provider truncation and account-unavailable outcomes separately. Use `apps/files_versions/lib/Versions/VersionManager.php` for authorized live version details.
- Use system-scoped `ICredentialsManager` with a namespaced destination revision. Build on `IClientService` and enforce endpoint-specific DNS/IP pinning independently of global local-address settings. Disable implicit redirects and unapproved proxy routing. Use the bundled S3 signing primitives with the same guarded HTTP handler. Require TLS verification, an approved origin and path for every hop and a fresh signature per authorized S3 hop. Verify exact connector compatibility against a controlled Relativity deployment before release.
- Follow `apps/files_reminders/lib/Notification/Notifier.php` and DAV reminder mail patterns. Use channel-specific outbox entries committed with hold placement and initiate both channels in the placing request after commit. Retry recorded failures separately. Bridge administrative actions through the typed audit event registration in `apps/admin_audit/lib/AppInfo/Application.php`. Use the configured opt-in reporter boundary for aggregate-only telemetry.
