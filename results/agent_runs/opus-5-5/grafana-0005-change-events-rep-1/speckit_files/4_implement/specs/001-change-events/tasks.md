---

description: "Task list for Change Events (deploy and change markers from CI/CD tools)"
---

# Tasks: Change Events (deploy and change markers from CI/CD tools)

**Input**: Design documents from `/specs/001-change-events/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan requires them (Constitution Check G2, research R19, quickstart.md), and `AGENTS.md` requires tests for new functionality. Go tests use `testing/synctest` for every time-based rule, never sleeps. Frontend tests follow the `frontend-testing-strategy` skill (Jest + React Testing Library + MSW). Tests that need the SQL database matrix are named `TestIntegration*`; everything else is a plain unit test.

**Organization**: Tasks are grouped by user story so each story can be built and tested on its own. Phases follow spec priority: US1 (P1), US2 (P1), US3 (P2), US4 (P2), US6 (P2), US5 (P3), US7 (P3).

**Field constraints**: `data-model.md` is the canonical source for field constraints. Tasks cite fields as `data-model.md` `Entity.field` and do not repeat the constraints, except where a task narrows a rule.

**Coding rules for every task**:
- Follow the surrounding code's patterns.
- Comments explain only *why* and contain no links.
- Never log or store secrets, tokens, signature headers or request bodies, except the raw body in kvstore `changeevents.raw` and held deliveries.
- Backend and frontend changes go in separate PRs (plan "Delivery slicing": B1–B4, F1–F3).
- Do not `git push` without human approval.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Grafana monorepo layout from plan.md "Project Structure":
- **Domain logic** (App SDK module, own `go.mod`): `apps/changeevents/`
- **Grafana wiring**: `pkg/registry/apps/changeevents/`, plus small edits under `pkg/services/`, `pkg/setting/`, `conf/`
- **Integration tests**: `pkg/tests/apis/changeevents/`
- **Frontend**: `public/app/features/change-events/`, plus targeted edits in dashboard-scene, Explore, the Grafana datasource and the alert rule viewer
- **E2E**: `e2e-playwright/various-suite/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the new module, feature flag and instance settings.

- [X] T001 Scaffold the App SDK module `apps/changeevents` by copying the layout of `apps/shorturl`: create `apps/changeevents/go.mod` (module `github.com/grafana/grafana/apps/changeevents`), `apps/changeevents/Makefile` (targets `generate`, matching `apps/shorturl/Makefile`) and `apps/changeevents/kinds/cue.mod/module.cue`
- [X] T002 Add `apps/changeevents` to the Go workspace with `make update-workspace` and commit the resulting `go.work` and `go.work.sum` changes
- [X] T003 [P] Register the feature flag `grafana.changeEvents` in `pkg/services/featuremgmt/registry.go` exactly as specified in contracts/provisioning-and-config.md "Feature flag" (`FeatureStagePublicPreview`, `Expression: "false"`, `Generate{Go: true, React: true}`). Run `make gen-feature-toggles` and commit the generated outputs, including `packages/grafana-runtime/src/internal/openFeature/openfeature.gen.ts`
- [X] T004 [P] Add the `[change_events]` section with the four keys and comments from contracts/provisioning-and-config.md "Instance settings" to `conf/defaults.ini` and, commented out, to `conf/sample.ini`
- [X] T005 [P] Write unit tests `TestChangeEventsSettings*` in `pkg/setting/setting_change_events_test.go`: defaults; overrides; `max_sources_per_org = 0` means unlimited; negative values and zero `max_deliveries_per_minute_per_source` or `deleted_retention_days` fall back to defaults
- [X] T006 Implement `pkg/setting/setting_change_events.go`: a `ChangeEventsSettings` struct (`MaxDeliveriesPerMinutePerSource`, `MaxSourcesPerOrg`, `DeletedRetentionDays`, `EnrichmentEnabled`), parsed in `readChangeEventsSettings` and called from `Cfg` loading in `pkg/setting/setting.go`. Invalid values fall back to defaults and log a warning (contracts/provisioning-and-config.md). Make T005 pass

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Build what every story needs: the `ChangeSource` kind and generated types, the event model and annotation encoding, admission, app registration, RBAC, the anonymous authn client, metrics, and the generated frontend client.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Kind, manifest and code generation

- [X] T007 Define the `ChangeSource` kind in `apps/changeevents/kinds/changesource.cue` with `spec`, `secure` and `status` schemas. Field names, types, enums and defaults come from `data-model.md` §1:
  - spec: `ChangeSource.spec.title`, `ChangeSource.spec.type`, `ChangeSource.spec.state`, `ChangeSource.spec.ingestKey`, `ChangeSource.spec.defaultLabels`, `ChangeSource.spec.linkedDashboards`, `ChangeSource.spec.linkedFolders`, `ChangeSource.spec.allowUnsignedArgoCD`, `ChangeSource.spec.quietDuringDeploys.enabled`, `ChangeSource.spec.quietDuringDeploys.windowMinutes`, `ChangeSource.spec.enrichment.hosts`, `ChangeSource.spec.alsoPostTo`
  - secure: `ChangeSource.secure.signingSecret`, `ChangeSource.secure.previousSigningSecret`, `ChangeSource.secure.enrichmentToken`
  - status: `ChangeSource.status.deletedAt`, `ChangeSource.status.previousSecretExpiresAt`, `ChangeSource.status.secretCreatedAt`, `ChangeSource.status.lastDeliveryAt`, `ChangeSource.status.lastTestEventId`, `ChangeSource.status.heldDeliveries`
- [X] T008 Define `apps/changeevents/kinds/manifest.cue` (group `changeevents.grafana.app`, version `v0alpha1`, kind `ChangeSource` plural `changesources`, namespaced) and `apps/changeevents/kinds/config.cue`. Declare the custom routes from contracts/changesource-api.md and contracts/changes-api.md with request/response schemas, so the OpenAPI spec and RTK client include them:
  - source subresources: `secret`, `test`, `held`, `replay`, `postabletargets`
  - namespace routes: `changes`, `changes/{eventId}`, `changes/{eventId}/raw`, `changes/coverage`, `inboundsources`, `inboundsources/{ownerOrgId}/{sourceUID}`
  - `ingest` is a connector subresource registered in Go (T026), not a manifest route
- [X] T009 Run `make gen-apps` (or `make -C apps/changeevents generate`) and commit the generated Go types under `apps/changeevents/pkg/apis/changeevents/v0alpha1/` and the manifest output

### Domain model (pure Go, no Grafana-internal imports)

- [X] T010 [P] Define the normalised event model in `apps/changeevents/pkg/events/model.go`:
  - `ChangeEvent` with fields `data-model.md` `ChangeEvent.id`, `ChangeEvent.kind`, `ChangeEvent.time`, `ChangeEvent.timeEnd`, `ChangeEvent.message`, `ChangeEvent.deploymentId`, `ChangeEvent.labels`, `ChangeEvent.links`, `ChangeEvent.commits`, `ChangeEvent.repositoryUrl`, `ChangeEvent.author`, `ChangeEvent.source`, `ChangeEvent.format`, `ChangeEvent.test`, `ChangeEvent.rawRef`, `ChangeEvent.enrichment`, `ChangeEvent.notes`, `ChangeEvent.receivedAt`
  - `CommitRef` (`data-model.md` `CommitRef.sha` and its other fields)
  - `EnrichmentState` (`data-model.md` `EnrichmentState.status`)
  - a `Normalize()` method that enforces the caps on `ChangeEvent.message`, `ChangeEvent.deploymentId`, `ChangeEvent.links` (also drops non-`http`/`https` URLs), `ChangeEvent.commits` and `ChangeEvent.notes`, and validates `CommitRef.sha`
  - ULID generation for `ChangeEvent.id`
- [X] T011 [P] Implement label merging in `apps/changeevents/pkg/ingest/labels.go`: `MergeLabels(defaults, delivery)`. The delivery wins on conflicts, `change_*` keys from either side are dropped, and the `data-model.md` `ChangeEvent.labels` limits apply. Dropped keys add a `ChangeEvent.notes` entry such as "3 labels dropped (limit 32)" (FR-018, FR-020)
- [X] T012 [P] Implement tag building in `apps/changeevents/pkg/ingest/tags.go`: `BuildTags(event, sourceUID)` returns `change`, `change_kind:<kind>`, `service:<v>`, `env:<v>` and `change_source:<uid>`, normalised as in contracts/annotation-event.md "Columns". It also asserts that the JSON of all tags stays within a `tagsLength` argument (R7)
- [X] T013 [P] Implement annotation encoding in `apps/changeevents/pkg/events/annotation.go`: `EncodeData(event)` produces the versioned `data.changeEvent` document from contracts/annotation-event.md (version 1, ≤ 60 KB). It never includes the ingest key, ingest URL, `metadata.name`, namespace, secrets or headers. `DecodeData` reads it back
- [X] T014 [P] Implement the one-line `text` rendering in `apps/changeevents/pkg/events/text.go`, following the pattern and verb table in contracts/annotation-event.md "Text rendering" (≤ 1 KB, missing parts omitted)
- [X] T015 [P] Unit tests in `apps/changeevents/pkg/events/model_test.go`, `apps/changeevents/pkg/events/annotation_test.go` and `apps/changeevents/pkg/events/text_test.go`:
  - caps and truncation with `…`
  - non-http link dropping
  - round trip of `data`
  - forbidden fields absent
  - size stays under 60 KB with maximal inputs
  - each verb in the text table
- [X] T016 [P] Unit tests in `apps/changeevents/pkg/ingest/labels_test.go` and `apps/changeevents/pkg/ingest/tags_test.go`:
  - delivery overrides default `env`
  - `change_*` keys dropped from both sides
  - the 32-key limit adds a note
  - `:`, `,` and control characters replaced
  - 100-rune truncation
  - worst-case tags fit in 500 characters

### App, dependencies and admission

- [X] T017 Define the injected dependency interfaces in `apps/changeevents/pkg/app/deps.go`, so `apps/changeevents` has no Grafana-internal imports:
  - `AnnotationStore` (Save/Update/Find for one org)
  - `KVStore` (Get/Set/Del/Keys by org+namespace)
  - `SilenceStore` (exactly as in research R10)
  - `SecretDecrypter`
  - `PermissionChecker` (HasChangeSourcesWrite(ctx, userUID, orgID))
  - `OrgLookup` (Exists/Name)
  - `Clock`
  - a `Config` struct mirroring `ChangeEventsSettings`
- [X] T018 [P] Implement metrics in `apps/changeevents/pkg/metrics.go`: a `NewMetrics(reg prometheus.Registerer)` using `promauto.With(reg)` that registers every collector in research R17 with the exact names and bounded label values listed there. No source, org or user labels. Follow `contribute/backend/instrumentation.md`
- [X] T019 Implement mutating admission in `apps/changeevents/pkg/app/mutate.go` on create:
  - generate `data-model.md` `ChangeSource.spec.ingestKey` from `crypto/rand`; reject client-supplied values in validation
  - default `ChangeSource.spec.state`, `ChangeSource.spec.allowUnsignedArgoCD` (based on `ChangeSource.spec.type`) and `ChangeSource.spec.quietDuringDeploys.windowMinutes`
  - lowercase `ChangeSource.spec.enrichment.hosts`
- [X] T020 Implement validating admission in `apps/changeevents/pkg/app/validate.go`. Return `422 Invalid` with field causes, plus the specific status codes in contracts/changesource-api.md "Specific failures":
  - the constraints for `data-model.md` `ChangeSource.spec.title` (409 on case-insensitive duplicate via a namespace list), `ChangeSource.spec.type` (immutable), `ChangeSource.spec.ingestKey` (immutable), `ChangeSource.spec.defaultLabels`, `ChangeSource.spec.linkedDashboards`, `ChangeSource.spec.linkedFolders`, `ChangeSource.spec.quietDuringDeploys.windowMinutes`, `ChangeSource.spec.enrichment.hosts` and the structural rules of `ChangeSource.spec.alsoPostTo` (owning org excluded, no duplicates, org exists via `OrgLookup`)
  - the per-namespace limit from `data-model.md` §1 "Limits" (403 with the contract message; deleted sources count)
  - reject `secure.signingSecret` / `secure.previousSigningSecret` from non-service identities with 400 "signing secrets are generated; use the secret subresource" (`ChangeSource.secure.signingSecret`, `ChangeSource.secure.previousSigningSecret`)
  - the target-org permission check (US5), state transitions (US6) and provisioned read-only rule (US7) are added later
- [X] T021 [P] Unit tests for admission in `apps/changeevents/pkg/app/mutate_test.go` and `apps/changeevents/pkg/app/validate_test.go`:
  - ingestKey generated, 22 chars, unique, client value rejected, immutable
  - `allowUnsignedArgoCD` default per type
  - each field limit in T020
  - duplicate title (case-insensitive) → 409
  - limit reached → 403, and 0 = unlimited
  - windowMinutes 0/121 → 422
  - user-supplied signing secret → 400
- [X] T022 Implement the app in `apps/changeevents/pkg/app/app.go` with `simple.NewApp`: register the `ChangeSource` kind with the mutator (T019) and validator (T020), and accept the dependencies from T017 through the app config

### Grafana wiring

- [X] T023 Create the installer in `pkg/registry/apps/changeevents/register.go`, copying `pkg/registry/apps/shorturl/register.go`:
  - `RegisterAppInstaller` adapts Grafana services to the T017 interfaces: `annotations.Repository`, `kvstore.KVStore`, `decrypt.DecryptService`, `accesscontrol.Service.SearchUserPermissions`, `org.Service`, `cfg.ChangeEvents`, `prometheus.Registerer`
  - declare fixed roles `fixed:changesources:reader` and `fixed:changesources:writer`, granted to `Admin`, with `DeclareFixedRoles` (contracts/changesource-api.md "RBAC")
  - the `SilenceStore` adapter is wired in T099
- [X] T024 Register the installer in `pkg/registry/apps/apps.go` and `pkg/registry/apps/wireset.go`, gated on `grafana.changeEvents` at startup like the other flag-gated apps. Run `make gen-go` and commit `pkg/server/wire_gen.go`
- [X] T025 [P] Add the `changeevents.grafana.app` → `changesources` entry to `pkg/services/authz/rbac/mapper.go`, copying the `playlist.grafana.app` entry: get/list/watch → `changesources:read`; create/update/patch/delete → `changesources:write`; subresources `secret`, `test`, `replay` → write; `held`, `postabletargets` → read (research R13). Add cases to `pkg/services/authz/rbac/mapper_test.go`
- [X] T026 [P] Create the anonymous authn client in `pkg/services/authn/clients/changeevents.go`, copying `pkg/services/authn/clients/provisioning.go`. `Test()` matches only `POST /apis/changeevents.grafana.app/v0alpha1/namespaces/{ns}/changesources/{name}/ingest/{key}`. `Authenticate()` returns an anonymous identity with `AuthenticatedBy: authn.ClientChangeEvents`. Add the `ClientChangeEvents` constant in `pkg/services/authn/authn.go` and register the client in `pkg/services/authn/authnimpl/registration.go`
- [X] T027 [P] Unit tests for the authn client in `pkg/services/authn/clients/changeevents_test.go`: it matches the ingest path only; GET, other subresources and other groups are not matched
- [X] T028 [P] Add the "Change events" admin nav item under Administration → Plugins and data in `pkg/services/navtree/navtreeimpl/admin.go`, URL `/admin/change-events`, shown only when `grafana.changeEvents` is on and the user has `changesources:read` (research R16)
- [X] T029 Implement the per-instance source cache in `apps/changeevents/pkg/ingest/sourcecache.go`. Key `(namespace, name)`, invalidated on informer events, with a 10 s TTL safety net (research R6). It exposes `Get(ns, name)` and decrypts candidate secrets on demand through `SecretDecrypter`

### Generated frontend client

- [X] T030 Add `...createAPIConfig('changeevents', 'v0alpha1')` to `packages/grafana-api-clients/src/scripts/generate-rtk-apis.ts`. Run `pnpm generate-apis` and commit `packages/grafana-openapi/src/apis/changeevents.grafana.app-v0alpha1.json` and the generated RTKQ client
- [X] T031 Create `public/app/api/clients/changeevents/v0alpha1/index.ts`, wrapping the generated API with `enhanceEndpoints`: tag types `ChangeSource`, `Changes`, `InboundSource`, with list/detail invalidation on create, update, patch, secret, replay and inbound delete
- [X] T032 Update the OpenAPI snapshot for the new group under `pkg/tests/apis/openapi_snapshots/` by running `go test ./pkg/tests/apis/ -run TestIntegrationOpenAPIs` with snapshot regeneration as documented in `pkg/tests/apis/openapi_test.go`

**Checkpoint**: Foundation ready. The `ChangeSource` CRUD API exists behind the flag with validation and RBAC. User story work can begin.

---

## Phase 3: User Story 1 - Connect a CI/CD tool and see changes arrive (Priority: P1) 🎯 MVP

**Goal**: An Org Admin creates a source and gets an ingest URL plus a one-time secret. Every supported, correctly authenticated delivery becomes an org-wide `change` annotation within seconds. Bad signatures are rejected and unsupported events are acknowledged and dropped.

**Independent Test**: Create a source of each type and send a valid sample delivery for each format. Confirm an annotation is stored with the expected kind, message, labels, commit reference and tags. Confirm an unsigned or badly signed delivery returns 401 and writes nothing (quickstart.md scenarios 1–3).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T033 [P] [US1] Add fixture deliveries to `apps/changeevents/pkg/ingest/formats/testdata/`, one JSON file per row of contracts/ingest-api.md "Mapping":
  - GitHub: deployment; deployment_status in_progress, success, failure and inactive; push to the default branch and to another branch; release published; ping; star; form-encoded `payload=`
  - GitLab: Deployment Hook running, success and failed; Push Hook; Release Hook
  - Argo CD: each trigger, `kind: rollback`, missing trigger
  - Generic: valid, missing `kind`, bad `time`, string and object `commits`
- [X] T034 [P] [US1] Unit tests for detection in `apps/changeevents/pkg/ingest/formats/detect_test.go`: the four-step order from contracts/ingest-api.md "Format detection", including a GitHub header that wins over an `app` body, and an Argo CD User-Agent
- [X] T035 [P] [US1] Table-driven mapping tests in `apps/changeevents/pkg/ingest/formats/github_test.go`, `gitlab_test.go`, `argocd_test.go` and `generic_test.go`, using the T033 fixtures. For each row assert kind, deploymentId, repositoryUrl, commits, added labels, message, author and links, or "ignored". Malformed JSON → a parse error
- [X] T036 [P] [US1] Unit tests for authentication in `apps/changeevents/pkg/ingest/auth_test.go`, using `testing/synctest`:
  - GitHub HMAC valid/invalid/missing
  - GitLab token
  - Generic valid; `t` 301 s in the past or future → reject; 299 s → accept
  - Argo CD with `allowUnsignedArgoCD` on (no header needed) and off (`X-Grafana-Token` required)
  - format spoofing: an `app` body sent to a GitHub source with no signature → 401
  - no secret yet → every signed format fails
  - previous secret accepted only while `now < previousSecretExpiresAt`
- [X] T037 [P] [US1] Unit tests for rate limiting in `apps/changeevents/pkg/ingest/ratelimit_test.go`, using `testing/synctest`: 600/min with burst 60 per source; one source over the limit does not affect another; the LRU bound evicts old buckets
- [X] T038 [P] [US1] Unit tests for the ingest handler in `apps/changeevents/pkg/ingest/handler_test.go`, with fakes for the source cache, queue and metrics. Cover every response row in contracts/ingest-api.md "Responses" and the processing order:
  - wrong key, unknown source and flag off → identical 404
  - disabled → 410 with nothing enqueued
  - 1 MB + 1 byte → 413
  - 429 with `Retry-After`
  - 401 before parse
  - 400 on malformed JSON
  - ignored → 202
  - queue full → 503 with `Retry-After: 5`
  - error bodies never echo request content
  - exactly one info log line without body or headers
- [X] T039 [P] [US1] Unit tests for the worker in `apps/changeevents/pkg/ingest/worker_test.go`, with fake `AnnotationStore` and `KVStore`:
  - one org-wide annotation (empty dashboard UID, user 0) with tags, `text` and `data`
  - raw body stored at kvstore `changeevents.raw` under the event ID, without headers (`data-model.md` `ChangeEvent.rawRef`)
  - `lastDeliveryAt` updated at most once a minute (`data-model.md` `ChangeSource.status.lastDeliveryAt`)
  - lag metric observed
- [X] T040 [P] [US1] Integration test `TestIntegrationChangeEventsIngest` in `pkg/tests/apis/changeevents/ingest_test.go`, using `apis.NewK8sTestHelper` with the flag on:
  - create a source, then call `secret`, then send a signed GitHub `deployment` delivery → 202, and the annotation appears via `/api/annotations?tags=change`
  - wrong signature → 401 and no annotation
  - `star` → 202 ignored
  - `test` subresource → the event has `data.changeEvent.test=true`
  - Generic `labels.env=staging` overrides the default `env` and keeps `team`
  - a Viewer gets 403 on `changesources` create and the `secret` subresource
- [X] T041 [P] [US1] Integration test `TestIntegrationChangeEventsSourceCRUD` in `pkg/tests/apis/changeevents/crud_test.go`:
  - create/get/list/update
  - GET never returns secure values
  - duplicate title → 409
  - limit → 403 (set `max_sources_per_org` low in the test config)
  - window out of range → 422
  - `type` change → 422
  - `secret` returns 64 hex chars with `Cache-Control: no-store`
  - the flag off → the group is absent

### Implementation for User Story 1

- [X] T042 [P] [US1] Implement format detection in `apps/changeevents/pkg/ingest/formats/detect.go`, following contracts/ingest-api.md "Format detection". It sets `data-model.md` `Delivery.format` and `Delivery.formatEvent`
- [X] T043 [P] [US1] Implement the GitHub mapper in `apps/changeevents/pkg/ingest/formats/github.go`, following the GitHub table in contracts/ingest-api.md "Mapping". Form-encoded `payload=` bodies are decoded after verification. `ChangeEvent.kind`, `ChangeEvent.deploymentId`, `ChangeEvent.commits` and `ChangeEvent.links` are set per `data-model.md`
- [X] T044 [P] [US1] Implement the GitLab mapper in `apps/changeevents/pkg/ingest/formats/gitlab.go`, following the GitLab table in contracts/ingest-api.md "Mapping"
- [X] T045 [P] [US1] Implement the Argo CD mapper in `apps/changeevents/pkg/ingest/formats/argocd.go`, following the Argo CD table in contracts/ingest-api.md "Mapping": the trigger is read from the body; the `kind: rollback` override; default `service=app.metadata.name`; template `labels`
- [X] T046 [P] [US1] Implement the Generic mapper and schema validation in `apps/changeevents/pkg/ingest/formats/generic.go`, following contracts/ingest-api.md "Generic format body". `kind` must be one of the `data-model.md` `ChangeEvent.kind` values and `message` is required. `time` accepts RFC3339 or epoch ms. `commits` accepts strings or objects
- [X] T047 [US1] Implement authentication in `apps/changeevents/pkg/ingest/auth.go`. Per-format checks follow contracts/ingest-api.md "Authentication", over the candidate set (`data-model.md` `ChangeSource.secure.signingSecret`, `ChangeSource.secure.previousSigningSecret` gated by `ChangeSource.status.previousSecretExpiresAt`), using `hmac.Equal` and `subtle.ConstantTimeCompare` only. The Argo CD path honours `ChangeSource.spec.allowUnsignedArgoCD` and never relaxes checks for other formats. Make T036 pass
- [X] T048 [P] [US1] Implement per-source token buckets in `apps/changeevents/pkg/ingest/ratelimit.go` using `golang.org/x/time/rate`. Key by source UID, use an LRU-bounded map copied from `pkg/registry/apis/provisioning/webhooks/ratelimit.go`, and set the limit from `Config.MaxDeliveriesPerMinutePerSource` with burst 60. Make T037 pass
- [X] T049 [US1] Implement the bounded queue and worker pool in `apps/changeevents/pkg/ingest/queue.go` and `apps/changeevents/pkg/ingest/worker.go`:
  - capacity 10,000 and 8 workers (research R6); `TryEnqueue` returns false when full
  - for each job: `MergeLabels`, `BuildTags`, `EncodeData`, render `text`, `AnnotationStore.Save` into the owning org as the service identity, store the raw body (`data-model.md` §7 raw delivery body)
  - observe `grafana_change_events_worker_lag_seconds` and `grafana_change_events_queue_depth`
  - write `ChangeSource.status.lastDeliveryAt` with per-instance coalescing
  - the target-org list is a function so US5 can extend it; enrichment (US3) and windows (US4) attach as post-write hooks
  - make T039 pass
- [X] T050 [US1] Implement the transport-agnostic ingest handler in `apps/changeevents/pkg/ingest/handler.go`. It runs steps 1–10 of contracts/ingest-api.md "Processing order" in order, with `http.MaxBytesReader` (`data-model.md` `Delivery.body`), constant-time `ingestKey` compare, flag check through an injected evaluator, state check, rate limit, detect, auth, parse, map and enqueue, and the exact JSON responses. Deleted-state holding is a hook filled in US6. Increment `grafana_change_events_deliveries_total{format,result}`, observe `grafana_change_events_delivery_duration_seconds`, and write one `Info` line from logger `change-events.ingest` with only the fields in contracts/provisioning-and-config.md "Logs". Make T038 pass
- [X] T051 [US1] Implement the `ingest` connector subresource in `pkg/registry/apps/changeevents/ingest_connector.go`, copying `pkg/registry/apis/provisioning/webhooks/webhook.go`. It is POST only (405 otherwise). `Authorize()` returns `DecisionAllow` only for resource `changesources` with subresource `ingest`. Switch to `identity.WithServiceIdentityContext(ctx, orgID, identity.WithServiceIdentityName("change-events"))` and delegate to the T050 handler. The flag is evaluated with `openfeature.NewDefaultClient()` per request
- [X] T052 [US1] Implement the `secret` connector subresource (first creation) in `pkg/registry/apps/changeevents/secret_connector.go`. Generate 32 bytes from `crypto/rand`, hex-encoded (`data-model.md` `ChangeSource.secure.signingSecret`). Write it as a secure value as the service identity and set `ChangeSource.status.secretCreatedAt`. Return `{"secret", "previousValidUntil": null}` with `Cache-Control: no-store` (contracts/changesource-api.md). Rotation is added in US6
- [X] T053 [US1] Implement the `test` connector subresource in `pkg/registry/apps/changeevents/test_connector.go`:
  - build the sample delivery for `spec.type` (contracts/changesource-api.md "send test event") and sign it with the current secret
  - serve it in-process through the T050 handler, with an unexported context key that sets `data-model.md` `ChangeEvent.test`; it cannot be set over HTTP
  - set `ChangeSource.status.lastTestEventId`
  - return the handler's result
- [X] T054 [US1] Start and stop the worker pool, source cache informer and rate limiter from the installer in `pkg/registry/apps/changeevents/register.go` (a background service with graceful drain on shutdown). Pass the `[annotations] tags_length` setting to `BuildTags`
- [X] T055 [US1] Create the hourly background job runner in `pkg/registry/apps/changeevents/jobs.go`. Its first job deletes `changeevents.raw` entries older than `[annotations.api] max_age` (90 days when unlimited), or whose annotation is gone in every target org (`data-model.md` §7). Later stories add jobs. Add `pkg/registry/apps/changeevents/jobs_test.go` using `testing/synctest`

### Frontend for User Story 1 (PR F1)

- [X] T056 [P] [US1] Add routes `/admin/change-events`, `/admin/change-events/new` and `/admin/change-events/edit/:name` in `public/app/routes/routes.tsx`, gated by `useFlagGrafanaChangeEvents` / `getFeatureFlagClient()` and `changesources:read`, loaded lazily from `public/app/features/change-events/pages/`
- [X] T057 [P] [US1] Implement label helpers in `public/app/features/change-events/utils/labels.ts`: parse and format `key=value` pairs, and validate client-side against `data-model.md` `ChangeSource.spec.defaultLabels`, including rejecting `change_*` keys
- [X] T058 [P] [US1] Implement `SetupInstructions` in `public/app/features/change-events/components/SetupInstructions.tsx`. Show per-type steps for GitHub, GitLab, Argo CD (including the default notification template with the `app` object and `trigger` field) and Generic (the `X-Grafana-Signature` scheme with a shell example), each with copy buttons for the ingest URL (`root_url` + ingest path)
- [X] T059 [P] [US1] Implement `SecretOnceModal` in `public/app/features/change-events/components/SecretOnceModal.tsx`. It shows the secret with a copy button and a warning that it will not be shown again. The secret is held only in component state and never in Redux or the RTK cache
- [X] T060 [P] [US1] Implement `SendTestEvent` in `public/app/features/change-events/components/SendTestEvent.tsx`. It calls the `test` subresource, polls `GET changes/{eventId}` for up to 10 s, then shows arrived, failed or timeout
- [X] T061 [US1] Implement `SourceForm` in `public/app/features/change-events/components/SourceForm.tsx` with react-hook-form:
  - fields for `data-model.md` `ChangeSource.spec.title`, `ChangeSource.spec.type` (disabled on edit), `ChangeSource.spec.defaultLabels`, `ChangeSource.spec.linkedDashboards`, `ChangeSource.spec.linkedFolders` (dashboard/folder pickers), and `ChangeSource.spec.allowUnsignedArgoCD`, with the FR-022 explanation that turning it on makes the URL a secret
  - map API 409/403/422 causes to field errors
  - layout with `Stack`/`Box`; all text via `@grafana/i18n`
- [X] T062 [US1] Implement `SourceEditPage` in `public/app/features/change-events/pages/SourceEditPage.tsx`. In new mode it creates the source, calls `secret` and opens `SecretOnceModal`, then shows the ingest URL, `SetupInstructions` and `SendTestEvent`. In edit mode it shows the same without the secret. It is read-only when the user lacks `changesources:write`
- [X] T063 [US1] Implement `SourcesListPage` in `public/app/features/change-events/pages/SourcesListPage.tsx`. It lists sources showing title, type, state and `status.lastDeliveryAt`, with a "New source" button gated by `changesources:write` and an empty state
- [X] T064 [P] [US1] Frontend tests in `public/app/features/change-events/pages/SourceEditPage.test.tsx`, `public/app/features/change-events/pages/SourcesListPage.test.tsx` and `public/app/features/change-events/components/SendTestEvent.test.tsx`, using MSW handlers in `public/app/features/change-events/mocks/handlers.ts`:
  - the create flow shows the secret once and the ingest URL
  - a duplicate title shows the field error
  - per-type instructions render
  - send test reports arrival
  - a Viewer sees no create button

**Checkpoint**: User Story 1 works on its own. Deliveries become annotations, visible through the existing annotations API.

---

## Phase 4: User Story 2 - See changes on dashboards and in the Changes drawer (Priority: P1)

**Goal**: Changes appear as dashboard markers through the built-in Changes annotation, in a Changes drawer (dashboards and Explore), in an event detail with raw delivery and Copy as curl, and on the alert rule detail page. All of this requires only annotation read permission.

**Independent Test**: Seed change events directly (or with Generic deliveries). As a Viewer, open a dashboard with a `service` variable, the drawer, Explore and an alert rule page. Confirm the right events appear for the right service and time range, unlabelled events follow the covering rule, Copy as curl is hidden, and removing `annotations:read` hides everything (quickstart.md scenario 4).

### Tests for User Story 2 ⚠️

- [X] T065 [P] [US2] Unit tests for the timeline filter in `apps/changeevents/pkg/events/filter_test.go`:
  - OR across `service`, `env`, `kind` and `sourceUID` values
  - covering rule: an unlabelled event is included when the source has no links, or `dashboardUID` is linked, or sits in a linked folder; otherwise excluded
  - `q` matching is case-insensitive over message, author, commit and PR titles and label values
  - newest first
  - `limit` and `continue`
- [X] T066 [P] [US2] Integration test `TestIntegrationChangeEventsRead` in `pkg/tests/apis/changeevents/read_test.go`:
  - `GET changes` as a Viewer returns seeded events filtered by service, env and time
  - `changes/{id}` returns the full data document
  - `changes/{id}/raw` returns the exact body
  - `changes/coverage` reports linked dashboards
  - a cross-org namespace → 403
  - a user without `annotations:read` → 403
  - a Viewer gets 403 on `GET changesources`
  - the existing `/api/annotations?tags=change&tags=service:payments-api` still returns the events (FR-021)

### Backend implementation for User Story 2

- [X] T067 [P] [US2] Implement the timeline filter in `apps/changeevents/pkg/events/filter.go`: in-memory OR filtering, the covering rule (FR-018, research R15) using `data-model.md` `ChangeSource.spec.linkedDashboards` and `ChangeSource.spec.linkedFolders` plus an injected folder-ancestry resolver, the `q` search (≤ 200 chars), sorting, `limit` (default 100, max 500) and an opaque continuation token. Make T065 pass
- [X] T068 [US2] Implement the read routes in `pkg/registry/apps/changeevents/routes_changes.go`, following contracts/changes-api.md:
  - authorize `annotations:read` on `annotations:type:organization` in the namespace's org; any other org → 403
  - `GET changes` calls `annotations.Repository.Find` with the caller's identity (`Tags=["change"]`, `Type="annotation"`, ≤ 5,000 rows) and returns `ChangeEventSummary`, with `to − from` ≤ 90 days
  - `GET changes/{eventId}`
  - `GET changes/{eventId}/raw` resolves the annotation in `{ns}` first, then reads `data-model.md` `ChangeEvent.rawRef`, with `Content-Disposition: inline`, or 410 when cleaned up
  - `GET changes/coverage?dashboardUID=` requires dashboard read
  - make T066 pass

### Frontend implementation for User Story 2 (PR F2)

- [X] T069 [P] [US2] Add `GrafanaAnnotationType.Changes = 'changes'` and the `GrafanaChangesAnnotationQuery` interface (contracts/changes-api.md) to `public/app/plugins/datasource/grafana/types.ts`
- [X] T070 [US2] Handle `type: 'changes'` annotation queries in `public/app/plugins/datasource/grafana/datasource.ts`:
  - interpolate `service`/`env` with `templateSrv`, expanding multi-value variables into repeated params
  - call `GET changes` with `from`/`to` from the range and `dashboardUID` from the scene
  - map items to annotation events with `text`, tags, time and `color: purple`
  - add tests in `public/app/plugins/datasource/grafana/datasource.test.ts`
- [X] T071 [P] [US2] Add the Changes query editor (service, env, kinds multi-select, free-text `q`) in `public/app/plugins/datasource/grafana/components/ChangesAnnotationEditor.tsx` and wire it into the existing annotation editor for the Grafana datasource
- [X] T072 [P] [US2] Create the shared built-in definition helper in `public/app/features/change-events/utils/builtInChangesAnnotation.ts`. `getChangesAnnotation({hasEnvVariable, enabled})` returns the JSON from contracts/changes-api.md "Grafana datasource annotation query type". `shouldEnableChanges({isNew, linked})` returns `true` for new dashboards or linked ones (research R15)
- [X] T073 [US2] Add the built-in Changes annotation for v1 dashboards in `public/app/features/dashboard/state/DashboardModel.ts`, only when the flag is on, the dashboard has a `service` variable and no Changes annotation exists yet. It uses T072, plus `GET changes/coverage` for existing dashboards. Add tests in `public/app/features/dashboard/state/DashboardModel.test.ts` for: no `service` variable → unchanged; new → enabled; existing and unlinked → disabled; linked → enabled
- [X] T074 [US2] Add the same built-in Changes annotation logic for v2 and scene dashboards in `public/app/features/dashboard-scene/serialization/transformSaveModelSchemaV2ToScene.ts` and `public/app/features/dashboard-scene/serialization/transformSaveModelToScene.ts`, next to `getGrafanaBuiltInAnnotation`, using T072. Add cases to `public/app/features/dashboard-scene/serialization/transformSaveModelSchemaV2ToScene.test.ts`
- [X] T075 [P] [US2] Implement `useChangesTimeline` in `public/app/features/change-events/hooks/useChangesTimeline.ts` (RTKQ `GET changes` with time range, service, env, `q` debounced 300 ms, and continuation) and `useCanManageSource` in `public/app/features/change-events/hooks/useCanManageSource.ts`. `useCanManageSource` is true only when the current org equals `data.source.ownerOrgId` and `GET changesources` for the source UID succeeds (contracts/changes-api.md "Copy as curl")
- [X] T076 [P] [US2] Implement the curl builder in `public/app/features/change-events/utils/curl.ts`, following contracts/changes-api.md "Copy as curl": a single-quoted heredoc, the format event header, and a signature placeholder header chosen by format. It never includes a secret or signature. Add tests in `public/app/features/change-events/utils/curl.test.ts`, including a body containing `EOF` and single quotes
- [X] T077 [P] [US2] Implement `RawDeliveryView` in `public/app/features/change-events/components/RawDeliveryView.tsx`. It fetches `changes/{id}/raw` and pretty-prints the JSON as text (never HTML), handles 410, and falls back to plain text for non-JSON bodies
- [X] T078 [P] [US2] Implement `CopyAsCurl` in `public/app/features/change-events/components/CopyAsCurl.tsx`. It renders only when `useCanManageSource` is true, and builds the command with T076 from the fetched source and raw body
- [X] T079 [US2] Implement `ChangeEventDetail` in `public/app/features/change-events/components/ChangeEventDetail.tsx`. It shows the message, author, commits with PR links and +/−, labels, source title, received time, the enrichment status and errors (`data-model.md` `EnrichmentState.status`), `ChangeEvent.notes`, the test badge, **View raw delivery** (T077) and **Copy as curl** (T078). All text is escaped, and only `http`/`https` links are rendered
- [X] T080 [US2] Implement `ChangesTimeline` in `public/app/features/change-events/components/ChangesTimeline.tsx`. It is a presentational, newest-first list with kind icons, the free-text filter, a "load more" control, and a click that opens `ChangeEventDetail`. Props: time range, services, envs, dashboardUID (optional)
- [X] T081 [US2] Add the deep-link route `/changes/:eventId` (the target of silence comment links, US4) in `public/app/routes/routes.tsx`, rendering `public/app/features/change-events/pages/ChangeEventPage.tsx` (wraps `ChangeEventDetail`, requires annotation read)
- [X] T082 [US2] Implement the dashboard Changes drawer:
  - a `ChangesDrawer` scene object in `public/app/features/dashboard-scene/scene/changes/ChangesDrawer.tsx` that renders `<Drawer>` with `ChangesTimeline`, fed by the dashboard's `service`/`env` variable values and time range
  - register it as the `changes` overlay in `public/app/features/dashboard-scene/scene/dashboardViewRegistry.ts`, copying the share drawer pattern
  - add a toolbar button next to the time picker in `public/app/features/dashboard-scene/scene/DashboardControls.tsx` (and the new-toolbar actions), gated by the flag
- [X] T083 [US2] Add a "Changes" `ToolbarButton` to `public/app/features/explore/ExploreToolbar.tsx`, gated by the flag. It opens a `Drawer` with `ChangesTimeline` for the Explore time range, without variable filters
- [X] T084 [US2] Implement `RuleChanges` in `public/app/features/alerting/unified/components/rule-viewer/RuleChanges.tsx` ("Changes in the last 6h", queried with the rule's `service` label and `from=now-6h`) and render it in the `RuleViewer.tsx` sidebar next to `<Details>` when the flag is on and the rule has a `service` label. Follow `public/app/features/alerting/unified/AGENTS.md`
- [X] T085 [P] [US2] Frontend tests using the `frontend-testing-strategy` skill and MSW:
  - `public/app/features/change-events/components/ChangesTimeline.test.tsx`: order, filter and detail opening
  - `public/app/features/change-events/components/ChangeEventDetail.test.tsx`: Copy as curl hidden for a Viewer and shown for a manager; a raw view with a script-like body renders as text; `javascript:` links not rendered
  - `public/app/features/dashboard-scene/scene/changes/ChangesDrawer.test.tsx`: variables passed to the query
  - `public/app/features/alerting/unified/components/rule-viewer/RuleChanges.test.tsx`: shown only with a `service` label, using RBAC fixtures

**Checkpoint**: MVP complete (B1 + F1 + F2). User Stories 1 and 2 work end to end.

---

## Phase 5: User Story 3 - Commit and PR context on every marker (Priority: P2)

**Goal**: Events that reference commits are enriched with the commit title, author, diff stat and PR/MR number and title. Requests go only to allowed hosts, with a cache and redacted errors.

**Independent Test**: Send an event referencing a public github.com commit and one on a listed self-managed host; enrichment fields are filled. Send one with an unlisted host; no request is made and a note appears. A provider error shows a truncated, redacted message. Ten events for one commit cause one provider call (quickstart.md scenario 5).

### Tests for User Story 3 ⚠️

- [X] T086 [P] [US3] Unit tests for the host allow-list in `apps/changeevents/pkg/enrichment/hosts_test.go`:
  - `github.com` → `https://api.github.com`
  - `gitlab.com` → `https://gitlab.com/api/v4`
  - a listed host keeps the repo URL's scheme, host and port plus `/api/v3` or `/api/v4`
  - an unlisted host → `not_allowed`
  - provider choice by source type, with Generic and Argo CD trying GitLab then GitHub
  - the token is attached only for the type's public provider or a listed host
- [X] T087 [P] [US3] Unit tests for the providers and cache in `apps/changeevents/pkg/enrichment/github_test.go`, `gitlab_test.go`, `cache_test.go` and `redact_test.go`, using `httptest.Server` and `testing/synctest`:
  - commit and PR responses parsed
  - a 403 body over 2 KB is truncated and the token value replaced with `[REDACTED]`
  - a cross-host redirect is not followed
  - 10 s timeout → `timeout`
  - 10 concurrent lookups of one commit → one server hit (singleflight)
  - a success is cached for 24 h; an error for 5 min
  - more than 20 commits → only the first 20 are looked up

### Implementation for User Story 3

- [X] T088 [P] [US3] Implement the host allow-list and provider selection in `apps/changeevents/pkg/enrichment/hosts.go`, using `data-model.md` `ChangeSource.spec.enrichment.hosts` and `ChangeSource.spec.type` (FR-031, FR-032)
- [X] T089 [P] [US3] Implement redaction in `apps/changeevents/pkg/enrichment/redact.go`: truncate to 2 KB and replace every token value with `[REDACTED]` (`data-model.md` `EnrichmentResult.error`)
- [X] T090 [P] [US3] Implement the GitHub provider in `apps/changeevents/pkg/enrichment/github.go` (`GET /repos/{o}/{r}/commits/{sha}` and `.../pulls`) and the GitLab provider in `apps/changeevents/pkg/enrichment/gitlab.go` (`GET /projects/{id}/repository/commits/{sha}` and `.../merge_requests`). Both use an injected `*http.Client` with a 10 s timeout and a same-host `CheckRedirect` that otherwise returns `http.ErrUseLastResponse` (research R11)
- [X] T091 [US3] Implement the cache in `apps/changeevents/pkg/enrichment/cache.go`: a 10,000-entry in-memory LRU in front of kvstore org 0, namespace `changeevents.enrichment`, with key and TTLs per `data-model.md` `EnrichmentResult.fetchedAt`, plus per-key `singleflight`
- [X] T092 [US3] Implement the orchestrator in `apps/changeevents/pkg/enrichment/enricher.go`:
  - `Enrich(ctx, source, event)` handles the first 20 commits, fills `data-model.md` `CommitRef` fields and `ChangeEvent.author` from the head commit, and sets `ChangeEvent.enrichment` (`EnrichmentState.status`: `skipped` when disabled or there are no commits) and the `ChangeEvent.notes` "Host x not allowed for enrichment"
  - increment `grafana_change_events_enrichment_requests_total{provider,result}`
  - log errors at `Debug`, already redacted
- [X] T093 [US3] Attach enrichment as a post-write hook in `apps/changeevents/pkg/ingest/worker.go`. After the annotation is saved, call `Enrich` when `Config.EnrichmentEnabled`, then update `text` and `data` of the annotation in every target org with `AnnotationStore.Update`. The event stays visible while enrichment is pending
- [X] T094 [US3] Wire the enrichment HTTP client from `httpclient.Provider` and the enrichment-token decryption (`data-model.md` `ChangeSource.secure.enrichmentToken`) in `pkg/registry/apps/changeevents/register.go`
- [X] T095 [P] [US3] Add the enrichment hosts list and write-only enrichment token fields (show "configured" when a reference exists, with a replace action) to `public/app/features/change-events/components/SourceForm.tsx`, validating against `data-model.md` `ChangeSource.spec.enrichment.hosts`. Extend `public/app/features/change-events/pages/SourceEditPage.test.tsx`
- [X] T096 [US3] Integration test `TestIntegrationChangeEventsEnrichment` in `pkg/tests/apis/changeevents/enrichment_test.go`. It points a listed host at an `httptest.Server`, checks the annotation `data` gets PR and commit fields, and checks that an unlisted host gets a note and no request

**Checkpoint**: Markers and event details carry commit and PR context. Stories 1–2 are unaffected when enrichment is off.

---

## Phase 6: User Story 4 - Quiet during deploys (Priority: P2)

**Goal**: When enabled on a source, `deploy.started` with a deployment ID and `service` label opens a silence (extended by repeats, capped at 2 h). `deploy.finished`/`deploy.failed` closes it immediately.

**Independent Test**: Enable the setting. Send `deploy.started`, then `deploy.started` again, then `deploy.finished` with the same deployment ID. Confirm the silence is created, extended and expired. Confirm there is no silence without `service`, without a deployment ID, or with the setting off (quickstart.md scenario 6).

### Tests for User Story 4 ⚠️

- [X] T097 [P] [US4] Unit tests in `apps/changeevents/pkg/windows/windows_test.go` with a fake `SilenceStore` and `KVStore`, using `testing/synctest`. Cover every transition in `data-model.md` §4:
  - off → no silence
  - missing `service` or deploymentId → no silence plus a note
  - matchers exclude `change_*`
  - comment and `createdBy` text
  - a repeated start extends to now + w, never beyond receipt + 2 h
  - a manually expired silence → a new silence on the next start
  - finish/fail expire it and delete the record
  - finish with no window → no-op
  - the same deploymentId from another source does not close it
  - natural expiry with cleanup deleting the record

### Implementation for User Story 4

- [X] T098 [US4] Implement deploy windows in `apps/changeevents/pkg/windows/windows.go`:
  - store records in kvstore `changeevents.windows` keyed per `data-model.md` §4, with fields `DeployWindow.silenceId`, `DeployWindow.deploymentId`, `DeployWindow.openedAt`, `DeployWindow.endsAt` (also capped in code at last start + 2 h, SC-004) and `DeployWindow.eventId`
  - `OnEvent(ctx, source, event, orgIDs)` handles each transition per org through `SilenceStore`, using `ChangeSource.spec.quietDuringDeploys.enabled` and `ChangeSource.spec.quietDuringDeploys.windowMinutes`
  - silence comment `Created by change source <title> for deployment <id> — <root_url>/changes/<eventId>` and `createdBy = "Change Events"`
  - `ExpireAll(ctx, sourceUID, orgIDs)` for US6/US5
  - make T097 pass
- [X] T099 [US4] Provide the `SilenceStore`. Adapt `*notifier.MultiOrgAlertmanager` (from `AlertNG.MultiOrgAlertmanager`) in `pkg/registry/apps/changeevents/silences.go` and inject it in `register.go`. If that causes an import cycle, add `ProvideSilenceStore(ng *AlertNG)` in `pkg/services/ngalert/changeevents_silences.go` instead. Run `make gen-go`
- [X] T100 [US4] Call `windows.OnEvent` from the worker in `apps/changeevents/pkg/ingest/worker.go` for every target org right after the annotation write. Record created silences in `data.changeEvent.silences` and skip notes in `data-model.md` `ChangeEvent.notes`, then update the annotation
- [X] T101 [US4] Add the stale-window cleanup job (delete records with `endsAt < now`) and recompute `grafana_change_events_deploy_windows_open` in `pkg/registry/apps/changeevents/jobs.go`. Extend `jobs_test.go` with synctest cases
- [X] T102 [P] [US4] Add the "Quiet during deploys" section to `public/app/features/change-events/components/SourceForm.tsx`: an enable switch and window minutes validated against `data-model.md` `ChangeSource.spec.quietDuringDeploys.windowMinutes`, with help text explaining that the `service` label and deployment ID are required. Extend `public/app/features/change-events/pages/SourceEditPage.test.tsx`
- [X] T103 [US4] Integration test `TestIntegrationChangeEventsDeployWindows` in `pkg/tests/apis/changeevents/windows_test.go`, using the real Grafana Alertmanager. Run start → silence active with the exact matchers and comment, start again → extended, finish → expired. A start without `service` → no silence

**Checkpoint**: Deploy windows work for single-org sources.

---

## Phase 7: User Story 6 - Source lifecycle: rotate, disable, delete, restore (Priority: P2)

**Goal**: Rotate the secret with a 24 h grace period. Disable (410) and delete (deliveries held, nothing written), with open silences expired. Restore with replay or discard of held deliveries. Purge after retention.

**Independent Test**: Rotate; both secrets work, and only the new one after 24 h (synctest). Disable/delete → no events or silences. Restore → history kept, held count shown, replay keeps the original received time. DELETE on an active source → 409 (quickstart.md scenario 8).

### Tests for User Story 6 ⚠️

- [X] T104 [P] [US6] Unit tests in `apps/changeevents/pkg/app/validate_test.go` and `apps/changeevents/pkg/app/mutate_test.go` for state transitions:
  - → deleted sets `deletedAt`; restore clears it
  - restore after retention → 422
  - `DELETE` when `state != deleted` → 409 "move the source to Recently deleted first"
- [X] T105 [P] [US6] Unit tests in `apps/changeevents/pkg/ingest/held_test.go`:
  - a deleted source with valid auth → `202 {"status":"held"}`, nothing enqueued
  - a deleted source with bad auth → 401 and nothing held
  - only allow-listed headers stored
  - the cap drops the oldest record and increments `grafana_change_events_held_deliveries_dropped_total`
  - replay re-detects the format from stored headers without re-authenticating and keeps `receivedAt`
- [X] T106 [P] [US6] Integration test `TestIntegrationChangeEventsLifecycle` in `pkg/tests/apis/changeevents/lifecycle_test.go`:
  - rotate → both secrets 202
  - disable → 410 and open windows expired
  - delete → held 202, no annotation or silence
  - `held` count; restore + replay → annotation with the original time; discard → count 0
  - DELETE when active → 409; DELETE when deleted → 200, then ingest 404, and existing annotations remain
  - the purge job removes sources past retention (set retention in test config, drive the job directly)

### Implementation for User Story 6

- [X] T107 [US6] Extend admission in `apps/changeevents/pkg/app/validate.go` and `apps/changeevents/pkg/app/mutate.go` with the `data-model.md` §1 state machine for `ChangeSource.spec.state` and `ChangeSource.status.deletedAt`: allowed transitions, restore only within `Config.DeletedRetentionDays`, and k8s `DELETE` only from `deleted` (409 otherwise). Make T104 pass
- [X] T108 [US6] Add rotation to `pkg/registry/apps/changeevents/secret_connector.go`. When a secret exists, move it to `data-model.md` `ChangeSource.secure.previousSigningSecret`, set `ChangeSource.status.previousSecretExpiresAt` to now + 24 h, and return `previousValidUntil`. Rotation is audited as the `secret` subresource request
- [X] T109 [US6] Implement held deliveries in `apps/changeevents/pkg/ingest/held.go`. Store records in kvstore `changeevents.held` with the key, value and cap from `data-model.md` §2 (held delivery record, `Delivery.formatHeaders` allow-list only), and maintain `ChangeSource.status.heldDeliveries`. Fill the deleted-state hook in `apps/changeevents/pkg/ingest/handler.go`. Add `Replay(ctx, source)` (re-detect, map, enqueue with the original `receivedAt` as `ChangeEvent.time`) and `Discard`. Make T105 pass
- [X] T110 [US6] Implement the `held` (GET) and `replay` (POST `{action}`) connector subresources in `pkg/registry/apps/changeevents/replay_connector.go`, following contracts/changesource-api.md. `replay` is allowed only when `state=active`, and both actions delete the records
- [X] T111 [US6] Add a `ChangeSource` reconciler in `apps/changeevents/pkg/app/reconciler.go`. On a transition to `disabled` or `deleted`, call `windows.ExpireAll` for the owning org and every `alsoPostTo` org. Invalidate the source cache on every event. Register it in `apps/changeevents/pkg/app/app.go`
- [X] T112 [US6] Add jobs to `pkg/registry/apps/changeevents/jobs.go`:
  - a secret sweep that clears `previousSigningSecret` after `previousSecretExpiresAt`
  - a purge that issues `DELETE` as the service identity for sources with `deletedAt < now − deleted_retention_days`, removing secure values and the kvstore records in `changeevents.held`, `changeevents.windows` and `changeevents.inbound`
  Extend `jobs_test.go` with synctest cases
- [X] T113 [P] [US6] Add row actions to `public/app/features/change-events/pages/SourcesListPage.tsx` and `SourceEditPage.tsx`: Disable/Enable, Delete (move to Recently deleted, with a confirm explaining that deliveries are held), and Rotate secret (confirm → `SecretOnceModal` showing `previousValidUntil`)
- [X] T114 [P] [US6] Implement `RecentlyDeletedPage` in `public/app/features/change-events/pages/RecentlyDeletedPage.tsx` (list where `spec.state=deleted`, with client-side filtering as fallback, showing days until purge) and `RestoreDialog` in `public/app/features/change-events/components/RestoreDialog.tsx` (restore, then show the `held` count with Replay/Discard). Add the `/admin/change-events/deleted` route in `public/app/routes/routes.tsx`
- [X] T115 [P] [US6] Frontend tests in `public/app/features/change-events/pages/RecentlyDeletedPage.test.tsx` and `public/app/features/change-events/components/RestoreDialog.test.tsx`: restore → held count shown → replay calls `replay` with `{action:"replay"}`; rotate shows the new secret once

**Checkpoint**: Safe operation and incident response (spec goal 5) are in place.

---

## Phase 8: User Story 5 - One source feeding many orgs (Priority: P3)

**Goal**: A source can "Also post to" other orgs. Events and deploy windows are written to each org. Adding a target requires source-management permission there. Target-org admins can see and remove inbound sources. Fan-out survives the configuring user leaving.

**Independent Test**: A source in org A also posts to B and C. One delivery → events (and silences if enabled) in A, B and C. A user lacking rights in C cannot add C. B's admin sees the inbound source and removes B (quickstart.md scenario 7).

### Tests for User Story 5 ⚠️

- [X] T116 [P] [US5] Unit tests in `apps/changeevents/pkg/app/validate_test.go`:
  - a newly added org where the requester lacks `changesources:write` → 403 with the contract message
  - already-present org IDs are not re-checked
  - the service identity is exempt
  - an org admin passes
- [X] T117 [P] [US5] Unit tests in `apps/changeevents/pkg/ingest/worker_test.go` for fan-out:
  - an annotation in each target org with identical labels and the same event ID
  - a deleted target org is skipped and others still written
  - a write failure in one org does not block others
  - windows opened in each org
- [X] T118 [P] [US5] Integration test `TestIntegrationChangeEventsFanOut` in `pkg/tests/apis/changeevents/fanout_test.go`:
  - Admin in orgs 1 and 2 sets `alsoPostTo: [2]` → a delivery creates annotations in both
  - a Viewer in org 2 → PATCH 403, and `postabletargets` excludes org 2
  - org 2 `GET inboundsources` lists the source; DELETE removes 2 from `alsoPostTo` and expires org 2 windows
  - after removing the configuring user from all orgs, deliveries still fan out

### Implementation for User Story 5

- [X] T119 [US5] Add the target-org permission check to `apps/changeevents/pkg/app/validate.go` on create and update for `data-model.md` `ChangeSource.spec.alsoPostTo`. Only newly added IDs are checked, through `PermissionChecker` (`SearchUserPermissions` with prefix `changesources:`), and service identities are exempt (FR-036). Make T116 pass
- [X] T120 [US5] Extend the target-org function in `apps/changeevents/pkg/ingest/worker.go` to the owning org first, then each `alsoPostTo` org that still exists (`OrgLookup.Exists`). Each org write runs in its own service-identity context with isolated errors, and `windows.OnEvent` receives all written orgs. Make T117 pass
- [X] T121 [US5] Implement the `postabletargets` subresource (item and collection form `-`) in `pkg/registry/apps/changeevents/postabletargets.go`. It lists the user's orgs from `org.Service.GetUserOrgList`, filtered to those with `changesources:write`, excluding the owning org (contracts/changesource-api.md)
- [X] T122 [US5] Maintain the inbound index in `apps/changeevents/pkg/app/reconciler.go`: kvstore `changeevents.inbound` in each target org, with key and fields per `data-model.md` §6 (`InboundSource.ownerOrgId`, `InboundSource.ownerOrgName`, `InboundSource.sourceName`, `InboundSource.title`, `InboundSource.type`, `InboundSource.labels`, `InboundSource.state`). Add or update entries for current targets. Remove entries for removed targets (and purge) and call `windows.ExpireAll` for those orgs
- [X] T123 [US5] Implement `GET inboundsources` and `DELETE inboundsources/{ownerOrgId}/{sourceUID}` in `pkg/registry/apps/changeevents/routes_inbound.go`, following contracts/changesource-api.md "Inbound sources". Reads require `changesources:read` in `{ns}`. Delete requires `changesources:write` in `{ns}`, then as the service identity patches the owner's `alsoPostTo` to remove this org and expires this org's windows
- [X] T124 [P] [US5] Add the "Also post to" multi-select to `public/app/features/change-events/components/SourceForm.tsx`, fed by `GET changesources/{name|-}/postabletargets`. Already-present orgs the user cannot manage show as read-only chips. Map the 403 cause to a field error
- [X] T125 [P] [US5] Implement `InboundSourcesTab` in `public/app/features/change-events/pages/InboundSourcesTab.tsx` (list showing owner org, title, type, labels and state, with a Remove confirm) and add it as a tab on `SourcesListPage.tsx`
- [X] T126 [P] [US5] Frontend tests in `public/app/features/change-events/pages/InboundSourcesTab.test.tsx` and extend `SourceEditPage.test.tsx`: the picker lists only postable orgs; Remove calls DELETE and refreshes the list

**Checkpoint**: Multi-org fan-out works with authorisation and revocation.

---

## Phase 9: User Story 7 - Manage sources as code (Priority: P3)

**Goal**: Server admins provision sources from YAML files for any org. Provisioned sources are read-only for users. The HTTP API covers full lifecycle management with audit (the Terraform provider change lives in its own repository and is out of scope).

**Independent Test**: Put a provisioning file for org 3 in place and start Grafana. The source exists with the file's settings, carries the provisioned annotations, is read-only in UI and API (403 "source is provisioned"), and its `alsoPostTo` is accepted (quickstart.md scenario 9).

### Tests for User Story 7 ⚠️

- [X] T127 [P] [US7] Unit tests in `pkg/services/provisioning/changesources/reader_test.go` and `applier_test.go`, with YAML fixtures in `pkg/services/provisioning/changesources/testdata/`:
  - parse `changeSources` and `deleteChangeSources`
  - `$__env{}` expansion
  - signing secret < 32 chars → file error
  - create if missing; update only when changed; secret updated only when different
  - `deleteChangeSources` → `state: deleted`
  - one invalid file does not block others
- [X] T128 [P] [US7] Unit tests in `apps/changeevents/pkg/app/validate_test.go`: a source with `grafana.app/managedBy=classic-file-provisioning` rejects update, patch, delete, `secret` and `replay` from non-service identities with 403 "source is provisioned"; service-identity writes, including `secure.signingSecret`, are allowed
- [X] T129 [P] [US7] Integration test `TestIntegrationChangeEventsProvisioning` in `pkg/tests/apis/changeevents/provisioning_test.go`. Provision a file for a second org, start the server, and check that the source exists with its settings, annotations and accepted `alsoPostTo`. A user PATCH → 403. A delivery signed with the provisioned secret → 202

### Implementation for User Story 7

- [X] T130 [US7] Add the provisioned read-only rule and the provisioning secret exception to `apps/changeevents/pkg/app/validate.go`. Service identities may set `data-model.md` `ChangeSource.secure.signingSecret`; this task narrows the canonical rule to require ≥ 32 chars only for that path. Apply the same check in the `secret` and `replay` connectors in `pkg/registry/apps/changeevents/secret_connector.go` and `replay_connector.go`. Make T128 pass
- [X] T131 [P] [US7] Implement the YAML types and reader in `pkg/services/provisioning/changesources/types.go` and `pkg/services/provisioning/changesources/reader.go`, following contracts/provisioning-and-config.md "Provisioning file". Use the existing provisioning `values` helpers for `$__env{}`. Validate `orgId` exists
- [X] T132 [US7] Implement the applier in `pkg/services/provisioning/changesources/applier.go`. Using the App Platform client as the service identity in each `orgId` namespace, create or update idempotently with `utils.ManagerProperties` (`grafana.app/managedBy: classic-file-provisioning`, `grafana.app/managerId: changesources`), set secure values only when changed, and apply `deleteChangeSources` as `state: deleted`. Log validation errors per file
- [X] T133 [US7] Call the change sources provisioner from `pkg/services/provisioning/provisioning.go` after datasources and before alerting, only when `grafana.changeEvents` is enabled. Add the constructor dependency and run `make gen-go`
- [X] T134 [P] [US7] Add `conf/provisioning/changesources/sample.yaml`, the commented example from contracts/provisioning-and-config.md
- [X] T135 [P] [US7] Show a "Provisioned" badge on provisioned sources and make the form read-only for them (hide save, rotate, delete and replay) in `public/app/features/change-events/pages/SourcesListPage.tsx` and `SourceEditPage.tsx`. Extend `SourceEditPage.test.tsx`
- [X] T136 [US7] Extend `pkg/tests/apis/changeevents/crud_test.go` with full API lifecycle checks for FR-002 / Story 7 scenario 2: create, update, rotate, delete and restore with a service account token holding `fixed:changesources:writer`; 403 without it

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, i18n, end-to-end coverage, performance and security checks across all stories.

- [X] T137 [P] Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`
- [X] T138 [P] Write the E2E spec `e2e-playwright/various-suite/change-events.spec.ts` with the flag on: create a Generic source, send a test event, open a dashboard with a `service` variable, open the Changes drawer and see the event, then open the detail and the raw view
- [X] T139 [P] Write the user documentation under `docs/sources/setup-grafana/configure-grafana/change-events/` (`_index.md`, plus per-tool setup pages for GitHub, GitLab, Argo CD and Generic signing, Quiet during deploys, multi-org, lifecycle and provisioning), following `docs/AGENTS.md`. Add the `[change_events]` reference to `docs/sources/setup-grafana/configure-grafana/_index.md`
- [X] T140 [P] Write a benchmark and load test in `apps/changeevents/pkg/ingest/handler_bench_test.go` checking that the synchronous path stays well under 150 ms p99. Record the quickstart.md scenario 11 results (50 rps for 2 minutes) in the PR description
- [X] T141 Security pass across `apps/changeevents/` and `pkg/registry/apps/changeevents/`:
  - grep for logging of bodies, headers, secrets or tokens
  - check that every secret and signature comparison is constant-time
  - confirm annotation `data` never carries the ingest key, URL, name or namespace (add an assertion to `annotation_test.go` if missing)
  - check that rendered text and links are escaped in the frontend
- [X] T142 Run `make lint-go`, `pnpm typecheck`, `pnpm lint` and `pnpm prettier:write`, and fix the findings in changed files
- [X] T143 Run every command in quickstart.md "Automated checks" and walk through manual scenarios 1–10. Fix any failures before requesting human review (no `git push` without approval, AGENTS.md "Human Review Gates")

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User stories (Phases 3–9)**: All depend on Foundational.
- **Polish (Phase 10)**: Depends on the stories being shipped.

### User Story Dependencies

| Story | Depends on | Notes |
|---|---|---|
| US1 (P1) | Foundational | MVP backbone: ingest, secret, test, admin pages |
| US2 (P1) | Foundational | Backend read routes can be built and tested with seeded annotations. The live `test` flow and E2E need US1 |
| US3 (P2) | US1 (worker post-write hook, T049) | Frontend display is already in US2 (T079) |
| US4 (P2) | US1 (worker, T049) | Silence comment link targets the US2 route (T081) |
| US6 (P2) | US1 (handler hook T050, secret connector T052) and US4 (`windows.ExpireAll`, T098) | Reconciler window expiry needs US4 |
| US5 (P3) | US1 (worker target orgs) and US4 (windows per org) | Reconciler file shared with US6 (T111 before T122) |
| US7 (P3) | Foundational. The secret exception touches connectors from US1 and US6 (T052, T108, T110) | |

### Within Each User Story

- Write tests first and confirm they fail.
- Order: pure domain packages (`apps/changeevents/pkg/...`), then Grafana wiring (`pkg/registry/apps/changeevents/...`), then frontend.
- Run code generation (`make gen-apps`, `make gen-go`, `make gen-feature-toggles`, `pnpm generate-apis`, `make i18n-extract`) right after the change that needs it.
- Shared files are edited in sequence, never in parallel:
  - `worker.go`: T049 → T093 → T100 → T120
  - `validate.go`: T020 → T107 → T119 → T130
  - `SourceForm.tsx`: T061 → T095 → T102 → T124
  - `jobs.go`: T055 → T101 → T112
  - `reconciler.go`: T111 → T122
  - `register.go`: T023 → T054 → T094 → T099

### Parallel Opportunities

- **Setup**: T003, T004 and T005 in parallel.
- **Foundational**:
  - After T009: T010–T016 (pure model files), T018, T025, T026–T027 and T028 in parallel.
  - T030–T031 (frontend client) run alongside the backend wiring once T009 is done.
- **US1**: T033–T041 (tests) all in parallel. Then T042–T046 (one mapper per file) and T048 in parallel. Frontend T056–T060 in parallel with all backend work.
- **US2**: Backend T067–T068 run alongside frontend T069, T071, T072 and T075–T078.
- **Across stories**: once US1's T049 and T050 exist, US3 (enrichment package T086–T092) and US4 (windows package T097–T098) can be built in parallel by different people, because they live in separate packages.
- **Polish**: T137–T140 in parallel.

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "Fixture deliveries in apps/changeevents/pkg/ingest/formats/testdata/"
Task: "Detection tests in apps/changeevents/pkg/ingest/formats/detect_test.go"
Task: "Mapping tests in apps/changeevents/pkg/ingest/formats/{github,gitlab,argocd,generic}_test.go"
Task: "Auth tests (synctest) in apps/changeevents/pkg/ingest/auth_test.go"
Task: "Rate limit tests in apps/changeevents/pkg/ingest/ratelimit_test.go"
Task: "Integration test in pkg/tests/apis/changeevents/ingest_test.go"

# Launch all format mappers together:
Task: "GitHub mapper in apps/changeevents/pkg/ingest/formats/github.go"
Task: "GitLab mapper in apps/changeevents/pkg/ingest/formats/gitlab.go"
Task: "Argo CD mapper in apps/changeevents/pkg/ingest/formats/argocd.go"
Task: "Generic mapper in apps/changeevents/pkg/ingest/formats/generic.go"

# Frontend in parallel with backend:
Task: "SetupInstructions in public/app/features/change-events/components/SetupInstructions.tsx"
Task: "SecretOnceModal in public/app/features/change-events/components/SecretOnceModal.tsx"
Task: "SendTestEvent in public/app/features/change-events/components/SendTestEvent.tsx"
```

## Parallel Example: User Story 2

```bash
Task: "Timeline filter in apps/changeevents/pkg/events/filter.go"
Task: "Changes annotation type in public/app/plugins/datasource/grafana/types.ts"
Task: "Curl builder in public/app/features/change-events/utils/curl.ts"
Task: "RawDeliveryView in public/app/features/change-events/components/RawDeliveryView.tsx"
Task: "useChangesTimeline / useCanManageSource hooks in public/app/features/change-events/hooks/"
```

## Parallel Example: User Stories 3 and 4

```bash
Task: "Enrichment host allow-list in apps/changeevents/pkg/enrichment/hosts.go"
Task: "GitHub/GitLab providers in apps/changeevents/pkg/enrichment/{github,gitlab}.go"
Task: "Deploy windows in apps/changeevents/pkg/windows/windows.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational. This is critical and blocks every story.
3. Complete Phase 3 (US1). **Stop and validate** with quickstart.md scenarios 1–3: deliveries become annotations visible through `/api/annotations?tags=change`.
4. Complete Phase 4 (US2). **Stop and validate** with quickstart.md scenario 4.
5. MVP = backend PR B1 + frontend PRs F1 and F2 (plan "Delivery slicing"). Ship behind `grafana.changeEvents`.

### Incremental Delivery

| Step | Phase / story | PR | Validate with |
|---|---|---|---|
| 1 | US3 enrichment | B2 (backend) + T095 in F2/F3 | quickstart.md scenario 5 |
| 2 | US4 deploy windows | B3, then the form section in F3 | scenario 6 |
| 3 | US6 lifecycle | B3 + F3 | scenario 8 |
| 4 | US5 multi-org | B3 + F3 | scenario 7 |
| 5 | US7 provisioning | B4 | scenario 9 |
| 6 | Polish | — | quickstart.md in full, limits (scenario 10), performance (scenario 11) |

### Parallel Team Strategy

1. The whole team completes Setup and Foundational together.
2. Then split the work:
   - **Developer A**: US1 backend (ingest).
   - **Developer B**: US1 frontend, then US2 frontend.
   - **Developer C**: US2 backend read routes, then US3 enrichment.
3. After US1's worker lands:
   - **Developer A**: US4, then US6.
   - **Developer C**: US5, then US7.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- The [Story] label maps each task to a user story for traceability.
- Each user story can be completed and tested on its own.
- Verify that tests fail before implementing.
- Commit after each task or logical group, and stop at any checkpoint to validate the story on its own.
- **Decisions made in this step** (no stakeholder available):
  - The event deep link used in silence comments is a new frontend route, `/changes/:eventId` (T081). The plan referenced `<grafana_url>/…/changes/<eventId>` without naming a route.
  - The ingest handler lives in `apps/changeevents/pkg/ingest/handler.go` (transport-agnostic, unit-testable), and `pkg/registry/apps/changeevents/ingest_connector.go` adapts it. The plan lists only the connector file.
  - Phases follow spec priority, so US6 (P2) comes before US5 (P3). Story labels keep the spec numbering.
  - Changes to the Terraform provider are out of scope, because they belong in the provider repository (plan "Deferred"). T136 covers the API surface that the provider uses.
- **Decisions made during implementation** (no stakeholder available):
  - Interfaces to Grafana services live in the leaf package `apps/changeevents/pkg/deps` and metrics in `apps/changeevents/pkg/metrics`, so the domain packages never import `pkg/`. Route logic lives in the app module (`pkg/app/operations.go`, `changes.go`, `targets.go`, `jobs.go`); the files in `pkg/registry/apps/changeevents/` are thin HTTP adapters.
  - The ingest connector is added by wrapping the installer's `InstallAPIs`, because App SDK kind routes cannot carry the `{key}` path segment. `metav1.Status` is registered in the group's scheme so that OpenAPI generation can resolve the connector's response type.
  - The `changesources` authorizer evaluates `changesources:read` / `changesources:write` with `accesscontrol.AccessControl`, the same as the custom routes. The RBAC mapper entries are still registered for remote authz and service identities (`changeevents.grafana.app:*` is in the service identity token permissions).
  - Users cannot create a source that is already marked as provisioned. The per-org source limit counts deleted sources until they are purged.
  - Ingest returns 503 (with `Retry-After`) when it cannot decrypt secrets or look up a source.
  - The raw-delivery cleanup checks at most 500 orphaned keys per run and only checks the owner org.
  - The provisioning integration test provisions into org 1, because the second test org does not exist yet when provisioning runs at startup. Multi-org `alsoPostTo` provisioning is covered by the applier unit tests.
  - The E2E spec skips itself when the backend change-events API is not registered. The shared e2e server config (`scripts/grafana-server/custom.ini`) does not enable `grafana.changeEvents`, so the feature cannot change other suites.
  - The benchmark (T140) reports p99 for the synchronous path in-process (`BenchmarkHandlerProcessParallel`, about 15 µs/op and p99 under 10 ms on a 16-core runner). The 50 rps HTTP scenario in quickstart 11 is still a manual step for the PR description.
  - T143: all automated Go checks in quickstart.md were run. The manual scenarios and the Playwright run need a live server and are left to human review.
