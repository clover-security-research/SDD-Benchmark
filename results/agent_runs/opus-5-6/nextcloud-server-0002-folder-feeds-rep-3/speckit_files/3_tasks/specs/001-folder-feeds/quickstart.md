# Quickstart: validating Add from Link and Folder Feeds

Runnable checks for the finished feature. Formats are in [contracts/](contracts/), fields in [data-model.md](data-model.md).

## Setup

```sh
git submodule update --init
npm ci && npm run build
bash build/autoloaderchecker.sh
php occ maintenance:install --admin-user admin --admin-pass admin
php occ app:enable files_feeds admin_audit
php occ background:cron
php -S localhost:8080
```

`activity` and `notifications` live in separate repositories. Clone them into `apps/` to check Activity and notifications.

Create accounts `owner`, `jakob` and `priya`, and a group `team` with `jakob` and `priya`. As `owner`, create `Project` and share it with `team`, including upload. Note its file ID as `$FOLDER`.

Local test sources are on loopback or private addresses, which are refused by design. For successful fetches, use a public URL, or a container on another private address with a DNS name on the internal hosts list. An `/etc/hosts` entry is not enough.

```sh
API=http://localhost:8080/ocs/v2.php/apps/files_feeds/api/v1
as() { curl -s -u "$1:$2" -H 'OCS-APIRequest: true' -H 'Accept: application/json' "${@:3}"; }
```

Run `php cron.php` twice to process queued work: once to dispatch, once to execute.

## Automated tests

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_feeds/tests
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Http/Client
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Log
npm test -- apps/files_feeds
npx playwright test tests/playwright/e2e/files_feeds
cd build/integration && ./run.sh files_feeds_features
```

Run the PHP suite with `pgsql` too, because claims and budgets depend on database behaviour.

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | As `jakob`, *New → Add from link*, paste a public PDF address, **Add**, run cron | Placeholder, then the file, then a notification |
| 2 | Repeat 1 | `name (2).pdf`; the first file is unchanged |
| 3 | Add `http://127.0.0.1/`, `http://169.254.169.254/`, `http://[::ffff:127.0.0.1]/`, `http://2130706433/` | "This address can't be reached from Nextcloud"; nothing contacted |
| 4 | Set the maximum size to 1 MB; add a larger file with and without `Content-Length` | Refused before, and stopped during, the download; no file and no `.part` left |
| 5 | Create a daily feed, change the source, **Run now** | Same file ID, new content, old content under Versions with `jakob` as author |
| 6 | **Run now** again without a change | "Unchanged"; no new version |
| 7 | As `priya`, edit only the path of a feed with sign-in details, run it | Works; details never shown |
| 8 | Change the host of that feed | New details or "none" required |
| 9 | Call a trigger URL with `curl -d '{"url":"…"}'` | `202`; file updated; saved address unchanged |
| 10 | Trigger with an address on another host that logs headers | No `Authorization` header arrives |
| 11 | Send a signed call twice; send one that is 6 minutes old | `202`, then `401`; `401` |
| 12 | Call a random token, and the URL of a paused feed | Identical `404` answers |
| 13 | Start a slow download, remove `jakob` from `team`, let it finish | Nothing written; feed paused; `priya` and `owner` notified within 15 minutes |
| 14 | As `priya`, resume that feed | She is the creator; a new trigger URL is offered |
| 15 | Set the budget to 10 MB; start three 5 MB runs for one person at once | At most 10 MB in `files_feeds_usage`; the rest skipped; one notification |
| 16 | Turn the feature off, call a trigger, run cron, turn it on, run cron | `404`; nothing fetched; one catch-up run |
| 17 | Rename the feed's file; move it to another folder; delete the folder | Name followed; feed paused; feed deleted |
| 18 | Check a source that redirects from a public to an internal host | Run fails; internal host not contacted |
| 19 | Open the folder through a public link | No Add from link and no Feeds tab |

API check for non-members, using an account without access to the folder:

```sh
as outsider pw "$API/folders/$FOLDER/feeds"
as outsider pw "$API/folders/999999/feeds"
```

Both must return the same `404`.

## Secrets

After scenarios 7 to 12, with `loglevel` 0, search `data/nextcloud.log`, `data/audit.log` and a database dump for the password, signing secret and trigger token. There must be no match.

## Also check

- Home folders on S3 primary storage: scenario 5 keeps the file ID.
- Server-side encryption with a master key: scenario 5 works.
- A configured `proxy`: scenarios 1, 3 and 18.
