# Validation after implementation

Use a disposable checkout with Docker Compose, Node ≥22.22, Corepack, pnpm 11.10.0 and two independent browser profiles plus a mobile browser. From repository root run once:

```bash
./setup.sh
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Use web on port 3000, Space on 3002, Live on 3100 and API on 8000. Start disabled. For staged runs set proposed FEATURE_COEDIT=true and COEDIT_STAGE=1 through 7 in API and Live env files, restarting services and workers after changes. Use a second Live process with a distinct port and hostname sharing Redis and API for cross-instance tests. Use test adapters for Grants, Portal and Vault where external services are absent.

```bash
pnpm --filter live test
pnpm --filter @plane/editor test
pnpm check
pnpm --filter=@plane/i18n sync:check
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
```

Create a workspace, two writers, a reader, a published guest, a page and a private source issue. Compare results with [interfaces](contracts/coedit.md) and [state rules](data-model.md).

1. Verify legacy editing while disabled. Enable shared editing. Route writers to different instances, type and format the same paragraph and observe as reader. Replay one update and submit a malformed one. Restart immediately after confirmation. All copies must converge with both additions once. Downgrade one writer and verify continued reads only. Repeat with sign-out, expired access and unavailable Grants.
2. Select text, disconnect one participant and join as guest. Check anonymous labels, private email suppression and recent-only departure. Advance the test clock five minutes and verify removal. Unpublish and confirm delivery stops.
3. Cache on web and mobile, disconnect, edit, restart offline and advance seven days. Edit online elsewhere. Switch accounts and verify isolation. Reconnect twice with a lost receipt and reordered delivery. Verify attribution and exactly one copy. Repeat with revoked write, deletion, full storage and flag rollback. Check blocked, volatile and retained pending states.
4. Insert page and issue references. Change a nested source and compare open and fresh views. Exercise cyclic links, depths five and six, occurrences 100 and 101 and restricted sources. Inspect returned data, saved bodies and guest output for leaks.
5. Edit continuously for five minutes then edit and idle one minute. Race two save workers. Check unique dated versions. Restore while another writer inserts text, then replay an already confirmed pre-restore edit and a new offline edit. Check pre-image, attribution, preserved additions and reader denial.
6. Compare workspace, Portal and Vault PDFs against 20 permitted views with diagrams, styles, covers, computed fields and missing images. Require all 20 to match except pagination and branding. Revoke access mid-job and exceed each evaluator limit separately. Expect no downloadable file.
7. Interrupt mobile pagination after one persisted batch. Resume, repeat and poll at head. Verify strict ordering and empty final results. Try foreign, invalid, future and expired tokens. Refresh with pending work intact.

## Release evidence

Record zero unauthorized actions or disclosures across all scenarios. Time server-side join and reconnect decisions separately from transport (p99 <10 ms). In a stable ten-person session measure remote paint for edits and selections separately (p95 ≤1 s). Require at least nine of ten unaided pilot editors to restore and identify sync status. Over rolling 30-day beta windows divide divergent or manually resolved sessions by synchronized multi-writer sessions (<0.1%) and automatically drained queues by eligible reconnecting queues with stable connectivity and retained write access (>99.5%). Require zero duplicated confirmed edits.
