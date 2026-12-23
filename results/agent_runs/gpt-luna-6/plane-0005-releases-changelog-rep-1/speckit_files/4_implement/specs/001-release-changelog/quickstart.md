# Quickstart: Validate Releases & Public Changelog

This guide is the implementation validation path. It does not create implementation code. See [the data model](data-model.md) for persistence and [the API contract](contracts/api-contract.md) for request/response boundaries.

## Prerequisites

- A local Plane checkout with the repository's documented Node/pnpm and Python/uv versions.
- Docker and Docker Compose for the local API, PostgreSQL, Redis, Celery worker, and beat stack.
- Local environment configured with `./setup.sh` once and `apps/api/.env` generated from `.env.example`.
- A test workspace with an Admin and at least two Members, two projects, issues in both projects, an external reader identity, and a configured email sink/webhook endpoint.

## Start the local environment

From the repository root:

```bash
./setup.sh
pnpm dev
```

The repository's `pnpm dev` command starts web/admin/space and expects the local API stack from `docker-compose-local.yml` on port 8000. If the stack is not started by the local developer environment, follow the repository's local Docker Compose instructions before browser validation.

## End-to-end scenarios

### 1. Assemble a release across projects

1. Sign in as a workspace Member and create a release with a free-text version.
2. Add work items from two projects using search, including one project the editor cannot open.
3. Paste up to 500 entries containing valid identifiers, valid Plane links, a duplicate, a malformed link, an unknown item, and a reference from another workspace.
4. Confirm every valid in-workspace issue is added once; failed entries are individually reported and do not roll back valid additions.
5. Confirm another release can reference the same issue and that Guests receive a denial from list and detail APIs.

### 2. Edit notes, sections, and images

1. Add a Release note on an issue as a project editor and confirm it appears in the release with issue identifier, title, state, assignees, labels, and note.
2. Add an issue with no note and confirm the UI marks the title/first-description-paragraph draft clearly.
3. As a release editor who lacks project membership, change the issue's Release note from the release editor and confirm the source issue note and issue activity are updated.
4. Move items between mapped sections, add section introduction text and an image upload, then add an allowed external image and an inaccessible image URL.
5. Confirm copied images resolve to Plane-hosted public assets and copy failure retains the source URL with status and bounded detail.

### 3. Review, schedule, and publish

1. Keep default approval enabled. Submit a major/minor release; approve as a configured approver and confirm the owner cannot approve their own release.
2. Schedule an approved release in a non-UTC IANA timezone. Check the public changelog, release URL, feed, and widget immediately before the stored UTC instant; no release information should be present.
3. At/after the instant, confirm publication, activity, subscriber delivery record, and one `release.published` webhook event. Retry the worker task and confirm there is no duplicate publication, email, or webhook event.
4. Un-schedule an approved release and confirm it returns to approved. Separately schedule and un-schedule a non-zero patch release and confirm it returns to draft.
5. Edit notes after approval/scheduling and verify approval remains intact and activity identifies the actor and time.

### 4. Validate public and preview surfaces

1. Enable the changelog and publish releases with untargeted, release-targeted, section-targeted, and item-targeted content.
2. As an anonymous reader, verify the changelog and canonical version-based release URL show only untargeted content, newest first; verify RSS includes full untargeted notes for no more than 50 releases.
3. As a permitted signed-in Member, open an unpublished release in the public page/widget preview and confirm a visible Preview indicator. Repeat anonymously and as a Member without access; unpublished content must not be returned.
4. Correct a published release's version/name and confirm its canonical URL remains usable and its displayed content updates. Archive it and confirm public page, feed, widget, and release URL no longer expose it.

### 5. Validate subscribers and widget audiences

1. Subscribe a test address and verify it receives a confirmation link; confirm it once within 48 hours, then test expired/unconfirmed and unsubscribed addresses.
2. Configure a widget and embed its iframe using the public `widget_id`. Generate an RS256 identity token server-side using the private key and claims described in the API contract.
3. Verify matching readers see only eligible entries and get an individual unread count; readers without matching audiences receive no targeted entries. Verify the private key is absent from generated HTML and browser configuration.
4. Regenerate the widget credential. Confirm the former ID and key are immediately rejected and the new pair works.
5. Add an anonymous and identified reaction to one entry and confirm one reaction per reader. Confirm anonymous feedback is rejected and identified feedback creates one issue in the configured project with reader contact and release link.

## Focused repository validation commands

Run these after implementation changes, from the repository root:

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/api plane/tests/unit/bg_tasks/test_release_publication.py -m 'unit or contract'
pnpm turbo run check:types --filter=web --filter=space
pnpm turbo run build --filter=web --filter=space
pnpm --filter=@plane/i18n sync:check
```

Focused implementation coverage lives in `apps/api/plane/tests/api/` and exercises workspace access, release version rules, issue-note text limits, workflow eligibility, audience filtering, subscription token hashing, RS256 identity validation, settings validation, and response-filter/cache-isolation budgets. Run it with:

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/api -m unit
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/api -m contract
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit/bg_tasks/test_release_publication.py -m unit
```

The API implementations are under `apps/api/plane/api/views/` for authenticated workspace and token APIs and `apps/api/plane/space/views/` for public reads. Background work is under `apps/api/plane/bgtasks/`; the authenticated UI lives in `apps/web/`, and the public changelog and iframe widget live in `apps/space/`. The repository's backend test walkthrough is [apps/api/tests/RUNNING_TESTS.md](../../apps/api/tests/RUNNING_TESTS.md).

## Performance validation

Measure public changelog and identified/anonymous widget API response time with representative workspace and release counts, while verifying the returned content for audience exclusion. Record p95 separately for the changelog initial response and widget entries; acceptance targets are `<200 ms` and `<150 ms`, respectively. Include both cold-cache and expected warm-cache runs, and ensure a reader-specific response cannot be served from another reader's cache key.
