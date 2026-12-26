# Quickstart: Validating Releases & Public Changelog

How to check that the feature works end to end. Details are in the [contracts](./contracts/) and [data model](./data-model.md).

## Prerequisites

- Docker, Node 22.22+ and pnpm (see `CONTRIBUTING.md`)
- `./setup.sh` has been run

## Automated checks

```bash
# Backend: everything for this feature
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest plane/tests -k "release or changelog"

# Backend: full suite, to catch regressions
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v

# Frontend
pnpm --filter=@plane/changelog-widget test
pnpm check
pnpm build
pnpm --filter=@plane/i18n sync:check

# API lint and migrations
cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check --dry-run
```

All must pass.

## Run it locally

```bash
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

Web `:3000`, admin `:3001`, public site `:3002/spaces`, API `:8000`. Emails need SMTP settings in the admin app; any local mail catcher will do.

Create a workspace `acme` with: an admin; Members Sam, Priya and Dev; a listed approver Lena; a Guest; and projects WEB (public), API (public) and SEC (secret, Sam not a member).

## Scenarios

| # | Do this | Expect | Spec |
|---|---|---|---|
| 1 | As the admin, turn the changelog on in Settings → Changelog | Page opens at `/spaces/acme/changelog`; a `pcw_` key is shown | US10 |
| 2 | As Sam, create `Web 3.8.0`. Paste `WEB-1`, `API-1`, `SEC-1` and `NOPE-1` | Two added. `SEC-1` and `NOPE-1` have the same message. | US1, SC-009 |
| 3 | As the SEC project admin, turn on **Allow in releases**; Sam pastes `SEC-1` again | Added, with a notice. Dev (not on the team) sees "1 hidden item". | US1 |
| 4 | As Priya (editor, not in SEC), edit that item's note | Work item shows the new note and Priya in its activity. Priya still cannot open the work item. | US2 |
| 5 | Submit with one draft left | Refused until the draft is accepted | US2 |
| 6 | Submit. As Lena, open the review; Priya edits a note; Lena approves | Refused and shown the new content. The second try succeeds. | US3 |
| 7 | Schedule for 3 minutes ahead. While signed out, poll the page, `feed.xml`, the likely address and the widget | Nothing until the time, then visible everywhere within 60 s | US3, SC-005, SC-006 |
| 8 | Before that time, load the address as Priya, then signed out, then as Priya | Priya sees "Preview" both times, the other visitor a 404 | US6 |
| 9 | As Dev, create `Web 3.8.1` and publish; then try `Web 9.0.1` | First goes live as "without review" and Lena is notified. Second needs approval. | US5 |
| 10 | Embed the widget in a plain HTML page on another port | Badge, unread count, public entries | US7 |
| 11 | Sign a token with `audiences: ["enterprise"]` using the identity secret, then using the widget key | First shows enterprise entries. Second shows public ones only. | US7, SC-007 |
| 12 | Regenerate the widget key and reload with the old one | 403 at once | US7 |
| 13 | Subscribe, confirm, publish, correct the notes, unsubscribe | One email in total. Opening the unsubscribe link alone changes nothing. | US8 |
| 14 | React twice with different emoji; send feedback as an identified reader | One reaction. A pending Intake item with the verified email. | US9 |
| 15 | Archive a published release | Page, feed, widget and its image addresses stop within 60 s | US4, SC-011 |

## Checks that need extra setup

- **Image copying** (SC-010): the unit tests use a fake resolver to cover private, metadata, redirecting and rebinding addresses. To try it by hand, paste `http://169.254.169.254/x.png` and `http://localhost:8000/x.png`. Both fail with "could not be reached". Paste an address that returns an HTML login page: "not an image".
- **Publisher outage** (SC-006): stop the worker and beat containers, let a scheduled time pass, then load the page. The release is published by the read-time check, once. Start the containers again and confirm that emails go out once.
- **Speed** (SC-012, SC-013): request the page and `widget/entries/` 200 times against a production build. Compare the 95th percentile with 200 ms and 150 ms, and confirm that public responses after the first add no publication queries.
- **Server rendering in containers**: build with `docker compose up --build` and run `curl -s http://localhost/spaces/acme/changelog`. The HTML must contain release text, which proves the runtime API address works (research F1, F2).

## Results of the run on 2026-12-26

Run against a migrated database with the production settings, a Celery worker and beat, MinIO, a mail catcher, the built space server and the built web app, behind one address. The browser checks used Chromium with axe (WCAG 2 A and AA).

All 15 scenarios, image copying and the publisher outage gave the expected result. Notes:

- **Publisher outage**: the first read after the scheduled time publishes the release. Reads that arrive in the same instant can still get the old answer; the next one shows the release. This is within the 60 seconds of SC-006.
- **Speed**: 95th percentile over 200 requests on a busy shared machine was 142 ms for the page and 120 ms for `widget/entries/`.
- **Scenario 8**: the server answers 404 for a release that is not published, also to a signed-in member. The browser then adds the preview for that member.
- **Not run**: `docker compose up --build`. Server rendering with a runtime `API_BASE_URL` was checked with the built space server instead.
