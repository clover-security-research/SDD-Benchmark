# Quickstart: validating Git Sync

How to prove the feature works end to end. Details are in [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Prerequisites

- `./setup.sh` has been run once; Docker, `pnpm` and `uv` (the version in `apps/api/pyproject.toml`)
- `SECRET_KEY` and `WEB_URL` set in `apps/api/.env`
- For live checks: a gitlab.com group with a token (`api` scope, Owner), a private and a public repository, two provider accounts (one without write access), and a public HTTPS tunnel to port 8000
- For github.com: a test GitHub App with the permissions in [provider-interface.md](./contracts/provider-interface.md), entered in god-mode

## Run

```bash
docker compose -f docker-compose-local.yml up -d
pnpm install && pnpm dev
```

## Automated checks

```bash
# Backend
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k git_sync
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit/bg_tasks/test_url_security.py plane/tests/unit/bg_tasks/test_ssrf_advisories.py
docker compose -f docker-compose-test.yml down -v
(cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check)

# Frontend
pnpm check
pnpm turbo run test --filter=@plane/services
pnpm --filter=@plane/i18n sync:check
```

Expected: all pass. The second backend command proves existing webhook protection is unchanged.

## Scenarios

### 1. Link and see activity (story 1)
1. As workspace admin, add the GitLab group, test, choose *selected repositories*, save.
2. As project admin of `WEB`, link the repository.
3. Open a merge request titled `Fix login redirect (WEB-1)`.

**Expect**: it is on `WEB-1` within 30 s; a CI change shows; no API response contains the token; reloading does not show the webhook secret again; a restricted guest gets `403` for another person's item.

### 2. Private server (story 2)
Run GitLab on another machine or VM on a private address, with a certificate from your own CA.

**Expect**: the test fails with `certificate_error`, then passes once the CA is uploaded. Each of these is distinguishable: wrong token, wrong path, an HTML error page, a redirect to a sign-in page. These are refused with nothing sent: `http://169.254.169.254`, `http://plane-redis:6379`, `http://localhost:8000`, Plane's own URL. Changing the base URL without credentials gives `CREDENTIALS_REQUIRED`.

### 3. Automation (story 3)
Map *opened → In Review*, *merged → Done*. Open and merge a PR naming `WEB-2`.

**Expect**: both moves happen, credited to the mapped member. Replaying both deliveries changes nothing. Pushing `Fixes WEB-3` with a forged author email credits the pusher. Moving an item to *Cancelled* and then merging leaves it alone.

### 4. Comment (story 4)
**Expect**: one comment, edited in place about 5 s after an item changes. In the public repository, identifier and link only. After making a private repository public, the detailed comment is gone and a new limited one exists. A title such as `@team /close #1 <img src=x>` appears as plain text and triggers nothing.

### 5. Outside contributor (story 5)
From a fork, open a PR with `Closes SDK-1`, also naming an item in an unlinked project.

**Expect**: marked as outside contributor, no state change until a maintainer merges; the unlinked item shows nothing anywhere.

### 6. Actions (story 6)
**Expect**: *Create branch* makes `web-1-…` and shows it within 10 s; *Open draft PR* names the member; the public repository asks first; a direct `POST` without `confirmed` gives `409`; a guest gets `403`; an existing name gives `BRANCH_EXISTS`.

### 7. Personal account (story 7)
**Expect**: after connecting, the picker offers nothing of it. After sharing one repository, only that one. After deactivating the owner, the next event is not processed and the link shows that it needs attention.

### 8. Log and replay (story 8)
**Expect**: a failed call shows method, address, status, duration and excerpt, with `authorization` and `private-token` masked. A project admin sees only their own repositories. Replay works after fixing the cause.

### 9. Legacy migration (story 9)
Create legacy rows with a factory, then:

```bash
docker compose -f docker-compose-local.yml exec api python manage.py migrate_legacy_git_sync --dry-run
docker compose -f docker-compose-local.yml exec api python manage.py migrate_legacy_git_sync
```

**Expect**: running it twice, or opening the settings page, adds nothing. Links are *unconfirmed* and inactive, issue links are kept, plaintext credentials are gone.

### 10. Secret sweep (SC-006)
Use a recognizable token, run scenarios 1–8, then search for it:

```bash
docker compose -f docker-compose-local.yml exec plane-db pg_dump -U plane plane | grep -c "MARKER_TOKEN"
docker compose -f docker-compose-local.yml logs | grep -c "MARKER_TOKEN"
```

**Expect**: both print `0`.
