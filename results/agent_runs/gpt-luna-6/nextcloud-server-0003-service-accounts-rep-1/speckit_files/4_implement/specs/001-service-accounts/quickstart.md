# Service Accounts Validation Quickstart

This guide validates the feature after its implementation is complete. It covers independent behavior checks from the acceptance scenarios; it does not replace unit/integration tests or the contributor's live-instance validation.

## Prerequisites

- A Nextcloud Server 36 development instance running a supported PHP 8.3+ build with the SQLite test database available.
- An administrator account, two ordinary local users (one manager and one scan recipient), and one test group.
- Mail configured if verifying expiry/failure email notifications.
- Background jobs configured to run on the test instance for retry, expiry reminder, and orphan cleanup checks.
- For delivery tests, an HTTPS test receiver reachable under the instance's configured outbound HTTP policy. Do not point it at a production credential receiver.
- A service-account build with migrations applied and the Settings/Files changes enabled.

## Automated Validation

Run the focused PHP tests introduced for each layer:

```bash
NOCOVERAGE=0 ./autotest.sh sqlite core/tests/Controller/ServiceAccountControllerTest.php
NOCOVERAGE=0 ./autotest.sh sqlite core/tests/lib/ServiceAccount/ServiceAccountManagerTest.php
NOCOVERAGE=0 ./autotest.sh sqlite apps/provisioning_api/tests/Controller/ServiceAccountDetailsTest.php
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/Controller/ServiceAccountShareesTest.php
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/Controller/ServiceAccountScanControllerTest.php
```

Run the focused Settings frontend tests:

```bash
npm run test -- apps/settings/src/sections/service-accounts
npm run test -- apps/settings/src/sections/account-management
```

Expected result: each focused suite passes, including manager authorization failures, expiry bounds, atomic pairing capacity, delivery success/failure transitions, scan eligibility failures, and UI loading/error states. These are planned test locations; adjust paths to the final task-level file layout if implementation uses different names.

## Live Instance Scenarios

### Create, delegate, and discover a service account

1. Sign in as administrator and create a service account with UID, display name, description, and the ordinary manager user.
2. Confirm creation does not ask for or store a password. Confirm the user list and sharing search show the Service badge and that a description search finds the account.
3. Sign in as the manager. Open the assigned service account, add it to the test group, and verify the manager cannot open or edit an unrelated user's account.
4. Share a folder with the service account from an ordinary user account. Confirm existing sharing permission rules apply.

Expected result: the account appears in account management and sharing search, the manager can manage only the assigned account, and group/share access uses normal Nextcloud mechanisms.

### Convert an existing technical account

1. Prepare a local account with a test file, group membership, direct share, and a retained app-password token.
2. Convert it from service-account management.
3. Confirm the file, share, group membership, and existing token still work; confirm the token appears in service-account credential inventory and can be revoked there.
4. Attempt interactive password login, password reset, and sign-in approval for the converted account.

Expected result: content and relationships are preserved, the existing app password remains visible until revoked, and password-based/interactive access is refused.

### Issue, renew, rotate, and revoke credentials

1. As manager, create a credential with a name, an existing API scope, and an expiry within the configured instance maximum.
2. Copy the secret once; reload the credential list and confirm the secret is not returned. Verify metadata includes creator, scope, dates, last activity/IP, and device label when available.
3. Renew the credential and verify expiry becomes current time plus the selected permitted lifetime. Revoke it and verify the next authentication attempt fails.
4. Configure a credential lifetime under the instance maximum and attempt to issue/renew beyond that maximum.
5. Set a credential to expire in seven days in the test database/clock and run the expiry notification job; verify the manager receives an in-app notification and email with a working renewal action.

Expected result: valid credentials authenticate, secrets are one-time, renewal is bounded by policy, and a revoked credential is rejected immediately.

### Pair devices under concurrency and abuse limits

1. Create a pairing code with device limit one. Pair one device using account UID, code, and device name.
2. Verify the response includes one credential secret and that inventory shows a separate paired credential with the device name.
3. Submit another pairing request for the same code and submit concurrent requests against a separate code with a small limit.
4. Submit five incorrect codes and attempt to reuse expired, exhausted, and invalidated codes.

Expected result: the configured device capacity is never exceeded, only successful pairings consume a slot, the code stops working after five incorrect attempts, and managers receive the required exhaustion notification.

### Deliver and rotate a credential

1. Enable instance delivery, set a controlled HTTPS receiver on one service account, and send a test delivery.
2. Verify the receiver gets a test marker without a credential secret and the manager sees attempt time, status, duration, and bounded response content.
3. Trigger an automatic rotation in a test environment. First make the receiver return a failure, then restore a 2xx response before the 24-hour retry deadline.
4. Authenticate with the old credential while delivery is failing. After successful retry, authenticate with the replacement and confirm the old credential is rejected.

Expected result: failures retry with persisted backoff state, attempt history is recorded without exposing secrets, the old credential remains valid until delivery succeeds, and the replacement lifetime starts at rotation.

### Upload, list, and retrieve a recipient scan

1. As manager, enable Scan to me for the service account and select the test group as eligible.
2. As the recipient, choose an existing folder in their own files as the Scans folder; leave a second eligible test user on the default `/Scans` path.
3. Using the service account's paired credential, upload a file for the recipient by username and another by private badge number. Verify a name collision creates a non-overwriting name.
4. Sign in as another ordinary user and confirm the badge number is not visible in profile/search results. Request recent scans and a thumbnail, then retrieve one scan for print-again. Verify the file is owned by the recipient and activity attributes the service account.
5. Attempt upload, list, and retrieval while Scan to me is disabled, for a user outside the allowed group, and for another recipient's file ID.

Expected result: eligible uploads land in the selected/default folder, only the five most recent workflow scans are listed, print-again returns only an authorized scan, and every ineligible access is refused before file IO.

### Disable, delete, and audit ownership changes

1. Disable a service account with active managed and paired credentials; retry each credential.
2. Delete a test service account and confirm credentials, pairing codes, and delivery history are removed under normal account deletion behavior.
3. Delete the only individually assigned manager for another account.
4. Review audit records for create/convert/disable, manager and group updates, credential operations, pairing, destination changes, delivery failures, and scan activity.

Expected result: all credentials are rejected after disable, deletion uses normal user-file deletion behavior, remaining-manager alerts are sent, and required audit/activity events are present.
