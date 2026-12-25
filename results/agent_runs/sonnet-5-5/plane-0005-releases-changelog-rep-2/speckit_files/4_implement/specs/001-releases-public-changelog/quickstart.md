# Quickstart: Validating Releases & Public Changelog

Prerequisites: `./setup.sh`, `pnpm install`, Docker. Details of fields/endpoints: [data-model.md](./data-model.md), [contracts/](./contracts/).

## 1. Automated checks
```bash
# Backend (isolated Docker stack)
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm api-tests pytest plane/tests -k "release or changelog"
# Frontend + repo checks
pnpm check && pnpm --filter=@plane/i18n sync:check
```
Expected: all green; migration check passes (`migrations_lockfile.txt` committed).

## 2. Run locally
```bash
docker compose -f docker-compose-local.yml up -d   # API :8000, workers, beat
pnpm dev                                          # web :3000, space :3002
```

## 3. Scenario walk-through (maps to spec stories)
1. **Assemble (S1)**: as a Member create release `Web 3.8.0`; paste ~46 identifiers (3 bogus, 1 from a private project) → expect 42 added, 4 unknown; paste 501 → rejected, nothing added.
2. **Notes (S2)**: add items with/without Release notes → drafts marked *Draft from work item*; edit a note as a non-project member → appears in the work item's activity.
3. **Review (S3)**: submit → approve as another approver; self-approve refused; publish a `3.8.1` straight from draft.
4. **Embargo (S4)**: schedule `3.8.0` one minute ahead. As anonymous run:
   ```bash
   curl -i localhost:8000/api/public/workspaces/<slug>/changelog/       # not listed
   curl -i localhost:8000/api/public/workspaces/<slug>/changelog/3-8-0/  # 404
   curl -s localhost:8000/api/public/workspaces/<slug>/changelog/feed.xml
   ```
   After the minute, the release appears in all three; archive → 404 immediately.
5. **Images (S5)**: publish a note with a GitHub image, an unreachable link and a `http://169.254.169.254/` link → first copied (Plane-hosted URL), others kept with entries in the publish log (status/reason only). Add `10.20.0.0/16` to internal hosts and retry a host in range → copied; metadata address never.
6. **Preview (S6)**: open `/<slug>/changelog` while signed in → draft shows "Preview" ribbon; signed out → absent. Confirm preview responses carry `private, no-store`.
7. **Email (S7)**: subscribe → confirm (token valid ≤ 48 h) → publish → one email; edit published release → none; one-click unsubscribe.
8. **Widget/audiences (S8–9)**: embed snippet on a test HTML page; anonymous sees untargeted only; mint a token with the signing secret (`audiences:["enterprise"]`) → targeted section visible; tampered/expired/`exp>24h`/widget-key-signed token → anonymous. Regenerate widget key → old key `404` even through cache.
9. **Admin/API (S10)**: non-admin settings → refused; CI call `POST /api/v1/workspaces/<slug>/releases/` with API key; webhook `release.published` received once.

## 4. Concurrency & timing checks
- Fire "publish now" and the beat task simultaneously (pytest uses threads/`transaction=True`) → one `published_at`, one email delivery row per subscriber, one webhook log.
- Cache check: `curl -I` neutral widget entries shows `public, s-maxage`; identified request shows `private, no-store`.
