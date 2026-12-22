# Quickstart: validating Gitea Apps

Validation guide for reviewers and for `/speckit-implement`. Contracts: [app-authentication](contracts/app-authentication.md), [rest-api](contracts/rest-api.md), [webhook-events](contracts/webhook-events.md), [manifest](contracts/manifest.md), [web-ui](contracts/web-ui.md), [configuration](contracts/configuration.md). Entities: [data-model](data-model.md).

## Prerequisites

- Go toolchain from `go.mod`, pnpm, Git LFS (see `docs/build-setup.md`).
- `make build` succeeds; SQLite is enough.
- Default `[apps]` settings (feature on).

## Automated checks

```bash
make fmt && make lint-go && make lint-templates && make lint-js
make generate-swagger && make swagger-validate
go test -run '^TestAppPermissions' ./models/app/
go test -run '^TestAppAssertion' ./services/auth/
go test -run '^TestGetAppInstallationTokenRepoPermission$' ./models/perm/access/
go test -run '^TestGetDefaultWebhooksExcludesApps$' ./models/webhook/
make test-integration#TestAppRegistration
make test-integration#TestAppInstallationToken
make test-integration#TestAppSuspend
make test-integration#TestAppEvents
make test-integration#TestAppUserToServer
make test-integration#TestAppManifest
make test-integration#TestAppPermissionChange
make test-migration
GITEA_TEST_E2E_FLAGS='tests/e2e/apps.test.ts' make test-e2e
```

Expected: all pass; each integration test under ~2 s.

## Manual end-to-end scenario

Run `make watch` (or `./gitea web`), sign in as `user1` (admin) and create org `halvard` with private repos `billing-api`, `infra`, `secret`.

1. **Register (US1)**: `user2` opens **Settings → Apps → New app**, registers *ReleaseDesk* with webhook `http://127.0.0.1:9999/hook` (after allowing loopback in `[webhook] ALLOWED_HOST_LIST`), *contents: write*, *releases: write*, events `push`, `release`, public. Expect App ID and client ID shown; `/releasedesk[bot]` profile exists with the bot label; signing in as it is impossible. Generate a key → PEM downloaded once; a third key is refused.
2. **Install (US2)**: as owner of `halvard`, open `/apps/releasedesk` → **Install** → `halvard` → *Selected*: `billing-api`, `infra`. Expect redirect to the first callback address with `installation_id`. `billing-api` → **Settings → Apps** lists the installation; `secret` does not.
3. **Token (US3)**: build an RS256 JWT (`iss` = App ID, `iat` = now-60, `exp` = now+540) with the PEM, then:
   - `GET /api/v1/app/installations` → only the `halvard` installation.
   - `POST /api/v1/app/installations/{id}/access_tokens` → `gta_...`, `expires_at` ≈ 1 h.
   - `git clone http://x-access-token:<gta>@localhost:3000/halvard/billing-api.git`, commit, push → success, author shown as `releasedesk[bot]`.
   - Clone `halvard/secret` → 404/401. `PATCH /api/v1/repos/halvard/billing-api` (settings) → 403. `GET /api/v1/user/emails` → 403.
   - Token request with `repositories: ["secret"]` → 422. Using the JWT on `/api/v1/repos/...` → 401. Using `gta_` on `/api/v1/app` → 401.
4. **Stop (US4)**: suspend on the installation page; the same `gta_` token → 401 on next request; new token → 403. Unsuspend → new token works. As site admin suspend the app on `/admin/apps` → JWT refused.
5. **Events (US5)**: run a listener on port 9999; push to `billing-api` → one delivery with `installation.id`, valid `X-Hub-Signature-256`; push to `secret` → nothing. App **Advanced** page lists the delivery; **Redeliver** works.
6. **User-to-server (US6)**: give `user4` read on `infra`, write on `billing-api`; perform the OAuth2 code flow with the app client ID → consent names ReleaseDesk and its owner. With the access token create a release in `billing-api` → shows `user4` with **via ReleaseDesk**; same in `infra` → 403. Revoke in **Settings → Applications** → next call 401.
7. **Manifest (US7)**: serve an HTML form posting `manifest` + `state` to `/user/settings/apps/manifest`; confirmation page shows fields, logo from Gitea, redirect host; invalid permission shows next to its field. Confirm → redirected with `code`; `POST /api/v1/app-manifests/{code}/conversions` → 201 with `pem`; second call → 404.
8. **Evolve (US8)**: add *issues: write* to the app → `halvard` owners get an inbox notification and email; installation page marks **Updated**; new tokens lack `issues` until **Accept**. Lower *contents* to read → existing `gta_` push fails immediately.
9. **Branch protection (US9)**: protect `main` on `billing-api`, add `releasedesk[bot]` to the push allowlist (offered in the picker; not offered on an uncovered repo); push with a `gta_` token succeeds. Post a commit status and select it as required check.
10. **Feature off**: set `[apps] ENABLED=false`, restart → `/apps/releasedesk` 404, JWT and `gta_` tokens 401; re-enable → data still present.
