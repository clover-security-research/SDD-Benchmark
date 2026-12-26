# Validation after implementation

Use an isolated checkout with Docker Compose, repo-pinned Node and pnpm, Python 3.12 and uv 0.12.21. Configure local Space origin, private MinIO storage, a test mail sink and event recorder. Use controlled clocks for API, beat and workers, and synthetic customer data.

From the repository root run setup once, then start the stack.

```sh
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
docker compose -f docker-compose-local.yml ps -a
pnpm dev
```

Verify migrator success, API on 8000, worker and beat-worker running, web on 3000, admin on 3001 and Space on 3002. In another terminal run the regression checks.

```sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
pnpm --filter @plane/services test
pnpm --filter @plane/blocks test
pnpm --filter @plane/editor test
pnpm --filter=@plane/i18n sync:check
pnpm check
docker compose -f docker-compose-test.yml down -v
```

## Acceptance rehearsal

Use [interfaces](contracts/interfaces.md) and [state rules](data-model.md) for response assertions. Record observed timestamps and counts.

1. Test Cloud on March 7, March 8 and April 19 2027 with beta and ordinary workspaces. Verify self-managed opt-out blocks API and UI. Enable distribution as admin. Create owner, editor, independent reviewer and guest accounts.
2. Join owner to two of five projects. Time creation of Web 3.8.0 targeting March 22 and paste 46 known items across five projects plus duplicate, foreign and unknown references. Expect 46 rows within five minutes, two unresolved, joined search only and zero writes for 501. Verify sort, filters, delegation, transfer, guest denial and revoked automation access.
3. Test written, empty and title-only notes, overlapping labels, intro, drag and shared edit from outside project. Verify activity and second release placement. Reject 2,001 characters preserving 2,000. Preview pasted screenshot, approved wiki and generic MIME image. Verify blocked redirects, oversized and slow sources warn safely and never appear in reader network requests.
4. Return with comment, resubmit and approve independently. Reject owner review, past times and Oslo spring gap. Require offset for autumn fold. Schedule March 22 2027 at 09:00 Europe/Oslo (08:00 UTC), edit at 08:59 local and check only authorized previews see it. Race workers at due time. Expect corrected edition and first mail/event during minute 09:00, no earlier asset access. Retry after worker restart. Check one event and one mail per confirmed active address. Publish v3.8.1 immediately and test separate scheduled patch cancellation and exemption loss.
5. Publish 51 public editions plus restricted-only content. Inspect Space and feed.xml for newest 50 eligible full RSS entries and no hidden metadata. Test expired confirmation at 48 hours, renewal and one-click unsubscribe. Change source issue, correct version and archive. Expect frozen notes, stable URL, no resend then 404 and removal even after warming caches.
6. Switch enterprise plus beta, enterprise alone, standard, expired and anonymous identities in one browser. Check nested visibility, 20-entry limit, badge isolation, reaction replacement and anonymous feedback denial. Submit identified feedback with unavailable then restored Intake and check retained text and single linked request. Rotate key and disable distribution. Repeat reads must fail immediately.
7. Replay 1,000 representative page and widget reads each through the delivery edge, including cold starts and identity switches. Record p95 TTFB against 200/150 ms respectively and public widget cache hits against 95%. Compare aggregate metrics with fixture counts. Require zero unauthorized entries and duplicate deliveries. Capture each of four partner teams completing its primary workflow and confirming customer readiness before sign-off.
