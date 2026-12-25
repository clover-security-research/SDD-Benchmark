# Validation after implementation

Use Docker Compose, Node and pnpm matching repository pins, local test accounts, an isolated mail sink, a recording webhook receiver, private object storage and a controlled clock. Use test-only customer signing keys and synthetic data. Run from repository root on a fresh checkout.

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Open Web on localhost:3000, Admin on :3001 and Space on :3002. Verify API :8000, migration completion, worker and beat logs. Configure local email and webhook sinks before publishing. Use a second terminal for checks. The web and space test scripts below are planned Vitest additions.

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k 'release or changelog'
pnpm --filter web test
pnpm --filter space test
pnpm --filter=@plane/i18n sync:check
pnpm check
docker compose -f docker-compose-test.yml down -v
```

## Rehearsals

1. Check Cloud before and at March 8 beta and April 19 GA 2027 UTC with enrolled and ordinary tenants. Check self-managed 1.15 default and off switch. Disable during scheduling, confirm routes and delivery stop, then reenable and verify retained data without surprise launches.
2. Create five projects, join Sam to two, seed 46 items across all five. Time sidebar creation through paste and reopen under five minutes. Expect two projects in search, 46 unique usable rows, separate duplicate and unknown/foreign results, 501 rejected without writes. Repeat with user API credential and Guest. Check numeric v3.10.0 before 3.9.0 and text last, all filters, transfer and independent backport removal.
3. Share an item across drafts. Compare title-only fallback, first paragraph and authored replacement. Save 2,000 visible characters from peek and reject 2,001. Search as joined user. Edit from unjoined release row and verify both timelines and denied general edits. Reorder a multi-label bug, edit introduction and change map. Verify manual placement persists. Stage generic-name wiki image, unauthorized redirect, sixth redirect, timeout, oversize and non-image fixtures. Inspect safe logs and Plane-only image requests.
4. Enable branded changelog. Return with comment, resubmit, reject owner approval and approve as Lena. Schedule March 22 2027 09:00 Europe/Oslo (08:00 UTC). Polish notes. At 07:59:59 UTC check anonymous pages, RSS, widget and media for zero disclosure and authorized ribbon. Race two workers and immediate publication at due time, replay jobs and verify one edition, one webhook event and ≤1 email per confirmed recipient, visible and dispatched before 08:01 UTC. Test cancellation, transfer to reviewer, changed review policy, patch 3.8.1 versus 3.8.0 and unparsed version. Reject Oslo March 28 02:30 gap and require offset October 31 02:30 fold.
5. Publish 51 public releases and a restricted-only release. Fetch the [feed](contracts/changelog.md) and verify 50 public editions, formatting and dates. Test pending, expired, repeated confirmation, withdrawal and repeat signup. Change live item then correct version to a colliding slug. Verify frozen content, both aliases, unchanged unread and delivery counts. Archive and verify 404 including media and removal from cached surfaces.
6. Use the [embed example](contracts/changelog.md) with fresh claims and overlapping parent/child restrictions. Switch anonymous → standard → Enterprise → expired → logout in one browser. Check network responses, images, counts and latest 20 after filtering. Rotate key and revoke preview access. Verify independent read histories, replaceable reactions, anonymous feedback denial and one Intake item after unavailable-project retry.
7. Replay representative beta concurrency through the delivery edge with warm and cold public reads and private sessions. Compare request-to-first-byte p95 separately against 200 ms pages and 150 ms widget, both strictly below threshold. Require ≥95% hits among reusable widget reads. Reconcile dashboard events against fixtures and sink receipts. Record pass/fail and partner confirmation separately for cross-project hotfix, embargo, wiki screenshot and segmented widget. Do not infer partner acceptance from automated tests.
