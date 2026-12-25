<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Phase 0 research

## Enforcement across sessions

**Decision** Register a local home storage wrapper with BeforeFileSystemSetupEvent following apps/files_trashbin/lib/Listener/EventListener.php. Test wrapper ordering so capture precedes trash interception (priority 1) and reads logical bytes. Resolve the underlying home owner even for shared writes. Serialize placement, release, cleanup and mutations with cluster-wide account locks, acquiring multiple owners in sorted order. Include unheld writes in the barrier, holding through stream close. Read committed hold state from the primary after locking.

**Rationale** A session or mount cache can predate placement. Post-write listeners and periodic scans lose intermediate states. Cover truncate/open, copy or rename over target, move out, recursive removal and manual trash purge. Preserve original identity through trash mapping. Stage all descendants before allowing removal. Exclude appdata and suppress nested duplicate capture only for the same operation.

**Alternatives considered** Trash and versions alone permit manual purge. Guard automatic expiry separately via a synchronous optional veto in Trashbin::expire and files_versions Storage::expire and expireOlderThanMaxForUser, keeping the barrier through deletion. Use a private classification mapping and scoped Files filter. Retention integrations must consult a server-side skip decision before automated deletion because a hidden label alone cannot enforce retention. No retention app ships here, so require a compatible consumer in integration tests.

## Identity and accountability

**Decision** Use OCP delegated settings for manager grants, separate admin-only configuration, IUserManager search plus email lookup and getDisabledUsers. Use authenticated local principals including guests. Persist ordered audit events and independent admin copies with keyed integrity checks and externally anchored heads. Forward to admin_audit when available.

**Rationale** Case deletion must leave a verifiable history. Group delegation grants creation only. Recheck membership from storage on each operation.

**Alternatives considered** Ordinary activity leaks silent holds. Optional logging alone gives no durable deletion guarantee.

## Collection and reporting

**Decision** Traverse owned home nodes and use apps/dav CalDAV/CalDavBackend and CardDAV/CardDavBackend for native retrieval. Add bounded DAV readers over owned parent and object IDs where list methods return whole arrays. Use getCalendarObject and getCard after resolving parent and URI. Advertise content only with an installed account-scoped full-text adapter. Provide a consent-checked aggregate provider for an optional reporting consumer, disabled without consent or consumer.

**Rationale** Principal listings include shares. User-session search may omit disabled accounts. This checkout has no bundled survey_client.

**Alternatives considered** A single global search cannot establish exhaustive paging or reliable ownership. Avoid an independent telemetry network endpoint.

## Production and transport

**Decision** Use ext-zip ZipArchive with private disk staging, streamed SHA-256 and ZIP64 validation. Use OCP HTTP client with automatic redirects off and the repository's S3 signing facilities where compatible. Bind approved origins, path prefixes, resolved networks and credential audiences to admin-managed profiles. Require configured Relativity workspace test and upload routes with documented success receipts for that deployment.

**Rationale** Large productions exceed request memory. Platform routes differ. Revalidate each redirect and pinned connection, including regional re-signing. On-premises designation alone grants no private network permission.

**Alternatives considered** In-memory packaging and unrestricted automatic redirects fail scale or recipient guarantees. No new package required.
