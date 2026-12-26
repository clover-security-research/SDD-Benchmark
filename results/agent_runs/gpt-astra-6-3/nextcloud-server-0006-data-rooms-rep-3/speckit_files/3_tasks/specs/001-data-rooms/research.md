<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Data Rooms research

## Packaging and access

**Decision** — Build a disabled bundled app in Nextcloud 36. Register a Files action via the Files script event, separate authenticated and public Vue entry points and a delegated settings page. Follow apps/files_sharing/src/files_actions and apps/webhook_listeners/lib/Settings/Admin.php. Pair IDelegatedSettings with AuthorizedAdminSetting on settings controllers.

**Rationale** — core/shipped.json distinguishes shipped and default-enabled apps. Room membership is independent of instance delegation. Existing public shares cannot express group inheritance, NDA versions or view-only page access.

**Alternatives considered** — Extending public links would couple revocation and events to unrelated shares. Global Files actions in public and embedded pickers would incorrectly offer room creation outside authenticated Files.

## Durable source authority

**Decision** — Validate the selected path and ID together through IRootFolder::getUserFolder and Folder::getById. Capture an app-owned read capability scoped to that exact source subtree and the selected mount's readable scope. Resolve through the backing owner's mount for personal shares and a persistent provider mount for team storage. Bind provider identity and enforce its restrictions. Resolve aliases to backing IDs before overlap checks.

**Rationale** — lib/public/Files/Folder.php warns that first matches can have different permissions. Creator membership cannot serve as a durable credential. IUserMountCache can locate candidates but cannot authorize them. Prove persistent resolution on each supported provider before rollout. If a provider needs creator credentials, implement a provider adapter before declaring support. Fail closed on uncertain scope or unavailable storage.

**Alternatives considered** — Copies drift. A creator path disappears on departure. Arbitrary mount fallback can expand authority. Use node events for invalidation and live containment checks for correctness even after external changes.

## Admission and consistency

**Decision** — Use IMailer, ISecureRandom, IHasher, BruteForceProtection and AnonRateLimit plus shared database counters. Use short transactions with a write to a singleton registry revision for structural changes and a room revision for roster mutations. Recheck predicates after acquiring the write lock.

**Rationale** — Database serialization works across web workers and supports SQLite without relying on SELECT FOR UPDATE. A unique root alone misses ancestor races. IP throttling alone cannot implement the address pause.

**Alternatives considered** — Browser timers, process locks and revocation by cookie expiry leave stale access. Recheck state on each request and run background transitions for idle rooms.

## Pages and exports

**Decision** — Use an isolated headless Office-to-PDF adapter with private temporary output, following the configured executable convention in lib/private/PreviewManager.php. Prefer an existing Files conversion provider only when it guarantees private output and equivalent isolation. Use Imagick with a restricted PDF delegate for page rasterization and marked raster PDF assembly. Draw paginated index rows with the same engine. Stream XLSX using XMLWriter and ZipArchive with explicit string cells.

**Rationale** — lib/private/Preview/Bitmap.php selects the first page and Office.php produces a preview. IConversionManager returns a path, so verify destination semantics before use. Test installed read/write capabilities, Unicode fonts, orientation and multipage fidelity. Run conversion without network or macros, with isolated profiles, bounded time, pixels, memory and disk, and cleanup on failure. Keep server-wide image policies intact.

**Alternatives considered** — Browser overlays expose originals. Full-document rendering before page one jeopardizes latency. Coalesce base renders by version, prewarm on grant/write, prioritize first pages and measure cold performance separately. No new Composer or npm dependency proposed.

## Evidence and delivery

**Decision** — Store authoritative events locally. Publish team notifications through OCP Activity IManager and a permission-aware IProvider. Dispatch CriticalActionPerformedEvent as consumed by apps/admin_audit/lib/AppInfo/Application.php. Follow apps/webhook_listeners/lib/BackgroundJobs/WebhookCall.php for IClientService and use a dedicated outbox.

**Rationale** — Optional apps and destination outages must leave local history usable. A destination revision prevents queued data reaching a replacement endpoint. Apply instance outbound controls on every connection, including tests, without redirects or app-level local-network exceptions.

**Alternatives considered** — Synchronous posting delays reads. Global listener configuration lacks room ownership and the required retry schedule. Use a minute-frequency worker and durable due times.
