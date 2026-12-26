<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Offboarding and Handover

**Feature** `001-offboarding-handover` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Feature specification](spec.md)

## Summary

Ship a default-enabled Offboarding app for Nextcloud 36. Manual and HR requests enter the same authorization, scheduling and execution services. Give the successor a live, revocable Files mount during preparation. At cutoff, a durable worker disables the account and transfers owned work and responsibilities in the specified order. Keep the originals of share tokens and record provider-level outcomes so administrators can reconcile the handover and resume a failed step.

## Technical Context

| Area | Implementation target |
| --- | --- |
| Runtime | Nextcloud Server 36, PHP 8.3 baseline, AppFramework OCS controllers, Symfony Console, Vue 3 and TypeScript using the repository build and translation pipelines. |
| Persistence | IDBConnection, app migrations, mapped entities, filecache identities, normal storage and share providers. Store protected PDF output in app data and secrets in the credentials manager. |
| Background work | Queued work plus indexed due-plan, reminder and callback scans. Run cron at least every five minutes and monitor backlog against the five-minute start target. Persist absolute retry deadlines and use a one-minute runner for timely callbacks. |
| Limits | Page manifests by stable ID, stream ZIP and file reads, bound callback response capture to 2 KB and show 500 recent deliveries per connector. Avoid loading a user's file tree into memory. Match plan and item revisions on concurrent access. |
| Clients and tests | Standard Files/DAV namespace on web, desktop and mobile. PHPUnit for domain and adapter behavior, Vitest for Vue actions, Behat for DAV/OCS/provider contracts and Playwright for Accounts, sidebar and settings. Exercise SQLite and PostgreSQL plus platform migration compatibility. |

## Constitution Check

Before research, `.specify/memory/constitution.md` contains an unratified template with no adopted gates. Repository gates apply: use existing service boundaries, enforce permissions before side effects, cover changed behavior with regression tests, add SPDX headers and run the autoloader checker for new PHP files. Plan live and human verification before submission.

After design, each interface below has a server-side authority check, each persistent side effect has a recovery path, and the [validation guide](quickstart.md) covers client, provider and failure behavior. Design review passes with no exception. Before implementation, discuss the shared Files and DAV changes in a maintainer ticket. Suitable review units are the plan lifecycle, Files privacy/transfer primitives, cutoff orchestration and HR integration.

## Project Structure

| Location | Planned responsibility |
| --- | --- |
| `apps/offboarding/appinfo`, `lib`, `src`, `templates`, `tests` (new) | App metadata, routes, migrations, domain services, background jobs, commands, mount provider, settings, Activity/notification integration and Vue components. Register the app in both lists in `core/shipped.json`. |
| `apps/settings`, `apps/provisioning_api` | Accounts row action and shared per-target administration policy. Personal and delegated administrative pages belong to Offboarding. |
| `apps/files/lib/Service/OwnershipTransferService.php`, `apps/files_sharing`, `apps/sharebymail`, `apps/federatedfilesharing` | Extract staged transfer operations, retain provider metadata, rebind work grants and regression-test standalone transfers. |
| `apps/files_versions`, `apps/files_trashbin`, `apps/dav`, `lib/private/Authentication` | Scoped history access and permanent deletion, DAV mount and absence support, token revocation and device wipe. |
| `build/integration`, `tests/playwright` | Cross-app acceptance fixtures and browser journeys. Use shipped public event, Activity, mail, notification and audit integrations. |

The design documents under `specs/001-offboarding-handover/` are [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [quickstart](quickstart.md).

## Lifecycle and preview design

**FR-001–004, FR-015.** Centralize create-or-update, revision checks, cancellation, successor eligibility, delegation, timezone conversion and due claims. Queue effects in the same transaction as each transition. The server returns permissions for the Accounts action and My offboarding. New naming or reassignment takes effect at commit, immediately withdraws the former successor's mount/grants and queues notifications. Send the leaver the message by mail and in-app, and notify the named successor. Schedule one reminder for three days before cutoff, recompute on edits and include it in the first notice when the window is shorter.

**FR-005–007.** Mount “Handover from <leaver name>” at the successor's root. Wrap owned storage with read/list/metadata access and a scoped grant action. Filter every traversal and file-ID lookup by ownership, current plan generation, ancestry and recipient. Enforce this in DAV, search, download, preview/thumbnail, ZIP, version/trash and grant resolution, including public and embedded views. Invalidate mount, share, preview and client listing caches on policy changes. Independent rights retain their original source. Expose history through read-only backend adapters; deny mutations, restores and reshares outside the successor's grant action. Exclude incoming/external mounts from owned content. Subscribe to rename, move and deletion so a personal designation protects the entire subtree across historic identities. Suppress ambiguous history and stop before destructive transfer if it cannot be reconciled. Stream the leaver ZIP from canonical marked roots with authorization throughout streaming. Return only count and bytes to others, including in errors, Activity and reports.

## Cutoff execution (FR-008)

Acquire the execution claim before exposing any transferred data. Freeze a consistent inventory of ownership, personal lineage, provider share IDs and pre-handover group overlap. Coordinate concurrent storage writes with Files locking, verify snapshot revisions and re-inventory changes before mutation. Recheck successor eligibility at claim and before each transfer or role grant. Record each item intent before its operation and reconcile actual state before replay. Fence obsolete workers during writes. Stop with a resumable error when a backend cannot prove completion.

| Step | Operation and recovery evidence |
| --- | --- |
| 1 | Disable via IUser and verify backend state. Invalidate sessions, app passwords and both remembered-login mechanisms. Record each device and request wipe through RemoteWipe, retaining only wipe-handshake access. A recorded request suffices while a device is offline. |
| 2 | Permanently delete canonical personal subtrees, associated versions and trash, including previously deleted descendants. Bypass ordinary trash creation for purges. Verify absence from each backend against manifest keys and retain only aggregate deletion counts and bytes for disclosure. |
| 3 | Move remaining owned Files into “Handover from <leaver> (<YYYY-MM-DD>)”. Reserve the destination once, suffix collisions without overwriting, checkpoint old/new node identities across storages, and reconcile file counts and bytes. Fail explicitly on quota, locks or unsupported encryption. |
| 4 | Rebind outgoing user, group, mail, federated and public shares and surviving scoped handover grants to transferred nodes. Keep provider identifiers, link token, recipient, expiry, password, permission and other access conditions. Verify per provider and item. |
| 5 | Transfer incoming grants with prior group overlap. For each remaining owner, persist one limited re-share action. Only the sharer's affirmative decision creates the successor grant. Record pending decisions in the report. |
| 6 | Ensure successor membership and subadmin assignments once per group through group/subadmin services. Keep leaver memberships, exclude admin from both operations and flag instance-admin membership for manual action. |
| 7 | Set the disabled leaver's open-ended absence effective from cutoff, using the configured organisation, name and successor wording. Expose it through existing absence/reply consumers and validate with an actual sender. |
| 8 | Generate a reconciled report snapshot and PDF and deliver in-app and by email to the original creator and successor. Record each channel outcome. Use stable notification and mail message IDs and reconcile an uncertain mail handoff before retransmission. Finalize the report with the delivery/retry outcomes and issue completion Activity, event and callback. |

**FR-009–014.** Route signed HR input and explicitly authorized pilot input through the lifecycle service, with connector-scoped event reservations and terminal departure bindings. Commit receipt, match outcome, plan update and callback outbox atomically. Run callbacks outside the request path. The [contract](contracts/interfaces.md) specifies authentication, destination approval and retry timing.

**FR-016–017.** Persist the actor and transition on every plan or connector change, and step and attempt on cutoff events. Forward safe summaries through the audit integration. Publish Activity on creation/change to leaver and naming/completion to successor. Dispatch typed app events after commit with stable transition IDs. Include opt-in monthly counts, fraction HR-created, median creation-to-cutoff lead time, failed/attempted executions per step and distinct successors opening their preview per eligible plan. Exclude identifiers from exported metrics.

## Verification

Test state transitions with a fixed clock, two competing DB connections and crash injection immediately before and after side effects. Compare provider records and client-visible content, including access after changes made through another client. Maintain regression coverage for legacy ownership transfers and bounded absences. Follow the live guide for SC-001–005 before release.
