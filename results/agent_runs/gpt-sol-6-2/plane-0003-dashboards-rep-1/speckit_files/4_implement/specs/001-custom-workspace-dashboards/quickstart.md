# Dashboard validation quickstart

Run after implementation in an isolated checkout with Docker Compose, repo-pinned Node/pnpm and uv, and a local mail capture transport. Use a controlled JSON fixture and test-only workspace and destination policies. From the repo root, initialize the API environment with `./setup.sh`, install frontend dependencies with `pnpm install --frozen-lockfile`, start `docker compose -f docker-compose-local.yml up --build` and run `pnpm dev` in another terminal. Use web on port 3000, admin on 3001 and Space on 3002. Apply the generated migrations using the API's existing local workflow.

Run backend coverage with:

```sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k 'dashboard or workspace_analytics_project_scope'
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Follow the [interfaces](contracts/interfaces.md) and [data model](data-model.md) when setting up fixtures and inspecting responses.

1. **Build and share.** Enable Dashboards for a test workspace. Create projects A and B with distinct work items. Give the owner both projects, an editor and guest only A, and a viewer neither. Create a private board, add the editor and verify both editors see the owner's project choices. Populate 24 widgets, move and resize them, reload and verify a rejected 25th leaves the layout intact. Confirm an ungranted admin can manage access without reading data.
2. **Compare viewer scopes.** Warm the board as owner, then share it with the workspace and open it as editor, guest and no-project viewer. Check all chart types, counts, table data, PNGs, CSVs and drill-ins against the eligible rows. Apply a personal priority filter, confirm matching exports and unchanged defaults for other viewers. Remove project membership and repeat using the warm cache. Verify grant removal under specific sharing and workspace removal under workspace sharing. Duplicate as guest and verify independent edits and limited capabilities. Observe a fullscreen refresh after five minutes.
3. **Capture scheduled mail.** Set a Monday 08:00 Europe/Warsaw digest for a member and an external recipient. Advance the test clock through the occurrence and confirm matching snapshots, inline numbers, widget PNGs and table CSVs. Replay dispatch and confirm one handoff per subscribed recipient. Try manual single-recipient and multi-recipient sends, unsubscribe one address and repeat. Exercise short months and DST gap/overlap timestamps. Suspend the owner and verify sends stop until ownership is transferred.
4. **Publish and revoke.** Open public and embed views in a browser without a session. Compare owner-scoped totals and verify table counts and aggregate-only actions, including redacted labels. Cache the result, remove owner project access and check the next read. Rotate and test old credentials, then disable and test direct actions for the new credentials. Verify expired embeds, deletion and policy changes deny access.
5. **Read an external metric.** Test a controlled source with a known redaction marker and a numeric value, then save and confirm value, unit and cadence. Duplicate and check inherited approved access without a credential value in the response. Fail a refresh and compare editor details, generic viewer warning and stale reading. Verify configured destination policy on test, save and refresh, including redirects, credential origin, size/time limits, Cloud internal rejection and self-managed allowed sources. Turn off external metrics and confirm workers stop fetching.
6. **Validate release targets.** Seed representative dashboards and scopes, including 20,000 recently opened boards. Record dashboard p95 for 300 viewers on a 12-widget board, peak prepared reuse at simulated Monday 09:00, batch duration, embed p95 and digest handoff delay. Compare to SC-001–004. Run the membership and publication cases against prepared and fresh reads for SC-005. In moderated design-partner sessions measure unaided create, add chart and share completion against the 90% SC-006 target. Verify the activity events, digest logs and rollout controls alongside the help documentation.

## Implementation validation

Use the dashboard-specific frontend suites with `pnpm --filter web --filter space test`. The implementation uses Pillow for light-theme PNG rendering and the existing Space path and origin configuration for public and embed links.

Local verification uses isolated PostgreSQL and Redis containers, the Django development server, a Redis-backed Celery worker, and Django's file-based mail capture. Frontend and browser checks use the repository's pinned Node and pnpm and Chromium in a standalone Playwright container.

| Target | Local evidence | Release status |
| --- | --- | --- |
| SC-001 | A local Gunicorn run returned HTTP 200 for all 300 concurrent requests to a single warm 12-widget dashboard. API p95 was 10.842 seconds, including local queueing. | The 800 ms target was not met. Monday peak reuse across representative scopes was not measured. |
| SC-002 | The ten-minute preparation entry was registered in Celery Beat. Unit coverage verified scope and projection keys, miss coalescing, and the ten-minute cache TTL. | A representative 20,000-dashboard refresh was not measured. |
| SC-003 | Chromium loaded a cross-origin iframe, then showed the unavailable state after public-link rotation. Local HTML and API responses verified the dedicated framing behavior. | Steady-state wiki-traffic p95 was not measured. |
| SC-004 | A due digest reached local file-based mail capture 3.6 seconds after its scheduled time. Redis and Celery replay produced one handoff. Automated coverage exercised manual idempotency and ambiguous transport outcomes. | Evidence is from the local stack. |
| SC-005 | Backend contracts covered current membership with a warm cache, scoped overrides and drill-in, management-only access, public table counts, token rotation, and policy revocation. The controlled JSON endpoint was permitted under the explicitly approved self-managed CIDR and denied under the Cloud setting. | Covered local cases passed. |
| SC-006 | Chromium verified an authenticated user can add a widget and use presentation mode. | No design-partner participants were available for a moderated study. |

The dashboard and Analytics test selection passed 32 backend tests. The web and Space component suites passed seven tests. A fresh PostgreSQL database applied the migration chain and contained no dashboards before fixture creation. Web, Space, and admin builds, type checks, and lint checks passed. The migration and translation checks passed.

T052 remains open for the missed latency target, representative load measurements, and moderated design-partner evidence.
