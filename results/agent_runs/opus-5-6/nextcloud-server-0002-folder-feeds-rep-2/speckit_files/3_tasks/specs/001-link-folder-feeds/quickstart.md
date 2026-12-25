# Quickstart: Validating Add from Link and Folder Feeds

These scenarios show that the finished feature works on a live instance. Expected responses are defined in [contracts/](./contracts/), stored values in [data-model.md](./data-model.md).

## Prerequisites

- PHP 8.3 or later with `curl`, `intl` and a database driver; Node 24
- The `3rdparty` submodule: `git submodule update --init`
- The `activity`, `notifications` and `groupfolders` apps, which are not in this repository, for Activity, notifications and Team folders

```bash
npm ci && npm run build
php occ maintenance:install --admin-user admin --admin-pass admin
php occ app:enable admin_audit files_versions files_sharing
php occ background:cron
php -S 0.0.0.0:8080 -t .
```

Use a real domain or container name for the instance if the test source must be a different host. Create the users `jakob` and `priya`, and let `jakob` share the folder *Reports* with `priya` with Upload permission.

**Test source**: any web server whose content you can change, reachable under a host name that resolves to a private address, for example a second container `source.test.internal`. Loopback addresses are always refused, so `localhost` cannot be used.

**Run background jobs** without waiting for cron:

```bash
php cron.php
```

## Automated checks

```bash
composer run cs:check && composer run psalm
composer run openapi
build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files/tests/Link
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Log
npm run lint && npm run test
npx playwright test tests/playwright/e2e/files/links-feeds.spec.ts
cd build/integration && ./run.sh files_features/links-feeds.feature
```

Run the budget and slot tests on PostgreSQL or MySQL as well. SQLite serialises writes and hides race conditions.

## Scenario 1: Add from link (story 1)

1. As `jakob`, open *Reports*, choose *New → Add from link*, enter a public address and press **Add**.
2. Run the background jobs.

**Expected**: Progress is shown, the file arrives and a notification is sent. Repeating it creates `name (2).ext`. In `oc_files_links`, `url` and `credentials` are null.

3. Set the maximum size to 1 MB and add a larger file, first from a source that announces the size, then from one that uses chunked transfer.

**Expected**: The first is refused before downloading, the second is stopped. The folder has no new file and the temp directory no leftovers.

## Scenario 2: Internal hosts (story 2)

| Step | Expected |
|---|---|
| Use `http://source.test.internal/a.csv` with an empty list | "This address can't be reached from Nextcloud"; no request in the source's access log |
| Add `source.test.internal` to the list and repeat | Download succeeds |
| Let the source redirect to an unlisted internal host | Run fails; the other host receives nothing |
| Redirect to `http://169.254.169.254/` or `http://127.0.0.1/` | Refused, even if the host name is listed |
| Change the DNS entry of a public feed host to a private address, then run | Run fails without a connection |
| Set `allow_local_remote_servers` to true and use an unlisted host | Still refused |
| Configure an outbound `proxy` and repeat the first two steps | Same results; the proxy log shows `CONNECT` to an IP address |

## Scenario 3: Scheduled feed (story 3)

1. Create a daily feed for `data.csv`, run the jobs and share the file by link.
2. Run it again without a change at the source. **Expected**: result "unchanged", same modification time, no version.
3. Change the source and press **Run now**. **Expected**: same file ID, the share link shows the new content and there is one new version.
4. Stop the source during a transfer. **Expected**: the file is unchanged.
5. Let five runs fail. **Expected**: one notification at the first failure, one when the feed pauses.

## Scenario 4: Team management (story 4)

1. `jakob` creates a feed with user name and password. `priya` changes only the path. **Expected**: the next run succeeds.
2. `priya` changes the host without new sign-in. **Expected**: `400` with `auth_required`; the other host never receives an `Authorization` header.
3. A user without access requests `GET /feeds/{id}`. **Expected**: the same `404` as for ID 999999.

## Scenario 5: Trigger (story 5)

```bash
curl -i -X POST "$URL"
curl -i -X POST -d '{"url":"http://source.test.internal/42/app.zip"}' "$URL"
curl -i -X POST -d '{"url":"http://other.example/app.zip"}' "$URL"
curl -i -X POST "${URL%?}x"
BODY='{"name":"app-42.zip"}'
curl -i -X POST -d "$BODY" -H "X-Nextcloud-Signature: sha256=$(printf %s "$BODY" | openssl dgst -sha256 -hex | sed 's/.* //')" "$URL"
```

**Expected**: `202`, `202`, `400`, `404`, and `202` with a signing secret set. Without the header, a signed feed gives `401`. The 31st accepted call within a minute gives `429`. After **Reset URL**, the old URL gives `404`.

## Scenario 6: Creator loses access (story 6)

Repeat for each: remove the share, reduce it to read-only, let it expire, remove the user from the sharing group, disable the account, delete the account.

**Expected**: Nothing more is written, the feed is paused and members are notified. **Resume and take over** makes the resuming member the creator.

Also remove access **while a large download is running** in a worker that was started before the change. **Expected**: The content is discarded. This confirms that cached users and groups are refreshed.

## Scenario 7: Limits and audit (story 7)

1. Set the budget to 100 MB. Start ten 30 MB feeds of one creator with several workers in parallel:

   ```bash
   for i in 1 2 3 4 5; do php occ background-job:worker -t 2m 'OCA\Files\BackgroundJob\RunFeedJob' & done; wait
   ```

   **Expected**: Three runs succeed, at most three run at once, recorded usage is at most 101 MB, and there is one budget notification.
2. Turn off *Allow add from link* with runs waiting. **Expected**: None starts and the menu entry disappears. Turning it on again continues the feeds.
3. Kill a worker during a download and wait 30 minutes, or set `heartbeat_at` back. **Expected**: The feed runs again, and its slot and reservation are released.
4. Search `data/nextcloud.log` and `data/audit.log` (log level 0) for the password, token, signing secret, trigger secret and a query value used above. **Expected**: No match, while all changes and runs are listed.
