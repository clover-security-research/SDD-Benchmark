<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Quickstart — Validate Service Accounts

Run these scenarios after implementation on a disposable Nextcloud 36 instance with local user accounts, working background jobs and captured email. Use HTTPS for the instance and a controlled HTTPS receiver. Enable Activity and admin audit where installed. Prepare instance admin, delegated administrator, manager, group subadmin, eligible recipient and ineligible recipient actors. Put a test folder under a group share and create a local personal backup account with an existing app password and sample files and shares.

Install the checkout’s PHP and Node dependencies and configure the test database services. Playwright uses Docker for its test instance. From the checkout root, run the relevant suites as their feature tests become available.

```sh
NOCOVERAGE=0 ./autotest.sh sqlite tests/Core
NOCOVERAGE=0 ./autotest.sh pgsql tests/Core
npm test
npm run playwright:install
npm run playwright
```

Run the touched app suites and token/session regression tests on both databases. Configure the live instance with cron and run a single background job sweep on demand as its webserver user with `php -f cron.php`. Use a controllable test clock and deterministic receiver in automated tests for time boundaries. Use live tests or a pilot for actual device and browser behavior.

## Accounts, tokens and conversion

1. Set the maximum to seven days in Accounts policy. As delegated administrator, create an account with a named manager and a manager group. Confirm new manager notifications, the Service label and Accounts filter. Verify the delegated administrator can read authorized details and cannot edit manager assignments or mutate credentials unless separately a manager.
2. Share a folder directly through the standard picker. As a manager with group membership authority add an eligible group, then repeat with a manager without that authority and expect denial before changes. Verify direct shares and current memberships in Personal settings.
3. Issue a limited-scope token and record it from the issuance response. Verify inventory metadata, capped expiry, immediate short-term reminder and absent secret on reload. Use the bearer with the account UID on its DAV endpoint and confirm permitted and denied operations. Verify login, enrollment and password recovery reject the service identity. Renew a valid token and verify the new term and reminder. Self-rotate through the existing endpoint and verify the predecessor is refused.
4. Revoke, expire, disable and turn off the feature in independent runs. Check denial at each cutoff and that re-enabling admits only still-eligible credentials. Remove the last effective manager and check notifications to instance and delegated administrators. Reassign a manager, then delete a disposable account and confirm service data cleanup.
5. Set `backup_uid` and `manager_uid` to fixture UIDs and run `php occ user:convert-to-service "$backup_uid" --manager="$manager_uid"` as the webserver user. Verify authorized legacy app-password access and the earlier expiry boundary, unchanged UID, membership and share access, and rejection of existing browser sessions and pending client enrollment. Exercise the same conversion in Accounts with a second fixture. Include an encrypted-storage fixture where configured.

## Device pairing

Generate a two-place code in Personal settings and submit three valid device requests simultaneously using the [pairing contract](contracts/service-accounts.md#ocs-v1). Confirm two distinct inventory entries and no third issuance. Repeat with 50 simultaneous valid requests behind one NAT and an extra request after capacity is reached. Run independent scenarios for replacement, exact seven-day expiry, five incorrect attempts, mixed concurrent valid/invalid checks and a burst across fixture accounts. Verify one exhaustion notification. In the installer pilot, time entry through completion for ten participants and expect at least nine successes in under a minute.

## Delivery

1. As instance admin verify and approve a controlled HTTPS receiver. As manager select it and send a test. Confirm the receiver sees a sample credential and history exposes only safe response content. Repeat with an expressly approved private hub, an approved redirect, and a redirect to an unapproved destination. Verify the unapproved receiver gets no payload. Verify a routine device bearer cannot manage destinations or inspect logs.
2. Use a test clock or age controlled fixtures to 30 days with original credentials still valid. In a 140-token batch, make the receiver return failures, recover inside 24 hours and acknowledge by 2xx. Confirm stable IDs across retries, valid old credentials up to acknowledgment, rejection afterward and uninterrupted authorized access after replacement.
3. Repeat with expiry before acknowledgment, no recovery by 24 hours, destination revision change, revoke, account or delivery disable and concurrent self-rotation. Confirm cutoff boundaries, sanitized history, one failure notification for terminal failure and no promotion from a stale response. Verify Activity and audit records omit credential material.

## Scan to me

Enable scanning for the fixture account and pair a copier or test client. Start verification with a username and then a private badge. Confirm on the recipient’s signed-in browser and exchange the challenge. Use the [scan contract](contracts/service-accounts.md#ocs-v1) to upload six files and put an unrelated file in the folder separately. Confirm default /Scans creation, duplicate filename suffixing, recent-five ordering, thumbnail, scoped download and recipient Activity. Repeat with a custom folder, removed folder, full quota and duplicate badge. Verify denied requests for the wrong human confirmation, expired proof, another device account, current group removal, unrelated files and files moved outside the current folder. During the ten-person pilot, expect at least nine first-attempt deliveries and successful lookups.

## Release evidence

Record results against SC-001–006 and capture aggregate counts and ratios for FR-025. Confirm the administrator, pairing and integration guides match the released interfaces and that captured rollout records contain no scan content or credential secrets. Confirm recipient badge values remain private in ordinary profile and sharing responses.
