# Quickstart: Service Accounts

This guide validates the proposed end-to-end behavior on a disposable Nextcloud instance after implementation. The OCS routes are specified in [contracts/ocs-api.yaml](contracts/ocs-api.yaml), and the outbound callback payload is in [contracts/delivery-callback.md](contracts/delivery-callback.md); stored fields and invariants are described in [data-model.md](data-model.md).

## Prerequisites

- A current development checkout with the bundled `service_accounts` app enabled and database migrations applied.
- One instance administrator, one eligible service-account manager, one permitted recipient, and a test group.
- A local HTTPS callback endpoint if validating automatic credential delivery.
- `curl` and an API client capable of preserving the returned credential secret securely. Do not put secrets in shell history or logs.

Enable the app and confirm the instance is in maintenance-free normal mode:

```sh
php occ app:enable service_accounts
php occ status
```

Confirm that the service-account feature is enabled by default and that the administrator maximum credential lifetime defaults to 90 days. Create a service account through the admin interface with a display name, description, and an eligible user manager.

## Create, share, and disable an account

1. In the administrator's user list, filter for service accounts and verify the account has a visible service designation and manager.
2. Sign in as the manager, add the account to a permitted group, and verify it appears in the normal sharing dialog. Share a test folder with that group and confirm the service account can access it.
3. Attempt to use interactive web sign-in and password recovery for the service account; both must be denied without disabling its token authentication.
4. Disable the account as an authorized manager or administrator, then verify each service token is rejected. Re-enable it and verify the account's non-revoked tokens work again if still unexpired.

## Issue, inspect, renew, and revoke a credential

As a manager, create a named credential with a scope and a lifetime no longer than the configured maximum. Copy the secret from the one-time response into a secure client. Inspect the credential list and verify it contains name, scope, creator, creation and expiry times, last use, last IP, and paired device name where relevant, but never the secret.

Using the credential for authenticated OCS API access, validate self-rotation:

```sh
export NC_URL='https://cloud.example.test'
export SERVICE_UID='scanner-bot'
read -rsp 'Service token: ' SERVICE_TOKEN; printf '\n'
curl --fail-with-body -u "$SERVICE_UID:$SERVICE_TOKEN" \
  -H 'OCS-APIRequest: true' -H 'Accept: application/json' \
  -X POST "$NC_URL/ocs/v2.php/apps/service_accounts/api/v1/credentials/rotate"
unset SERVICE_TOKEN
```

Save the replacement secret from the response securely. Verify the old credential is rejected after rotation, the new credential is accepted, and the inventory has the new expiry. Separately renew and revoke credentials from the manager interface and verify the API accepts/rejects them accordingly.

## Pair a device and exercise limits

1. Create a pairing code for two devices and note the six-digit code from the one-time response.
2. Submit the account name, code, and distinct device names to `POST /ocs/v2.php/apps/service_accounts/api/v1/pair`.
3. Verify each response contains a different token and that both devices have separate inventory rows.
4. Submit a third pairing request with the same code and verify that no token is issued.
5. On a separate code, submit five incorrect attempts and verify the code is disabled and managers are notified. Verify expired and replaced codes also fail without creating credentials.

## Validate automatic delivery and retry

1. Configure an HTTPS test receiver and send a test delivery. Verify a sanitized outcome, duration, destination, and response excerpt appear in delivery history.
2. Configure a credential to rotate on the 30-day schedule (or use the development clock/job controls provided by implementation).
3. Make the receiver return a retryable error, run the scheduled job, and verify the old credential remains valid while retries are pending.
4. Restore a successful 2xx response and run the job again. Verify the replacement arrives, the previous credential is revoked only after successful delivery, and attempt history records both results.
5. Keep the receiver failing through the retry window and verify retries stop by 24 hours, managers receive an alert, and the last working credential remains active while unexpired.

## Deliver scans to a recipient

1. Add a private badge number to the recipient's profile and enable Scan to me for the service account. Repeat after restricting recipients to a group and include/exclude recipients to validate the policy.
2. Create a service credential with the scan write/read scopes and upload a small file as multipart form data:

```sh
export NC_URL='https://cloud.example.test'
export SERVICE_UID='scanner-bot'
read -rsp 'Service token: ' SERVICE_TOKEN; printf '\n'
curl --fail-with-body -u "$SERVICE_UID:$SERVICE_TOKEN" \
  -H 'OCS-APIRequest: true' -H 'Accept: application/json' \
  -F 'recipient=recipient-user' -F 'file=@./sample-scan.pdf' \
  "$NC_URL/ocs/v2.php/apps/service_accounts/api/v1/scans"
unset SERVICE_TOKEN
```

3. Verify the first upload creates `/Scans` if no folder was selected, stores the file under the recipient's own files, and records activity with the service-account actor.
4. Request `GET /scans/recent?recipient=recipient-user`; verify no more than five files and preview metadata are returned. Fetch one listed file by its ID and verify the bytes match the upload.
5. Repeat using the badge number. Confirm unknown users, disallowed recipients, disabled Scan to me, files outside the Scans folder, and stale destination folders fail without exposing another account's identity or files.

## Regression validation

Run focused tests added for core login/reset policy, token inventory and lifecycle, pairing concurrency, delivery state transitions, recipient authorization, and file placement. Run the account-management UI tests for the new controls. For any new PHP file, run:

```sh
./build/autoloaderchecker.sh
```

Finally, validate runtime behavior on a live local Nextcloud instance, including an upgraded instance with existing app passwords and a converted account. Confirm existing integration credentials remain visible and usable, ordinary account/group sharing still works, and deleted accounts clean up feature-owned rows while following normal file deletion behavior.
