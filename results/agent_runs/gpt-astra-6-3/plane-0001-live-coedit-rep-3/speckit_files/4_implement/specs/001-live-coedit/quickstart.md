# Live Co-edit validation

Run after implementation from the repository root with Docker Compose, Node >=22.22, pnpm 11.10.0 and two independent browser profiles plus a mobile browser. Use a disposable checkout for first setup.

```sh
./setup.sh
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Use web on 3000, Space on 3002, Live on 3100 and API on 8000. First verify legacy editing and reopening with FEATURE_COEDIT disabled. Set FEATURE_COEDIT=true in API and Live environment files, enable all implemented stages and restart services, recreating API and workers. Run a second Live process on a separate port against the same Redis and API. Route one browser to each instance through the development proxy.

Provision two writers, one reader, a published guest, a restricted issue, nested pages and an enterprise workspace. Configure test Grants, Portal and Vault adapters with explicit allow and deny fixtures. Check unavailable adapters deny by default. Use [contract events](contracts/coedit.md) and [record invariants](data-model.md) for assertions.

## Automated checks

```sh
pnpm --filter live test
pnpm --filter @plane/editor test
pnpm check
pnpm --filter=@plane/i18n sync:check
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
```

## End-to-end trials

1. Insert distinct words simultaneously in one paragraph across instances. Compare both writers and reader. Attempt reader edits, malformed and oversized input. Expect no shared mutation or bystander disconnect. Interrupt Redis, kill Live after receipt before checkpoint and reopen. Verify both words exactly once. Change Grants and reconnect to confirm new rights.
2. Select text before a late join. Check cursor, section, profile masking and anonymous published presence. Close all tabs of one participant. Verify removal from active and expiry from recent after five minutes.
3. Save on desktop and mobile, disconnect, edit, restart offline and inspect pending work. Simulate seven days, edit online, interrupt replay after commit and retry twice. Expect one copy of each edit. Repeat with account switch, revoked write and deleted page. Verify retained isolated work and stopped retries.
4. Embed an issue through a page. Change it and compare open and late views. Test a cycle, six hops, deleted and private sources alongside readable siblings. Compare network responses, history, published output and downloads for hidden metadata.
5. Edit continuously for five minutes then edit and idle one minute. Race checkpoint workers and verify one version per revision. Compare versions and restore while another writer adds a note. Confirm pre-restore history, actor, time and agreement including an offline returning writer. Repeat alone for exact restoration and as reader for denial.
6. Export default, branded, Portal and Vault PDFs. Compare text, reading order, diagrams, styles, tables, fields, restricted references and missing images against each audience's view. Inspect every page for clipping. Try unsupported and over-budget templates and retry with default.
7. Save a mobile cursor, commit three changes and refresh twice without a socket. Expect three then zero. Interrupt application and verify cursor unchanged. Test future, unknown and foreign cursors, reload preserving pending edits and deny refresh after read revocation.

## Release gates

Record numerator, denominator and latency distributions across repeated trials including reconnects. Require SC-001 failures below 0.1% of multi-writer sessions and SC-002 automatic success above 99.5% of eligible offline sessions. Measure SC-003 end-to-end access p99 below 10 ms and SC-004 at least 95% of edits and movements visible within one second. Require every reference PDF to pass review, at least nine of ten unaided writers to restore the target with eventual agreement, and zero unauthorized disclosures across the audience matrix (SC-005–007).

## Local implementation trial record

**Promotion blocked.** Keep `FEATURE_COEDIT=false`. Enable it on API, workers and Live together in an isolated environment. Set `COEDIT_STAGE=mobile` for all seven stages, use the same private `LIVE_SERVER_SECRET_KEY`, configure the browser origins and point `COEDIT_LIVE_URL` at the Live base including `/live`. The local trial used Django on 8011, Live on 3100 and 3101, and a second pair on 3120 and 3121 with a disposable Redis-compatible instance. Reference resolution runs alongside Django authorization so render, history and delivery share the same audience checks. Deployment-specific Grants, layout and Vault integrations require configured adapters.

| Gate | Local evidence | Decision |
| --- | --- | --- |
| SC-001 | Two writers and a reader agreed in 3/3 controlled sessions including restart and a session with Live's Redis stopped. The reader mutation was rejected each time. The first harness retained its synthetic edit locally until discarded. The repeat trials isolated that edit from the shared document. | No shared divergence observed. Too few trials to establish the target. |
| SC-002 | 2/2 Chromium viewport trials (390 × 844 and 1366 × 900) reopened offline, unlocked with a virtual platform authenticator, edited, restarted again and synced automatically. A separate protocol trial aged the base record seven days, added two online edits, disconnected after commit and repeated the operation twice. One copy survived. HTTP refresh returned three changes then zero. | Separate browser trials hid the page after an account switch, restored the pending edit after unlock, and retained one pending edit in each of two denial cases (locked and deleted). Controlled harness only. No physical device or week-long browser retention result. |
| SC-003 | Five Live access requests in the outage and movement trials took 70.0, 73.9, 89.0, 97.5 and 148.1 ms rounded. Nearest-rank p50 was 89.0 ms and p99 was 148.1 ms. | Failed the 10 ms limit. |
| SC-004 | A late join saw the selection and section without private profile fields. Disconnect moved the sender to recent. Across two processes, 10/10 movements and 8/10 edits arrived within one second. Combined nearest-rank p50, p95 and maximum were 744, 1020 and 1397 ms. These timings measure client send to peer frame arrival with polling fallback. | Failed at 18/20 (90%). Five-minute expiry has automated coverage only. |
| SC-005 | Inspected 2/2 pages of the branded fixture. Cover preceded body and header, footer and body fit. Automated rendering also exercised a flowchart, 45-row table and omitted image. | Incomplete visual set. Portal, Vault, remaining diagrams and authorized media need audience comparisons. |
| SC-006 | One scripted restore and retry returned the same receipt. Checkpoint and history tests checked deduplication, pre/post versions, attribution and reader denial. | 0 of 10 human writers available. No unaided success rate can be reported. A second scripted restore preserved a concurrent note and an offline edit while removing the superseded text. Both rejoined copies agreed. |
| SC-007 | See matrix below. | Incomplete cross-product. No release clearance. |

| Audience | Exercised | Still required |
| --- | --- | --- |
| Anonymous / Portal | Private source unavailable, explicit publication download switch, revoked publication denied | Complete guest presence and rendered PDF review |
| Reader | Live convergence and rejected mutation, denied history and restore, scoped download expiry | Full refresh inspection after read revocation |
| Writer | Two-instance edits, durable retries, cursor scope, revoked source, cycle and depth fallback, restore and rollback | Complete nested history and PDF comparison |
| Vault | Untrusted archive request rejected | Entitled archive delivery with a real recipient adapter |

The rollback test disables the feature on a seeded page, verifies empty capabilities and unavailable stream, applies a legacy title update, re-enables and checks a new generation and a single reconciliation revision. In a real-time run, 16 edits spaced 20 seconds apart took the page from revision 24 to 40. Two simultaneous worker calls saved exactly one version at revision 40. Another edit followed by 61 seconds idle and two worker calls saved exactly one version at revision 41. Editor tests rejected interrupted and discontinuous refresh batches without advancing the cursor. Physical mobile interruption and the remaining audience and usability trials are outstanding.

### Automated checks

- All 56 repository check tasks passed. Live, web and Space production builds succeeded. All locale keys matched English.
- Docker API suite at build time passed 1,718 tests. The final focused API run passed 16 tests including the added rollback case. These counts overlap.
- Live passed 87 tests with three skipped. Editor passed 28 tests and web offline state passed two.
- Release validation remains incomplete until the missing comparisons and human trials are performed and failed gates pass on repeat measurement.
