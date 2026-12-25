<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Implementation Plan: Service Accounts

**Branch** `001-service-accounts` (Spec Kit identifier, detached HEAD `f8338cb584e`) · 2026-12-24 · [Specification](spec.md)

## Summary

Keep each service account as a local Nextcloud user. Core owns identity, authorization and credential state. Settings, occ, OCS and background jobs call the same services. Preserve ordinary sharing and storage behavior and check effective permission before every operation.

## Technical Context

- **Language and dependencies** PHP ^8.3, AppFramework, Symfony Console, TypeScript, Vue 3.5 and @nextcloud/vue. No new packages.
- **Storage** Core migrations using IDBConnection and portable query builder operations, existing app config, auth tokens and Files nodes.
- **Platform and project type** Nextcloud 36 server, bundled apps, web UI, DAV, OCS, occ and cron.
- **Testing** PHPUnit, Vitest, integration fixtures, SQLite and PostgreSQL including multi-worker contention, then live human trials.
- **Scale and performance** 50 simultaneous pairings, 140 rotations within 24 hours, 100 scans. Index due work and page through it with bounded worker leases. Never hold database transactions during HTTP.
- **Constraints** First-request invalidation across nodes, independent human review, unchanged ordinary user scopes, local users only. Exclude reverse conversion, federation and printer control.

## Constitution Check

Before research, pass. The constitution contains unratified placeholders and supplies no additional gates. Apply AGENTS.md for scoped changes, authorization, licensing and testing.

After design, pass for planning. The contracts separate roles and the validation guide covers negative paths and concurrency. Implementation requires SPDX headers, translated labels, unit coverage for changed logic, build/autoloaderchecker.sh for new PHP files and contributor validation on a live instance. Recommend a maintainer discussion ticket before coding, particularly for mount permissions and migration.

## Project Structure

### Documentation (this feature)

Under `specs/001-service-accounts/` use [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md) alongside this plan and the specification.

### Source Code (repository root)

| Area | Planned responsibility |
|---|---|
| lib/private/ServiceAccounts/, core/Migrations/ | Shared policy, transactions, mappers, event publication and scheduled work |
| lib/private/User/, lib/private/Authentication/Token/, lib/private/Files/, apps/dav/ | Password and session guards, inventory checks and mount permissions |
| core/Controller/, core/Command/User/ | OCS device endpoints, login flow and recovery guards, conversion command |
| apps/settings/lib/, apps/settings/appinfo/info.xml, apps/settings/src/sections/account-management/ | Register delegated section and personal panel, account filter, badge, membership and conversion |
| apps/provisioning_api/, apps/files_sharing/lib/Controller/ShareesAPIController.php, apps/files_sharing/src/components/SharingInput.vue | Account metadata and sharing results across authenticated, public and embedded consumers respecting existing visibility |
| lib/private/Accounts/, apps/files/src/components/FilesAppSettings/ | Private badge field and recipient folder picker |
| apps/admin_audit/, tests/lib/, tests/Core/, tests/integration/, apps/*/tests/ | Audit listeners and regression coverage alongside Vue component tests |

Keep cross-app enforcement in core. Expose narrow OCP interfaces and typed events to bundled apps. Register workers through core job registration and regenerate affected OpenAPI descriptions.

## Delivery sequence

**P1 by 14 January 2027** Split review by identity and delegated ownership (FR-01–06), authentication and lifecycle (FR-07–13), then pairing (FR-14–16). Land denial checks before exposing creation. Use one transaction for local user changes, assignments, credential inventory and session invalidation. Preflight unsupported backends and password-dependent storage before conversion. Clear cached sessions and reject stale sessions at request time. Block password recovery, provisioning resets, web login, Login Flow v2 approval and alternate token minting. Keep ordinary users on existing paths.

**P2 by 4 February** Build hub delivery (FR-17–20) and scan workflows (FR-21–24) separately on the inventory guard. For scans, resolve the current recipient root, reserve names exclusively with numeric suffixes, stream under quota, clean incomplete writes and publish Activity only after success.

**Across both releases** Ship FR-25–28 with each capability. Publish committed events to account and current manager Activity, record failed attempts separately in audit and dispatch notifications through the notification manager and mailer. Include administrator migration and retirement instructions, printable pairing instructions and an integrator recovery guide. Run SC-01–06 before 18 February freeze. On rollback suspend operations and drain workers, retaining core denial checks and records. Never downgrade past the identity guard with converted users present.

## Complexity Tracking

No gate exceptions. Separate logical and provider token IDs support asynchronous delivery without retaining active plaintext secrets.
