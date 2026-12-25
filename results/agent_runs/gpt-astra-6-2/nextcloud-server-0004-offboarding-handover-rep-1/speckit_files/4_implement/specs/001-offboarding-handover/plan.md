<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Offboarding and Handover

**Feature** `001-offboarding-handover` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Ship a default-enabled Nextcloud 36 app that opens a live, filtered Files handover when an authorised manager schedules a departure. At cutoff, a durable worker revokes access, removes personal material, transfers work and reconciles the results. Manual and HR commands use the same application service, authority checks and lifecycle.

## Technical Context

| Area | Implementation target |
|---|---|
| Platform | Nextcloud Server 36, PHP ^8.3, OCP AppFramework, Symfony Console, Vue 3.5, TypeScript, Vite and Node 24 per the root manifests |
| Storage | Portable Nextcloud migrations, IDBConnection and query builder on supported databases. Store file content in Files and private generated reports in appdata. |
| Integrations | Files mounts/cache, DAV, trashbin, versions, sharing providers, provisioning, groups, authentication, remote wipe, absence, mailbox vacation-rule adapter, Activity, notifications, mail, admin audit and consent-gated telemetry |
| Performance | Index due plans, reminder and callback work. Claim due cutoffs within the five-minute cron interval under normal load. Page tree traversal and share enumeration, stream personal ZIPs, batch moves with checkpoints. Keep cutoff claiming independent of long transfers. |
| Tests | PHPUnit service and integration fixtures, Behat DAV/OCS, Vitest components and Playwright account/Files workflows. Live instance acceptance includes desktop, mobile, real mailbox delivery and device wipe. |

## Constitution Check

**Before research — pass.** The constitution is an unratified template with no operative principles. Apply AGENTS.md for access checks, repository conventions, licensing, regression coverage and live validation. This multi-subsystem feature warrants a maintainer design ticket before implementation.

**After design — pass.** The interfaces below scope access before reads and writes. Existing personal and CLI transfer callers retain their behavior. The validation guide ties changes to unit, integration and live tests. Use focused reviews for the mount/privacy layer, cutoff/core integrations and HR delivery. Human testing, disclosure and DCO apply before submission.

## Project Structure

| Repository path | Responsibility |
|---|---|
| specs/001-offboarding-handover/ | [Research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md) and [validation](quickstart.md) |
| apps/offboarding/ (new) | appinfo declarations, migrations, PHP controllers/services/mappers, background jobs, commands, listeners, settings, Vue screens, translations and tests |
| core/shipped.json, apps/offboarding/appinfo/info.xml | Package the app and enable by default on fresh installation and upgrade |
| apps/settings/src/sections/account-management/, apps/files/src/, apps/dav/ | Accounts action, Files actions/sidebar, DAV mount and read-only history surfaces |
| apps/files/lib/Service/, apps/files_sharing/, apps/sharebymail/, apps/federatedfilesharing/, apps/files_trashbin/, apps/files_versions/ | Extract reusable ownership operations and implement provider-specific filtering, deletion and share continuity |
| lib/private/Authentication/, lib/public/, apps/dav/lib/ | Credential coordinator, typed lifecycle events, absence contracts and service extensions |
| build/integration/, tests/playwright/ | Cross-app API/DAV fixtures and browser acceptance |

## Execution design

1. **Schedule and prepare (FR-001–005).** Form one open plan per leaver under a database uniqueness constraint. Commit changes, participant notifications and activity intents together. Freeze mutations at the saved deadline even during cron delay. Run immediate claims on save for today or earlier. Keep former successor grants tied to their original generation. Register Files actions for owned folders and the sidebar note for eligible viewers across web and embedded contexts. Enforce the same visibility in the server mount, DAV, previews, search and public share entry points. Reminder jobs use the current revision and send once, immediately for a short window.
2. **Claim and reconcile (FR-006).** Acquire a fenced lease by compare-and-set. All subsequent workers check its generation before committing effects. Snapshot source identities, policy restrictions, group relations, personal totals and targeted trash/version provenance before any destructive operation. Obtain storage locks for the affected nodes. If identity, ancestry or a prior outcome cannot be verified, stop at the affected step with a recoverable diagnostic. Recheck successor and initiating authority before grants.
3. **Run the eight steps in specification order.** Disable access and request wipe. Permanently purge marked content and related history. Reserve one collision-safe dated folder, preflight encryption/quota, move owned work in batches, and record destination node mappings. Rebind outgoing provider shares in place, preserving all restrictions and URL tokens. Convert eligible preview grants. For incoming shares use pre-role common group membership, retain original policy, and issue a single owner action for the rest. Add permitted groups and subadmin roles, recording admin and restricted assignments for review. Set open-ended absence and confirm the mailbox vacation rule. Build the report from committed counts and history, persist one PDF and dispatch creator/successor copies. A failed item blocks advancement. Release the active slot only on completion or cancellation.
4. **Integrate HR (FR-007–010).** Validate raw event authentication and mapping before any plan mutation. Use per-connector unique event reservation, scoped polling and approved callback endpoints. Admin controls cover delegation, presets, default time, lead toggle and absence text. See the wire contract for responses and retry timing.
5. **Publish and measure (FR-011–012).** Transactional outbox emits typed creation, update, cancellation, cutoff-start and completion events with plan and participant IDs. Emit admin audit records for all required plan, step and connector operations. Record the first authorised successor preview read once. When telemetry is enabled, publish monthly counts, HR fraction, median days from creation to cutoff, per-step failures/attempts and preview-opened fraction of plans with handover. Emit aggregates only. Verify zero export with consent off.

## Complexity Tracking

No constitution exceptions. Cross-app changes are limited to operations a standalone controller cannot enforce, particularly credential revocation, Files history privacy, share identity and open-ended absence.
