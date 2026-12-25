# Quickstart: Releases & Public Changelog

**Feature**: `001-releases-changelog` | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/)

A validation guide: how to run the feature locally and prove each user story works end to end. Implementation detail lives in `tasks.md` and the implementation phase, not here.

## Prerequisites

- Docker, pnpm, Node version from the repo, and `uv` at the version in `apps/api/pyproject.toml` (`required-version`).
- `./setup.sh` run once, which generates `apps/api/.env`.

## 1. Start the stack

```bash
pnpm install
pnpm dev                       # web:3000, admin:3001, space:3002, live:3100
docker compose -f docker-compose-local.yml up -d   # API on :8000
```

Enable the feature for the instance: the `RELEASES_ENABLED` flag is on by default. To check the off path, set `RELEASES_ENABLED=0` and restart the API. The Releases entry must disappear and `/spaces/{slug}/changelog` must return not found (FR-065, US11-4).

Schedule interval: `RELEASE_SCHEDULE_INTERVAL_SECONDS` (default 60). A change needs a Celery worker and beat restart.

## 2. Database and migration check

```bash
cd apps/api
uv sync
uv run python manage.py migrate
uv run python manage.py makemigrations --check --dry-run   # must report no changes
```

`migration-check.yml` requires `apps/api/migrations_lockfile.txt` to match the migration graph. The only migration added is `0126_releases_changelog`.

## 3. Backend tests

Unit tests run without services:

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit -k "release or changelog"
```

Contract tests cover the permission matrix, visibility matrix and cache headers:

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k "release or changelog"
```

Full suite before the PR:

```bash
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
```

## 4. Frontend checks

```bash
pnpm --filter @plane/changelog-widget test     # widget and identity handling
pnpm --filter @plane/services test             # releases API client
pnpm check:types
pnpm check:lint
pnpm --filter=@plane/i18n sync:check
```

## 5. Scenario walk-through (maps to the user stories)

Use a workspace with two projects that the release manager belongs to only one of, and an approver account.

### US1: assemble a release

1. As a member, create release `Web 3.8.0`. Confirm the caller is owner.
2. Paste 46 valid identifiers spanning five projects, plus two unknown ones. Expect 46 added and the two unknown identifiers listed with a reason.
3. Paste 501 identifiers. Expect a refusal that names the 500 limit and adds nothing.
4. Add one item to a second release `Web 3.7.4`. Expect the item to belong to both, each with its own section.

### US2: notes and drafts

1. Add an item with no release note whose description starts "Adds SSO login.". Expect the row to show that sentence marked "Draft from work item".
2. As an editor who is not a member of the item's project, write a note in the release editor. Expect the note on the work item and an activity entry.
3. Save a note over 2,000 characters. Expect rejection and the text kept.
4. Embed one image of each kind (upload, paste, and links from GitHub, Figma export, Google Drive, Confluence and an internal wiki host). Expect all five to render in preview.

### US3: review, approve, schedule, publish

1. With approval required, submit a minor release. Expect `in_review`, and the owner cannot publish.
2. Approve it from a second account. Expect `approved` and the approver in the activity feed.
3. Try to approve a release the approver owns. Expect refusal.
4. Edit a note while approved. Expect status to stay `approved`.
5. Schedule for 09:00 `Europe/Oslo` the next day. Before 09:00, check the page, feed, widget and email as an anonymous visitor: nothing appears. At 09:00 the release appears within one minute.
6. Unschedule. Expect `approved`, and nothing is published.

### US4: patch hotfix

1. With approval required, create `Web 3.8.1`, add two items, write notes and publish. Expect publish without review, recorded as published by that member.
2. Create `2027.04`. Expect acceptance, sorted after parsed versions, and no patch flag.

### US5 and US7: public changelog, feed and preview

1. Publish two releases and keep one in draft. As anonymous, open `/spaces/{slug}/changelog` and the feed. Expect the two published releases, newest first, and no draft.
2. Archive one. Expect it absent from the page, feed and widget, and its URL to return not found.
3. As a signed-in member, open the page. Expect the draft with a "Preview" ribbon. Anonymously request the same page through the cache. Expect no draft.
4. Check headers: anonymous page `Cache-Control: public, max-age=60`; member preview `private, no-store`.

### US6: subscriptions

1. Subscribe with a test address. Confirm within 48 hours. Publish. Expect one email.
2. Unsubscribe through the link. Publish again. Expect no email.
3. Target a section to `enterprise`. Expect its items to be absent from the email.

### US8 and US9: widget, identity and audiences

1. Embed the snippet on a test page. Expect the badge count and up to 20 entries.
2. Create audience `enterprise`. Target a section to it. Anonymous readers do not see the section.
3. Issue an identity token with `enterprise`, expiring within 24 hours. The reader sees the section.
4. Use an expired token and a token with a wrong signature. The reader is anonymous.
5. React twice with different emojis. The count is one.
6. Send feedback as the identified reader. Expect an intake item titled `Feedback on <release> — <entry>` in the feedback project, with the reader and the link.
7. Regenerate the widget key. The old snippet shows no entries; the new key works at once.

### US10: image copy

1. Publish a release with an image from a public host that redirects twice, an internal-host image, and a private-address image. Expect the first two served from the changelog's storage.
2. The private-address image keeps its link, and the publish log shows the refusal.
3. Publish with an image over 10 MB. Expect the original link kept and the log to show the failure. Publishing still succeeds.

### Edge cases worth a manual pass

- Publish the same release from two tabs at once: one publication, one email per subscriber.
- Run the scheduler twice in the same minute: one publication.
- Delete a work item that is in a release: it leaves the release, the activity shows it, and a published snapshot is unchanged.

## 6. Done when

- The unit and contract suites pass, and `makemigrations --check` reports no changes.
- The scenario walk-through passes on a staging workspace.
- The sign-offs in [research.md](research.md#open-items-that-need-a-human-decision-not-blocking-the-plan) are recorded.
