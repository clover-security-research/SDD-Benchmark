<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Phase 0 decisions

## Authority and timing
**Decision** — Register a distinct IDelegatedSettings section. Mirror apps/provisioning_api/lib/Controller/UsersController.php setEnabled checks for scoped management, including self exclusion, non-admin target for delegated user admins and subadmin accessibility. Keep creation policy separate. Use instance timezone, reject nonexistent local times and choose the earlier offset for ambiguous times. Persist the resolved instant.

**Rationale** — A visible Accounts action cannot establish authority. A minute-resolution due scan plus immediate dispatch avoids browser dependence. Use dedicated worker capacity for disablement because bulk copies can occupy ordinary cron workers.

**Alternatives considered** — Broad delegated admin checks conflate two roles. A single queued job per original date becomes stale after edits.

## Files and ownership
**Decision** — Follow apps/files_sharing/lib/MountProvider.php with OCP Files Config IMountProvider. Combine a filtered filesystem with provider checks for existing shares and DAV. Integrate apps/files_versions/lib/Versions/IVersionManager.php and apps/files_trashbin/lib/Trash/ITrashManager.php through owning-app adapters. Maintain lineage for deleted and renamed nodes and verify historical mappings before exposure.

**Rationale** — Permission bits alone expose names. apps/files/lib/Service/OwnershipTransferService.php couples moves with restoration and incoming share changes. Extract reusable primitives behind tested interfaces, preserving manual callers.

**Alternatives considered** — A snapshot misses edits. A normal root share cannot enforce exclusions or revoke all derived access.

## Account and absence
**Decision** — Add a narrow core service around lib/private/Authentication/Token/RemoteWipe.php and token provider enumeration. Retain only wipe protocol access for marked devices, invalidate remaining tokens and clear remember_login_tokens and legacy login_token preferences per lib/private/User/Session.php. Verify zero devices separately from marking failure.

**Rationale** — Deleting all tokens first loses wipe delivery. Extend apps/dav/lib/Service/AbsenceService.php and its readers with a cutoff instant and open end, replacement and reply text. Expose active reply to mail integrations even for disabled users. Require a configured incoming mail responder for delivery and validate with a real mailbox.

**Alternatives considered** — A distant last day misrepresents indefinite absence. Outbound server mail alone cannot respond to inbound mail.

## Delivery and reports
**Decision** — Use OCP HTTP client, explicit admin destination approvals per hop, encrypted connector material and a transactional outbox. Render escaped local report templates using app-scoped [dompdf/dompdf](https://repo.packagist.org/p2/dompdf/dompdf.json) verified in Packagist. Pin a compatible reviewed release during implementation, disable remote resources and scripts and bundle licensed Unicode fonts.

**Rationale** — Worker isolation prevents callback delays from blocking cutoff. Server rendering gives both recipients the same downloadable evidence.

**Alternatives considered** — Browser printing requires an interactive session. Automatic redirect following skips destination checks. Setup remains explicitly unsigned until first verified request per spec, with a conspicuous real-effects warning and restricted pilot ingress.
