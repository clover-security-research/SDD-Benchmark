# Quickstart: validating Git Sync

## Prerequisites
- `./setup.sh` (generates `apps/api/.env`); Docker available.
- Provider fixtures: recorded GitHub/GitLab webhook payloads under `apps/api/plane/tests/` (mock provider HTTP; no live accounts needed).

## 1. Backend tests
```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k git_sync
docker compose -f docker-compose-test.yml down -v
```
Expected: unit tests (references, automation idempotency, attribution, redaction, destination policy), contract tests (permissions per [rest-api](./contracts/rest-api.md), signature rejection per [webhooks](./contracts/webhooks.md)) pass; the SC-006 sentinel-secret test finds no leaks.

## 2. Migrations
```bash
cd apps/api && uv run python manage.py makemigrations db -n git_sync_models && uv run python manage.py migrate
```
Expected: lockfile `apps/api/migrations_lockfile.txt` updated; legacy data migration test leaves legacy tables unchanged and is idempotent (run twice → same row counts). Entities: [data-model](./data-model.md).

## 3. End-to-end (local stack)
1. `pnpm dev`; API in Docker. Enable Git Sync for a workspace; as admin add a GitLab connection (base URL of a test/mocked instance) → *Test connection* shows per-check status/time/excerpt; save shows webhook URL + secret once; reload never shows the secret.
2. As project admin, link a repository; map "PR opened → In Review", "PR merged → Done".
3. POST a signed `Merge Request Hook` payload (`curl` with `X-Gitlab-Token`) mentioning `WEB-123`: expect `202`, item panel lists the MR in < 30 s, item → In Review. Re-send same delivery id: `200`, no change. Merge payload: item → Done, activity "… via !N", origin `git_sync`.
4. Send a request with a wrong token: `401`, empty body, no `EventDelivery`.
5. Create branch from the item: branch `web-123-<slug>` exists on the mock provider and appears in the panel.
6. Open Sync log: inbound + outbound entries present with redacted headers; replay is idempotent.

## 4. Quality gates
```bash
pnpm check && pnpm --filter=@plane/i18n sync:check
cd apps/api && uv run ruff check .
```
