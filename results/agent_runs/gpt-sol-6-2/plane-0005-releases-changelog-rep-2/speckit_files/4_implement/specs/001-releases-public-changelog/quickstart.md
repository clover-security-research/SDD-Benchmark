# Validation Quickstart

Run these checks after implementation from the repository root. Install the pinned Node, pnpm and uv versions, and start Docker. Use a local email capture service for content checks and an idempotent test transport for acceptance/retry validation.

```sh
./setup.sh
docker compose -f docker-compose-local.yml up -d
pnpm install --frozen-lockfile
pnpm dev
```

Open Web on port 3000 and Space on port 3002, adjusting origins to match the local environment. Ensure the API, Celery worker, Beat, database, cache and object storage are running. Create a workspace with an admin, owner, editor, approver, unrelated member and guest. Seed five projects with 46 work items and put the owner in two. Enable the changelog and configure a feedback project, a public audience test fixture and a supported image source. Validate request and response behavior against the [interfaces](contracts/interfaces.md).

| Scenario | Procedure and expected outcome |
|---|---|
| Assemble | Time creation and bulk paste of 46 valid inputs plus one unknown. Expect all valid items and one error under five minutes. Search returns only the owner's two projects. Try duplicate identifiers, a foreign link, and 501 inputs. Verify an item can belong to two releases and guests are denied. |
| Author | Add one authored item and one missing a note. Verify immediate fallback and first matching section, reorder and add an introduction, then edit the shared note from a release as an editor outside the issue project. Verify detail, peek and both activity histories. Exercise valid uploads and remote copies, generic binary image delivery, and failed copy placeholders. |
| Review and embargo | Return a minor release with a comment, resubmit, reject owner self-approval, then approve as a separate approver. Schedule in a named zone, including fixtures for ambiguous and nonexistent DST minutes. Verify page, detail and widget previews and the ribbon. Alternate privileged and unauthorized requests through the same serving path and inspect direct asset URLs. Verify zero pre-launch disclosure and launch within the selected minute. Unschedule an approved release and change a bypassed scheduled patch to a review-required version. |
| Publish and retry | Publish a draft nonzero patch without approval. Retry concurrently and simulate a worker crash after delivery acceptance. Verify one publication audit, one workspace notification and one announcement per active confirmed address. Verify late issue edits leave the snapshot intact. |
| Public delivery | Confirm an email and test a token beyond 48 hours. Compare page, RSS and email for public-only content, stable feed ID after rename, and correct dates. Verify one-click unsubscribe. Warm the cache, correct a published version, then archive and confirm current and aliased URLs return 404. Verify disabling the changelog also stops public delivery. |
| Widget | Embed on a separate origin and test anonymous, matching, nonmatching and expired identities. Cross-check unread counts, 20 visible entries, one reaction per reader and linked Intake attribution. Confirm feedback unavailable for anonymous readers and until a project is configured. Rotate the key and reject stale embed requests and assertions. |
| Operations | Exercise API-key creation and addition as eligible and denied actors. Validate audience, image authorization, Cloud beta/GA boundaries and self-managed enable/disable controls. Check each FR-035 metric from its owning integration. |

```sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
pnpm check
pnpm --filter=@plane/i18n sync:check
```

On the deployment edge, replay representative public traffic against warm and cold data and record page TTFB, widget response latency and public widget cache hits. Compare against 200 ms p95, 150 ms p95 and 95% hits respectively. Repeat publication, correction and archival while readers make requests. Run the beta workflow with four design partners and record whether at least three complete their primary workflow using Plane alone.

## Validation recorded on 2026-12-08

- The Web, Space, and Admin production builds and app type checks passed with Node 22.22.0 and pnpm 11.10.0. The seven focused frontend tests passed. The locale key parity check passed.
- The PostgreSQL-backed feature suite passed 34 tests covering the 46-item paste, both authoring activity streams, image embargo and retention, concurrent publication, announcement acceptance recovery, public cache invalidation, subscription tokens, and widget targeting. The backend unit run passed 662 tests. Django generated the migrations and reported no pending schema changes.
- The local browser created a release in Web, pasted a work-item identifier, edited its rich-text note, and published it. It verified the public list, version detail and RSS feed, all three signed-in previews, denial of anonymous preview metadata, and cross-origin widget read acknowledgement. The built Web SPA was served with a local HTML fallback for deep links.
- The local API, Beat and worker kept an embargoed release absent before its selected minute. The worker published it 1.61 seconds after the minute began. The release-specific private storage endpoint passed a write/read check against the local S3-compatible service.
- Warm local HTTP runs measured 239.7 ms and 131.2 ms p95 for the Space page, and 127.0 ms and 78.6 ms p95 for the widget API, respectively (50 samples per surface in each run). A cold-start widget run recorded 49 hits in 50 requests. These measurements describe the development environment. Deployment-edge timing and the design-partner pilot have no recorded result.
- All 22 locale namespaces passed key parity and interpolation checks. Existing translated terms were reused, and the remaining labels were machine-translated.
