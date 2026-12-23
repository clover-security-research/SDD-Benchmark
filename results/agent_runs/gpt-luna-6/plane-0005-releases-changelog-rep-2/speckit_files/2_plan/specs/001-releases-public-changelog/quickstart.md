# Quickstart: Releases and Public Changelog Validation

This is the implementation validation guide for the feature. It assumes the release API, `apps/web` management UI, `apps/space` public pages/widget, and background tasks described by the [API contract](./contracts/releases-api.md) are implemented.

## Prerequisites

- A local Plane checkout with `pnpm` and the repository's required `uv` version.
- A local API environment created with `./setup.sh` and `cd apps/api && uv sync`.
- The local Docker services from `docker-compose-local.yml`, including PostgreSQL, Redis, and API/Celery services.
- Two projects in one workspace, three active workspace Members/Admins, and one Guest. User A is release owner; User B is a release editor but is not a member of one of the projects. User C is a configured approver.
- Two distinct audience keys and two customer reader identities for widget targeting validation.
- Email delivery configured to a local capture inbox or a non-production test mail service.

## Start and prepare the application

```bash
./setup.sh
cd apps/api && uv sync
cd ../..
pnpm install
docker compose -f docker-compose-local.yml up -d
```

Apply API migrations and start the web clients using the repository's normal development setup:

```bash
cd apps/api && uv run python manage.py migrate
cd ../..
pnpm dev
```

The authenticated web app is available at `http://localhost:3000`; public app and API base URLs depend on the local compose configuration. Sign in as User A and enable the workspace changelog in workspace settings.

## Scenario 1: Cross-project assembly and notes

1. Create a draft release with name, version, and target date. Confirm User A is owner.
2. Invite User B and add issue identifiers from both projects, including a duplicate, malformed input, unknown identifier, and valid link. Confirm per-item added/existing/unresolved results and that at most one release item exists for each issue.
3. As User B, edit a release item from the project where they have no project membership. Confirm release operations succeed without granting any project access.
4. Confirm an issue with a saved Release note shows it. Confirm an issue without one shows a title/first-paragraph draft marked as a draft and leaves the Issue note blank until saved.
5. Save the note as User B and inspect the issue detail/peek and issue activity as a permitted project user. Confirm the shared note is updated and no more than 2,000 characters can be saved.
6. Try a Guest account and confirm release list, detail and edits are denied.

Expected: valid cross-project issues are added once; unresolved values remain identifiable; editing release note does not require project membership; guest cannot manage releases.

## Scenario 2: Review, schedule, embargo, and patch bypass

1. Leave approval required. Submit a major/minor release as User A; confirm it enters review.
2. Try approving as User A and confirm the owner is rejected. Approve as User C with a comment and confirm actor/comment/time in activity.
3. Schedule the approved release a few minutes in the future with a non-UTC time zone. Before the time, fetch the public changelog, release endpoint, RSS, Atom and widget anonymously; confirm the release is absent everywhere.
4. Wait for the due-release worker to run. Confirm the release appears by one minute after its configured instant and feed publication time reflects the scheduled instant.
5. Unschedule a reviewed release and confirm it returns to approved. Unschedule a patch bypass release and confirm it returns to draft.
6. Create a version that parses as a patch with non-zero patch value. Publish/schedule from draft without approval and confirm the major/minor flow still requires approval.
7. Edit an approved/scheduled release and confirm approval remains while activity records the change. Attempt to publish a past-due but unapproved release and confirm it stays private.

Expected: only eligible releases publish; anonymous endpoints enforce the embargo; scheduled publication meets the one-minute bound; transitions preserve the specified review state.

## Scenario 3: Snapshot, public pages, subscriptions, feeds, and archive

1. Publish a release containing a public section, audience-targeted section, public image, and linked issue. Confirm anonymous changelog/release pages contain public content and omit restricted content.
2. Confirm exactly one workspace `release.published` integration notification is emitted with release metadata and no audience-restricted content.
3. Change the source issue title/description after publication. Confirm the public release continues to render its release snapshot.
4. Subscribe an email address. Confirm the initial response does not reveal whether the address exists, no release update arrives before confirmation, and the confirmation link expires after 48 hours.
5. Confirm the address, publish a second release, and verify exactly one email for that release with public notes and one-click unsubscribe. Retry the delivery task and confirm no duplicate email.
6. Edit the published release name/version and confirm the public page changes without another subscriber message.
7. Archive the release. Confirm it disappears from changelog, RSS, Atom and widget, and its direct public page returns `404`. Previously sent email remains unchanged; its release link now resolves unavailable.
8. Turn off changelog settings and confirm anonymous public surfaces are inaccessible.

Expected: public content comes from a stable, audience-filtered snapshot; confirmed subscribers get at most one public-only email; archive and disable remove current public access.

## Scenario 4: Preview and widget audience behavior

1. As a workspace Member/Admin who can open a draft release, open its changelog and widget preview. Confirm a visible Preview indicator and private/no-store response behavior.
2. Try the same preview as a Guest and anonymously; confirm neither receives draft content.
3. Generate a widget credential and have a customer backend sign an identity token with reader A's subject and audience A. Confirm reader A sees public entries plus entries targeting audience A. Repeat for reader B in audience B and confirm the results differ as configured.
4. Mark an entry read as each identity and confirm unread counts are personal. React twice as one identified reader and confirm only one reaction is recorded. React anonymously and confirm an anonymous reaction is accepted.
5. Submit feedback with a valid identified token. Confirm the configured feedback project receives a linked issue with external requester metadata. Try anonymous feedback and confirm rejection.
6. Rotate the widget credential. Confirm a token signed with the old credential is rejected, and a fresh token works. Confirm an expired token and a token with an unknown audience are rejected.

Expected: preview is private; widget content matches validated audience claims; unread and reaction state is per reader; anonymous readers cannot submit feedback; rotation invalidates old credentials immediately.

## Scenario 5: Image copying and failure reporting

1. Add an uploaded image, an external image URL, and a URL from a workspace-configured internal image host. Wait until image-copy preparation reports an outcome for each image, then publish and inspect any failure warnings.
2. Confirm successful images render from Plane's reader-accessible storage, not from the original host.
3. Use a blocked internal address, a redirect to a blocked address, an invalid URL, and a host that returns an error. Confirm SSRF protections reject disallowed targets and publish results show source plus response diagnostics without losing editability. If an image copy is still pending, confirm publish/schedule returns `409` with preparation state; once the attempt fails, publication can proceed with that image omitted.

Expected: only configured/safe hosts are fetched using bounded reads; copied content is stable; failed copies are visible to editors and do not silently appear successful.

## Repository checks for implementation

Run the feature API tests added by implementation, then the existing quality checks for touched packages:

```bash
cd apps/api && uv run pytest plane/tests/unit plane/tests/contract
cd ../..
pnpm --filter=web check:types
pnpm --filter=space check:types
pnpm --filter=@plane/i18n sync:check
```

Run `pnpm check:lint` or targeted package lint checks when the changed code is ready. For migration work, generate and check migrations using `uv run python manage.py makemigrations db -n <name>` and commit the generated `apps/api/plane/db/migrations_lockfile.txt` with the migration. This guide does not claim these commands have been run.

