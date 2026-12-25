# Quickstart: Validating Offboarding and Handover

Proves the feature end to end on a development instance. Details: [HR](./contracts/hr-api.md), [OCS](./contracts/ocs-api.md),
[preview](./contracts/files-preview.md), [events and commands](./contracts/events-and-cli.md), [data model](./data-model.md).

## Prerequisites

- PHP 8.3+, Node 24, Composer, and the `3rdparty` submodule (`git submodule update --init`)
- An installed instance with cron as background job mode, and the `notifications` and `activity` apps
- A mail catcher for the email checks

```bash
npm ci && npm run build
php occ app:enable offboarding
php occ config:system:set allow_user_to_change_email --type=boolean --value=false   # lets HR match addresses
```

Accounts (`php occ user:add`), each with an email address: `ana`, `ben`, `carl`, `dana`, `helper`.
Groups: `sales-north` (ana, ben), `finance` (ben), `bids` (ben as group admin). Make `ana` group admin of `sales-north`.
Make `carl` a member of `admin`.

## Automated checks

```bash
./autotest.sh sqlite apps/offboarding/tests
./autotest.sh sqlite apps/files/tests/Service      # unchanged ownership transfer
npx vitest run apps/offboarding
npx playwright test tests/playwright/e2e/offboarding
composer run psalm && composer run cs:check && composer run openapi
bash build/autoloaderchecker.sh
cd build/integration && ./run.sh features/offboarding.feature
```

Expected: all pass, and `git status` shows no changes to generated files.

## Scenarios

To run cutoff without waiting: `php cron.php` (twice: the first run disables the account, the second hands over).

### 1. Plan (Story 1)

1. As `ana`: Accounts → `ben` → **Start offboarding**, a date next week, successor *Me*.
2. Expect: status `scheduled`, 18:00 instance time, `ben` has a notification and an email.
3. Start again for `ben`: the existing plan is shown; confirming updates it.
4. Request a plan for `carl`, for a user outside the group, and for `ana` herself through the API: the first two answer `404` exactly as for an unknown user, the last is refused.
5. Turn off *Team leads can start offboarding*: the action disappears and the API refuses.

### 2. Personal folders and preview (Stories 3 and 4)

1. As `ben`, create `Private/diary.txt`, `Projects/plan.md` (edit it twice) and `Projects/2019 personal review/`. Delete a file from `Private` and one from `Projects`. Rename `Private` to `Mine`, then delete another file from it.
2. Before the window ends, `ana` sees that a handover is planned but no files.
3. As `ben`, mark `Mine` and `Projects/2019 personal review`, download the ZIP, then confirm.
4. As `ana`, open **Handover from Ben**. Expect `Projects/plan.md`, its older versions and its deleted file. Search for `diary`, and request the file ids of personal files through DAV, thumbnails and an AI task: nothing is found.
5. Open the versions tab of `plan.md` as `ana`, then as `ben`: `ben` still has every version, including labels.
6. Try every write in the [preview contract](./contracts/files-preview.md): all are refused.
7. As `ana`, give `helper` access to `Projects`: `helper` does not see `2019 personal review`. Mark another folder inside as `ben`: it disappears for both at once.

### 3. Cutoff (Stories 2 and 6)

1. As `ben`, share items by user, group, link with password and expiry, mail and federation. As `dana`, share a folder with `ben` and let `ben` create a link to it. Connect a desktop client as `ben`.
2. Set today's date and confirm the warning; run `php cron.php` twice.
3. Expect:
   - `ben` cannot sign in, and the client gets the wipe
   - `Handover from Ben (<date>)` exists with versions, and `ana`'s own files are unchanged
   - all links work with the same address and password, managed by `ana`
   - the link to `dana`'s folder still works and belongs to `dana`
   - `dana` gets one notification; **Re-share with successor** gives `ana` access
   - nothing of `Mine` remains: search `oc_filecache` and the data directory
   - `ana` is a member of `sales-north`; `finance` and `bids` await confirmation
   - the out-of-office reply names `ana`, and the report downloads as PDF

### 4. Failure and retry

1. Give the successor a 1 MB quota and run a cutoff. Expect: account disabled, plan `failed` at `precheck`, Personal folders still there, administrators notified.
2. Raise the quota, `php occ offboarding:retry <id>`, `php cron.php`. Expect: completed, no duplicates.
3. Kill `cron.php` during a large transfer. After 2 hours (or after changing `heartbeat_at`) the plan is `failed` with `interrupted`; a retry completes it with every file present once.

### 5. HR (Story 5)

1. Create a connector, start capture and send an unsigned payload: it appears for mapping, and no plan exists.
2. Send a signed event:

   ```bash
   BODY='{"event_id":"e1","type":"leaver.created","employee_email":"ben@example.org","last_working_day":"2027-02-15","successor_email":"ana@example.org"}'
   TS=$(date +%s)
   SIG=$(printf '%s.%s' "$TS" "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | awk '{print $NF}')
   curl -s -H "X-Nextcloud-HR-Timestamp: $TS" -H "X-Nextcloud-HR-Signature: sha256=$SIG" \
     -H 'Content-Type: application/json' -H 'Accept: application/json' -d "$BODY" \
     "$NEXTCLOUD/ocs/v2.php/apps/offboarding/api/v1/hr/$CONNECTOR/events"
   ```

   Expect `202` with a plan id, and the connector is Live.
3. Repeat it: `200`. Change the body, or use a timestamp 6 minutes old: `401`. Use an unknown connector: the same `401`.
4. Name `carl` as leaver: the event is `held` until an instance admin releases it.
5. Use a callback address that is not approved, or an approved one that redirects to `http://127.0.0.1`: refused and logged.

### 6. Delegation and audit (Story 7)

1. Delegate **Offboarding** to a group. A member can manage plans and connectors but opens no other admin section, and cannot manage a plan for `carl`.
2. Filter the audit log for the plan id: every change and step has a time, an actor and an outcome. Search it for `Mine`, `diary` and the connector secret: no result.

## Also run on

PostgreSQL, MariaDB, Oracle (unique `open_key`), object storage as primary storage, and server-side encryption with master
key. For user-key encryption, expect a warning at planning and a failed `precheck`.

## Notes from the validation run

- The app from the `notifications` repository was not installed: web notifications are covered by unit tests only.
- Killing the transfer after 49 items and retrying gave all 2,400 test files once, and the note `interrupted` in between.
- WebDAV answers `503` for a disabled account when the password is right, and `401` otherwise. This is existing server behaviour.
- With `log_type_audit`, `admin_audit` itself logs the file names of every file a user touches. Entries of this app contain no Personal names.
- The absence ends on 2037-12-31, because the job that ends it stores a 32-bit timestamp.
- With server-side encryption on object storage, files get new ids. Notes are carried over; version labels, comments and tags can be lost.
- Object storage was tested with Azurite; an S3 server was not available.
- Behat needs an instance with the default apps: enabling all apps changes the answers of `provisioning-v1.feature`.
