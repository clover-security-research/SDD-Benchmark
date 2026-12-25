# Quickstart: Validating Offboarding and Handover

Shows that the feature works on a live instance. Details are in [data-model.md](./data-model.md) and [contracts/](./contracts/).

## Prerequisites

- PHP 8.3 or newer, Composer, Node 24, and the submodule: `git submodule update --init`
- A **disposable** development instance: the scenarios disable accounts and delete files
- `notifications` and `activity` apps, and a mail catcher
- The following from the repository root:

```bash
npm ci && npm run build
php occ app:enable offboarding admin_audit
php occ background:cron
```

### Test accounts

| Account | Role |
|---|---|
| `admin` | instance admin |
| `ana` | group admin of `sales-north` |
| `ben` | member of `sales-north` and `finance`, group admin of `sales-north` |
| `carl` | member of `finance` |
| `dana`, `eva` | normal users |
| `hrit` | member of `hr-it`, which is delegated the Offboarding section |

As Ben, create:

- `Projects/plan.txt` with at least two versions, `Projects/2019 personal review/MARKER-A.txt`, `Private/MARKER-B.txt`
- shares of `Projects`: a link with password and expiry, a user share to `dana`, a share to `finance`, a mail share
- a folder shared by Eva with Ben, moved into `Private/`

Run cron by hand with `php cron.php`. For cutoff without waiting, choose today as the last day and confirm.

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/dav/tests/unit/Service/AbsenceServiceTest.php
cd build/integration && ./run.sh offboarding_features && cd ../..
npm run test
npm run playwright -- tests/playwright/e2e/offboarding
composer run psalm
bash build/autoloaderchecker.sh
bash build/openapi-checker.sh
```

All pass. The existing ownership transfer tests pass **unchanged** (FR-088).

## Scenarios

### 1. Plan and cutoff (US1)

1. As Ana, open **Accounts**, choose **Start offboarding** for Ben, a future date, successor *Me*. Ben and Ana get a notification and mail.
2. As Ana, try the same for `carl` and `admin` through the API. Both answer the same `404` as an account that does not exist.
3. Change the date to today. A confirmation is required. Confirm, then run cron, twice if needed.

Expected:

- `php occ offboarding:list` shows `completed`.
- Ben's login, open session and app password fail.
- Ana has `Handover from Ben (<date>)` with `Projects`, including versions.
- The link works at the same address with the same password and expiry. Dana, `finance` and the mail recipient still have access.

### 2. Failure and retry (US1)

1. Give the successor a quota below the size of Ben's files and start an immediate plan.
2. After cron: status `failed` at `transfer_files`, Ben locked out, his files still in his account.
3. Raise the quota, run `php occ offboarding:retry <id>` and cron.

Expected: `completed`; each file, share and notification exists once; the report names the retried step.

### 3. Personal folders (US2)

1. With a new plan, as Ben mark `Private` and `Projects/2019 personal review`. Delete a file inside `Private` as well.
2. As Ana, before Ben finishes: the handover folder holds only the information file.
3. As Ben, download the ZIP and finish the review.
4. As Ana, look for `MARKER` in the preview, search, deleted items and versions. As Ana and `admin`, look at the plan.
5. After cutoff, look for `MARKER` in both accounts' storage, trash and versions, and in the report, mails and the audit entries written during cutoff.

Expected: no hit anywhere. Managers see only number and size. Eva's folder and files are unchanged.

### 4. Preview (US3)

```bash
curl -u ana:<app-password> -X PROPFIND -H 'Depth: 1' \
  "https://<host>/remote.php/dav/files/ana/Handover%20from%20Ben/"
```

- Change a file as Ben: Ana sees the change on reload.
- `PUT`, `MKCOL`, `MOVE` and `DELETE` in the folder answer `403`.
- Share `Projects` with Dana as helper: Dana does not see the personal subfolder and cannot re-share.
- Cancel the plan: the next request by Ana or Dana answers `404`.
- Repeat with a desktop client.

### 5. Roles and incoming shares (US4)

| Plan made by | Expected for the successor |
|---|---|
| `ana` | keeps `sales-north`; `finance` and the group-admin assignment listed as outstanding where not already held |
| `admin` | gains `sales-north`, `finance` and the group-admin assignment |
| anyone, with Ben also in `hr-it` | `hr-it` never passed on, listed |

Use a successor other than Ana for the second row. Eva accepts *Re-share with successor*: the successor then has access with at most Ben's permissions. Ben's own memberships are unchanged.

### 6. HR connector (US5)

Create a connector as `hrit`, keep the secret, approve a public HTTPS test receiver, and set matching account IDs in the mapping.

```bash
BODY='{"eventId":"evt-1","type":"leaver.created","employee":{"uid":"ben"},"lastDay":"2027-02-15","successor":{"uid":"ana"}}'
TS=$(date +%s)
SIG="sha256=$(printf '%s.%s' "$TS" "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.* //')"
curl -i -X POST "https://<host>/ocs/v2.php/apps/offboarding/api/v1/hr/$CONNECTOR/events" \
  -H 'Content-Type: application/json' -H "X-Nextcloud-HR-Timestamp: $TS" \
  -H "X-Nextcloud-HR-Signature: $SIG" --data-binary "$BODY"
```

| Test | Expected |
|---|---|
| Signed event | `202`; plan appears after cron; connector is Live |
| Same event again | `200`, no change |
| No signature, changed body, changed timestamp, 10 minutes old, unknown connector | identical `401`, no plan |
| Unsigned during sample capture | `401`; shown as a sample only |
| Email of an account that can change its own address | `held`, admins alerted |
| `callbackUrl` to an unapproved host, `https://127.0.0.1/` or `https://169.254.169.254/` | blocked, nothing sent, reason in the log |
| Approved receiver redirecting to an unapproved host | not followed |
| Poll with the signature of another event | `401` |

### 7. Report, audit, administration (US6, US7)

- The report has every item of FR-058 and downloads as PDF. Dana gets `404`.
- `audit.log` has each plan change and step with its actor, and never the secret.
- As `hrit`: managing connectors works; approving an internal destination or changing the review window answers `403`; a plan for `admin` is refused.
- Turn off *Team leads can start offboarding*: Ana is refused, and existing plans still run.

### 8. Large account

Hand over an account with 100,000 small files and 1,000 shares, on local storage and on object storage. Stop the cron process during step 3 and retry.

Expected: finished without manual repair, with file and share counts equal to those before.
