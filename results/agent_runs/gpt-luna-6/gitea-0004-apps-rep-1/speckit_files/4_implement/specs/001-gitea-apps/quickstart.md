# Gitea Apps Validation Quickstart

This guide describes how to validate the feature after implementation. See the [API contract](contracts/apps-api.md) for app-facing operations and the [data model](data-model.md) for persisted state and invariants.

## Prerequisites

- Prepare the checkout using [Gitea's build setup guide](../../docs/build-setup.md).
- Use a local SQLite-backed Gitea instance for the default validation path; no external database is required.
- Create a site administrator, an ordinary user, and an organization with at least two repositories. Configure a test app owner-controlled HTTPS endpoint or local test server for webhook delivery.
- Enable Gitea Apps in the site administration settings. Keep the default policy values unless a scenario below changes one.

## Build and focused tests

From the repository root:

```bash
make build
make generate-swagger
make swagger-validate
go test -run '^TestAppCredentialScope$' ./services/app/
make test-integration#TestAppInstallationAccess
GITEA_TEST_E2E_FLAGS='tests/e2e/apps.test.ts' make test-e2e
make test-migration
```

The focused test names and e2e file are planned coverage points; implementation should add them or use equivalent existing test names. See [testing.md](../../docs/testing.md) for database setup and test runner details. Run frontend unit tests with `pnpm exec vitest <app-component-test-path>` when a Vue component contains testable behavior.

## Scenario 1: Register an app and exchange a manifest code

1. Register an app from user settings with a unique slug, HTTPS callback and webhook URLs, selected permissions/events, and a logo URL.
2. Confirm the settings page shows the persisted details and app bot identity. Create and remove keys, checking that the initial private key is only returned at creation and a third active key is rejected.
3. Submit a valid manifest, inspect the preview, confirm creation, and exchange the conversion code before ten minutes elapse. Attempt the same exchange again.
4. Submit manifests with an invalid callback, inaccessible/oversized logo, and unsupported field; check field-specific feedback and that invalid values are not silently substituted.

**Expected**: Owner registration and manifest registration create one app and its bot atomically. The conversion response returns app credentials once, and repeat or expired conversion attempts fail. Imported logos are stored locally as 256×256 images. Invalid fields identify the received value and the reason; logo diagnostics include response status, content type, and no more than the first 2 KB of response content.

## Scenario 2: Install and enforce narrowed access

1. Install the public app on the test organization, selecting one repository. Verify the permission/event review before confirming.
2. Use app proof from [the API contract](contracts/apps-api.md) to list installations and mint a credential for the selected repository with a subset of approved permissions.
3. Use that credential for an allowed REST API action in the selected repository, then try the same action in the unselected repository and an action above the granted permission.
4. Repeat the allowed/disallowed read or write through Git-over-HTTP, LFS, and package registry where the granted permission applies.
5. Narrow the credential again and attempt to expand repositories or permissions beyond the installation's consent.

**Expected**: The allowed action succeeds; every out-of-scope repository/action is denied consistently across the four access surfaces. The response expiry is no more than one hour after issue. The token cannot be widened beyond its installation. The app bot can be selected in eligible branch-protection allowlists, and a check/status created with the required app permission is usable as a required check.

## Scenario 3: Installation lifecycle and credential revocation

1. Add a second selected repository, suspend the installation, resume it, then uninstall it as an account owner.
2. Verify repository admins can view coverage and request an app, but the request alone creates no access.
3. Mint a credential, revoke it through the app credential endpoint, and use it again. Separately suspend the app at the site administration level and try to mint credentials and deliver events.
4. Disable Gitea Apps globally and repeat an access request using a previously issued credential.

**Expected**: Only account owners can change installation state. Coverage changes update effective access and emit lifecycle events. Revocation and global feature disablement block the credential immediately. Suspension blocks new credentials and deliveries; an already issued unrevoked credential expires within its original lifetime, capped at one hour. No new activity is available after uninstall.

## Scenario 4: User authorization and attribution

1. Authorize the app using the standard OAuth authorization-code flow as a user with access to both installed and uninstalled repositories.
2. Request repository access and create one supported user-authorized content item in an overlapping repository.
3. Try to read an uninstalled repository and perform an action beyond the installation's permissions. Revoke the user authorization and retry.

**Expected**: The app accesses only the overlap between user-readable repositories and active installation coverage, with installation-bounded permissions. Created content identifies the user and app. Revocation blocks future use of access and refresh credentials.

## Scenario 5: Event delivery, audit, and administration

1. Subscribe the app to one ordinary event and trigger it in a covered repository and an uncovered repository.
2. Create an installation lifecycle change without subscribing to ordinary events. Inspect recent deliveries and redeliver one failed attempt.
3. Change app permissions/events and check owner notifications and highlighted changes on the installation page.
4. Review site audit history after registration, key change, installation update, and credential issue; then suspend and delete the app.

**Expected**: Only subscribed covered-repository events are delivered, while lifecycle events are always delivered with installation identity. The HMAC signature validates against the configured webhook secret. Delivery outcomes and redelivery attempts are visible. Audit records include security changes and credential scope without storing cleartext credentials. Deletion stops access/delivery and preserves existing content attribution.
