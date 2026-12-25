# Quickstart: validating Gitea Apps

**Feature**: `001-gitea-apps` | **Date**: 2026-12-24 | **Inputs**: [spec.md](spec.md), [plan.md](plan.md), [contracts/](contracts/)

This guide shows how to run the feature end to end and check the spec's outcomes. It lists
commands and expected results only. Rules live in the contracts and the data model.

## Prerequisites

- Build prerequisites from [docs/build-setup.md](../../docs/build-setup.md), including Git LFS for integration tests.
- `make help` lists the development targets (`AGENTS.md`).
- An instance with `[app] ENABLED = true` in `custom/conf/app.ini`. The feature is off by default.
- Two organizations, `acme` and `globex`, each with one owner and five repositories, plus a
  signed-in developer account that owns an app.

## 1. Build and check the basics

```bash
make build
make lint-go
make test-backend
```

Expected: the build succeeds, lint reports nothing new, and the unit tests pass. Unit tests cover
the logic in `models/app` (slug uniqueness, the two-key limit, permission narrowing, expiry).

## 2. Migration

```bash
make test-migration
```

Expected: migration `370` runs on an existing database, adds the tables in
[data-model.md](data-model.md) and `webhook.app_id`, and leaves existing rows unchanged.

## 3. Register an app and its key (US3)

1. Sign in as the developer and open `/user/settings/apps`. Register an app with a name, homepage,
   webhook URL and secret, callback URL, permissions, events and visibility.
2. Generate a key. Note the private key shown on screen.
3. Reload the page. The key is listed by fingerprint, without its private part.
4. Generate a second key, then try a third. The third is refused until one key is deleted.

Expected: the app and its `<slug>[bot]` account exist. A deleted key stops authenticating
immediately (US3 scenario 4).

## 4. Install on selected repositories (US1)

1. Sign in as an owner of `acme`. Open the app's install page.
2. Confirm the page lists every permission and event in plain language before install.
3. Choose "Selected repositories" and pick two of the five repositories. Install.
4. Repeat as a member who is not an owner. The install is refused.

Expected: the installation covers exactly the two repositories. Install takes under 3 minutes
(SC-001).

## 5. Installation credentials (US2)

With the app's private key, request an app JWT and call the app routes (see
[contracts/rest-api.md](contracts/rest-api.md)):

```bash
curl --silent --header "Authorization: Bearer <app-jwt>" http://localhost:3000/api/v1/app/installations
curl --silent --request POST --header "Authorization: Bearer <app-jwt>" http://localhost:3000/api/v1/app/installations/<id>/access_tokens
```

Then use the returned credential:

```bash
curl --silent --header "Authorization: token <credential>" http://localhost:3000/api/v1/repos/acme/<covered-repo>/issues --request POST --json '{"title":"check"}'
curl --silent --header "Authorization: token <credential>" http://localhost:3000/api/v1/repos/acme/<uncovered-repo>
```

Expected:

- The issue's author is `<slug>[bot]` (US2 scenario 2).
- The request on the uncovered repository is refused (US2 scenario 3).
- The credential works over Git HTTP and LFS on the covered repository, as basic auth with
  username `x-access-token` (US2 scenario 5).
- The credential stops working after one hour, and an immediate `DELETE /api/v1/installation/token`
  stops it at once (US2 scenario 4, FR-010).
- Requesting a permission beyond the installation is refused (US2 scenario 6).

## 6. Suspend and unsuspend (US4)

1. Start a long job with a credential, or hold a credential open.
2. As an owner, suspend the installation.
3. Make a request with the credential.

Expected: the request is refused at once, and no further events are delivered (US4 scenario 1).
Unsuspend, and access is restored on the next credential request (US4 scenario 2).

Automated check: a single integration test covers suspension and the next request, and
must finish in under 2 seconds (`AGENTS.md`).

## 7. Events (US5)

1. Subscribe the app to push and issues and install it on `acme` and `globex`.
2. Push to a repository in each organization.
3. Check the signature with the webhook secret, then open the delivery history and redeliver one.

Expected: two deliveries, each with the correct `installation.id` and account. The signature
verifies. The redelivered event arrives again (SC-005).

## 8. Manifest (US6)

1. From a test page on a separate host, post a manifest with a logo link that redirects.
2. Confirm the page shows the app exactly as it will be created, with the logo preview.
3. Confirm. Exchange the returned code for credentials.
4. Exchange the same code again.

Expected: the app exists with its logo stored on the instance. The first exchange returns the
identifier, client credentials, webhook secret and private key. The second is refused (US6
scenario 4). Under 2 minutes from manifest to running app (SC-004).

## 9. Acting for a user (US7)

Authorize the app as a user through the OAuth2 flow, list repositories through the app and create
a release on a repository the user can read and the app covers. The release shows the user as author
with a "via <app name>" badge. A repository the user can read but no installation covers is refused.

## 10. Repository admins and branch protection (US8)

As a repository admin, open the repository's Apps tab, request an app, and check that owners
receive a notification. Add the bot to a push allowlist, and confirm the bot can push through a valid
credential while another user without permission cannot.

## 11. Permission change (US9)

Add a permission to the app. Owners of every installation receive an in-app and email notification
within a minute (SC-006), and the installation page marks the line "Updated".

## 12. Instance-wide suspension (US10)

As a site administrator, suspend the app from `/-/admin/apps`. No installation accepts credentials or
receives events. An owner's unsuspend is refused until the administrator lifts the instance-wide
suspension.

## Automated test commands

```bash
go test -run '^TestName$' ./models/app/
make test-integration#TestAppInstallation
pnpm exec vitest <path-filter>
GITEA_TEST_E2E_FLAGS='tests/e2e/app-install.test.ts' make test-e2e
```

Each e2e test must finish in under 4 seconds, and each integration test in under 2 seconds
(`AGENTS.md`).

## Lint and generated files

```bash
make fmt
make generate-swagger
make lint-go
make lint-js
make lint-templates
```

Run `make generate-swagger` after route changes and `make fmt` after `.go` edits (`AGENTS.md`).
