<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Offboarding validation

## Observed results

| Check | Result |
| --- | --- |
| Fresh Nextcloud 36 installation | Offboarding was enabled on a disposable SQLite instance. |
| Scheduling smoke test | The live service created and edited a plan with the same ID, showed the updated message to the leaver, recorded successor acknowledgement, and released the open claim when the manager cancelled. Lifecycle, notification and activity intents were acknowledged by the installed services. |
| Authenticated routes | On a disposable server, a scoped group admin retrieved the eligible successor list, created and edited a plan, and cancelled it through the authenticated routes. The leaver read the updated schedule through My offboarding. |
| PHPUnit | 16 tests and 54 assertions passed on SQLite and PostgreSQL 17. Coverage includes scoped grants, DST, immediate due timestamps, revision conflicts, reminder invalidation, outbox leases and filtered OCC output. |
| Application metadata and PHP | The bundled app metadata passed the shipped XSD. PHP lint passed for the new PHP files and the changed Settings controller. |
| Frontend build | Vite built the Offboarding and Accounts assets under Node 24. ESLint passed for the new frontend code and the scheduling spec. |
| Playwright | The Accounts scheduling scenario passed against the disposable server using Chromium in a browser container. It covered scoped scheduling, date edits, cancellation, and the leaver’s My offboarding view. |
| Autoloader checker | Ran in a scratch checkout. Composer generated the new app mapping. The checker printed its up-to-date result alongside a pathspec diagnostic for the untracked generated Offboarding `installed.php` file. |

## Acceptance criteria pending

| Criterion | Remaining validation |
| --- | --- |
| SC-001 | Measure the Accounts flow with representative managers. |
| SC-002 | Implement and time cutoff execution. Scheduling currently persists indexed cutoff intents. |
| SC-003 | Implement and verify preview exclusions, credential revocation and share continuity. |
| SC-004 | Implement and verify per-effect cutoff recovery and HR event deduplication. |
| SC-005 | Implement and verify opt-in survey metrics and opt-out behavior. |

Upgrade, MySQL/MariaDB, and the native Files, DAV, sharing and manual transfer acceptance scenarios remain pending.
