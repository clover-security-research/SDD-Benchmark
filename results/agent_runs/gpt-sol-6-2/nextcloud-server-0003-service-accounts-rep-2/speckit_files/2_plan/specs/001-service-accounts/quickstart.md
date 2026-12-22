<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Service Accounts Validation Guide

Run after implementation on a disposable Nextcloud instance served over HTTPS. Use an isolated database, a job runner and a test TLS receiver with an instance-trusted certificate. Use test users and throwaway secrets. Endpoint and command names follow the [proposed contracts](contracts/interfaces.md).

## Prepare

From the repository root, initialize the checkout's dependencies and start the server using the repository's development setup. For an uninstalled disposable instance, run the following as its web-server user.

```sh
php occ maintenance:install --database=sqlite --admin-user=admin
php occ status
php occ user:add manager
php occ user:add recipient
php occ user:add outsider
php occ group:add scan-test
php occ group:adduser scan-test recipient
```

Use PostgreSQL for the concurrent test to exercise multi-worker transaction behavior. Install frontend dependencies with `npm ci` and build with `npm run build` when testing changed assets. Run focused suites as applicable.

```sh
./autotest.sh sqlite tests/lib/Authentication
./autotest.sh pgsql tests/Core
npm test -- apps/settings/src/sections/account-management
build/autoloaderchecker.sh
```

## Identity and Credential Lifecycle

1. Sign in as an instance admin. Enable delegation for a test administrator and create a service account with the manager. Check notification, badge, filter and sharing autocomplete as the outsider. Verify that management is denied to the outsider and that delegated admin inventory access does not grant issuance.
2. Share one folder directly and another through a group. As manager, confirm the direct share listing and add/remove the eligible group. Verify the group-derived folder gains and loses access. Confirm protected groups require their ordinary administrative privileges.
3. Issue a scoped credential, then check both allowed and denied operations over DAV and OCS. For DAV, use `curl -u "$service_uid" -X PROPFIND -H 'Depth: 1' "$origin/remote.php/dav/files/$service_uid/"` and enter the secret at the prompt. Confirm name, expiry, usage and IP appear without the secret in inventory.
4. Renew and self-rotate. Check the expiry and scope and try the prior secret immediately after rotation. Revoke a credential and disable the account, then repeat DAV and OCS requests. Confirm next-request denial including a warmed session/cache. Use a controlled test clock for expiry and reminder checks, including immediate reminder for seven days or less. Verify email, notification, Activity and audit redaction.
5. Create a personal test user with a file, shares, group memberships, a working app password and a browser session. Convert with `php occ user:convert-to-service legacy-scanner --manager=manager` after substituting the test UID. Check preserved access and inventory, then verify password sign-in, reset, client-assisted login and old interactive session are rejected. Revoke the retained credential. Test feature switch behavior and delete a second test service account under the normal Files deletion policy.

## Pairing

1. Create a two-device code. Redeem twice with distinct labels and verify each credential independently. Third redemption fails. Revoke one device and check the other still works.
2. Test leading zeroes with a deterministic code fixture. Submit five wrong attempts and verify one exhaustion alert, generic failure and successful one-action replacement. Check stale and expired codes and inject a failure before token commit to verify rollback preserves capacity.
3. Use a fresh 50-device code. With PHP and database workers running concurrently, issue 60 valid submissions with different device labels from one shared client address. Capture only result status and credential IDs. Check exactly 50 distinct successes and ten denials and then compare inventory with successful responses. Repeat with one slot and two submissions.

## Approved Delivery

1. Approve a test receiver including its private address if applicable. Configure it, then test as manager and from a delivery-enabled credential. Confirm synthetic data, account isolation and sanitized history. Verify unapproved receiver, address change and redirect are refused before secret transmission.
2. With a controlled job clock, advance a credential to day 30. Have the receiver fail, then resume with 2xx before 24 hours. Run `php -f cron.php` at each due retry. Check stable rotation ID, prior secret validity until acknowledgment, and replacement activation after committed acknowledgment. Repeat with an old expiry inside the retry window.
3. Keep the receiver unavailable for the full window and check manager notice, history, and invalid replacement. Repeat with an in-flight revoke or disable and confirm no retry or activation. Verify a token with an initial lifetime below 30 days expires before scheduled rotation.

## Scan to Me and Reporting

1. Enable scanning for the test group, issue an authorized device credential, and choose a recipient-owned folder. Initiate confirmation by username and badge, approve in the recipient browser, and upload a PDF. Check the selected folder and Activity attribution. Repeat with no folder preference, a removed explicit folder, and a duplicate file name.
2. Upload six scans and place an unrelated file in the folder. The device lists five eligible scans with preview and retrieves one for printing. Try another recipient's file, stale previews, ambiguous badges, a different device, a revoked device and an expired recipient session. Check that authorization failure exposes no profile or file data.
3. Inspect Activity and enabled admin audit for all required lifecycle events. Run design-partner trials for first-attempt pairing within one minute and unassisted scan delivery confirmation. Check each reaches 90%. Review local reporting for new versus converted accounts, credentials per account and issuance mix, median first pairing time, delivery and rotation rates, daily scans and Print again usage. Confirm no personal identifiers, scan contents or secrets appear in reporting.
