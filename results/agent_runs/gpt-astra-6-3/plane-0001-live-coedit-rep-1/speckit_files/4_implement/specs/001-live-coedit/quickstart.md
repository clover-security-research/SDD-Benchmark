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

## Implementation evidence — 2026-12-24

The default remains disabled. No rollout stage was promoted. Django uses Plane sessions, workspace membership, active project links and page visibility for workspace decisions. Publication uses an active page DeployBoard anchor. Vault grants use a short-lived Django-signed requester, workspace and page tuple. The deployment must provision the shared signing configuration and a trusted grant issuer. Configure identical Live service secrets and explicit browser origins. Public PDF media origins default to an empty set. Export objects and frozen inputs use private Redis cache keys with 15-minute expiry.

| Exercise | Observed evidence | Pending verification |
| --- | --- | --- |
| Disabled and rollback | Contract tests checked disabled legacy access, stage ceilings, handoff, compaction, 410 and receipt retention. | Browser rollback with queued edits and intervening legacy changes |
| Shared editing | Two signed-in writers on separate Live processes sharing PostgreSQL, Redis and Django inserted into the same paragraph. Both received two ordered updates, their own acknowledgements and identical content containing both edits. A fresh third process recovered the same body and returned a replay receipt without emitting another change. | Forced process loss during delivery and repeated failover |
| Presence | Relative positions, Redis leases and filtered rosters are implemented. | Browser selection paint, expiry and visibility permutations |
| Offline and mobile | Device test reapplied a batch without duplicating content or replacing pending edits. API tests covered cursor scope, pagination, empty reads and revocation. | Mobile restart, week-long disconnection, quota and account-switch trials |
| References | Traversal tests cover repeated occurrences, cycles and neutral output. | Live nested permission changes across all audiences |
| History | Tests preserve concurrent text and late insertions into removed blocks. | Timed worker races on large documents |
| PDF | Tests covered closed layout validation, computed fields, rendering a cover PDF, requester binding and invalid layouts. | Independent memory and timeout fault injection and representative document review |

| Gate | Measurement status |
| --- | --- |
| SC-001 | Pending. Rolling 30-day divergent or manually resolved sessions and synchronized multi-writer session denominator are unmeasured. |
| SC-002 | Pending. Rolling 30-day automatically drained queues and eligible reconnecting queue denominator are unmeasured. Retry tests showed no duplicate confirmed change. |
| SC-003 | Join p99 and reconnect p99 are both pending. No transport-inclusive timing is used as decision latency. |
| SC-004 | Pending. Zero of 20 representative PDFs reviewed. |
| SC-005 | Pending. Ten-person edit paint p95 and selection paint p95 have not been measured. |
| SC-006 | Pending. Zero of ten pilot participants tested. |
| SC-007 | Membership revocation, publication removal, session binding and internal route denial passed focused tests. Full disclosure and mutation matrix pending. |

The local toolchain used Node 22.20.0 and pnpm 11.10.0. Node emitted an engine warning. Repeat release validation on the supported Node version. Generated migrations end at db 0130. Django reported no missing migrations. The Docker unit run passed 636 tests. The focused API run covered 28 tests. Live passed 80 tests with three skipped, and the editor passed 24. All 22 locale trees passed the synchronization check.
