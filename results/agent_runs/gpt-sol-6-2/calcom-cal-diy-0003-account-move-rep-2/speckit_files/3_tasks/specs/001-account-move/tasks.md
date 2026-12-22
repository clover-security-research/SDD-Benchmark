# Tasks for Account Move

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/account-move.md), and [validation guide](quickstart.md).

## Format

`- [ ] Tnnn [P] [USn] Description with repository-relative path`. The parallel marker and story label apply where shown. Paths for new feature modules are proposed implementation locations.

## Phase 1 — Setup

- [ ] T001 Resolve the streaming ZIP codec and document private shared volume, trust keys, size settings and worker cadence in `specs/001-account-move/quickstart.md` before integrating the codec. Obtain implementation-time approval for any new direct dependency, schema changes, and cross-package work under the repository guide.

## Phase 2 — Foundational prerequisites

- [ ] T002 Define typed Prisma models, relations, indexes and uniqueness constraints in `packages/prisma/schema.prisma`, add the approved migration under `packages/prisma/migrations/` and regenerate the client. Use the following field citations from [data-model.md](data-model.md): `Export.owner`, `Export.generation`, `Export.status`, `Export.created`, `Export.expiry`, `Export.token digest`, `Export.artifact reference`, `Export.bytes`, `Export.sanitized failure`; `Staged input.owner or signup session binding`, `Staged input.entry point`, `Staged input.stable source identity`, `Staged input.payload digest`, `Staged input.redacted label`, `Staged input.artifact reference`, `Staged input.staged time`, `Staged input.expiry`; `Import attempt.entry point`, `Import attempt.initiating actor`, `Import attempt.target account or pending new account`, `Import attempt.batch`, `Import attempt.prior attempt ID`, `Import attempt.staged input reference`, `Import attempt.confirmation digest`, `Import attempt.reviewed role`, `Import attempt.reviewed lock`, `Import attempt.authorization binding`, `Import attempt.status`, `Import attempt.timestamps`; `Batch.admin initiator`, `Batch.creation time`, `Batch.child attempts`; `Step report.attempt`, `Step report.step`, `Step report.status`, `Step report.counts`, `Step report.warnings`, `Step report.failure class`, `Step report.timing`, `Step report.resumable checkpoint`; `Source match.target user`, `Source match.source instance`, `Source match.source user`, `Source match.entity kind`, `Source match.source ID`, `Source match.destination ID`, `Source match.last applied snapshot precedence`; `Target claim.logical attempt lineage`, `Target claim.normalized email`, `Target claim.target user`, `Target claim.fenced worker lease`; `Account email intent.target`, `Account email intent.message purpose`, `Account email intent.stable dispatch identifier`, `Account email intent.outcome`.
- [ ] T003 [P] Register `account-move` as opt-in for the 2027-02-22 beta in `packages/features/flags/config.ts` and expose a shared server-side guard in `packages/features/account-move/featureGate.ts`.
- [ ] T004 [P] Implement private bounded artifact streaming, atomic publication, encrypted retained inputs and expiry/orphan cleanup primitives in `packages/features/account-move/artifactStore.ts`.
- [ ] T005 [P] Implement bounded outbound streaming, per-hop and connection-time checks, trusted private-origin configuration and sanitized HTTP failures in `packages/features/account-move/sourceTransport.ts`, reusing `packages/lib/ssrfProtection.ts`. Support origin confinement on credential-bearing requests.
- [ ] T006 [P] Define v1 Zod section schemas, the portable profile registry and source-ID/reference validation in `packages/features/account-move/snapshot.ts`. Apply [data-model.md](data-model.md) Bundle snapshot definitions for `Bundle snapshot.manifest`, `Bundle snapshot.profile`, and `Bundle snapshot.sections`, and the exact archive fields and omission rules in [the archive contract](contracts/account-move.md#archive).
- [ ] T007 Implement streaming ZIP read/write, entry allowlists, compressed and expanded limits, duplicate rejection and validated-content counts in `packages/features/account-move/archive.ts` using T001, T004 and T006.
- [ ] T008 Implement selected-field persistence, source mappings and transactional precedence, fencing and checkpoint primitives in `packages/features/account-move/moveRepository.ts` after T002. Commit mappings and checkpoints with the corresponding destination writes.

## Phase 3 — US1 Move into an existing account (P1)

**Goal** — Export in Settings and import by file or link with preview, background apply, report and repeat imports.

**Independent test** — Move between two instances by link, repeat with a newer edited upload after interruption, and verify identity, omitted records, images and counts.

- [ ] T009 [P] [US1] Cover owner-only export, replacement and anonymous download, invalid intake, preview binding, retry expiry, sanitized diagnostics and overlap in `packages/features/account-move/existingAccount.integration.test.ts`.
- [ ] T010 [P] [US1] Build snapshot-consistent owner projections, history cutoff, absolute image URLs and transfer exclusions in `packages/features/account-move/exportSnapshot.ts`. Define explicitly selected booking export fields for US2 and test unrelated/shared ownership exclusion.
- [ ] T011 [P] [US1] Implement independently configured signer verification, payload-bound email attestations and recipient-protected compatible connection envelopes in `packages/features/account-move/transferTrust.ts`.
- [ ] T012 [US1] Implement export creation, immediate replacement or revocation, stale-worker publication checks, owner download, reusable bearer download, cleanup and idempotent readiness email in `packages/features/account-move/exportService.ts` after T010–T011.
- [ ] T013 [US1] Implement shared staged upload and link intake, actor-bound previews, prospective creates/updates/conflicts, reviewed-mutation digest and fresh previews when material changes occur in `packages/features/account-move/intakeService.ts`. Bind source digest, actor, target and policy for later confirmation.
- [ ] T014 [US1] Implement existing-account profile preservation, schedule hierarchy reconciliation, event-type matching and suffix allocation, and dependent remapping in `packages/features/account-move/settingsSteps.ts`. Preserve omitted records and share matching logic with T013.
- [ ] T015 [P] [US1] Restore supported app connections with destination protection and map selected/destination calendars in `packages/features/account-move/appStep.ts` after T011. Report incompatible or unavailable connections.
- [ ] T016 [P] [US1] Re-host decoded and validated images with fallback and reconcile imported webhook subscriptions in a disabled state in `packages/features/account-move/mediaAndWebhookSteps.ts`.
- [ ] T017 [US1] Wire the ordered step registry, immutable confirmation, reauthorization at execution, fenced batches, failure isolation, dependency blocking, and job dispatch/sweep in `packages/features/account-move/importService.ts`, `packages/features/tasker/internal-tasker.ts` and `apps/web/app/api/tasks/cron/route.ts`. Register booking reconciliation in US2.
- [ ] T018 [US1] Implement authorized report reads and reruns, bounded redacted failure details, retained-input expiry and same-source/target re-preview for replacements in `packages/features/account-move/reportService.ts`.
- [ ] T019 [P] [US1] Implement guarded download and upload streams with size limits, generic unavailable responses, cache prevention and capability redaction in `apps/web/app/api/account-move/download/route.ts` and `apps/web/app/api/account-move/upload/route.ts` after T012–T013.
- [ ] T020 [P] [US1] Register authenticated structured export, preview, confirmation, report and rerun operations in `packages/trpc/server/routers/viewer/accountMove.ts` and `packages/trpc/server/routers/_app.ts` after T012–T018.
- [ ] T021 [US1] Wire settings navigation, feature-gated pages and translated export/import views under `apps/web/app/(use-page-wrapper)/settings/my-account/account-move/page.tsx`, `apps/web/modules/settings/my-account/account-move-view.tsx` and `packages/i18n/locales/en/common.json`. Include progress, ready actions, report and fresh-source retry.

## Phase 4 — US2 Keep attendee links working (P1)

**Goal** — Preserve original booking links and stored calendar references across a same-domain move.

**Independent test** — Open the original booking, reschedule and cancel URLs after switching domains to the destination. Verify status and zero import-triggered notifications, webhook deliveries or calendar event creation.

- [ ] T022 [P] [US2] Add booking reconciliation fixtures for ownership collisions, updates, omitted event types, repeat/overlapping moves, interrupted writes and zero side effects in `packages/features/account-move/bookingStep.integration.test.ts`.
- [ ] T023 [P] [US2] Add same-hostname original-link acceptance coverage in `apps/web/playwright/account-move-continuity.e2e.ts` for booking, reschedule and cancel across supported statuses and recurrence.
- [ ] T024 [US2] Implement side-effect-free matching and writes in `packages/features/account-move/bookingStep.ts` and register the step in `packages/features/account-move/importService.ts`. Preserve public UID and matched local ID, enforce authorized ownership, reconcile children and stored provider references, remap recurrence/reschedule relations, and apply safe omitted-event-type fallback or a reported skip under [data-model.md](data-model.md).

## Phase 5 — US3 Sign up with a bundle (P2)

**Goal** — Create an account using the common import flow and the mover's chosen password.

**Independent test** — Complete trusted open signup and reach Bookings with status. Exercise altered evidence, existing email, closed signup and retry after account creation.

- [ ] T025 [P] [US3] Add open/closed signup, trusted/altered evidence, duplicate email and same-claim retry scenarios in `apps/web/app/api/auth/signup/handlers/accountMoveSignup.integration.test.ts`.
- [ ] T026 [US3] Implement shared atomic new-account claiming, normalized email conflict handling, free username allocation, password and verification integration, and durable email intents in `packages/features/account-move/newAccountService.ts`. Reuse claims across authorized reruns and keep passwords out of staged inputs and attempts.
- [ ] T027 [US3] Implement a rate-limited, expiring signup staging session and scoped preview/confirmation in `apps/web/app/api/auth/signup/account-move/route.ts`, integrating existing self-hosted signup rules from `apps/web/app/api/auth/signup/handlers/selfHostedHandler.ts` and shared byte intake. Grant verified status only from trusted evidence and route existing-email conflicts to sign-in.
- [ ] T028 [P] [US3] Build the upload/link, review and password form in `apps/web/modules/auth/account-move-signup-form.tsx` against the documented signup contract.
- [ ] T029 [US3] Integrate the form in `apps/web/app/(use-page-wrapper)/signup/page.tsx`, surface authorized import status on Bookings and add strings in `packages/i18n/locales/en/common.json`. Use existing sign-in and confirmation behavior as appropriate.

## Phase 6 — US4 Onboard a group (P2)

**Goal** — Onboard multiple accounts with per-bundle role and lock review, and provide admin audit and retry.

**Independent test** — Submit 31 eligible bundles plus malformed and conflicting inputs. Include locked and privileged users and verify per-bundle outcomes, one set-password issuance and admin-only audit/rerun.

- [ ] T030 [P] [US4] Cover batch partial success, 31 eligible accounts, privileged-role approval, email collisions, mail idempotency and admin-only audit in `packages/features/account-move/adminBatch.integration.test.ts`.
- [ ] T031 [US4] Implement independent batch staging, per-bundle review and explicit privilege approval, aggregate status and set-password dispatch in `packages/features/account-move/adminBatchService.ts`, reusing the common preview, new-account claim and report primitives.
- [ ] T032 [US4] Wire admin-only batch control, audit listing and authorized reruns in `packages/trpc/server/routers/viewer/accountMove.ts`. Recheck admin permissions and reviewed policy at confirmation and execution.
- [ ] T033 [P] [US4] Implement translated batch-review UI and the Users entry action in `apps/web/modules/settings/admin/account-move-batch-view.tsx` and `apps/web/modules/settings/admin/components/UsersTable.tsx` after T032.
- [ ] T034 [P] [US4] Implement the audit list, report details and rerun UI in `apps/web/modules/settings/admin/account-move-audit-view.tsx` after T032.
- [ ] T035 [US4] Wire admin-gated pages and navigation in `apps/web/app/(use-page-wrapper)/settings/admin/users/import-accounts/page.tsx` and `apps/web/app/(use-page-wrapper)/settings/admin/account-moves/page.tsx` and add strings to `packages/i18n/locales/en/common.json`.

## Phase 7 — US5 Bring data from Cal.com (P3)

**Goal** — Retrieve supported Cal.com data with a request-scoped key and use the common import preview, apply and report.

**Independent test** — Use an approved paginated test source, confirm key confinement and reconnect warnings, then rerun the retained snapshot with the source offline.

- [ ] T036 [P] [US5] Add paginated v2 fixture, wrong-origin redirect, redaction, normalization and retained-snapshot retry coverage in `packages/features/account-move/calComSource.integration.test.ts`.
- [ ] T037 [US5] Implement approved-origin, bounded paginated retrieval using endpoint-specific version headers in `packages/features/account-move/calComSource.ts`. Normalize profile, schedules, owned event types and hosted bookings using stable service and remote IDs. Surface unsupported capabilities and reconnect warnings, with app names when available.
- [ ] T038 [P] [US5] Build the Cal.com source form and reconnection messaging in `apps/web/modules/settings/my-account/calcom-move-form.tsx` against the documented source contract.
- [ ] T039 [US5] Add the signed-in retrieval operation to `packages/trpc/server/routers/viewer/accountMove.ts`, pass the normalized snapshot through encrypted common staging, and wire the form and translations in `apps/web/modules/settings/my-account/account-move-view.tsx` and `packages/i18n/locales/en/common.json`.

## Phase 8 — Polish and cross-cutting concerns

- [ ] T040 Instrument privacy-safe export/download, import entry point, queue and step timings, rerun share, 14-day reconnects and 30-day attributable booking-not-found outcomes in `packages/features/account-move/telemetry.ts` and wire the corresponding operation and attendee entry points. Establish valid attribution across the same-domain switch.
- [ ] T041 Record the explicit v6.5 default-on change for 2027-04-05 against `packages/features/flags/config.ts` in `specs/001-account-move/quickstart.md`. Apply the default change with that release.
- [ ] T042 Run focused Vitest, Biome and `yarn type-check:ci --force` and record results in `specs/001-account-move/quickstart.md`. After repository approval, run the targeted web scenarios and benchmark readiness and completion including queue time against SC-001. Record measured results and verify boundary, cleanup and telemetry checks.

## Dependencies and execution order

Setup → Foundation → US1. US2 extends the US1 worker and completes the P1 booking path. US3 uses the US1 staging, confirmation and reporting interfaces. US4 uses US3's shared account-creation backend and US1's report authorization. US5 uses the foundational transport and US1 staging and can be developed independently of signup and admin onboarding once those shared interfaces are available. Verify end-to-end booking import for all entry points after US2. Complete cross-cutting verification after integration.

Within each story, define acceptance fixtures against the contracts, implement services, wire entry points, and run the independent scenario. Coordinate changes to the shared tRPC router, step registry and translation file sequentially. Use repository approvals at implementation time and stage reviewable persistence, core workflow, web entry point and adapter changes.

## Parallel opportunities by story

| Story | Tasks that can proceed together |
|---|---|
| US1 | T009–T011 against the contracts. T015 and T016 after trust primitives. T019 and T020 once their respective service dependencies are complete. |
| US2 | T022 and T023 use separate fixture files. |
| US3 | T025 and T028 can proceed against the signup contract while the claim service is implemented. |
| US4 | T033 and T034 can proceed after T032. |
| US5 | T036 and T038 can proceed against the adapter contract while retrieval is implemented. |

## Implementation strategy

Deliver US1 first as an internal self-service increment. Complete US2 before exposing the P1 move publicly so the bundle preserves attendee links and includes functional booking reconciliation. Add signup, admin onboarding and Cal.com as independently validated entry points. Keep beta opt-in and apply the default change with v6.5.
