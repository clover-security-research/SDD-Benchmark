# Quickstart: Validating Gitea Apps

**Feature**: [spec.md](spec.md) | **Contracts**: [contracts/](contracts/) | **Data model**: [data-model.md](data-model.md)

This guide proves the feature works end to end. Each scenario names its expected
outcome. Implementation details live in `tasks.md` and the code.

## Prerequisites

- A development checkout on branch `001-gitea-apps` (or the feature's PR branch).
- Backend and frontend dependencies installed (`make deps`). See
  [docs/build-setup.md](../../../docs/build-setup.md).
- Git LFS installed for integration tests (`docs/testing.md`).
- A running instance built with `make build`, started with SQLite (the default), with
  `[apps] ENABLED = true` (default).

Run `make help` for the full list of targets.

## 1. Build and static checks

```bash
make fmt
make build
make lint-go
make lint-templates
make generate-swagger
make swagger-validate
```

**Expected**: all succeed. `generate-swagger` leaves no diff after a second run, so the
committed spec matches the code (`make swagger-check` in CI).

## 2. Unit tests

The test names below are the planned ones. They exist once the feature is implemented;
until then, the commands are a checklist for `tasks.md`.

Run the new unit tests one at a time while developing:

```bash
go test -run '^TestAppSlug$' ./models/app/
go test -run '^TestInstallationTokenNarrowing$' ./services/app/
go test -run '^TestPermissionMapping$' ./models/app/
```

Run the full backend unit suite before review:

```bash
make test-backend
```

**Expected**: no failures. Unit tests cover the logic in isolation: slug rules, the
permission-to-unit mapping (R7), token narrowing and the widening refusal (FR-009), the
intersection of app and installation permissions (R5), and the manifest code exchange.

## 3. Integration tests

Planned test names, as in section 2. Integration tests live in `tests/integration/`.

```bash
make test-integration#TestAppInstallationFlow
make test-integration#TestAppInstallationTokenRevocation
make test-integration#TestAppWebhookFanout
```

**Expected**: each finishes in under 2 seconds on SQLite (`docs/testing.md`).

## 4. Migration test

```bash
make test-migration
```

**Expected**: migrations 370 and up apply on top of 369 and the upgrade test passes
(`docs/development.md`, "Database migrations").

## 5. Manual validation against a running instance

Use `http://localhost:3000` as the instance. Replace `<...>` with values from earlier
steps. Do not paste real credentials into shared logs.

### 5.1 Register and install (User Story 1)

1. Sign in as user `dev-owner`. Open **Settings → Applications → Apps** and register an
   app with a name, homepage, webhook URL and secret, a callback URL, permissions and
   events.
2. **Expected**: the app page shows a bot account named `<slug>[bot]` and the App ID and
   client credentials.
3. Sign in as an owner of organization `acme`. Open the app's install page.
4. **Expected**: every requested permission and event is listed in plain language before
   anything is installed.
5. Choose **Selected repositories** with two repositories and confirm.
6. **Expected**: the installation covers exactly those two repositories. Create a third
   repository in `acme`. **Expected**: the third is not covered.

### 5.2 Token use and attribution (User Story 2)

1. Generate a key in app settings and save the private key shown once.
2. Build an app JWT with the key (`iss` = App ID, `exp` ≤ 10 minutes from now) and call
   `GET /api/v1/app/installations` with `Authorization: Bearer <jwt>`.
3. **Expected**: 200 with the installation.
4. Issue a token with `POST /api/v1/app/installations/<id>/access_tokens`.
5. **Expected**: 201, a token expiring within one hour, and `repository_selection`
   `selected`.
6. Create an issue in a covered repository with the token.
7. **Expected**: the author is the bot account.
8. Call the same endpoint on the third repository.
9. **Expected**: 404, as if the repository did not exist for the bot.
10. Request a permission the installation does not grant.
11. **Expected**: 422 naming the category.
12. Revoke with `DELETE /api/v1/installation/token`, then retry step 6.
13. **Expected**: the revoked token is refused immediately.
14. Delete the key and retry step 2 with a JWT signed by it.
15. **Expected**: refused at once.

### 5.3 Suspend and uninstall (User Story 3)

1. With a valid installation token and push events flowing, suspend the installation in
   the account's **Installations** page.
2. **Expected**: the token is refused on its next request, no new token can be issued,
   and no further deliveries are sent for that account.
3. Unsuspend.
4. **Expected**: a new token can be issued and events resume.
5. Uninstall.
6. **Expected**: the app loses access to the account and the installation is gone from
   the app's installation list.

### 5.4 Manifest (User Story 4)

1. From a test page on any host, post a valid manifest to the instance's manifest
   endpoint with `redirect_url` pointing at a local receiver.
2. **Expected**: a confirmation page shows the app. No app exists yet (check the app
   list).
3. Confirm.
4. **Expected**: redirect to `redirect_url` with `code=<code>`, and the app exists.
5. Exchange the code once, then again.
6. **Expected**: the first returns App ID, client credentials, webhook secret and
   private key. The second is refused.
7. Submit a manifest whose logo returns a non-image.
8. **Expected**: the confirmation page shows the problem next to the logo field with the
   HTTP status, content type and the first 2 KB of the response.

### 5.5 Events (User Story 5)

1. Subscribe the app to `push` and `issues`. Install it on two accounts.
2. Push to a repository in each account.
3. **Expected**: two signed deliveries, each with the correct `installation.id`. Verify
   the signature with the webhook secret.
4. Open the app's delivery history and redeliver one.
5. **Expected**: the same payload is delivered again, and the redelivery appears in the
   history.
6. Add an event the app did not subscribe to, then trigger it.
7. **Expected**: no delivery for it. Lifecycle events (installation created) are still
   delivered.

### 5.6 Acting for a user (User Story 6)

1. As user `dev-user`, who reads repository A (covered) but not repository B, sign in
   through the app's authorization flow and approve.
2. **Expected**: the user token lists only repository A.
3. Create a release on repository A with the user token.
4. **Expected**: author is `dev-user` with a "via <app>" badge.
5. Attempt a write where the user can write but the installation grants read only.
6. **Expected**: refused.

### 5.7 Permission changes (User Story 7)

1. Add a permission to the app and save.
2. **Expected**: every installation owner receives an in-app and email notification
   listing the change. The installation page marks the line **Updated**.
3. Confirm that the new permission is not used by tokens until the owner accepts the
   update (research R5).
4. Change only the app's name and save.
5. **Expected**: no notification.

## 6. End-to-end

```bash
GITEA_TEST_E2E_FLAGS='tests/e2e/apps.test.ts' make test-e2e
```

**Expected**: the install flow from 5.1 completes in under 4 seconds per test, with
semantic locators and no fixed sleeps (`AGENTS.md`).

## 7. Clean up

Delete the test app and its installations. **Expected**: the bot accounts and their
tokens are gone, and the audit log holds the deletion events (FR-036).
