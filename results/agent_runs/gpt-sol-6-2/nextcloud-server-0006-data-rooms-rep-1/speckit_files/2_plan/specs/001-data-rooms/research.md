<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data Rooms research

## App and Files integration

- **Decision** — Ship an optional, disabled-by-default `data_rooms` app. Register a folder action on the authenticated Files surface through the Files script-load event and `@nextcloud/files`. Use separate authenticated deal-team and public visitor Vue entry points.
- **Rationale** — `apps/files_reminders/lib/AppInfo/Application.php` and `apps/files_reminders/src/files-init.ts` show the action pattern. `core/shipped.json`, `vite.config.ts` and `apps/webhook_listeners/appinfo/info.xml` provide app and build precedents.
- **Alternatives considered** — Extending public-share templates would couple visitor authorization to ordinary share tokens. A dedicated UI serves both the deal-team workflow and the room-specific visitor flow.

## Source identity, authority and ordering

- **Decision** — Resolve authorized Nodes from the current Files context and derive canonical backing identity and ancestry beneath mount wrappers. Use a provider-aware authority adapter for owned, shared and team folders. Persist the authorizing principal independently of room ownership. Re-resolve the source and its live external-sharing policy on protected reads. Serialize room creation against other root changes and recheck hierarchy after source moves.
- **Rationale** — `OCP\Files\IRootFolder`, Files mount interfaces and `OCP\Share\IManager` provide resolution and policy building blocks. `lib/private/Share20/Manager.php` is the precedent for permission, instance policy and restriction-event checks. A stable identity must resolve consistently through shared aliases. A provider that cannot establish identity or authority fails closed.
- **Alternatives considered** — Display paths can change and have aliases. A hidden link share would create another content entry point. A point-in-time authority snapshot cannot handle revocation.
- **Decision** — Maintain room ordering by node identity and parent, then derive one canonical numbering snapshot before applying audience filters. Preserve existing positions on reconciliation and append new siblings deterministically. Revalidate live ancestry before projecting rows or opening content.
- **Rationale** — Files events can invalidate cached projections, while current Nodes cover external changes and delayed event processing.
- **Alternatives considered** — Per-group numbering breaks citation agreement. An immutable file manifest does not track moves or edits.

## Visitor identity and schedule

- **Decision** — Use a room-scoped invitation, one-time email challenge and dedicated visitor cookie. Combine AppFramework brute-force protection with transactional address-specific counters. Use the instance mailer, UTC instants, a stored display timezone, synchronous lifecycle checks and a background closure sweep.
- **Rationale** — `OCP\Mail\IMailer`, the `BruteForceProtection` attribute and `OCP\BackgroundJob\TimedJob` support these patterns. A room-specific session can be invalidated independently of Nextcloud user sessions. Every protected request can enforce the deadline even when cron is late.
- **Alternatives considered** — Nextcloud account provisioning changes the sign-in model. Stateless visitor tokens complicate immediate revocation. Job-only transitions cannot enforce the deadline on requests.

## Rendering and exports

- **Decision** — Add a room-owned page adapter using the instance's supported raster capabilities (Imagick/PDF delegate and image decoding) and configured headless LibreOffice for Office-to-PDF conversion. Reuse temporary-file conventions and check capabilities explicitly. Use a bounded raster-to-PDF export for watermarked downloads and PDF indexes, and PHP ZipArchive/XMLWriter for a minimal XLSX workbook. Store text cells as text and neutralize formula interpretation in CSV.
- **Rationale** — `lib/public/IPreview.php` provides thumbnails without page selection. `lib/private/Preview/PDF.php`, `lib/private/Preview/Office.php` and `config/config.sample.php` show the configured renderer and isolated conversion pattern. Existing runtime primitives avoid a new package dependency. Paginated index output must preserve paths and metadata without clipping.
- **Alternatives considered** — Browser overlays do not attribute the delivered bytes. Core thumbnail URLs lack the room's page and identity checks. Whole-document rendering on first open puts the 300-page performance target at risk.
- **Decision** — Cache unwatermarked intermediate work by backing identity, source revision and renderer settings in private storage. Fetch the requested page first and generate additional pages on demand. Apply the requesting visitor's watermark after authorization for each response.
- **Rationale** — Repeat opens can reuse costly conversion work. Personalized bytes stay confined to their requesting session. Apply bounded processing, isolated converter profiles, temporary-file cleanup and expiry of cached intermediates.
- **Alternatives considered** — Sharing a cache of final pages complicates isolation and revocation. Converting all pages before the first response increases latency and memory pressure.

## Room events and CRM delivery

- **Decision** — Persist room Activity as the canonical record, with a transactional delivery outbox. Expose Activity to current deal-team roles and bridge Nextcloud Activity through a membership-aware provider/filter. Persist only opaque references in the bridge and resolve sensitive details within the room after authorization. Emit critical administrative actions to the existing admin audit pipeline.
- **Rationale** — `lib/public/Activity`, `apps/admin_audit` and `apps/webhook_listeners` provide Activity, audit and queued-job precedents. Activity records survive CRM failure and remain queryable when delivery is disabled.
- **Alternatives considered** — Direct posting from each controller couples the transaction to remote availability. Using generic webhook configuration directly misses room-specific approval, retry and payload rules.
- **Decision** — Resolve an instance-approved exact destination by ID, use `OCP\Http\Client\IClientService` with redirects disabled and preserve the instance outbound policy for every attempt. A private gateway must also be permitted by the instance policy. Store optional signing secrets encrypted. Apply finite timeouts and bounded plain-text response excerpts.
- **Rationale** — `lib/private/Http/Client/Client.php` enforces the instance's local-address rules. A room admin selects an approved record without taking control of outbound routing. Approval and configuration changes can invalidate queued attempts.
- **Alternatives considered** — Arbitrary URLs and enabling local-address access from a room controller would weaken the instance policy. A synchronous retry loop occupies a web request and lacks durable delivery state.
