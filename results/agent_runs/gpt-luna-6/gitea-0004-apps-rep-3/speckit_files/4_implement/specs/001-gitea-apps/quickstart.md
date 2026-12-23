# Quickstart: Validate Gitea Apps

This guide is for validating the feature after implementation. It covers registration, a scoped installation credential, and the cross-surface denial path. See [API contracts](contracts/api.md), [authentication rules](contracts/authentication.md), and the [data model](data-model.md) for details.

## Prerequisites

- A development checkout prepared using [docs/build-setup.md](../../docs/build-setup.md).
- SQLite (the repository test default), Git LFS for integration tests, and Node/pnpm for frontend tests.
- Apps enabled in the instance `[apps]` configuration and one user account plus one organization with an owner and a repository.
- The app's private key available to the test client; use a test-only generated key, never a developer or production key.

## Build and focused checks

```bash
make build
go test -run '^TestAppCredentialGrant$' ./services/app/
go test -run '^TestAppCredentialAuthentication$' ./services/auth/
go test -run '^TestAppInstallationAccess$' ./tests/integration/
make test-migration
pnpm exec vitest web_src/js/features/app/
GITEA_TEST_E2E_FLAGS='tests/e2e/app.test.ts' make test-e2e
```

The focused unit tests should verify token narrowing and signature/key validation. The integration test should exercise persisted app/installation state and repository permission enforcement. The migration test should pass on the supported database matrix in CI. The frontend test should cover manifest field validation and repository selection. The e2e test should cover owner review, install, suspension, and uninstall.

## End-to-end validation scenario

1. Sign in as an eligible user, register a public app with contents read permission, then download its private key once and confirm only its public key/fingerprint appears on later reads.
2. Create two repositories under an organization. As the organization owner, install the app with only the first repository selected and confirm the permission and repository review page.
3. Sign an app JWT with the active test key and request an installation token narrowed to the selected repository. Confirm that the token expires within one hour and its returned permissions/repositories match the requested subset.
4. Use the installation token against the selected repository API and Git HTTP endpoint; both should permit read access. Use the same token against the second repository, a write operation, LFS content outside the grant, and a package operation outside the grant; each should be denied.
5. Suspend the installation. Confirm that new token issuance and event delivery stop while the previously issued token remains valid only until its stated expiry. Uninstall the installation and confirm that token authentication is rejected immediately.
6. Revoke the signing key and confirm that a new assertion signed with that key is rejected while the app's other active key, if present, still works.

Expected result: registration creates an app bot without enabling interactive sign-in; every transport enforces the same repository and permission grant; lifecycle changes follow the expiry and immediate-revocation rules; no existing OAuth2 application flow changes.

## Manifest and delivery scenarios

- Submit a valid manifest, confirm the sanitized preview, exchange the conversion code once within ten minutes, and verify that replay and expired-code attempts return no credentials.
- Submit invalid callback, permission, and logo inputs. Confirm field-local feedback, secret masking, redirect/time/size limits, storage of the resized image, and bounded failure response details.
- Trigger one ordinary event for two installations and one installation lifecycle change. Confirm one correctly signed delivery per matching installation, installation identity in payloads, delivery history, and a queued retry with a distinct delivery ID.
