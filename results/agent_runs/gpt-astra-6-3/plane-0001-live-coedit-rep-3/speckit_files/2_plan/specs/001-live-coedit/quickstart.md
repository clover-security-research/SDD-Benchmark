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
