# Quickstart: Gitea Apps validation

**Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Contracts**: [app-api.md](contracts/app-api.md), [webhook.md](contracts/webhook.md), [manifest.md](contracts/manifest.md)

This guide shows how to run Gitea Apps end to end and what a reviewer should see. Test names are the ones planned in [research.md](research.md) R-16; they exist once the implementation lands.

## Prerequisites

- Build prerequisites from `docs/build-setup.md`, with Git LFS installed for integration tests
- Node and pnpm for e2e tests (`make deps-frontend`)
- Instance settings in `app.ini`:

```ini
[apps]
ENABLED = true
ALLOW_USER_APPS = true
```

## 1. Build and run the backend tests

```bash
make build
make test-backend
```

Single unit tests, for example key fingerprinting and JWT validation:

```bash
go test -run '^TestAppKeyFingerprint$' ./models/app/
go test -run '^TestAppJWTValidation$' ./services/auth/
```

**Expected**: all pass. A JWT whose `exp` is more than 10 minutes after `iat` is refused. A JWT that expired less than 60 s ago is accepted for clock skew, and one that expired longer ago is refused (FR-006).

## 2. Integration scenarios

```bash
make test-integration#TestAppRegistration
make test-integration#TestAppInstallationToken
make test-integration#TestAppSuspension
make test-integration#TestAppWebhookFanout
make test-integration#TestAppManifestCode
```

Each test should finish under 2 s (`AGENTS.md`).

| Scenario | Spec | Expected |
|----------|------|----------|
| Registration with a taken slug | US1-5 | Refused with the "slug is taken" message |
| Third active key | US1-3 | Refused until one key is deleted |
| Token for a repository outside the installation | US3-5 | 422 |
| Narrowed token used on another repository | US3-4, SC-005 | Refused on Git, LFS and API |
| Suspension, then token use | US4-1, SC-003 | Refused on the next request; no events delivered |
| Push to a covered repository | US5-1 | One signed delivery with `installation` |
| Manifest code exchanged twice | US6-4 | Second exchange refused |

## 3. Manual walk-through

1. Sign in as a developer and open the app registration page. Register `ReleaseDesk` with a webhook URL and two permissions.
2. Confirm the app page shows the bot account `releasedesk-bot`, displayed as `releasedesk[bot]`, and its App ID and client credentials.
3. Generate a key. The PEM is shown once, with its SHA-256 fingerprint next to it.
4. As an organization owner, open the app's install page. Check that permissions and events are listed in plain language before confirmation. Install it on two selected repositories.
5. Sign a JWT with the key and call `GET /api/v1/app/installations` (see [app-api.md](contracts/app-api.md)). Expect the one installation.
6. Create an installation token narrowed to one repository. Clone that repository over HTTPS with username `x-access-token`. Expect success. Clone the second repository. Expect refusal.
7. Suspend the installation as the owner. Repeat step 6. Expect refusal and no new deliveries.
8. Unsuspend, then redeliver a recent delivery from the app's settings. Expect the same payload and a recorded result.
9. Site administrator suspends the app instance-wide from **Site administration → Apps**. Expect every installation blocked until lifted.

## 4. E2E tests

```bash
GITEA_TEST_E2E_FLAGS='tests/e2e/app-install.test.ts' make test-e2e
GITEA_TEST_E2E_FLAGS='tests/e2e/app-manifest.test.ts' make test-e2e
```

Each file should finish under 4 s. Locators should be semantic (role and label), not CSS selectors (`AGENTS.md`).

## 5. Lint and generated files

```bash
make fmt
make generate-swagger
make swagger-validate
make lint-go
make lint-templates
```

Run `make tidy` only if `go.mod` changes, which this plan does not require.
