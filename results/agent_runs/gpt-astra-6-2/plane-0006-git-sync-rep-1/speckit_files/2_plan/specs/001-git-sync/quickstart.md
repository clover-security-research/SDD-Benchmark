# Git Sync validation guide

Run after implementation from the repository root. Use Docker Compose, the repository's Node/pnpm versions, a workspace with the feature enabled, two projects WEB and API, an editor, a restricted guest, an admin and a second isolated workspace with the same project keys. Prepare WEB-123 and API-41, disposable repositories, a hosted GitHub App, a customer GHES registration and a GitLab test group. Include a reachable private instance with its test CA and a personal contractor account. Use synthetic item content visible to the test repository audience.

## Start Plane and run checks

```sh
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Open web on port 3000 and instance admin on 3001. In a separate terminal run the isolated backend suite and client checks. Add focused Git Sync unit and API contracts during implementation, including concurrency and ambiguous provider-write fixtures.

```sh
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
pnpm --filter @plane/services test
pnpm --filter @plane/i18n sync:check
pnpm check
```

For schema changes use the pinned uv from apps/api/pyproject.toml in apps/api, run `uv run python manage.py makemigrations db -n git_sync`, review its generated migrations_lockfile.txt, then check `uv run python manage.py makemigrations --check --dry-run`. Use the translate skill when editing locale files.

## Acceptance runs

| Journey | Procedure and expected evidence |
|---|---|
| Connect and link | Configure provider apps in instance admin. Time setup separately for github.com, GHES, hosted and private GitLab; each should finish under ten minutes. Test expired GitLab token: version and group results remain independent. Replace token, inspect write-only fields and redacted previews, register hook manually if group setup is unavailable. Authorize personal account in Profile, search its repositories as a project lead and link the same repo to two projects. Unlink one and push again: only still-eligible projects update; historical entries remain. |
| Develop across projects | Link WEB, leave API never linked. From a fork open a request mentioning web-123 and API-41, repeat one reference, push 21 referenced commits and complete CI. Check both panels for one request with current CI, linked branch and newest 20 commits. Check hidden drafts via Show drafts. Guest with access to one item reads only that panel; repeat with its API key and test the other workspace. |
| Automate | Set distinct open/ready/merged/closed mappings for the two projects. Open as unmatched contributor, merge as personally mapped maintainer with “Closes SDK-88” on a prepared SDK item. Replay twice and deliver a late open. Expect one transition per eligible occurrence, correct project mapping, bot then maintainer activity, source link, notification and cycle attribution. Push “Fixed WEB-123” first to feature then default branch; only default push applies the merged mapping. Delete a mapped state and inspect the skipped outcome. |
| Publish | Enable summaries, edit duplicate references, then change an item's state directly in Plane. Expect one updated comment, complete fields and one coalesced update for simultaneous changes. Reference eleven items then clear all; verify count/collapse and neutral edit on the original comment. Disable summaries and repeat: remote version stays fixed. Deliver the same request to a second workspace; check separate comments and item fields. |
| Create | As editor without personal auth, select WEB-123 titled “Fix login redirect” with one link. Click Create branch, verify web-123-fix-login-redirect from default head, then create draft and inspect source, target and title. Repeat branch creation and confirm original head is preserved. Read-only user is denied at the API. Revoke connection and check the error and reauthorization status. |
| Diagnose and migrate | Seed legacy rows including repository, sync, issue and comment associations. Open settings concurrently, interrupt and reopen. Compare legacy IDs and per-workspace counts against mappings; legacy banner and historical links remain accessible. Correct a failed connection and replay; verify one logical effect. Project lead sees only link-attributable evidence; workspace admin sees redacted inbound/outbound details. Simulate 31 days and verify diagnostics and replay evidence have expired. |
| Recover under load | With a provider fixture paginate past 5,000, return a redirect and a rate limit, and delay one read. Verify cap, CA, destination-bound auth, shared 50/s budget and retry delay. Interrupt worker after DB commit and publisher after remote acceptance. Resume and replay with overlapping links: one comment, activity and notification. Verify invalid signatures, unknown installation/repository and link removed during processing cannot affect items. |

## Public API smoke test

Set API_BASE to the Plane origin, KEY to an authorized project admin's API key, W to workspace slug and P/I to project/item UUIDs. Set CONNECTION and REPO to the authorized connection UUID and external repository ID. Repeat the POST to verify stable link identity. Use a guest key for the visibility and write-denial cases.

```sh
project="$API_BASE/api/v1/workspaces/$W/projects/$P"
curl --fail-with-body -H "X-API-Key: $KEY" "$project/git-sync/links/"
curl --fail-with-body -H "X-API-Key: $KEY" -H 'Content-Type: application/json' \
  -d "$(jq -n --arg c "$CONNECTION" --arg r "$REPO" '{connection_id:$c,external_repository_id:$r}')" \
  "$project/git-sync/links/"
curl --fail-with-body -H "X-API-Key: $KEY" "$project/work-items/$I/development/"
```

Before GA, reconcile all 214 legacy workspace inventories with zero missing associations or duplicate links. Across beta traffic verify accepted ACKs within one second and event-to-panel median below five seconds and p95 below 30 seconds. Compare the reporting counters against distinct requests, effects and successful edits in a known fixture. Exercise the Cloud allow-list and self-managed 1.16 default independently. See the [contracts](contracts/git-sync.md) and [data model](data-model.md) for response and persistence expectations.
