# Validate Releases & Public Changelog

Run these scenarios after implementation. Use Node and pnpm versions from the root package manifest, Docker Compose v2 and the repository's local env files. Configure a test SMTP inbox and a workspace webhook receiver. For public-route and latency checks use a production-like proxy in front of Space and the API.

~~~bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
~~~

Use Web on port 3000, Admin on 3001, Space on 3002 and the API on 8000. Enable Releases in instance Features and enable the workspace changelog as a workspace Admin. Use distinct browser profiles for editor, customer and signed-out readers.

## Acceptance run

1. Create workspace Corvid, five projects, 46 issues, a release owner belonging to two projects, a Member editor, separate Member approver, Admin and Guest. Create an Intake-enabled feedback project and Enterprise audience. Set Oslo schedule zone, default approval and default section map. Confirm Guest cannot list releases.
2. Start a timer. Create Web 3.8.0. Search from the owner account, then paste 46 identifiers, duplicate links and a typo in one batch. Confirm search covers two projects, paste adds 46 distinct rows across five and reports the typo in under five minutes. Repeat via v1 acting-user credentials. A 501-input request changes no placements. Attach one item to another release and verify removal from one leaves the other intact.
3. Accept the editor invitation. Inspect a fallback with and without a description. Save an out-of-project note, confirm the engineer sees it in detail, peek and activity, then try an unrelated issue-field edit under the release grant and expect denial. Exercise the 2,000-character boundary. Move a row, reorder sections and add introductions. Include a valid copied image and a rejected source; editor sees the diagnostic and rendered HTML uses only managed images.
4. Submit, refuse owner self-approval, return with comment, resubmit and approve. Schedule 09:00 Oslo on a future test date. Check nonexistent/ambiguous local times separately. Preview page, detail, widget and media; immediately repeat anonymously through the same proxy and check bodies, status, counts and media bytes for zero disclosure. Unschedule and verify a stale timer cannot publish. Reschedule and edit at 08:55, preserving approval.
5. With a controllable test clock and real database, advance through 09:00 while ETA and recovery workers contend. Assert no early release, one edition/activity/event identity and eligible surfaces plus mail dispatch during the due minute. Confirm history identifies both scheduler and automatic delivery. Publish Draft 3.8.1 immediately; separately change a scheduled unapproved patch to 3.9.0 and confirm Draft. Test collision rejection, parsed/free-text ordering and every list filter.
6. Trust the Node or Python issuer in [delivery contracts](contracts/delivery.md). Target entries and sections at overlapping/disjoint audiences. Alternate Enterprise, other identified, expired-token and anonymous visits. Check public-only page/RSS/mail, latest 20 eligible widget entries, omission of empty releases, read-on-open across identified sessions, changeable reactions and exact counts. Submit feedback, retry and verify one pending Intake item with requester and release link. Anonymous feedback fails. Rotate the embed key while the cache is warm and repeat with the old key.
7. Subscribe three addresses; leave one pending and unsubscribe another after confirmation. Check expired confirmation at 48 hours. Publish public content and retry; exactly one delivery reservation and one test-inbox message for the confirmed address. One-click unsubscribe prevents the next delivery. A targeted-only release yields no public email. Edit the source issue after publication and confirm customer notes are frozen.
8. Correct name and version; follow an old link and verify the current announcement, stable RSS GUID/date and unchanged message count. Archive and request both old and new URLs, edition media, feed, page and widget through warm caches. Details and media return 404 and discovery excludes the release. With 51 eligible publications, check RSS has the latest 50 and full public HTML.
9. Replay a representative mix of repeated eligible audience sets and distinct readers against the delivery edge. Include key changes, publication and archive during the run. Capture p95 TTFB and widget entries latency plus cache hits divided by eligible content lookups. Compare with SC-005 in [the specification](spec.md); fail on any cross-reader disclosure even if timings pass. Check business and engagement metrics against known fixture counts. Disable instance availability and verify UI/API/worker gates; disable workspace public enablement independently and check public surfaces.

## Repository checks

~~~bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
pnpm check
pnpm --filter=@plane/i18n sync:check
~~~

Generate schema migrations from `apps/api` with `uv run python manage.py makemigrations db -n workspace_releases`; review the generated migration and migrations_lockfile.txt together. Test migration from a pre-feature database containing issues as well as a clean install.
