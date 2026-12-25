# Quickstart: Validating Releases & Public Changelog

## Prerequisites
```bash
./setup.sh                      # once, creates apps/api/.env
pnpm install
cd apps/api && uv sync          # local env
```

## Backend checks (Docker test stack)
```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k release
docker compose -f docker-compose-test.yml down -v
```
Expected: unit tests (version parsing, workflow transitions, snapshot/audience filtering, assertion verification, SSRF image rules, paste parsing) and contract tests (permissions, 404 uniformity, cache headers) pass.

## Migration
```bash
cd apps/api && uv run python manage.py makemigrations db -n releases_initial
```
Commit the migration with the regenerated `migrations_lockfile.txt`.

## Frontend
```bash
pnpm check              # format, lint, types
pnpm --filter=@plane/i18n sync:check
pnpm dev                # web:3000, space:3002; API via docker-compose-local.yml on :8000
```

## End-to-end scenarios (manual, mapped to spec stories)
1. **US1** — as a Member create `Web 3.8.0`; paste 46 identifiers across 5 projects (some invalid): valid ones added, invalid listed; paste 501 → rejected, nothing added.
2. **US2** — verify groupings and "Draft from work item"; edit a note as an editor outside the project; check work-item activity.
3. **US3** — walk `3.8.0` draft→in_review→approved→scheduled→published (owner cannot self-approve); `3.8.1` publishes from draft. With beat running, a release scheduled 1 minute ahead is live ≤ 60 s after time and not before.
4. **US4/5** — enable changelog; `curl -i http://localhost:8000/api/public/changelog/<slug>/` shows published only, `Cache-Control: public`; same URL with a member session shows Preview ribbon and `no-store`; then an anonymous request again shows no preview. `feed.xml` has no scheduled releases; archived → 404.
5. **US6** — subscribe (response identical for new/existing), confirm via mailpit/console link, publish → exactly one email (re-run the task: still one); unsubscribe link works in one click.
6. **US7** — create audience `enterprise`, target a section; request widget with a valid assertion (signed with the identity secret) vs none vs one signed with the widget key (must be anonymous); regenerate widget key → old key 401 at once.
7. **US9** — publish with a redirecting image, generic-content-type image, oversized image, dead link, `http://169.254.169.254/x.png` (refused) and an internal-host entry (copied once configured); inspect publish log.
8. Set `ENABLE_RELEASES=0` → Releases hidden, endpoints 404.
