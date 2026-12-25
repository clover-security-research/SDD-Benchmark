# Quickstart: Validating Releases & Public Changelog

Scenarios that show the feature works end to end. Details of requests are in [contracts/](./contracts/), rules in [data-model.md](./data-model.md).

## Prerequisites

```bash
./setup.sh                                          # once, creates the .env files
docker compose -f docker-compose-local.yml up -d    # API, worker, beat, Postgres, Redis, RabbitMQ, MinIO
pnpm install && pnpm dev                            # web :3000, admin :3001, space :3002
```

1. Set `SPACE_BASE_URL`, `WEB_URL` and SMTP in `apps/api/.env`. A local mail catcher is enough.
2. Set `API_BASE_URL=http://localhost:8000` for the Space server.
3. Create a workspace `corvid` with Sam and Priya (Members), Lena (Admin), and one Guest. Add projects `WEB`, `API`, `MOB` (public) and `SEC` (secret), each with a few work items and the labels `feature`, `improvement`, `bug`, `chore`. Sam is in `WEB` and `API` only.

## Automated checks

```bash
# API: unit and contract tests
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k "release or changelog"
docker compose -f docker-compose-test.yml down -v

# Migrations and lockfile
(cd apps/api && uv run python manage.py makemigrations --check --dry-run && uv run ruff check .)

# Front end
pnpm turbo run test --filter=@plane/changelog-widget --filter=@plane/utils
pnpm check
pnpm --filter=@plane/i18n sync:check
```

All must pass.

## Scenarios

### 1. Assemble a release (US1)
As Sam, create `Web 3.8.0` and paste valid `WEB`, `API` and `MOB` identifiers, `WEB-99999`, a `SEC` identifier and a link from another workspace.
**Expect**: valid items are added, including `MOB`. The other three are listed in the same way. As the Guest, `/corvid/releases` is refused.

### 2. Write notes (US2)
Add items with and without a Release note. As Priya, edit the note of a `MOB` item.
**Expect**: empty notes show *Draft from work item*. Items are grouped as New, Improved, Fixed and Other. The `MOB` work item shows the note and an activity entry by Priya, and Priya still cannot open the item.

### 3. Review and embargo (US3)
Submit as Priya, approve as Lena, schedule for three minutes from now. Meanwhile run:

```bash
while true; do date +%T
  for p in changelog changelog/web-3-8-0 changelog/feed.xml; do
    curl -s "http://localhost:3002/spaces/corvid/$p" | grep -c "Web 3.8.0"; done; sleep 5; done
```

**Expect**: all zero until the scheduled time, then non-zero within 60 seconds. Repeat with the worker and beat containers stopped: the result is the same (publish on read). Start them again: one email and one webhook event.
Also check: Sam, as owner, cannot approve. Rewording keeps the schedule. Adding an item warns, then returns the release to review.

### 4. Hotfix (US4)
With approval required, publish `Web 3.8.1` from draft.
**Expect**: published, with "skipped review as a patch release" in the activity feed. Renaming it to `4.0.0` waits for confirmation. Publishing a draft `3.9.0` is refused.

### 5. Public changelog (US5)
Publish a release with a targeted section. Read the page, release page and feed in a private window.
**Expect**: no section, heading or gap. After a version correction the old address redirects and the feed entry keeps its id. After archiving, page and image addresses return 404 within 60 seconds.
`curl -i` for an unpublished address and an invented one gives the same status, headers and body, apart from the address itself and the date.

### 6. Widget (US6)
Serve a test page with the snippet from another port. Read it anonymously, with a valid `enterprise` token, with an expired token, and with one signed with the widget key.
**Expect**: targeted entries appear only with the valid token. The others show public entries. Every response is `private`, and no request sends cookies. After regenerating the widget key, the old key gets 403.

### 7. Image copying (US7)

| Link in a note | Expect |
|---|---|
| PNG behind two redirects, reported as `application/octet-stream` | Copied and shown from Plane |
| `http://169.254.169.254/…`, `http://localhost:8000/…`, or a redirect to either | `address_not_available`, no request received there |
| Internal host that is not permitted, and a name that does not exist | The same `address_not_available` |
| The same internal host, permitted by the instance admin and enabled by the workspace admin | Copied |
| HTML or SVG reported as `image/png` | `not_an_image`, nothing stored |

The browser's network panel on every public surface shows no image request to a host other than Plane's.

### 8. Preview (US8)
Open the changelog as Priya, then at once in a private window and as the Guest.
**Expect**: only Priya sees unpublished releases, with a ribbon. The HTML document itself is identical for all three. A preview pass shows one release in the widget until it is revoked.

### 9. Email (US9)
Subscribe, open the confirmation link with `curl` only, then in a browser and press the button.
**Expect**: `curl` confirms nothing. After confirming, publishing sends one email without targeted notes. Unsubscribing takes one press.

### 10. Reactions and feedback (US10)
React twice with different emoji, then send feedback as an identified and an anonymous reader.
**Expect**: one reaction counted. One Intake item with the verified name and email inside Plane. The anonymous attempt is refused. A public board of that project shows neither name nor email.

### 11. Settings (US11)
As Priya, open changelog settings and call the settings API.
**Expect**: 403 both times. As Lena, deleting an audience in use is refused with a list. With `IS_SELF_MANAGED = False`, no internal image hosts are offered.

### 12. Switch off
Turn Releases off in the admin app with a release scheduled one minute ahead, wait, then turn it on.
**Expect**: 404 everywhere while off. The release is not published until someone confirms the schedule.

## Performance check

With 50 published releases, send 1,000 requests to the page and the widget entries endpoint.
**Expect**: 95% of page responses under 200 ms to the first byte and 95% of widget responses under 150 ms, with at least 95% of widget requests answered from Redis. Cloud measures the same at the network edge during the beta (research, open point O2).
