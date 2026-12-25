# Implementation Plan: Support Center

**Feature** `001-support-center` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Extend Grafana's support bundle service with organization-scoped evidence collection, a common signed-in and shared file viewer, revocable downloads and signed diagnostic recipes. Keep the collector-only instance API and original archive URLs usable throughout rollout. The authenticated scope travels with each job from authorization to evidence capture and publication.

## Technical Context

| Area | Design target |
| --- | --- |
| Languages and platform | Grafana Go 1.27.4 server and plugin integration, TypeScript 6, React 19, Node 26.13 and pnpm 12 in the existing web monorepo. |
| Dependencies | Grafana RBAC, collector registry, CheckHealth plugin client, HTTP client and proxy configuration, structured logger, age archive encryption, standard Go JSON canonicalization and Ed25519, Grafana UI, Redux Toolkit and Emotion. |
| Storage | Existing Grafana SQLite or shared PostgreSQL/MySQL. Add indexed relational metadata, transactional run/lease state and bounded archive chunks. Each replica owns its log ring and effective filter overlay. |
| Testing | Go unit tests with testing/synctest for timers and overlap, TestIntegration suites across SQL dialects, Jest/React Testing Library and browser tests with Playwright. |
| Performance and scale | Under one minute for the responsive default trial. Use bounded parallel target checks, per-target deadlines, streamed archives above 25 MB and paged chunk reads. Keep list queries independent of archive size. |
| Limits | 2,000 lines, 10 additional endpoints, 15 seconds per endpoint including redirects, 10 redirects, 64 KiB response preview per exchange, three live links, 72-hour base retention and 168-hour link lifetime by default. |

## Constitution Check

**Before research — pass.** The constitution in `.specify/memory/constitution.md` is an unratified template. The repository instructions supply the applicable engineering gates: extend existing components, test new behavior, keep backend and frontend changes independently deployable, and review metric registration and label cardinality.

**After design — pass.** Additive APIs preserve the old client. Ship backend capability discovery and scoped authorization before enabling the UI. Store-level concurrency tests, mixed-version checks, redaction fixtures and browser acceptance scenarios are specified below and in [quickstart.md](quickstart.md). No exception is required.

## Project Structure

| Path | Responsibility |
| --- | --- |
| `specs/001-support-center/` | This plan, [research](research.md), [data model](data-model.md), [interface contracts](contracts/support-center.md) and [validation guide](quickstart.md). |
| `pkg/services/supportbundles/` | Collector descriptors, scoped invocation, bundle store, archive writer, authorization, recipe validation, worker lifecycle, HTTP routes and usage reporting. |
| `pkg/services/sqlstore/migrations/`, `pkg/server/` | Add tables/indexes using existing dialect-aware migrator; inject store, plugin client, clock and registerer through Wire. |
| `pkg/infra/log/`, `pkg/infra/httpclient/`, `pkg/api/` | Runtime log filters and ring; per-check transport evidence; reuse datasource health context and public shell routing. |
| `pkg/services/folder/folderimpl/`, `pkg/services/pluginsintegration/` | Scope folder counts and plugin settings to each owning org; preserve instance selection. |
| `conf/defaults.ini`, `pkg/services/featuremgmt/`, `pkg/services/navtree/navtreeimpl/` | Settings, generated flag and scope-specific navigation. |
| `public/app/features/support-bundles/`, `public/app/routes/`, `public/app/types/supportBundles.ts` | Extend existing list/create flow with detail, viewer, link management, publisher and recipe screens. Key data caches by identity, org and scope; clear on switch. |

## Delivery design

1. **Scope and compatibility (FR-01–06, FR-22–23).** Add scoped repository operations, legacy reads, per-action policy and collector descriptors first. Retain existing role names, grants and instance restrictions. With org bundles enabled grant org Admins reader, writer and publisher writer in their org; grant Grafana Admins instance authority. A delegated reader may inspect and download authorized evidence. Give Editors and Viewers no default grant. Distinguish instance permission from an org grant even for a guessed UID. Resolve worker identity at execution and enforce current permission. Keep org data out of the instance-only legacy list for callers without all-bundle authority.
2. **Evidence and viewer (FR-07–13).** Use an archive sink shared by all collectors to validate entry names, redact structured values and reject unsafe output before compression or inspection. Normalize sensitive key matching case-insensitively; scrub headers, query parameters, signed URLs, cookies, request/response bodies and logs; omit uncertain secret-bearing content. Org logs admit attributable lines and explicitly safe common events only. Use structured org filters for plugin settings and folder stats. Bound preview bytes while allowing health clients to consume full responses. Preserve each redirect exchange. Apply configured outbound policy before initial connection and each redirected connection, including the effective resolved destination and proxy path. Use the same sanitized evidence for both viewers and shell-quote cURL arguments. Stream tar/gzip through optional age encryption to private staging chunks; publish only a complete generation. Encrypted archives never publish file content for inspection.
3. **Sharing (FR-14–17).** Serialize link issuance, revocation, delete and expiry cleanup on the bundle revision. Validate feature settings, scope, state, digest and deadlines on each public request. Stream downloads from any replica. Record success only after the server finishes writing the archive. Keep bearer URLs out of logs, analytics, traces, referrers, caches and copied diagnostics.
4. **Recipes (FR-18–21).** Preview and Apply call the same parser, signature verifier and whole-document validator with fresh trust, settings and authority. Apply atomically records the run, overrides and delayed work. A stopped or expired overlay reveals the next active override or the configured level. On reconnect, reconcile stopped runs; on process restart discard overrides from before this boot. Recheck scope and sharing at follow-up time. Use a unique run-to-bundle relation and lease fencing for failover. Surface scheduling, per-logger deadlines, failure and resulting bundle/link on the status card.
5. **Observability and release (FR-24–25).** Keep the existing usage count, add bounded aggregates by scope, registered collector ID, link creation/download and publisher tier. Register `grafana_support_bundle_duration_seconds{scope}` once per registry and `grafana_support_share_downloads_total` without labels. Use one `supportbundle.service` info event per create, download, share, delete and recipe application, with sanitized actor login, org, bundle UID and link label where applicable. Review against `contribute/backend/instrumentation.md`. Add `supportCenter` in the feature registry and regenerate. Keep it off in 13.4 nightly. Deploy additive backend/schema to all serving replicas before enabling new writes, then release the frontend independently. Enable by default in 13.5 preview across all Cloud stacks on February 23, 2027. Remove the flag in 13.6 GA on April 20, 2027. Disabling the flag hides and denies new features including token access; authorized legacy instance creation and downloads remain operational. Leave schema/data in place for re-enable and continue deadline cleanup.

## Verification gates

Use the [quickstart](quickstart.md) on the backend/frontend pair, on a legacy client against the new backend, and with mixed-version instances before enabling the flag. Require plugin transport coverage for supported health-check paths and verify the production publisher trust anchor before preview. Check real SQL races for link caps, worker failover and retention, and use deterministic clocks for long-duration recipe tests. Track the four-hour design-partner trial separately from accelerated tests.

## Complexity Tracking

No constitution exceptions.
