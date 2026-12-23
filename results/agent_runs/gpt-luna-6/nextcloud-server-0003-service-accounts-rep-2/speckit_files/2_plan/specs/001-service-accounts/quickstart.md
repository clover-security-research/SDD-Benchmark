# Service Accounts Validation Quickstart

This guide is for implementation validation on a disposable Nextcloud development instance. Use a test instance with outgoing HTTPS available for delivery scenarios. Do not use real user data or production credentials.

Detailed request and authorization definitions are in [contracts/service-accounts-ocs.md](contracts/service-accounts-ocs.md); entity and lifecycle details are in [data-model.md](data-model.md).

## Prerequisites

- A working Nextcloud development checkout and database.
- One administrator, two normal users, and a group for manager/recipient policy checks.
- The `service_accounts` bundled app installed and enabled. App migrations run through the normal Nextcloud upgrade path.
- An administrator app token and disposable test accounts. Configure the instance with the default maximum token lifetime (90 days).
- A controlled publicly routable HTTPS request receiver for destination delivery tests.

Enable the app and configure the instance using the normal app/admin interface:

```sh
php occ app:enable service_accounts
```

Set the test endpoint in the instance and obtain test account details through the existing `occ user:list` / account-management UI. Define the following shell variables without placing secrets in shell history:

```sh
export NEXTCLOUD_URL='https://nextcloud.test'
export ADMIN_USER='admin'
export ADMIN_APP_TOKEN='use-a-disposable-admin-app-token'
export SERVICE_UID='scanner-team'
export MANAGER_UID='manager1'
```

## Account creation, conversion, and share discovery

Create an account through the authenticated admin API and verify it is listed with the Service marker:

```sh
curl --fail-with-body -u "$ADMIN_USER:$ADMIN_APP_TOKEN" \
  -H 'OCS-APIRequest: true' -H 'Content-Type: application/json' \
  -X POST "$NEXTCLOUD_URL/ocs/v2.php/apps/service_accounts/api/v1/service-accounts?format=json" \
  --data '{"uid":"scanner-team","displayName":"Team scanner","description":"Shared office scanner","managers":["manager1"]}'

curl --fail-with-body -u "$ADMIN_USER:$ADMIN_APP_TOKEN" -H 'OCS-APIRequest: true' \
  "$NEXTCLOUD_URL/ocs/v2.php/apps/service_accounts/api/v1/service-accounts?format=json"
```

Check the Settings account list filter and a Files Sharing recipient search. The service account must remain an ordinary user share recipient, with its display name, description, and Service badge. Convert a disposable user and verify its files, shares, groups, and existing app passwords remain available while password login and password reset are refused.

## Manager authorization and token lifecycle

As `MANAGER_UID`, issue a named scoped token and confirm the plaintext secret appears only in the creation response. Reload the credential list and verify metadata is present but the secret is absent. As the unassigned second user, attempt the same token/group mutation and confirm it is denied. Revoke the issued token and verify authentication with it fails immediately. Disable the account and verify both new and retained credentials are rejected; re-enable it and verify only unrevoked credentials work.

Run a separate authentication matrix for a service account: interactive web login, Basic password login, password reset, session creation, existing app-password login, new service-token login, and instance-wide disablement. This validates the core auth integration and retained-credential compatibility.

## Pairing limits

As a manager, create a pairing code with device limit `2`. Exchange it twice using two different device names and verify each response includes a distinct token with the configured maximum lifetime. A third exchange must fail. Create another code, submit five incorrect attempts, and verify it is unusable and managers are notified. Confirm expired and globally/account-disabled codes cannot issue tokens.

Unauthenticated exchange request shape:

```sh
curl --fail-with-body -H 'OCS-APIRequest: true' -H 'Content-Type: application/json' \
  -X POST "$NEXTCLOUD_URL/ocs/v2.php/apps/service_accounts/api/v1/pairing/exchange?format=json" \
  --data '{"uid":"scanner-team","code":"000000","deviceName":"test-device"}'
```

## Delivery and retry continuity

Configure the controlled HTTPS receiver as the account's destination and send a sample test delivery. Confirm an attempt row includes timestamp, sanitized destination, status, duration, and at most 4 KB of response text. Trigger a due rotation, then make the receiver unavailable: retries must continue with backoff for up to 24 hours while the previous token continues to authenticate. Restore the receiver; verify the same pending replacement is delivered, the previous token is revoked only after success, and the secret is not present in app logs or plaintext database fields. Disable delivery instance-wide and confirm configuration/test operations are refused.

## Scan to me privacy

Enable Scan to me for the service account and restrict recipients to the test group. Set one recipient's destination to a folder in their Files area and leave another recipient without a selected folder. Upload scans as the service token and verify both land in their own selected or localized `Scans` folders. Confirm the device can list no more than five recent scans and retrieve a listed file. Try a non-member, unknown badge, another user's file ID, a folder owned by a different user, a disabled service account, and Scan to me disabled; each request must return no file or identifying scan details.

## Automated checks

Run targeted PHP tests for the new app and changed core integration paths, then frontend tests for changed account/sharing components:

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/User
npm test -- apps/service_accounts/src apps/settings/src/sections/account-management apps/files_sharing/src/components/SharingInput
```

Run `build/autoloaderchecker.sh` after adding PHP classes. Run the repository's OpenAPI validation after updating the published OCS schemas. Finally, execute the live-instance scenarios above; unit and frontend tests do not replace live validation for login, token revocation, outbound delivery, or cross-user Files access.
