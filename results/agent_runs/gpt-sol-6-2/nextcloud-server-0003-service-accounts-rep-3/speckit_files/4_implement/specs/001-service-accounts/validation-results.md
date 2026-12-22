<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Service Accounts validation

Validation used disposable Nextcloud 36 fixtures with a trusted test TLS certificate, local SQLite and PostgreSQL, a captured SMTP sink, and an HTTPS receiver that could switch from failure to acknowledgment. No live credential values, scan content, or private badge identifiers are included here.

| Criterion | Evidence | Status |
| --- | --- | --- |
| SC-001 | HTTPS enrollment succeeded with the printable six-digit setup data. | Ten-person installer pilot pending. |
| SC-002 | 50 concurrent client requests behind one address received 50 distinct credentials. A 51st request was denied. | Passed in the HTTPS fixture. |
| SC-003 | DAV accepted an issued credential, denied it while disabled, accepted it after re-enable, then denied it after self-rotation and revocation. Regression tests exercise exact expiry, stale inventory revisions, and the old bearer after rotation acknowledgment. | Passed in the HTTPS fixture. Twelve concurrent DAV requests raced each disable, revocation, and self-rotation. Every request started after the cutoff returned 401. |
| SC-004 | A private HTTPS receiver passed verification and acknowledged all 140 staged rotations after recovery. All 140 original credentials authenticated during the failure pass and were refused after acknowledgment. All pending bearer copies were cleared. The receiver captured identical payload digests for the 132 deliveries it observed on both passes. The fixture advanced scheduled retry eligibility through the database. | Passed with controlled retry scheduling. |
| SC-005 | The challenge redirected an unsigned browser to login. After confirmation and exchange, six uploads produced a latest-five list. The device retrieved a thumbnail and original content. An unrelated file was absent from the list and could not be retrieved. A regression test verified current group checks and replacement invalidation. | Automated and HTTPS scenarios passed. Ten-person user pilot pending. |
| SC-006 | An existing local account kept its UID, app-password access, and an existing DAV file through conversion. The former password was denied. Automated conversion validation also covered group membership, earlier credential expiry, scopes, and interactive session invalidation. | Plain-storage scenario passed. A separate HTTPS fixture verified that a recipient could read the same shared file before and after owner conversion. A live instance configured with per-user encryption keys refused conversion and retained the enabled local account. Master-key operation needs target-instance verification. |

## Build and regression checks

- The production build and affected frontend lint and Vitest checks passed. Vitest passed all 24 tests.
- SQLite passed 121 core tests and 105 authentication and session tests. PostgreSQL passed 40 focused core tests. The host required an extracted PHP runtime and a disposable PostgreSQL database for the test harness.
- Seven service account Playwright cases and the unified recipient-search regression passed in focused runs. A broader exploratory unified-sharing run encountered existing dialog selector drift and a SQLite lock during overlapping fixture runs. The focused recipient-search check was rerun serially.
- PHP syntax and the repository autoloader checker passed. An existing SQLite fixture upgraded successfully with a higher PHP memory limit. It reported existing schema drift in the system tag, job registry, and federated invite tables.
- The HTTPS fixture sent notification emails to a local capture sink. A sampled test bearer was absent from the Nextcloud and HTTP fixture logs. Native Chromium loaded the Accounts policy, the delegated inventory in Personal settings, the private badge after save and reload, and the scan folder controls in the Files section of Sharing settings. Legacy and unified sharing recipient searches both returned the service account annotation.

## Rollout reporting

The instance-administrator metrics endpoint reports current account origins and credential sources, a first-pairing median, acknowledged and failed automatic rotations, daily scan deliveries, and successful authorized Print again responses. Aggregate arithmetic and retry payload identity have automated coverage.

A contributor should repeat the quickstart on the target release instance, including encryption preflight, mail and in-product notifications, delegated administration, and both live pilots. This fixture did not have independent human participants.
