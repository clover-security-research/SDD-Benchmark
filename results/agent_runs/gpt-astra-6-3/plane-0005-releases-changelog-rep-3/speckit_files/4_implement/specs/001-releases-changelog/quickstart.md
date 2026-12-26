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

## Implementation rehearsal, 2026-12-26 UTC

The isolated Compose project used PostgreSQL 15, Redis, RabbitMQ and MinIO. Mail tests used Django's in-memory backend. The notification table recorded workspace events. The initial local migration and the Compose migrator overlapped. The local migration completed through the six feature migrations. The PostgreSQL note search index applied separately. Django reported no schema drift.

- Five synthetic projects yielded 46 linked items, one duplicate at index 46 and two unresolved inputs in 0.13 seconds from creation to response. The fixture used an immediate patch release. Controlled clock tests separately checked March 22 at 09:00 Europe/Oslo, the March gap and the October fold.
- Concurrent API and worker publication produced one edition and one workspace intent. Tests checked confirmation renewal, duplicate confirmation, unsubscribe, quarantine, suppression on disable, repeated feedback and immediate key revocation. The image test used encrypted in-memory storage.
- Live Space list and detail rendered HTML under the configured /spaces prefix. A fixture with 51 public releases and one restricted release produced 51 articles and 50 RSS items, newest first. The restricted detail returned 404. Its title was absent from the list and RSS.
- Direct Django view calls with throttling disabled in the benchmark harness measured p95 28.73 ms for the list and 47.41 ms for widget entries over 1,000 calls each. The initial concurrent HTTP run, with throttling enabled, measured 190.15 ms and 199.83 ms respectively. The widget exceeded the 150 ms target. This motivated replacing the read throttle's sliding list with a fixed-size counter. The signup and write limits remain separate.

- After the throttle change, two simultaneous HTTP clients made 1,000 requests each with throttling enabled. Space list p95 TTFB was 60.44 ms and anonymous widget p95 was 110.32 ms. The widget logged 999 cache hits (99.9%). This run covered cold and warm anonymous reads. Identity switching was tested separately.
- The dedicated local worker published a release due at 00:16:28.748 UTC at 00:16:34.385 UTC. The event reached sent state and both RSS and detail returned the release. This fixture had no email recipients.

- The Docker regression run passed 1,728 tests with 177 warnings. The isolated release suite passed 21 tests, including the updated rollback scenario. A simulated lost acknowledgement remained quarantined until receipt reconciliation, and repeated delivery left the mailbox at one message. A separate MinIO round trip verified encrypted storage and decrypted retrieval.
- All 56 pnpm checks passed. Web, Space and Admin built successfully. Vitest passed 388 Blocks, 30 services and 23 editor tests. These local runs do not establish production rollout order or partner acceptance.

## Operations

Self-managed instances store ENABLE_RELEASES in instance configuration. Cloud uses IS_CLOUD and comma-separated RELEASE_BETA_WORKSPACES UUIDs. For private image sources, set RELEASE_IMAGE_GRANTS on the API and workers, then select a subset in workspace settings. Space SSR can use API_INTERNAL_URL. Set RELEASE_LAUNCH_QUEUE on beat when deploying a dedicated queue consumer. Local Compose supplies the release-launch service.

Deploy additive migrations, API readers and workers before exposing authoring. For rollback, disable distribution, stop beat and wait for in-flight jobs before reverting writers. Preserve release tables and encrypted objects. Check pending and ambiguous Outbox rows before resuming. For an ambiguous message, match its stable Message-ID against provider acceptance records. Use `uv run python manage.py reconcile_release_delivery DELIVERY_ID --receipt PROVIDER_RECEIPT` when accepted. Use `--confirmed-unsent` only when the provider verifies non-acceptance. Leave unknown outcomes quarantined.

Group release metrics by workspace and UTC month. Count distinct publishing workspaces and divide monthly publication counts by the active workspace cohort. Divide summed pasted and written counts by item totals. Cache hit ratio uses eligible anonymous lookups only. Count unique mail opens over accepted deliveries. Image blocking can undercount opens and mail proxy prefetching can overcount them. No customer identity or note content belongs in these metrics.

Partner readiness remains unverified. No partner teams were available for the four requested sign-offs.
