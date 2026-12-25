<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Validation guide for Nextcloud 36

Run after implementation on a disposable configured instance with dependencies installed, a writable data directory, cron workers and a controlled HTTPS origin. Use the web server account for occ and cron. Enable Activity and Notifications where installed. From repository root run:

```sh
php occ status
php occ app:enable files_versions
php occ app:enable admin_audit
php occ background:cron
npm run dev
bash build/autoloaderchecker.sh
npm test -- apps/files/src
```

Run PHPUnit on an isolated test checkout with SQLite available (autotest resets test state):

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests
```

Cover every new branch with service/controller and component tests. Exercise actual database races with parallel workers on PostgreSQL too. Run the Files browser scenarios in tests/playwright. Schedule `php -f cron.php` every minute on the live fixture and check the worker logs. Use [API expectations](contracts/files.md) and [state transitions](data-model.md).

## Live walkthrough

1. Share a folder with two custom Upload members and a reader. Include a public upload link. Check New, folder sidebar and embedded pickers. Only eligible signed-in users can import or manage feeds. Verify direct API denials with known IDs. Check Team and external mounts allow imports only.
2. Serve a known drawing with Content-Disposition. Import twice, leave Files mid-transfer and verify progress, notifications, byte equality and the (2) suffix. Try invalid names, blocked addresses, interrupted streams, locks and exhausted owner quota. Expect safe errors, no partials or retained import credentials.
3. Create a daily authenticated feed. Check immediate run, listed fields and next due. Share, favourite and open the result. Alternate identical and changed payloads 20 times, checking ID, mtime, versions and all references each time. Edit same-site path as second member with blank password. Verify creator remains unchanged. Move folder, rename target explicitly and test conflicting names. Delete target during transfer and confirm no recreation.
4. Remove one of two Upload grants, then the last during a pending run. Only final loss pauses publication. Restore access and verify explicit takeover, notices and accounting. Repeat with disabled and deleted accounts. Force five failures, checking unchanged success resets streak and budget skip leaves it intact. Delete feed and confirm file survives.
5. Create a triggered feed and copy its URL into TRIGGER. Run unsigned first, then configure a disposable Advanced secret in SECRET and repeat the empty request expecting 401. Sign the empty body as follows.

```sh
curl -i -X POST "$TRIGGER"
curl -i -H 'Content-Type: application/json' --data-binary '{"name":"build.txt"}' "$TRIGGER"
signature=$(printf '' | openssl dgst -sha256 -hmac "$SECRET" -hex | awk '{print $NF}')
curl -i -X POST -H "X-Nextcloud-Feed-Signature: sha256=$signature" "$TRIGGER"
```

   Expect 202 for valid submissions. Change source bytes between runs to verify temporary names revert. Test source overrides, altered body, paused and absent feeds and call 31 across clients. Check origin logs for absence of cross-site credentials.

6. Use controlled public and private fixtures with exact and wildcard rules, redirects through hops five and six, changed DNS answers and instance proxy. Verify refused destinations receive zero requests. Race two imports against one daily limit with exact, missing, understated and oversize lengths. Check consumed bytes after interruption, midnight reset and seven-day cleanup. Disable feeds then master mid-run and confirm publication gates. Inspect Activity and audit for actors, results and redaction.
7. Test hourly, daily, weekly and raised minimum schedules with a controlled clock including DST. Measure 100 due starts (at least 95 within five minutes), FIFO overlap and crash recovery. Have ten pilot users import within a minute and ten maintainers edit unaided, requiring nine successes per group. Verify opt-out records nothing. On opt-in compare aggregates to fixture totals, then evaluate the under-4% repeat rate over the first full quarter after release.

The contributor must repeat live validation before submission.

## Local acceptance evidence, 2026-12-24

Two disposable Nextcloud 36 installations used PHP 8.3.35, SQLite and PostgreSQL 16.16. The test origin served mutable bytes from a private interface. A fixture DNS resolver mapped only the test hostname to the controlled server. The transfer used the instance hostname exception and the production cURL callbacks. No production data or credentials were used.

- Files installed with the six transfer tables on both databases. The focused PHP suite ran 50 tests and 124 assertions per database, including the log tests. PHPUnit reported six notices. Composer regenerated the Files maps. The autoloader checker passed in a disposable repository copy.
- Production Vite build passed with chunk size warnings. All 359 Files Vitest tests passed across 47 files using four workers and a 60-second hook timeout. The first run timed out in the existing sidebar setup hook.
- Both databases delivered duplicate imports with numbered names, skipped identical feed content and retained the file ID across a temporary trigger name and reversion. A separate fixture alternated content for 20 deliveries and retained the ID throughout. Deleting the target removed the feed. An expired run with a matching publication digest recovered as unchanged and discarded its input. Pausing cancelled pending work.
- Two PostgreSQL processes read the same queued generation. One claim succeeded and one returned conflict. For two simultaneous reservations of 7 against a ceiling of 10, one was accepted and one skipped.
- The streaming adapter staged 128 MiB with a 96 MiB PHP memory limit. This check measured retrieval only. A minute scan followed by direct worker execution completed all 100 due fixtures in 22 seconds. This measures the isolated scheduler and workers, excluding deployment cron latency.
- A shared folder with Read and Create granted feed access. A reader received 403. HTTP checks exercised administrator settings, authenticated list and edit, unauthenticated denial, exact-body signing, pause, resume and capability rotation. The shared rate check returned 400 for 30 invalid admitted bodies and 429 on call 31.
- Chromium opened New → Add from link on the SQLite installation and displayed the refusal for a loopback URL. The standard Docker Playwright launcher could not start without a Docker socket. The five new specs were discovered. For the scheduled and signed build scenarios, set LINK_TEST_SOURCE to a controlled URL reachable by Nextcloud and run minute cron.
- The opted-in fixture recorded 121 runs, a median of 9 bytes and 10 unchanged successes. The repeat-upload unit fixture measured one repeat in two large uploads. Schedule the production review for the first business day after the first full calendar quarter following general availability. Compare repeat count divided by qualifying uploads to 4% and record the denominator.

### Access logs and remaining verification

Before enabling build submissions, suppress the entire path suffix after `/apps/files/feeds/trigger/` in reverse proxy, origin access, tracing and error logs. Include deployments with an index.php or subdirectory prefix. Send a disposable trigger, inspect all logging layers for the literal test capability and rotate it by leaving and re-entering triggered mode. The PHP development server records raw request paths by default. Application log filtering alone cannot protect server access logs.

Repeat the walkthrough above before submission, including real DNS and proxy exclusions, Team and external storage, embedded views, simultaneous permission changes and interrupted publication. A CLI deletion without a logged-in session produced trash version-directory warnings. Verify normal authenticated trash and version history with an open share. The two ten-person pilots and the post-release quarter require real participants and elapsed time. The automated checks do not establish these outcomes.
