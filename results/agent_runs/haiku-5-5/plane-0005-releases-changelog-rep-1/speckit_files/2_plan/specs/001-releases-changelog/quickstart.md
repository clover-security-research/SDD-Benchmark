# Quickstart: Releases & Public Changelog

**Feature**: `001-releases-changelog` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This guide runs the feature locally and walks through the end-to-end scenarios that prove it works. It does not repeat implementation detail: see [data-model.md](./data-model.md) for fields and rules, and the files under [contracts/](./contracts/) for endpoints and payloads.

---

## 1. Prerequisites

- Docker and Docker Compose; `pnpm` (version from `package.json`); `uv` at the exact version in `apps/api/pyproject.toml` (`required-version`).
- Repo root: `./setup.sh` (once) generates `apps/api/.env` from `.env.example`.

## 2. Configure the feature

| Variable | Default | Purpose |
|---|---|---|
| `RELEASES_ENABLED` | `1` | `releases` feature flag (FR-050). `0` turns every release, changelog and widget route off. |
| `RELEASES_SCHEDULER_INTERVAL_SECONDS` | `60` | scheduled publish interval (FR-056). |
| `RELEASES_IMAGE_MAX_BYTES` | `10485760` | per-image limit, 10 MB (FR-052). |

Set these in `apps/api/.env` (API and workers) and in the frontend environment only if the instance flag is read there. Restart the API and the Celery worker and beat after changes.

## 3. Start the stack

```bash
pnpm install
cd apps/api && uv sync && cd -
docker compose -f docker-compose-local.yml up -d        # API on :8000, Postgres, Redis
pnpm dev                                                # web :3000, admin :3001, space :3002, live :3100
```

Apply migrations inside the API container (the usual Plane dev command):

```bash
docker compose -f docker-compose-local.yml exec api python manage.py migrate
```

Check that the scheduler is running: the beat log shows `publish_due_releases` every interval.

## 4. Set up the workspace

1. Sign in as a workspace **Admin**. Open **Settings → Changelog**.
2. Turn the changelog on and set a title, an accent colour and an optional back link (FR-030).
3. Keep **Require approval before publishing** on (the default, FR-018), and add one Member as an approver.
4. Leave the section map at the default: `feature → New`, `improvement → Improved`, `bug → Fixed`, others → `Other` (FR-015).
5. Under **Audiences**, add `enterprise` and `beta` (FR-046).
6. Under **Widget**, copy the snippet. Note the widget key (`pcw_` + 32 hex) and the identity secret, which is shown once (D8).

Expected: a Member who is not an admin sees these settings as read-only and cannot regenerate the key (US8 AC2).

## 5. Scenario walkthrough

Run the scenarios in order. Each one maps to a user story in the spec.

### A. Assemble a release across projects (US1)

1. As a Member who belongs to project **WEB** but not **MOB**, create a release **Web 3.8.0** with a target date. Expect status `draft`, owner = you (US1 AC1).
2. Search for items. Expect results only from WEB (US1 AC2, FR-005).
3. Paste a list of identifiers: some from WEB, some from MOB you cannot view, and two that do not exist. Expect the valid items added, the two unknown ones listed for correction, and the MOB items that you cannot view reported as unresolved without revealing them (FR-006, edge case).
4. Paste 501 identifiers. Expect nothing added and a message stating the 500 limit (US1 AC4).
5. Invite a colleague as editor. Expect them to edit items and notes; a non-invited Member cannot (US1 AC5).

### B. Draft notes and edit across projects (US2)

1. Open the release. An item with no Release note shows the draft labelled **Draft from work item**, built from the title and the first paragraph (FR-013, US2 AC1).
2. Save the draft as a note. Expect it stored on the work item and visible in its activity (FR-014, US2 AC2).
3. Enter a note of 2,001 characters. Expect a refusal with the limit stated (US2 AC4).
4. Put items with labels `feature`, `improvement`, `bug` and no label. Expect *New*, *Improved*, *Fixed* and *Other* (US2 AC5).

### C. Review, approve and schedule (US3)

1. Submit the minor release **3.8.0** for review. Expect `in_review` (US3 AC1).
2. As the owner, try to approve it. Expect refusal (US3 AC4, FR-019).
3. As the approver, send it back with a comment. Expect `draft`, the comment in activity, and the owner able to see it (US3 AC3).
4. Resubmit, then approve as the approver. Expect `approved` with approver and time recorded (US3 AC2).
5. Schedule it for two minutes ahead in a named time zone. Expect `scheduled` and the time shown (US3 AC8).
6. While it is scheduled, edit an item note. Expect status to stay `scheduled` and the edit in activity (US3 AC5, SC-005).
7. Wait for the publish time. Expect the release visible within 60 seconds of that time and not before (US3 AC9, SC-003).
8. Check the activity feed for the publish with actor and time (US3 AC12). Check that a second scheduler run does not publish again or send a second email (US3 AC13, SC-004).
9. Patch check: create **Web 3.8.1** in `draft` and publish it with approval required. Expect publish without review (US3 AC6, FR-020). Create **Web 3.9.0** and try to publish from `draft`. Expect refusal (US3 AC7).

### D. Public changelog page and feed (US4)

1. Open `http://localhost:3002/{workspace_slug}/changelog` in a private window. Expect only published releases, newest first, with branding (US4 AC1).
2. Open the release page `/{workspace_slug}/changelog/3-8-0`. Expect its sections and notes (US4 AC2).
3. Fetch `/{workspace_slug}/changelog/feed.xml`. Expect valid RSS, the last 50 releases, full HTML notes, and the scheduled release listed with its publish time as the date (US4 AC4).
4. Keep one release in `draft`. Sign in as a Member and view the changelog: the draft appears with a **Preview** ribbon. Sign in as a non-member, or view anonymously: it is absent and its page returns not found (US4 AC5, AC6).
5. Archive the published release. Expect its page to return not found and the release to vanish from the page and feed (US4 AC8, FR-010).
6. Turn the changelog off. Expect not found for the page and the feed (US4 AC3).

Check caching: anonymous responses carry `s-maxage=300`; preview responses carry `private, no-store` (D9).

### E. Email updates (US5)

1. On the changelog page, subscribe with an address. Expect a confirmation email and no subscription until confirmed (US5 AC1).
2. Open the confirmation link within 48 hours. Expect the address confirmed (US5 AC2). Open an old link (or one with its expiry moved back in a test database). Expect a new confirmation offered (US5 AC3).
3. Publish a release with one restricted section and one public section. Expect one email containing only the public section, with a working one-click unsubscribe link (US5 AC4, AC5, FR-038).
4. Click unsubscribe, then click again. Expect success both times and no further email (US5 AC6, edge case).

### F. Widget (US6)

1. Embed the snippet in a test page with the workspace slug and widget key. Expect a **What's new** badge with an unread count and up to 20 entries (US6 AC2).
2. Load the widget anonymously: only untargeted entries (US6 AC6). Load it with an identity token that has `aud_keys: ["enterprise"]`: targeted entries appear (US6 AC5).
3. Present an expired token, a token signed with the wrong secret, and a token older than 24 hours. Each must be treated as anonymous (US6 AC7, FR-042).
4. Regenerate the widget key. The old key is refused immediately (US6 AC4, FR-040).
5. As an identified reader, react with an emoji twice and from two tabs. The count goes up by one per reader per entry (US6 AC8, FR-044).

### G. Feedback (US7)

1. Configure a feedback project in settings. As an identified reader, send feedback on an entry. Expect an intake item titled `Feedback on <release> — <entry>` in that project, with name, email and the release linked (US7 AC1).
2. Remove the feedback project. Expect the reader told it is unavailable and nothing created (US7 AC3).
3. As an anonymous reader, confirm the feedback action is not offered (US7 AC2).

### H. Images (US9)

Prepare three images in a release note: a public URL that redirects, an internal URL on a host listed under **Internal image hosts**, and an unreachable host.

1. Publish. Expect the first two to render on the public page from the product's own address, and the third to keep its original address (US9 AC1, AC4, FR-053).
2. Open the release's publish log. Expect the failed image's URL, status code and the first 200 bytes of the response (US9 AC6, FR-029).
3. Use an internal URL on a host **not** listed. Expect it not to be fetched and the log to record the failure (US9 AC5).
4. Publish a second time. Expect already-copied images not to be fetched again (US9 AC7).

## 6. Automated checks

Backend unit and contract tests run in the isolated test stack (the usual Plane command):

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract
docker compose -f docker-compose-test.yml down -v
```

Key cases the tests must cover (see the test plan in the tasks phase):
- version parsing and sort order (FR-003, D15);
- publish idempotency under concurrent scheduler runs (FR-026, SC-004);
- audience filtering is identical across page, feed, widget and email (SC-008);
- identity token rejection cases (FR-042);
- image copy SSRF cases: blocked private addresses, rebinding, redirect limit, size limit, timeout (FR-052);
- note conflict (409) and length limit (422) (FR-012, edge case).

Frontend and shared checks:

```bash
pnpm turbo run check:types --filter=web --filter=space
pnpm check:lint
pnpm fix:format   # then confirm: pnpm check
pnpm --filter=@plane/i18n sync:check
```

## 7. Expected outcome

All acceptance scenarios A–H pass. The automated checks pass. `apps/api/migrations_lockfile.txt` matches the migration graph (`migration-check.yml`). Every new `.py`, `.ts` and `.tsx` file carries the `COPYRIGHT.txt` header.

## 8. Known limits to verify on a real deployment

- **CDN freshness**: public responses are cached for up to five minutes. Whether the CDN in front of Space can be purged on publish is not yet confirmed (research D9). Until it is, a publish, archive or edit can take up to the cache window to appear. Measure this against the production CDN, not the dev server (spec Assumptions).
- **Widget identity secret**: sign identity tokens with the separate secret, not the widget key (research D8). This departs from the literal wording of FR-042 and needs the spec amended before release.
