<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Validate link imports and folder feeds

Run these checks after implementation on a disposable Nextcloud 36 instance. Use a working web server, PHP 8.3+ with cURL, SQLite or PostgreSQL, Node 24/npm 11 and repository dependencies. Set up an owner, an Upload-enabled share recipient, a read-only recipient and a public-link visitor. Enable Files versions, Activity and Notifications. Use an HTTP fixture you control with a static file, mutable file, Basic or bearer protection, redirect, and configurable advertised and actual body lengths.

From the repository root as appropriate for your test installation:

```sh
npm ci
npm run build
php occ upgrade
php occ app:enable admin_audit
php occ background:cron
npm run test -- apps/files/src
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files/tests
bash build/autoloaderchecker.sh
```

Run `php -f cron.php` as the web server user between actions, or use the normal cron service. For immediate assertions wait for the attempt to reach a terminal state. Run the declared jobs from the installed instance, with two independent worker processes for race checks. See the [interface contract](contracts/folder-feeds.md) for request and response formats.

| Scenario | Check and expected outcome |
|---|---|
| Import | Add a known file into a writable folder containing the suggested name. The pending entry resolves to a matching copy with the ` (2)` suffix and the requester gets a success notice. Override the name once and test path-containing input. Read-only and public users cannot operate the feature. Repeat an eligible import into a Team folder and external mount, where feed creation is denied. |
| Transfer policy | Allow only the fixture hostname for internal testing, then remove the entry between attempts. Check public and approved sources, denied redirects, a six-hop redirect chain, and enforcement through the instance proxy. Confirm that toggling global local-address permission does not change feature policy and the off-origin fixture receives no credentials. Run the same checks during metadata probes and execution. |
| Transfer limits | Configure a small file limit and budget. Exercise an oversized announced body, an unknown-length body, a truncated body, an exhausted quota and parallel attempts charging one user. Inspect counters and the destination. Combined admitted bytes stay within the allowance, failed and unchanged bytes count, and failed publication leaves content and versions intact. |
| Scheduled updates | Create hourly, daily and weekly feeds. Confirm immediate initial runs and correct next due times. Advance the test clock across a missed slot, midnight and a DST transition in the instance timezone. Change source content and compare the original share link, file ID, original content in versions and owner quota. Repeat with identical bytes and verify no new version. Rename and move the parent folder before another run. |
| Team lifecycle | Edit a teammate's same-origin path with empty credential fields and run it. Confirm authorization works and the read response contains only a configured flag. Change origins and check credential requirements. Disable, delete or remove creator Upload access; verify pause, notifications and takeover with the new creator's allowance. Check five sequential failures and reset on resume. Delete the managed node, destination and feed controls in separate cases. Verify control deletion leaves its file. |
| Publication races | Start two simultaneous runs for one feed, and independent runs for another. Pause, delete, disable the feature or revoke permission during a slow transfer. Confirm stale attempts cannot publish, independent feeds can advance and attempts never duplicate a write or version. Exercise quota, conflict and commit errors on local, primary object storage and encrypted configurations, plus compatible external imports. |
| Triggers | Copy the URL for a triggered feed. POST an empty body and then a filename override. Check identity, restoration of the configured name on the next run and rejection of an occupied name. Verify correct/wrong/missing signatures, invalid override and 30-request rolling limit with parallel clients. Paused and missing feeds reject requests. |
| Activity, audit and telemetry | Review actor and outcome data, source host and bytes in the appropriate views. Confirm source query secrets, auth, signing keys and trigger tokens are absent from events and request logs. Test with auditing enabled and disabled. Verify opt-out and aggregate-only reporting with the bundled usage survey available. |

For an unsigned smoke test, copy the trigger URL into a shell variable without recording it in command history, then run `curl -sS -i -X POST "$TRIGGER_URL"`. Expect HTTP 202 and a queued attempt. Use the same body bytes for HMAC calculation and submission when signing is enabled.

For acceptance, record first-import and creator-takeover timing, task success and ease ratings against SC-001 and SC-003. Record at least 20 scheduled, manual and triggered runs for SC-002. Save limit and concurrent-run results for SC-004. Compare opted-in reporting windows for SC-005 over rollout, with the same threshold, denominator and 48-hour definition.

## Trigger endpoint logs

Serve capability URLs over HTTPS. Configure each reverse proxy and web server to omit access log entries for the trigger endpoint or redact the capability and query string before writing them. Verify this with a disposable capability and inspect the logs at each layer.
