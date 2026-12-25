<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Phase 0 decisions

## Packaging and authority

**Decision** Bundle data_rooms as an optional app in core/shipped.json. Follow apps/files_sharing/lib/Listener/LoadAdditionalListener.php for Files assets and apps/webhook_listeners for delegated settings, AuthorizedAdminSetting and job registration. Use normal instance app management for enablement. Use IAppConfig for defaults and IMailer with one localized invitation template.

**Rationale** Delegation covers configuration only. Snapshot caps on room/group creation so later edits never evict people. Empty creator restriction means all accounts.

**Alternatives considered** Extending link shares would couple independent access and deletion to room policy. A separate service would duplicate identity and administration.

## Folder authority

**Decision** Resolve the selected mount through IRootFolder and Folder::getById. Bind the room to the underlying file ID and storage identity plus the owner's specific mount context. Follow shared cache mappings through apps/files_sharing/lib/SharedStorage.php to compare source ancestors above mount boundaries. Serialize root changes with a singleton migration-seeded DB row updated inside a transaction. Require an independently readable successor mount before handoff. Preserve ordinary Files policies including download and write restrictions.

**Rationale** Folder.php permits multiple aliases with different permissions. Room roles delegate only capabilities available through the source. A readable folder can become a Draft even if policy prevents subsequent disclosure. Recheck before opening and serving. If the underlying account deletion destroys the source, missing-root denial takes priority. Transfer source stewardship first when needed.

**Alternatives considered** Path prefixes miss aliases. Creator-bound credentials would break handoff. Copies would diverge.

## Entry and scheduling

**Decision** Use separate AppFramework public controllers with opaque room handles, server-side visitor credentials and CSRF checks. Use platform brute-force attributes plus atomic address counters. Use a clock-driven transition service on every request and in a timed job.

**Rationale** Cron latency cannot determine access. Unchanged acceptance follows membership across sessions. Removal and reinvitation create different identities.

**Alternatives considered** Anonymous DAV shares bypass NDA and attribution. Stateless role claims delay revocation.

## Rendering and export

**Decision** Use an app adapter to an isolated, network-disabled worker with headless LibreOffice for Office to PDF and Imagick with a restricted PDF delegate for page rasterization and multipage PDF assembly. Render typed ODS tables to PDF through Office and write XLSX with ZipArchive and XMLWriter using inline strings. Verify worker capabilities, fonts, licensing and resource limits on deployment. Preconvert on file change and prioritize page one on cache miss.

**Rationale** lib/private/Preview/Office.php produces PNG and Bitmap.php selects the first frame. Neither provides full-document delivery. Cache private unmarked intermediates only, coalesce duplicate conversions and stamp per response. Benchmark cold conversion before release.

**Alternatives considered** Client overlays expose originals. Synchronous whole-document rendering penalizes first paint. Raster PDFs trade searchability and size for consistent attribution.

## Evidence and delivery

**Decision** Commit local activity and delivery intent together. Publish through OCP Activity and CriticalActionPerformedEvent for administrative audit, retaining app evidence when consumers are disabled. Use IClientService with redirects disabled and instance-managed destination approval. Use standard HMAC-SHA256 signatures.

**Rationale** Local evidence survives outages. A queued job per event can track retries and correlation independently of user requests.

**Alternatives considered** Synchronous callbacks couple visits to remote availability. A global local-network exception grants excessive scope. Use an operator-controlled egress proxy for approved private targets with address enforcement at connection time.

All design choices are resolved for planning. Deployment capabilities and measured latency remain validation gates.
