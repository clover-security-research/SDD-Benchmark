# Quickstart: Offboarding and Handover Validation

This guide is for a disposable Nextcloud 36 development/test instance. Use test accounts and test files only: cutoff permanently deletes designated personal files and disables the leaver account.

## Prerequisites

- Install this branch in a Nextcloud 36 instance with PHP 8.3 and cron mode configured.
- Enable the required existing apps: Files, Files Sharing, Files Trashbin, Files Versions, DAV, Notifications, and Admin Audit.
- Create three test users: an administrator, a leaver, and an enabled successor. Put the leaver and successor in a test group; grant the initiating team lead sub-admin authority over that group.
- Add a nested folder and sample files/versions to the leaver's Files. Create a share and a deleted item. Do not use production data.
- Configure the server's instance timezone, default cutoff time, callback host allowlist, and offboarding access settings.

## Install and inspect

1. Install/enable the app with the server's normal app deployment and `occ app:enable offboarding` flow.
2. Run the app's database migrations through normal Nextcloud upgrade/app-enable handling.
3. Open the administrator Offboarding settings and verify the team-lead default, cutoff time, message template, and delegated access.
4. Sign in as the authorized team lead and create a plan for the leaver with a future last working day. Verify that the existing plan is updated when the same leaver is submitted again.
5. Sign in as the leaver and mark a nested folder personal, download the combined ZIP, and add a note to a work folder. Verify other viewers see only personal item count/size.
6. Sign in as the successor and open the Files-root handover preview through web UI and WebDAV. Verify current files, notes, deleted items, and older versions are visible, and write/delete attempts against source items fail. Share an item from the preview and verify the share is associated with the transferred item after cutoff.

## Exercise the HR connector

1. Create a setup connector in administrator settings and record its one-time secret in a secure test location.
2. Submit a create event with an unsigned JSON body. Verify it is recorded for mapping and does not move the connector live.
3. Submit a uniquely matched signed create event using the exact raw body and signature format in `contracts/hr-events.md`. Verify a plan is created and the connector becomes live.
4. Replay the identical event ID. Verify it is acknowledged as a duplicate and causes no second plan effect.
5. Submit a missing or ambiguous primary email match. Verify the event remains unmatched and no plan changes.
6. Submit create, update, and cancel flows; rotate the secret and verify the connector remains live. Force a callback failure to inspect retry timing, status polling, and the 2 KiB response cap.

## Exercise cutoff and recovery

1. In a disposable account, set cutoff to the present/past and execute the queued job through configured cron or the normal test job runner.
2. Verify the leaver is disabled, sessions and tokens are revoked, wipe requests are marked, personal items and versions are permanently removed without trashbin recovery, and non-personal files and supported shares reach the successor's dated folder.
3. Verify group memberships remain on the disabled leaver, eligible memberships/assignments are applied to the successor, instance-admin membership is not transferred, and out-of-office has no end date.
4. Verify the creator and successor receive in-app and email reports and can download the PDF. Check counts, sizes, retries, incoming-share outcomes, and manual admin follow-up.
5. Force a supported step failure in a test environment, confirm later steps stop and the failed step is visible, then retry. Verify completed steps do not repeat and the plan completes or reports the next actionable failure.

## Automated checks

Add PHPUnit behavioral coverage under `apps/offboarding/tests/unit` and `apps/offboarding/tests/integration`, plus Vitest coverage under `apps/offboarding/tests/js` for added UI behavior. Run the repository's normal PHP and JavaScript checks for the changed apps. Validate runtime behavior on a live Nextcloud test instance before submission, including web, desktop/mobile-compatible Files access, WebDAV, and at least one supported database configuration.
