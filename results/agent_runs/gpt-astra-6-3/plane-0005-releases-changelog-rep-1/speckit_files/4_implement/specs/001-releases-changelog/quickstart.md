# Validation after implementation

Use a disposable checkout with Docker Compose, Node/pnpm from repository pins and configured Space, API, object storage, worker, beat and test mail sink supporting idempotency. Run setup once on a fresh environment. Configure a test signing secret and controllable clock.

```sh
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Open Web on localhost port 3000, God mode on 3001 and Space on 3002. API runs on 8000. Use a second terminal for checks, stopping local services before the isolated backend stack if ports overlap.

```sh
pnpm --filter @plane/services test
pnpm --filter @plane/editor test
pnpm --filter @plane/i18n sync:check
pnpm check
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
```

## Acceptance run

1. Verify beta and ordinary cloud workspaces either side of both rollout dates. Toggle self-managed Features off and on. Confirm retained data, blocked automation and no announcement until resume. Enable Settings → Changelog and configure branding, approver, Enterprise and Beta audiences, feedback project and a permitted wiki.
2. Follow [management](contracts/management.md) as Sam with two joined projects of five. Time 46 known items plus duplicate, missing and foreign inputs. Expect 46 rows within five minutes, scoped search and no foreign details. Try 501 inputs and verify zero writes. Remove one backport membership, check other release and filters, numeric 3.10.0 before 3.9.0 and text last. Deny Guest and revoked credentials.
3. Invite Priya without project access. Check blank fallback, detail/peek edits, 2,000 and 2,001 visible characters, shared activity, prevented unrelated edits, first label match and manual move surviving refresh. Try upload, paste, generic-labelled export, allowed wiki, denied redirect, sixth redirect, non-image, timeout and oversized file. Inspect safe logs, placeholders and browser requests for source leaks.
4. Exercise [state transitions](data-model.md) including owner rejection, required return comment, resubmission and independent approval. Reject Oslo 2027-03-28 02:30 and require occurrence for 2027-10-31 02:30. Schedule March 22 2027 09:00 Oslo (08:00 UTC). Polish at 08:59 local. Check three preview ribbons then anonymous HTML, JSON, media and RSS in the same browser for zero disclosure.
5. Confirm one duplicate signup, expire another at 48 hours. Race due workers at launch and retry after simulated sender acknowledgment loss. Within the chosen minute expect one publication, event and confirmed delivery. Inspect scheduler and system activity. Repeat with downtime, cancellation, approval off, immediate 3.8.1 and scheduled patch changed to 3.9.0. Verify actual late time, no cancelled send and owner notification on eligibility loss.
6. Seed 51 public releases plus newer restricted entries. Follow [delivery](contracts/delivery.md). Check branding, full RSS 50, widget 20 and public counts. Correct version, reject empty/colliding slug, edit source and verify stable aliases, frozen notes and no resend. Unsubscribe before next launch. Archive and verify every alias and media returns 404 and all online listings update.
7. In one embed switch both-groups → Enterprise only → Basic → expired → anonymous → preview. Verify intersection, empty ancestors, media, unread and counts before limits. Retire a key, retarget explicitly and rotate snippet key. Check cross-device reads, reaction replacement, anonymous restrictions, linked Intake requester and unavailable-project error. Complete a partner walkthrough and compare shipment with approved intent.
8. Replay representative cold and warm traffic at the delivery edge, separating public and personalized samples. Record p95 Space TTFB below 200 ms, widget retrieval below 150 ms and public widget cache hits at least 95% under steady load. Reconcile plan metrics with fixture counts and verify no preview events or personalized cache reuse. Record sample sizes, concurrency and misses alongside results.

## Local validation, 2026-12-24

- SC-001 used a disposable PostgreSQL workspace with five projects and membership in two. Creation and paste of 46 distinct identifiers, one duplicate, one missing and one malformed input took 1.57 seconds in the Django API client. All 46 fallback rows were populated. This excludes human interaction time.
- SC-002 used two concurrent due workers and a manual publisher. The PostgreSQL test observed one snapshot, one completed outbox event and one sent subscriber copy. The mail test sink records provider keys and simulates acknowledgement loss. Production needs a configured RELEASE_MAIL_PROVIDER supporting send(message, idempotency_key=...) and status(key) returning sent, absent or unknown. SMTP alone cannot resolve an ambiguous acceptance. Verify the production beat and mail provider before rollout.
- SC-003 exercised signed and invalid identities, layered restrictions, retirement, anonymous fallback, key rotation, hidden reads, authenticated preview exchange and revocation. The image test covers private staging, publication and archive. Browser session switching still needs a customer-hosted walkthrough.
- SC-004 used a production Space SSR build with VITE_API_BASE_URL set at build time, local Django HTTP, PostgreSQL and Redis. One publication contained 46 fallback notes. Each path ran sequentially at concurrency 1 with one forced cold fragment followed by 40 warm requests. The table reports milliseconds to the first response chunk, using nearest-rank p95 on warm samples. Each sample was checked for rendered content or 20 widget entries. RSS XML was parsed and the full note text checked.

| Path | Cold ms | Warm p95 ms | Target ms | Public fragment hits | Misses |
|---|---:|---:|---:|---:|---:|
| Space HTML | 134.5 | 170.3 | <200 | 40 | 1 |
| Anonymous widget | 56.3 | 90.9 | <150 | 40 | 1 |
| Identified widget | 105.0 | 142.1 | <150 | 40 | 1 |

The shared public fragment hit ratio was 97.6% including the cold miss, above 95%. Identified results were projected independently. This loopback sample does not establish production edge performance. Email opens reflect pixel retrieval and can be inflated by proxies or suppressed by image blocking. Only the first retrieval per delivery is counted.

- SC-005 requires an external partner to confirm approved intent. No partner was available. Keep this validation open for both cloud cohorts. Repeat at production concurrency and verify the provider capability and authenticated embed before enabling a cohort.

The local service stack used a disposable Compose override for the RabbitMQ tmpfs permissions because the default mount produced an Erlang cookie permission error. The API migration check showed no pending model changes. The delivery benchmark used the real API and Space HTTP listeners, validated server-rendered article markup, and checked feed XML. The separate integration suite covers the 50-release feed window, opt-out generations, revoked sessions, a simulated lost acknowledgement, and concurrent launch. Customer confirmation and production deployment verification remain external rollout checks.

### Implementation verification

The automated SC-005 rehearsal used separate author and reviewer accounts. The author assembled an issue and saved a sanitized note. The reviewer approved it, the author published twice, and the test verified one publication and one subscriber email containing the approved copy. After source deletion the public detail retained that copy. The widget test separately verified that repeating feedback produced one Intake issue. This rehearsal substitutes for the unavailable partner during implementation only. Partner confirmation remains a rollout blocker.

Docker pytest passed 1,727 tests in two batches. The identity read-only contract file ran separately (18 tests) because generated IDs differed between workers. Four workers ran the remaining 1,709 tests. After extending the walkthrough and isolating throttle counters, all 16 integration tests passed three consecutive times locally against PostgreSQL. All 56 pnpm check tasks, Web, Space and Admin production builds, six focused Vitest cases and locale parity passed. The build environment used Node 22.20, below the declared 22.22 minimum.
