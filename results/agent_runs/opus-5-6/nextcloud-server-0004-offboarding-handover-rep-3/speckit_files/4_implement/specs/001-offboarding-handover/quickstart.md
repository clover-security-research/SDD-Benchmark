# Quickstart: Validate Offboarding and Handover

Scenarios that prove the feature end to end. API details: [contracts/](contracts/). Data: [data-model.md](data-model.md).

## Prerequisites

- A running development instance of this branch with `3rdparty` checked out, PHP 8.3 or later, and the Notifications and Activity apps enabled
- System cron, or run `php cron.php` by hand where a scenario says *run cron*
- A mail catcher for email checks

```bash
git submodule update --init
composer install && npm ci && npm run build
php occ app:enable offboarding
```

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding/tests
cd build/integration && ./run.sh offboarding_features && cd ../..
npm run test -- apps/offboarding
npm run playwright -- tests/playwright/e2e/offboarding
bash build/autoloaderchecker.sh
bash build/openapi-checker.sh
composer run psalm && composer run cs:check && npm run lint
```

Existing transfer must stay unchanged (FR-074):

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Service/OwnershipTransferServiceTest.php
npm run playwright -- tests/playwright/e2e/files/transfer-ownership.spec.ts
```

## Test accounts

| Account | Role |
|---|---|
| `ana` | Group admin of `sales`, member of `sales` |
| `ben` | Leaver; in `sales` and `finance` |
| `sam` | Successor with existing files |
| `carla` | Shared one file with `ben` |
| `olga` | In a group with the Offboarding section delegated |
| `admin` | Instance admin |

Give `ben` files with older versions, a folder shared with a user, a password-protected public link with an expiry date, an expired share, and the folders `Private` and `Projects/2019 personal review`.

## Scenarios

### 1. Plan and cutoff (US1)

1. As `ana`, open Accounts and start offboarding for `ben` with successor `sam` and a future date.
2. Expect: `ben` and `sam` are notified. A group admin of an unrelated group gets `404` for this plan.
3. Change the date to today, confirm the warning, run cron.
4. Expect: `ben` cannot sign in or sync; `sam` has `Handover from Ben (<date>)` and all earlier files; older versions are available; the public link works with the same password; the expired share is still expired.

Repeat with a quota on `sam` that is too small. Expect: `ben` disabled, plan `failed` with the reason, no file moved or deleted. Raise the quota, run `php occ offboarding:retry <plan>`, expect `completed`.

### 2. Personal folders (US2)

1. As `ben`, mark both personal folders. Delete a file from `Private` first and one after.
2. As `sam`, `ana`, `olga` and `admin`, try file list, search, `/f/<id>`, thumbnail, WebDAV by path, comments, tags, versions, trash and folder ZIP.
3. Expect: `404` or no result everywhere, identical to an unknown ID. Folder sizes leave the folders out. The plan shows only number and size.
4. Try to share `Projects` as `ben`. Expect a refusal.
5. Download the ZIP as `ben`, then run the cutoff.
6. Expect: no file cache rows, version files or trash entries remain for the recorded IDs.

### 3. Preview (US3)

1. With a new plan, expect only `README.md` in the preview. As `ben`, confirm the review; expect the files to appear.
2. As `sam`, try to upload, rename, delete and restore a version in web, desktop client and WebDAV. Expect refusal.
3. Share a folder with `carla`; expect read-only access and no way to re-share.
4. Mark a subfolder of it as `ben`; expect it to vanish for `carla` at once.
5. Cancel the plan; expect the next request of `sam` and `carla` to fail.

### 4. Roles (US4)

Run the cutoff once with a plan by `ana` and once by `olga`. Expect `finance` withheld for `ana`'s plan and handed over for `olga`'s. Add `ben` to a group with delegated rights; expect it withheld both times.

### 5. HR connector (US5, US6)

Sign requests as described in [hr-connector-api.md](contracts/hr-connector-api.md):

```bash
ts=$(date +%s); path="/ocs/v2.php/apps/offboarding/api/v1/hr/$CONNECTOR/events"
sig=$(printf '%s\nPOST\n%s\n%s' "$ts" "$path" "$body" | openssl dgst -sha256 -hmac "$SECRET" -r | cut -d' ' -f1)
curl -i "$HOST$path" -H 'OCS-APIRequest: true' -H 'Content-Type: application/json' \
  -H "X-Nextcloud-HR-Timestamp: $ts" -H "X-Nextcloud-HR-Signature: sha256=$sig" --data-raw "$body"
```

| Request | Expect |
|---|---|
| Unsigned in Setup | `202`, sample only, no plan |
| Signed `leaver.created` | `202`, connector Live, plan after cron |
| Same request again | `200` duplicate |
| Changed body, other connector, 6 minutes old, new timestamp with old signature | `401`, all identical |
| Unsigned poll in Setup | `401` |
| Leaver in `admin` | Held; only `admin` can confirm |
| Address changed by `ben` himself | Held |
| `callback_url` to `http://169.254.169.254/` | Event processed, address never contacted, refusal in the log |
| Approved callback redirecting elsewhere | Redirect not followed |

Repeat the last two rows with `allow_local_remote_servers` set to `true`; the result must not change.

### 6. Sharers and report (US7, US8)

After cutoff, `carla` gets one notification; `sam` has no access until she re-shares. `ana` and `sam` can open the report and the PDF. `finance` appears by name only for administrators. With `admin_audit` enabled, every step appears with its actor.

### 7. Failure at every step

The integration suite makes each of the nine steps fail once and retries. Expect the same final state as an undisturbed run and no duplicate shares, notifications or group changes.

## Manual checks

- Desktop, Android and iOS: preview appears, opens and disappears; remote wipe still reaches the devices
- Keyboard and screen reader on all new screens
- Local, object and multi-bucket primary storage; server-side encryption with master key and with user keys
