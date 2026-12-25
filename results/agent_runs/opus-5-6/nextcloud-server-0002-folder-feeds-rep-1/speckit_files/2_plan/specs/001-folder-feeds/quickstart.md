# Quickstart: Validate Add from Link and Folder Feeds

End-to-end checks on a live instance. Details: [OCS API](./contracts/ocs-api.md), [trigger URL](./contracts/trigger-api.md), [events](./contracts/events.md), [data model](./data-model.md).

## Prerequisites

- PHP 8.3+, Composer, Node as in `package.json`, `git submodule update --init`.
- A Nextcloud from this branch with `admin_audit`, `notifications` and `activity` enabled. The last two are separate repositories.
- System cron every 5 minutes, or the worker command below.
- **A source that is not on loopback**, because loopback is always refused. Use a second container on the same Docker network, reachable as `source.feeds.internal`. A second one, `other.feeds.internal`, is needed for the redirect and sign-in checks.

```bash
docker network create feeds
docker run -d --name source --network feeds --network-alias source.feeds.internal -v "$PWD/www:/usr/share/nginx/html" nginx
# run Nextcloud in the same network, then:
composer install && npm ci && npm run build
./occ upgrade
./occ background-job:worker 'OCA\Files\BackgroundJob\Feeds\RunTransfer'    # one terminal per parallel run
```

## Automated tests

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files/tests/Db/Feeds     # conditional updates and unique index
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Group/ManagerTest.php
npx vitest run apps/files/src
npm run lint && composer run cs:check && composer run psalm
bash build/autoloaderchecker.sh && bash build/openapi-checker.sh
npx playwright test tests/playwright/e2e/files/feeds.spec.ts
```

Integration scenarios are in `build/integration/files_features/feeds.feature`.

## Scenarios

### 1. Add from link (Story 1)

1. As `jakob`, open a folder and choose *New → Add from link* with a public file URL. → Progress appears, then the file and a notification.
2. Add the same link again. → `name (2).ext`; the first file is unchanged.
3. Enter `http://source.feeds.internal/a.pdf` with an empty internal hosts list. → "This address can't be reached from Nextcloud"; nothing in the source's access log. The same message for a host that does not exist.
4. Set the maximum to 1 MB and add a larger file, once with and once without `Content-Length`. → Refused or stopped; no file and no temp file remains.
5. As a view-only user, `POST /links`. → `403`. On a public link the menu entry is missing.

### 2. Feed on a schedule (Story 2)

Add `*.feeds.internal` to the internal hosts, share a file link for the feed's file, and create an hourly feed.

1. Change the source and choose *Run now*. → Same file ID, new content, **one new version**, the share link shows the new content.
2. *Run now* without a change. → Modification time and versions stay the same.
3. Let the source answer `500` five times. → Paused after the fifth; creator and owner are notified; the file is unchanged.
4. Fill the owner's quota, then update. → "quota" reason, the old content is intact.
5. Open the dialog in a group folder, an external storage and an end-to-end encrypted folder. → No *Keep this up to date*; `POST /feeds` gives `422`.

### 3. Shared management (Story 3)

`jakob` creates a feed with sign-in details; `priya` has upload permission.

1. As `priya`, change only the path. → Saved, runs, details are not shown.
2. Change the host to `other.feeds.internal` without details. → `422 credentials_required`.
3. As a non-member, call every operation. → `404`, identical to an ID that does not exist.

### 4. Trigger (Story 4)

1. Run the `curl` commands from the [contract](./contracts/trigger-api.md). → `202`, content arrives, saved URL unchanged.
2. Trigger with a URL at `other.feeds.internal` and look at its request headers. → No `Authorization`. Repeat with a redirect from the first source to the second.
3. Trigger with `http://169.254.169.254/`, `http://127.0.0.1/`, `http://[::1]/`, `http://2130706433/` and an unlisted internal host. → `202`, the run fails, nothing is contacted.
4. Wrong signature → `401`. 31 calls in a minute → `429` for the last; another feed still accepts. Unknown token and paused feed → identical `404`.

### 5. Limits and address rules (Story 5)

1. Repeat scenarios 1.3 and 4.3 with `allow_local_remote_servers` set to `true`, and with a `proxy` configured. → Same results.
2. Remove a host from the list and run its feed. → Fails without a request.
3. Set the budget to 1 GB and start 20 runs of 200 MB in 20 workers, with and without announced sizes. → `files_transfer_usage.bytes` never exceeds 1 GB.
4. Switch the master switch off with runs waiting. → Nothing starts; after switching on, they continue.

### 6. People leaving (Story 6)

For each: remove the share, take away upload permission, remove from the group, let the share expire, disable the account, delete the account. → The feed pauses, the other members are told, nothing more is stored. `priya` resumes it and becomes creator.

Then start a slow download (`limit_rate` in nginx) and remove `jakob` **from the group** in another process while it runs. → The content is discarded. This is the check for stale caches (research R6).

### 7. Records (Story 7)

Compare Activity and `data/audit.log` with what was done. Then search for every secret used:

```bash
grep -rFf secrets.txt data/audit.log data/nextcloud.log && echo "LEAK" || echo "clean"
```

`secrets.txt` holds passwords, tokens and signing secrets, one per line. Search `audit.log` for trigger tokens as well. (`nextcloud.log` may contain request addresses if something else logs during a trigger call.)
