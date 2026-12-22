<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->


# Validation Quickstart

Run these checks after implementation on a disposable Nextcloud 36 instance with separate owner and collaborator accounts, a writable share, a read-only share and an upload-enabled public link. Include the shipped Activity, Notifications, Versions and survey client apps, enable admin audit, and configure cron. Use a controllable HTTP(S) fixture with known file bytes, mutable contents, metadata headers, authentication and configurable transfer behavior. For private fixtures, approve the exact fixture hostname in Files settings and leave the global local-server setting at its existing value.

From the checkout, with PHP and frontend dependencies installed and a test database configured:

```sh
npm run build
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files/tests
npm test
npm run playwright:install
npm run playwright:setup
npm run playwright
build/autoloaderchecker.sh
```

On the disposable instance, run `php occ upgrade` for migration and default checks on an upgraded copy. Run `php occ background:cron` and invoke `php -f cron.php` as the server user to process due work. Repeat cron invocations where a dispatcher queues a worker or wait for normal cron. Check both fresh and upgraded installs for the defaults in the [interfaces contract](contracts/interfaces.md).

| Scenario | Procedure and expected outcome |
| --- | --- |
| One-off import and permissions | As collaborator, import a fixture with a download header into a folder already holding that filename. Observe progress and notification and verify both files. Try an invalid name, read-only folder and public share. Expect rejection and neither feature on public shares. Verify one-off imports work on eligible Team folders and external mounts and that the Feeds tab is absent there |
| File identity and history | Create a daily feed and run cron. Share and favourite the resulting file, change fixture bytes and run again. Verify the same file ID and link, preserved favourite and previous content in Versions. Repeat unchanged and verify no new version. Try a rename collision and verify both files remain untouched |
| Rotation and trigger overrides | Copy a trigger URL and send a POST with the saved defaults. Verify 202 before transfer completion. For a signed feed, use the header and raw body in the contract to test a filename and URL override, then trigger with defaults and check the saved file name returns. Test missing signature, malformed JSON, rotation and the shared 30-call limit |
| Access and lifecycle | Remove Upload permission from the creator or disable/delete their account. Run cron, verify access pause and eligible-member notifications, then resume as collaborator and verify charges switch. Move the folder and verify lookup. Delete the managed file while work is pending and verify the run never recreates it. Separately delete a feed and verify its file stays |
| Limits and concurrency | Configure 1 MiB max and a small daily budget. Run concurrent transfers whose combined size exceeds the budget. Verify usage stays within the cap and the charged user is notified. Repeat with a missing size, misleading metadata and interrupted transfer. Verify no partial file and an unchanged previous feed file after failure |
| Destination and credential policy | Use controlled approved and denied fixtures and inspect fixture access logs. Verify probes and workers contact only approved destinations, including redirects and signed overrides. Test credential retention on same-origin HTTPS and verify credentials are absent at other origins. Repeat with configured proxy settings |
| Scheduling and stale work | Exercise hourly, daily and weekly due slots, clock transitions and switches using controlled time or integration tests. Verify one run per slot, minimum interval enforcement and cancellation after permission revocation, pause, deletion or switch-off. Queue manual and scheduled work together and verify one publisher per feed |
| Notifications and reporting | Produce five consecutive failures, verify pause and creator/owner notices, and verify budget skips leave the streak intact. Review folder Activity and admin audit for actors, changed fields, safe URLs, bytes and trigger IP. Compare opted-in aggregates with known fixture runs and verify no export with opt-in disabled |

For an unsigned trigger's empty-body request, set `TRIGGER_URL` to the copied URL and run `curl -i -X POST "$TRIGGER_URL"`. Use throwaway credentials and avoid recording token-bearing URLs in shared test output.

For rollout validation, time first imports and takeovers against SC-001 and SC-003, record version and limit acceptance results for SC-002 and SC-004, and compare the opted-in repeat-upload rate to the SC-005 baseline after rollout.

## Implementation validation status

The implementation checkout lacked host PHP, the populated `3rdparty` submodule and installed frontend dependencies. The frontend build stopped at the Vite invocation and the autoloader checker stopped while initializing Composer. A disposable Nextcloud instance and its mount matrix were unavailable. Proxy enforcement and interrupted staged publication remain unverified. Keep the live acceptance tasks open until these scenarios have run against the completed transfer path.

A standalone PHP 8.3 CLI later passed syntax checks on the added PHP files and exercised four schedule cases covering the spring gap, autumn overlap, repeated-slot suppression and weekly selection. The Nextcloud PHPUnit suite and database matrix still require the application dependencies and test instances.
