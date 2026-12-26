# Quickstart: validating Releases & Public Changelog

How to run the feature locally and prove each user story. Endpoint details are in [contracts/](./contracts/), entities and states in [data-model.md](./data-model.md).

## Prerequisites

- Docker, Node with pnpm, uv at the version required by `apps/api/pyproject.toml`.
- `./setup.sh` run once (creates the `.env` files).
- A workspace with: one Admin, two Members (one of them not a member of project B), one Guest; project A (both Members), project B (first Member only), each with a few work items labelled `feature`, `improvement`, `bug` and one unlabelled.

## Run

```bash
docker compose -f docker-compose-local.yml up -d     # API :8000, worker, beat, db, redis, storage
pnpm install
pnpm dev                                             # web :3000, admin :3001, space :3002
```

The `migrator` service of the compose file applies the new migration on start. The worker and beat containers must be running for publishing, image copies and email.

Useful local settings (API env): `CHANGELOG_PUBLISH_CHECK_INTERVAL_SECONDS=10` to shorten schedule tests; `CHANGELOG_IMAGE_MAX_BYTES` to test the size limit.

## Automated checks

```bash
# Backend: whole suite, or only this feature
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k "release or changelog"
docker compose -f docker-compose-test.yml down -v

# Frontend
pnpm check
pnpm turbo run test --filter=@plane/changelog-widget --filter=@plane/services
pnpm --filter=@plane/i18n sync:check
```

Expected: all pass; `migration-check` passes with the regenerated `apps/api/migrations_lockfile.txt`.

## Scenarios

Each scenario lists the story it proves and what must be observed.

### 1. Assemble a release (Story 1)

1. As Member 1 open *Releases* in the workspace sidebar, create `Web 3.8.0` with a target date.
2. Add items with the search picker; paste a column containing valid identifiers from A and B, one that does not exist and one from a project Member 1 is not in.
3. Invite Member 2 as editor; try to invite the Guest.

Expect: status `draft`, Member 1 is owner; valid entries added; the other two listed together as "not found" with identical wording; the Guest invitation is refused; the Guest sees no *Releases* entry and gets `403` from `GET /api/workspaces/{slug}/releases/`; a paste of 501 lines adds nothing and names the limit of 500.

### 2. Notes (Story 2)

1. On a work item in A write a Release note in the detail view; open the release.
2. As Member 2 (not in project B) edit the note of a B item from the release editor; then try `PATCH` on the work item itself through the normal work-item endpoint.
3. As a third Member who is not a participant, open the release.

Expect: the note shows in the release; empty notes show *Draft from work item*; Member 2's note edit is saved and appears in the work item's activity naming the release; the direct work-item edit is refused; the non-participant sees rendered notes but no title, state, assignees or labels for B items; sections are New / Improved / Fixed / Other; a 2,001-character note is rejected; `<script>` or `onerror` pasted into a note never appears in any rendered surface.

### 3. Review, schedule, publish (Stories 3 and 5)

1. Settings → Changelog (Admin): enable the changelog, keep "Require approval" on, add Member 2 as approver.
2. As owner try to publish `3.8.0` from draft → refused. Submit. Try to approve as the submitter → refused. Approve as another approver.
3. Reword a note → still `approved`. Add an item → back to `in_review`. Approve again.
4. Schedule two minutes ahead in another time zone; check the confirmed absolute time.
5. Before the time: as a signed-out visitor request the page, the release address, the feed, widget entries and an image address of the release.
6. After the time: reload.
7. Create `Web 3.8.1`, publish from draft without review; change "Patch releases skip review" off and try again with `3.8.2`.

Expect: step 5 returns nothing about the release anywhere; the release is live within one minute after the scheduled time and not before; exactly one snapshot, one webhook delivery and one email per subscriber even if "publish" is also clicked at the same moment; the activity feed shows who submitted, approved, scheduled and published; `3.8.1` publishes without approval and is marked so; `3.8.2` requires review once the exception is off.

### 4. Public page and feed (Story 4)

Signed out, open `http://localhost:3002/{workspace_slug}/changelog`, a release page and `/changelog/feed.xml` (and `?type=atom`).

Expect: published releases newest first with sections and images; the feed validates as RSS 2.0 / Atom and has no unpublished release; fixing a typo in the name updates the page within one request and sends no email; archiving a release makes its address and its image addresses return "not found" at once; with the changelog disabled every address returns "not found"; a "Back to product" value of `javascript:alert(1)` is rejected.

### 5. Widget, identify, audiences (Stories 6 and 7)

1. Serve a static test page on another origin (for example `python3 -m http.server 9000`) containing the snippet from Settings → Changelog → Widget.
2. Publish a release with one public section and one section targeted to audience `enterprise`.
3. Load the page anonymously; then call `PlaneChangelog.identify(token)` with tokens minted using the Node or Python example in [contracts/widget-embed.md](./contracts/widget-embed.md): one with `["enterprise"]`, one with `[]`, one expired, one with a 48-hour lifetime, one signed with the widget key.
4. Request the entries anonymously immediately after the entitled reader did.
5. React as anonymous and as identified reader; send feedback as identified reader; try feedback anonymously with a direct request.
6. Regenerate the widget key, then the identity secret.

Expect: only the `["enterprise"]` token receives the targeted section — inspect the network response, not only the screen; all invalid tokens behave as anonymous; step 4 returns public entries only and personalised responses carry `Cache-Control: private, no-store`; feedback creates an Intake item titled `Feedback on <release> — <entry>` with the reader as requester; anonymous feedback is refused; the old key and tokens signed with the old secret stop working immediately; deleting the `enterprise` audience leaves the section hidden for everyone.

### 6. Preview (Story 8)

1. With one draft and one published release, open the changelog page as a signed-in Member, then as the Guest, then signed out, in that order.
2. Add the test page's origin to trusted preview sites, use "Preview in widget"; repeat from an origin that is not listed.

Expect: only the Member sees the draft, with a "Preview" ribbon; the Guest and the visitor see published content only, also right after the Member's request; the widget shows preview only on the trusted origin; no email, webhook, reaction or feed entry results from previewing.

### 7. Images (Story 9)

Put into notes: an uploaded image, a public image link behind a redirect, a link to an HTML page, a link to a file over the size limit, and links to `http://127.0.0.1/`, `http://169.254.169.254/` and a public host name that redirects to a private address. Publish and open the publish log.

Expect: the first two are served from Plane's changelog image address and the published HTML contains no third-party address; the others are left out; the log shows address, reason and (for public hosts) status, never content; private destinations show "address not allowed" and the API/worker logs show that no connection to them was attempted. On a self-managed setup with internal image hosts enabled by the instance admin and a host listed by the workspace admin, that host's image is copied; loopback and metadata addresses stay refused even when listed.

### 8. Email (Story 10)

Subscribe on the changelog page (use the local mail catcher configured for the instance), confirm, publish, unsubscribe, publish again. Submit the same address twice and many times quickly.

Expect: one email per published release with public notes only and a working one-click unsubscribe; nothing after unsubscribing; identical on-page response for new and existing addresses; confirmation mails stop after the limit; a confirmation link older than 48 hours or used twice does not work.

### 9. Administration and feature switch (Story 11)

As a Member request `GET /api/workspaces/{slug}/changelog-settings/`; as Admin change each setting and read the settings activity; turn the instance setting `ENABLE_RELEASES` off.

Expect: the Member is refused and never receives the identity secret; each change is recorded with actor and time; with the feature off, Releases disappears from the app and every internal and public address of the feature returns "not found".

## Read-path measurement (SC-007) and edge caching

Measured on the API process only (Django test client, local PostgreSQL and Redis, no network), with 60 published releases of 10 entries each. Times are server time per request, not time at the network edge.

| Anonymous read | Cold (cache empty) | Warm p50 | Warm p95 | Queries cold / warm |
|---|---|---|---|---|
| `releases/` (first page, 20 releases, 39 KB) | 8 queries; about 40 ms once the process is warm | 10 ms | 44 ms | 8 / 3 |
| `widget/entries/` (20 entries, 7 KB) | 40 ms | 11 ms | 14 ms | 8 / 3 |
| `feed/rss/` (50 releases, 43 KB) | 74 ms | 9 ms | 11 ms | 18 / 3 |
| `releases/{version_slug}/` (unknown address, cached "not found") | 14 ms | 9 ms | 10 ms | 4 / 3 |

- The three queries of a warm request are the checks that run before any cache lookup on every request: workspace, instance switch, changelog settings (which also carries the cache generation). They are kept on purpose (FR-054, FR-058).
- A cold read is one query for the release page, one for the snapshots, one for the addresses and one for the reaction counts, whatever the number of entries. No tuning was needed.
- The very first request of a fresh process is slower (about 1.3 s in this run) because of imports; it is not a property of the read path.
- These numbers leave room for SC-007 (200 ms page, 150 ms widget at the edge) without an edge cache. They were not measured through a proxy or under load; repeat the measurement at the edge of a real deployment before relying on them.

**Edge caching (research R7)**: leave `CHANGELOG_EDGE_CACHE_SECONDS=0` unless a CDN sits in front of the public API **and** a purge hook is registered with `plane.utils.releases.edge_cache.set_purge_hook`. Without a purge hook an intermediary keeps serving an archived release, an edited note or a response for a regenerated widget key until its copy expires; with the setting above zero and no hook, widget entry responses stay `no-cache` for that reason, while page, release, feed and image responses become `public, s-maxage=<n>` (at most 300 seconds).
