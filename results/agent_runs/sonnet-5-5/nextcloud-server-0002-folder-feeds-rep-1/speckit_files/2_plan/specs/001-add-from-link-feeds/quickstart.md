# Quickstart: validating Add from Link and Folder Feeds

## Prerequisites
- Dev instance from this branch with cron or `occ background-job:worker`; `files_versions` enabled; two users (`alice` owner, `bob` share recipient with Upload) and an admin.
- A local web server serving a changing file, e.g. `python3 -m http.server` in a scratch directory on a private address, plus a public test URL.

## Automated
```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/Feeds
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Controller/FeedsControllerTest.php
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/BackgroundJob
npm run test -- apps/files/src
build/autoloaderchecker.sh
```

## Manual scenarios (map to spec stories)
1. **Story 1**: *New → Add from link*, public URL → placeholder → notification; repeat with private-host URL (generic refusal), oversized file, existing name (`name (2).ext`). Check public share page does not offer the entry.
2. **Story 2**: Tick *Keep this up to date* (hourly); change source; `occ background-job:execute` the scheduler job; confirm same file id, previous content in Versions; unchanged source → no new version.
3. **Story 3**: As `bob`, edit URL path then change host; confirm credentials kept/discarded, *Run now* works; as non-member requests return 403.
4. **Story 4**: Triggered feed; `curl -X POST <triggerUrl>` → 202; signed/unsigned/wrong-signature cases; 31 calls/min → 429; paused → 404.
5. **Story 5**: Admin settings: private host refused → add to internal hosts → accepted; redirect public→internal refused; lower budget → run skipped with notification.
6. **Story 6**: Remove alice's share / disable account → feed paused within 5 minutes, members notified; `bob` resumes and becomes creator.
7. **Story 7**: Activity stream and `admin_audit` log show events without credentials or query strings.

Contracts: [feeds-api](contracts/feeds-api.md), [trigger](contracts/trigger-endpoint.md), [settings](contracts/admin-settings.md); data: [data-model](data-model.md).
