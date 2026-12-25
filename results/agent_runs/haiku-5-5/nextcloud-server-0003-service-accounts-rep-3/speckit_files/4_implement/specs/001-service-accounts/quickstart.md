# Quickstart: Service Accounts Validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This guide proves the feature works end to end on a live instance. It does not repeat the
design. For behaviour, see the spec; for endpoints, see the contracts.

## Prerequisites

- A development checkout of this repository on branch `001-service-accounts` (or the implementation branch when it exists).
- PHP 8.3 with the extensions listed in the repository's `composer.json`, and a database (SQLite for quick runs, PostgreSQL for concurrency tests).
- Node.js for the frontend build (`npm ci`, then `npm run build`).
- `curl` and a second device or a small HTTP receiver for delivery tests (any HTTP listener on the local network).

## Setup

```bash
# from the repository root
composer install
npm ci
npm run build
./occ maintenance:install --database sqlite --admin-user admin --admin-pass '<choose one>'
./occ app:enable service_accounts
./occ config:app:get service_accounts enabled   # expect: yes (FR-041)
```

Create two ordinary users for the scenarios:

```bash
./occ user:add --display-name="Alice Manager" alice
./occ user:add --display-name="Bob Member" bob
```

## Automated checks

Run the unit and integration tests for the app (SQLite and PostgreSQL):

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts
NOCOVERAGE=0 ./autotest.sh pgsql apps/service_accounts
```

Run the frontend unit tests and the end-to-end scenarios:

```bash
npm run test
npx playwright test apps/service_accounts
```

Expected: all green. The concurrency tests for pairing (SC-005) and the rotation tests (SC-006) are in `apps/service_accounts/tests/Integration`.

## Scenario 1: Create a service account (US1, SC-001)

1. Sign in as `admin` and open **Settings → Users**.
2. Choose **Service accounts → Create**. Enter `warehouse-scanners`, a display name, a description, and manager `alice`.
3. Submit. Expected: the account appears with a *Service* marker; the list filter "Service accounts" shows it; Alice receives a notification.
4. Leave out all managers and submit. Expected: creation is refused and the form asks for at least one user manager (US1 scenario 4).
5. Try to sign in at the login page as `warehouse-scanners` with any password. Expected: refused (SC-003).

Command-line equivalent:

```bash
./occ service-account:create warehouse-scanners --display-name="Warehouse scanners" --description="Loading dock" --manager=alice
./occ service-account:list
```

## Scenario 2: Folder access through groups (US2)

1. As `admin`, create a group `warehouse` and add `bob`. Share a folder with that group from `bob`.
2. As `alice` (manager), open the service account, and add it to group `warehouse` through the group picker. Expected: the picker lists the same groups as the sharing dialog.
3. Check access with the service account's token (see Scenario 3). Expected: the shared folder is listed.
4. Remove the membership. Expected: the folder is no longer reachable with the token.
5. As `bob` (not a manager), try to change memberships through the API. Expected: `403` (contract: management API).

## Scenario 3: Issue, use, renew, revoke, and disable tokens (US3, SC-004)

1. As `alice`, issue token "CI export job" with the default scope and 30 days. Expected: the token value is shown once; the list shows name, scope, creator, created, expires, last used, last IP.
2. Use the token with Basic auth:

   ```bash
   curl -u 'warehouse-scanners:<token>' https://<host>/remote.php/dav/files/warehouse-scanners/
   ```

   Expected: `207 Multi-Status`. The list shows the last IP and the last used time.
3. Revoke the token in the account. Repeat the request. Expected: `401`.
4. Issue two tokens. Disable the account. Repeat with the other token. Expected: `401`.
5. Re-enable the account. Expected: revoked tokens stay refused; the other token works again only if it was not revoked (FR-011).
6. Request a token with 400 days. Expected: the expiry is capped at 365 days or refused, and the response says which (US3 scenario 6).

## Scenario 4: Pair a device with a code (US4, SC-002, SC-005)

1. As `alice`, create a pairing code for 2 devices. Expected: a 6-digit code, valid for 7 days.
2. Pair the first device:

   ```bash
   curl -X POST https://<host>/ocs/v2.php/apps/service_accounts/api/v1/device/pair \
     -H 'OCS-APIRequest: true' -H 'Content-Type: application/json' \
     -d '{"account":"warehouse-scanners","code":"<code>","deviceName":"Dock scanner 1"}'
   ```

   Expected: `201` with a token. The account list shows a token named "Dock scanner 1".
3. Pair a second device. Expected: `201`. Then a third attempt. Expected: `401` with the generic refusal.
4. Enter 5 wrong codes on a fresh code. Expected: the sixth attempt with the correct code is refused; each manager is notified (US4 scenario 4).
5. From one public address, pair many devices with the same valid code at the same time (a script with 50 parallel requests is enough). Expected: no more than the code's limit succeed (SC-005).
6. Use "replace code" on a used-up code. Expected: a new code is issued (US4 scenario 5).

## Scenario 5: Rotation and delivery (US5, SC-006)

1. Start a receiver on the local network that logs the request body and returns `204`.
2. As `alice`, set the delivery address to the receiver. Expected: the account shows the address, set by a person (FR-028).
3. Send a test delivery. Expected: the receiver gets a `test` payload; no token changes; the log shows the attempt with time, address, status, duration and body excerpt (FR-025, FR-026).
4. Force a rotation (set `next_rotation_at` in the past, or run `./occ service-account:rotate-now warehouse-scanners`). Expected: each token is delivered; the old token keeps working until the receiver answers `204`; then it stops (FR-024).
5. Make the receiver return `500`. Expected: retries with increasing waits; the old token keeps working; after 24 hours managers are notified (use a shortened window in tests).
6. Make the receiver return a redirect loop. Expected: fails after 3 redirects (US5 scenario 5).
7. As an integration holding a valid token, set the delivery address with that token. Expected: saved, and the account shows the integration as the setter.

## Scenario 6: Scan to me (US6, SC-007)

1. As `admin`, enable Scan to me for `warehouse-scanners` with policy "everyone".
2. As `bob`, open **Files → Personal settings** and set the Scans folder to `/Documents/Referrals`. Set badge number `4711` in the profile. Expected: the badge is private by default (FR-034).
3. Upload a file for `bob` by username with the device token:

   ```bash
   curl -u 'warehouse-scanners:<token>' -H 'X-Service-Person: bob' -H 'X-Service-File-Name: scan-1.pdf' \
     --data-binary @scan.pdf https://<host>/ocs/v2.php/apps/service_accounts/api/v1/device/scan
   ```

   Expected: `201`; the file is in `/Documents/Referrals` for `bob` within 30 seconds (SC-007); Bob's and the account's activity show it.
4. Upload again with the same file name. Expected: stored under a new name; the first file is unchanged (FR-032).
5. Upload with badge `4711`. Expected: delivered to `bob`. Upload with an unknown badge. Expected: `404` with a message the device can show.
6. Restrict the policy to group `warehouse` and upload for a person outside it. Expected: refused (FR-037).
7. Interrupt an upload (close the connection mid-body). Expected: no visible file in the Scans folder (FR-036).
8. List recent scans for `bob`. Expected: up to five newest with thumbnails. Download one by its ID. Expected: the file content.

## Scenario 7: Convert an existing account (US7, SC-009)

1. Create a user `scanner` with a shared folder, a group membership, and an app password for it.
2. As `admin`, convert it in the Accounts list, naming `alice` as manager. Expected: the account is marked as a service account, the password is removed, and the conversion appears in the admin audit log.
3. Use the existing app password. Expected: still works. Folder and group access remain. Password sign-in is refused.
4. Repeat on a second account with `occ service-account:convert scanner2 --manager=alice`. Expected: the same result as the web conversion (US7 scenario 3).

## Scenario 8: Delegation and permissions (FR-006, FR-047)

1. As `admin`, delegate the service-account section to group `svc-admins`. Add `bob` to it.
2. As `bob` (delegated), create a service account. Expected: created. Try to change instance settings. Expected: refused (US1 scenario 2).
3. As `carol` (ordinary user, not manager), open a service account's settings by URL or API. Expected: `403`, with no read of managers or tokens.

## Scenario 9: Feature switch and deletion (FR-038, FR-041)

1. As `admin`, turn the feature off: `./occ service-account:setting enabled no`. Expected: existing tokens stop working; accounts stay listed; re-enable restores the accounts (spec edge case).
2. Delete a service account. Expected: its tokens, codes and delivery log are removed (`occ` or the web action); its files follow normal account deletion.

## Clean up

```bash
./occ app:disable service_accounts   # only on a throwaway instance
```
