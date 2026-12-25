<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Phase 0 research and decisions

## Delivery boundary

**Decision** — Register a default-enabled bundled app using core/shipped.json, appinfo/info.xml, IBootstrap, AppFramework controllers, typed events and Vue 3 entries in vite.config.ts. Use PHP ^8.3 from composer.json and the existing Vitest setup. Expose narrow server interfaces for privileged operations.

**Rationale** — version.php targets 36. The app owns workflow data while Files, authentication and DAV retain their invariants. Keep the app disabled on rollback only after draining open plans and revoking mounts. Retain evidence.

**Alternatives considered** — A settings-only implementation misses background and DAV access. A separate service duplicates identity and storage.

## Authority and time

**Decision** — Follow apps/provisioning_api/lib/Controller/UsersController.php setEnabled for subadmin accessibility and delegated administration. Reject self-disable. Interpret the lead toggle as controlling creation only. Persist the instance zone, falling back to UTC. Reject nonexistent local times and choose the earlier instant on overlap. Use a minute TimedJob plus immediate dispatch on save.

**Rationale** — Role changes matter at request time. An accepted departure survives creator logout. Compare calendar days only on save, otherwise compare instants.

**Alternatives considered** — Browser timers and a daily scan miss the access deadline.

## Storage and history

**Decision** — Model the mount on apps/files_sharing/lib/MountProvider.php. Track lineage on move, trash, restore and version creation. Index existing history from backend metadata before exposing it. Withhold ambiguous history and block destructive operations until ownership and lineage reconcile.

**Rationale** — Cache and ID reads and separate Sabre endpoints bypass a filtered directory listing. A marked folder can move.

**Alternatives considered** — Static shares and path prefixes leave stale access. apps/files/lib/Service/OwnershipTransferService.php combines incoming and outgoing processing and tolerates partial errors. Extract strict primitives with explicit result maps for the workflow, retaining existing standalone defaults and regression tests.

## Access and absence

**Decision** — Add a core facade around lib/private/Authentication token invalidation, RemoteWipe and remember-login cleanup. Extend apps/dav/lib/Service/AbsenceService.php and its storage, event consumers and reply integration for open-ended records starting at an instant. Require an enabled reply consumer that supports disabled users, verify its acknowledgement and test actual inbound delivery.

**Rationale** — Wipe acknowledgements require retained markers. DAV currently expects finite local dates. A calendar entry alone cannot send mail.

**Alternatives considered** — Removing all token rows loses wipe state. A distant end date schedules a false end. Where no reply provider exists, fail step 7 visibly until configured.

## Reports and external delivery

**Decision** — Use a server-side PDF adapter with [dompdf/dompdf](https://repo.packagist.org/p2/dompdf/dompdf.json) verified on Packagist, app-scoped Composer build, escaped fixed templates, bundled fonts and remote resources disabled. Require license, dependency isolation and PHP compatibility checks before packaging. Use OCP Http Client with explicit redirect handling and an administrator-controlled destination policy. Use PHP hash_hmac and hash_equals, and OCP security encryption for recoverable signing keys.

**Rationale** — Recipients need the same durable PDF. Callbacks may cross approved tenant boundaries. Authentication needs original bytes and a secret retrievable only by the verifier.

**Alternatives considered** — Browser printing cannot guarantee an artifact. Automatic redirects bypass destination checks. A single synchronous request cannot survive outages. Use durable per-transition deliveries and event IDs independent of the 500-row display window.
