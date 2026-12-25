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

## Implementation validation, 2026-12-25

The isolated PostgreSQL database applied the entire migration graph, including db 0126–0128. Django reported no pending model changes. The Docker API image decoded JPEG and re-encoded PNG. RabbitMQ needed its test tmpfs mounted with UID 100, GID 101 and mode 0700 in this environment. A temporary Compose override supplied these options without changing the repository stack.

| Scenario | Automated evidence | Remaining verification |
| --- | --- | --- |
| Rollout | Controlled UTC cohort boundaries, disable and restore with suppression of a pre-disable delivery | Production cohort configuration and rollout drill |
| Assembly | Two joined projects out of five, 46 rows, picker scope, deduplication, stale revision and 501-input rollback | Timed operator walkthrough |
| Notes | Shared edits, generated fallback, 2,000 character limit, permutation rejection, private raster copies and per-hop redirect policy | Approved wiki over the deployment network and browser paste |
| Launch | Oslo gap and fold, transfer, cancellation, stale generations, two concurrent PostgreSQL workers, signed HTTP receiver on loopback and Django mail outbox | Beat-to-delivery timing under load |
| Public delivery | 51 public editions plus a restricted edition, aliases, snapshot isolation, archive, media removal, consent consumption and withdrawal | Deployed feed reader and mail provider |
| Widget | Proof expiry, wrong issuer and audience, rotation, single-use handoff, targeted visibility, feedback retry, read window and image cleanup | Browser account switching in a customer embed |

The signed delivery fixture recorded one webhook with a matching signature and stable edition ID, one email and two successful destination records after replay. The disable fixture recorded a suppressed destination and no mail after restoration. These are local counts. Production dashboard reconciliation is pending.

### Rollout order and rollback

Apply additive migrations first. Deploy the API readers and Celery consumers for media, due releases and delivery, then deploy Beat and enable authoring and distribution. Keep the instance switch off until consumers are healthy. Set PLANE_DEPLOYMENT to cloud and RELEASE_BETA_WORKSPACES to a comma-separated slug list for the Cloud cohort. Other installations default to self-managed. Email open receipts are opt-in through RELEASE_OPEN_RECEIPTS=1 where permitted.

To stop distribution, disable Releases in the instance workspace settings. This retains records, cancels schedules and advances the generation. Re-enable only after the consumers are healthy. Check the delivery ID against transport receipts before resolving an ambiguous send through reconcile_delivery. Never requeue a suppressed destination.

### Rehearsal 7

| Delivery edge measure | Required | Evidence |
| --- | --- | --- |
| Page p95 time to first byte | Under 200 ms | Unmeasured |
| Widget p95 time to first byte | Under 150 ms | Unmeasured |
| Reusable widget reads served from cache | At least 95% | Unmeasured |

Representative beta traffic and the delivery edge were unavailable. Local test durations do not establish these thresholds.

| Partner scenario | Confirmation |
| --- | --- |
| Cross-project hotfix | Pending |
| Embargo | Pending |
| Wiki screenshot | Pending |
| Segmented widget | Pending |

No partner was contacted. Keep beta and GA acceptance pending until the deployment measurements and independent partner decisions are recorded.

### Repository checks

The Web and Space Vitest runs passed 8 and 6 tests respectively. Locale sync reported 3,966 keys per locale. Repository checks ran with the supplied Node 22.20.0 and pnpm 11.10.0. React Router warned that the repository requires Node 22.22.0 or later. Use the repository pin for deployment.

For a local test runner that reports RabbitMQ cookie access errors, add this temporary second Compose file outside the working tree. Pass it with a second `-f` after `docker-compose-test.yml` for each Compose invocation.

```yaml
services:
  test-mq:
    tmpfs: !override
      - /var/lib/rabbitmq:uid=100,gid=101,mode=0700
```

The final Docker selection (`pytest -k 'release or changelog or workspace_member'`) passed all 57 selected tests, including 29 release tests, with 14 warnings. The repository check completed 56 of 56 tasks. Web, Admin and Space production builds passed. A built Space request-handler smoke test with a fixture API returned HTTP 200 for the list, detail, RSS, JavaScript loader and embed under the /spaces/ basename. This smoke test did not exercise a browser session.

Release settings, assembly, readers and delivery use shared Django services. Edition documents store entry IDs, authored flags, sanitized content and audience keys together. Raster copies are private database blobs served through the authorized media route. Worker imports use short-lived cache entries for source URLs. The Web sidebar, detail and peek use the workspace note endpoint. The release catalog contains 27 translated keys in all 22 locales. Some secondary control labels and diagnostics are still English.
