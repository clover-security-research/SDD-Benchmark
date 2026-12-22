<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Implementation Plan for Offboarding and Handover

**Feature identifier** `001-offboarding-handover`  
**Checkout** Detached HEAD. Spec Kit resolved the feature identifier from the configured feature directory.  
**Date** 2026-12-09  
**Specification** [Offboarding and Handover](spec.md)

## Summary

Ship a bundled Nextcloud 36 app that coordinates account offboarding, provides a Files handover preview, executes and reports the ordered cutoff, and synchronizes connector-owned plans with HR. Keep plan coordination and authorization in the app and route operations through the existing subsystem owners. Use durable claims and step checkpoints so a concurrent edit, job restart or duplicate event cannot create competing handovers.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and platform | PHP 8.3+, Vue 3 and TypeScript in the current Nextcloud 36 server checkout |
| Dependencies | Nextcloud OCP app, DB, files, auth, groups, jobs, notification, settings and event APIs. Existing Files, sharing, DAV, Activity, admin audit and mail integrations. Composer PDF renderer selected in [research](research.md). |
| Storage | Nextcloud DBAL migrations and query builders across supported databases. Existing user storage and Files metadata. App configuration for defaults and encrypted connector secrets. |
| Testing | PHPUnit against SQLite and PostgreSQL, Vue/Vitest and Playwright, live Nextcloud with real DAV clients and a controlled HR receiver |
| Performance | On a healthy beta instance, 95% of due plans start within five minutes. Index due work, paginate management and logs, and stream file inventories and archives. |
| Scope and constraints | Per-leaver authorization and state serialization, per-connector deduplication, bounded diagnostics, and backend-specific file/share eligibility. Keep current ownership-transfer entry points compatible. |

## Constitution Check

**Before research.** The constitution file is an unfilled template and defines no enforceable gates. Apply the supplied Nextcloud agent and contribution guidelines. Use existing subsystem APIs, enforce permissions on the server, provide behavioral tests and live validation, and include SPDX headers and AI disclosure when contributing.

**After design.** The design puts access checks before reads and mutations, preserves existing transfer entry points and includes functional coverage across authenticated Files, DAV, public share and embedded paths. Runtime validation and the PHP autoloader check belong to implementation. No constitution exception is required. Discuss the cross-subsystem interfaces with maintainers before implementation and review the feature in focused increments.

## Project Structure

### Planning artifacts

- [Research](research.md)
- [Data model](data-model.md)
- [Interface contracts](contracts/interfaces.md)
- [Validation quickstart](quickstart.md)

### Source layout

| Path | Planned integration |
| --- | --- |
| `apps/offboarding/appinfo/`, `core/shipped.json` | App registration, settings, routing, commands, background jobs and default enablement |
| `apps/offboarding/lib/`, `apps/offboarding/src/` | Domain services, migrations and mappers, authorization, UI, connectors, workers and reporting |
| `apps/settings/`, `apps/provisioning_api/` | Accounts actions and reusable account-management policy |
| `apps/files/`, `apps/dav/` | Files actions/sidebar, mount and history access, ownership transfer and absence integration |
| `apps/files_sharing/`, `apps/files_trashbin/`, `apps/files_versions/`, `apps/sharebymail/`, `apps/federatedfilesharing/` | Share lifecycle, history provenance and targeted purge |
| `lib/public/`, `lib/private/` | Reusable typed events and narrow core hooks where existing contracts cannot express the operation |
| `apps/admin_audit/`, `apps/offboarding/tests/`, `tests/playwright/` | Audit integration and behavioral regression coverage |

## Design and implementation sequence

1. Establish persisted plans, settings, actor checks, edit/claim serialization, and Accounts and My offboarding surfaces. Enqueue versioned reminders and assignment messages. Log creation and changes to Activity, and publish typed lifecycle events after commit. Covers FR-001–005 and the management portions of FR-020–021.
2. Add the live Files mount and permission projection, personal marks, notes, ZIP and history adapters. Apply policy to previews, archives, direct content reads, share creation and recipient access. Test embedded and public sharing consumers, alongside Files web, DAV and representative mobile and desktop clients. Covers FR-006–008.
3. Implement the cutoff steps with persisted work identities and provider adapters. Validate the successor before disabling the leaver and before each successor-dependent action. An ineligible successor at claim produces a failed first step without disabling the leaver. After claim, edits remain locked and retry uses the frozen successor. Covers FR-009–014.
4. Add connector settings, mapping preview, signed intake and polling, callback dispatch and the authorized log. Reuse plan policy, with additional restrictions for connector ownership and admin leavers. Covers FR-015–019.
5. Finish operational commands, audit, Activity and opted-in telemetry. Use the existing server telemetry integration for aggregate plans per month, HR proportion, lead time, failures by step and unique successor preview opens. Define denominators by cohort and count each plan/assignment once as applicable. Verify upgrade/default enablement, unit tests and live acceptance. Covers FR-020–022 and SC-001–005.

## Ordered cutoff

| Step | Execution and recovery |
| --- | --- |
| 1. Disable access | Claim and invalidate preview access. Disable the account, mark wipe-capable device tokens for wipe, revoke other credentials and remove remembered logins. Preserve only the restricted wipe handshake as needed. Reconcile each durable token operation before advancing. |
| 2. Purge personal material | Resolve the deduplicated marked subtree inventory, suppress trash creation during deletion, and purge associated trash and version entries. Record aggregate totals before mutations and verify absence on retry. |
| 3. Move owned Files | Reserve one recognizable destination per plan, using a stable collision suffix. Persist source/destination identities and mappings. Move remaining eligible work using the existing ownership-transfer behavior and reconcile destination nodes following an interrupted move. |
| 4. Preserve outbound shares | Update eligible shares and provenance against transferred nodes through provider operations. Preserve existing identities, tokens and recipient access. Rebind eligible preview-created shares after transfer and record exclusions. |
| 5. Handle incoming shares | Transfer eligible shares when the original sharer was a teammate at claim and provider policy permits. For other accessible incoming shares enqueue one action for the original sharer. Revalidate current permissions when clicked. |
| 6. Grant group roles | Add missing memberships and subadmin assignments from the cutoff snapshot, preserving existing grants and leaver memberships. Report the skipped instance-admin group and associated authority. |
| 7. Set absence | Use the configured message and successor, with indefinite end semantics and cutoff as start. Upsert and emit ordinary absence events once. |
| 8. Deliver report | Finalize one aggregate report and enqueue in-app and email delivery to original creator and successor, deduplicating equal recipients. Connector plans use the connector creator. Serve a PDF from the same report snapshot. |

Database effects and outbox intents commit together where possible. Filesystem effects reconcile against persisted identities before replay. Use stable effect identities for notifications and mail submission. For crash-safe mail recovery, require a delivery adapter or transport with durable idempotent acceptance keyed by the message identity. A generic SMTP send can return an ambiguous result after acceptance and cannot by itself provide exactly-once delivery. Verify this integration before claiming SC-005.

## Acceptance

The [quickstart](quickstart.md) defines live exercises for role boundaries, due-time latency, privacy, preserved access, connector behavior, crash recovery and reporting. The highest-risk integrations are history lineage across storage providers, public and federated share rebinds, wipe after credential revocation, and deduplicated mail submission. Prove these against representative live fixtures before beta.
