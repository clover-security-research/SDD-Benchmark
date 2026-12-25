# Phase 0 Research: Change Events

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

All open technical questions from the plan are resolved below. Each entry gives the decision, the rationale, and the alternatives considered. Items marked **Verify in tasks** are repository facts I did not fully check. They are decisions, but the implementation has to confirm them before coding starts.

## 1. Where source configuration is stored

**Decision**: Three SQL tables (`change_source`, `change_source_secret`, `change_deploy_window`) plus `change_event_detail`, migrated through `pkg/services/sqlstore/migrations/`. No new App SDK app.

**Rationale**:
- Source lifecycle is a state machine (active, disabled, deleted, purged), with a 30-day soft delete and restore (FR-027, FR-028). Name uniqueness covers deleted rows too (Edge Cases). Both are straightforward in an sqlstore transaction.
- Secrets have to be stored apart from anything annotation readers can read (FR-015). A separate table makes this a structural guarantee, not a field-level filter.
- Existing annotation and alerting code already uses sqlstore migrations with the three-database matrix (`pkg/services/sqlstore/migrations/annotation_mig.go`, `alert_mig.go`).

**Alternatives considered**:
- **App SDK kind (`apps/annotation`-style)**: gives a Kubernetes-style API and Terraform and provisioning for free. Rejected for now: the kind's spec and status would have to exclude secrets, and soft delete with a per-org name rule would need custom handling in the adapter. The annotation app's own store (`apps/annotation/pkg/app/*postgres*`) shows how heavy that path is. Recorded as a review item; it can move later because the domain service sits behind an interface.
- **Annotation rows for source config**: rejected. Annotation `data` is readable by every annotation reader, which violates FR-015 and SC-007.
- **In-memory or file-only sources**: rejected. Sources must survive restart and be editable in the UI (FR-002).

**Verify in tasks**: exact `sqlstore` migration helper names and the index syntax that works on all three databases for the uniqueness rules (see data-model.md).

## 2. Where change events are stored and read

**Decision**: Each stored event is an annotation row in each target org (`pkg/services/annotations`, via the existing `Repository.Save`/`SaveMany`), with tag `change` and label tags such as `service:payments-api`, `env:prod`, and `source:<sourceUID>`. Raw body, labels, commit references, enrichment result and enrichment error live in `change_event_detail`, keyed by annotation ID.

**Rationale**:
- Markers on dashboards, the Changes drawer and the Explore search by `change` tag (FR-010, FR-012) reuse the annotation query path. Annotation read permission is the existing one, so no new grant is needed (FR-043).
- Keeping the raw body and enrichment out of the annotation row keeps the annotation list response small and keeps the raw delivery readable only through the detail endpoint.
- The `source:<sourceUID>` tag is a non-secret identifier. Argo CD's credential is never a tag (see decision 4).

**Alternatives considered**:
- **A separate events table plus a custom query endpoint for all reads**: rejected. It would duplicate the annotation permission model and the dashboard integration.
- **Storing the body in annotation `data`**: rejected. `data` is returned by every annotation list call, so raw bodies would leak through list responses.

**Constraint found**: The annotation tag limit (`ErrBaseTagLimitExceeded` in `pkg/services/annotations/annotations.go`) applies. Events are capped at 20 labels, and tag values are validated at ingest, so the limit cannot be reached by a delivery.

**Verify in tasks**: whether `Repository.SaveMany` is needed for multi-org fan-out or whether one `Save` per org is clearer, and whether annotation rows can carry a `dashboard_uid` of nil for org-wide events. Org-wide events must appear on every dashboard whose service filter the source covers (FR-009), so the Changes query must not depend on `dashboard_uid`.

## 3. How the Changes annotation matches a dashboard's service (FR-009, FR-013)

**Decision**: The built-in Changes annotation on dashboards is a Grafana-datasource annotation query of a new type (`changes`). Its backend handler `GET /api/change-events` queries the annotation repository by the `change` tag and time range, then filters in Go by the dashboard's `service` and `env` variables. An event with no `service` label matches every dashboard service.

**Rationale**: The annotation tag-match semantics in `ItemQuery` are AND or OR across all tags, so "service equals X, or event has no service label" cannot be expressed in one tag query. The time range keeps the candidate set bounded, and filtering in Go over that set is cheap.

**Alternatives considered**:
- **Write a `service:*` wildcard tag on unlabelled events**: rejected. It needs a query that matches `service:X` OR `service:*` with AND across other tags, which `matchAny` cannot express.
- **Filter in SQL with a new annotation repository method**: possible, and the right move if volume grows. Deferred because the candidate set is bounded by time range and it adds a change to a shared repository.

**Verify in tasks**: the shape of `public/app/plugins/datasource/grafana` annotation query types and whether adding a type needs changes in `packages/grafana-schema` (`make gen-cue`).

## 4. Argo CD ingest credential (FR-015; spec Assumptions "Argo CD credential exposure")

**Decision**: Each source has at most one active Argo CD credential, which is a 256-bit random value encoded as base64url. The delivery URL is `POST /api/change-events/v1/argocd/{credential}`. The server stores a SHA-256 hash for lookup (unique index) and an encrypted copy, so source readers can see it again. Argo CD deliveries are accepted only on this URL. The source UID is never part of the Argo CD path.

**Rationale**: The URL is the only credential Argo CD can send without a signing secret in its own configuration. Hashing alone would stop source readers from copying the URL after creation, which FR-041 and US4 require. Encrypting alone would make lookup need a decrypt on every request. Hash-for-lookup plus encryption-for-display gives both. Because the credential has 256 bits of entropy, a plain SHA-256 index is enough. A slow KDF is not needed.

**Alternatives considered**:
- **Source UID in the Argo CD path**: rejected. The UID is in annotation tags, which every annotation reader can see, so the URL would be readable by Viewers (FR-015).
- **Signed header only**: rejected. Argo CD notification templates cannot sign requests without a secret in their configuration, which FR-015 forbids.
- **Rotating Argo CD credential with a 24-hour overlap**: out of scope. FR-003 covers only the signing secret. Recorded as a possible follow-up.

**Logging rule**: The URL path is never logged for Argo CD deliveries. Logs record the source UID resolved from the credential, the format and the result (FR-039). The Go HTTP access log must be checked for the credential path, and may need to redact it. **Verify in tasks** how the request logger in `pkg/middleware` records paths and whether a redaction hook already exists.

## 5. Signing and format authentication (FR-005, FR-014, FR-016)

**Decision**: One signing secret per source (plus a 24-hour previous secret after rotation). Each format uses its native mechanism:
- **GitHub**: `X-Hub-Signature-256` is HMAC-SHA256 over the raw body with the secret, compared in constant time.
- **GitLab**: `X-Gitlab-Token` is compared with the secret in constant time (GitLab's native secret token).
- **Generic**: `X-Change-Events-Timestamp` (Unix seconds) and `X-Change-Events-Signature: v1=<hex>`, where the signature is HMAC-SHA256 over `timestamp + "." + body`. Timestamps more than 5 minutes old or in the future are rejected as replays.
- **Argo CD**: no signature. Authentication is the credential in the URL (decision 4).

**Format detection order** follows FR-005 exactly: GitHub event header, then GitLab event header, then `User-Agent` prefix `argocd-notifications` or a top-level JSON `app` object, else Generic.

**Rationale**: Each format's own mechanism keeps the sender's setup to pasting a secret, as US1 requires. The previous-secret overlap follows FR-003 for every mechanism, so a rotation does not break any of them.

**Alternatives considered**: One HMAC scheme for all formats. Rejected because GitHub and GitLab would then need a custom sender, which breaks the no-scripts goal (SC-001).

**Verify in tasks**: the exact GitHub and GitLab header names and event names against their current documentation, and a parsing test for each recorded payload fixture.

## 6. Ingest pipeline, ordering and back-pressure (FR-036, FR-037, FR-038, Edge Cases)

**Decision**: The ingest handler parses, authenticates, applies the rate limit, checks the body size (5 MiB), and enqueues the delivery into a bounded in-memory queue. It returns `202 Accepted` immediately. Workers are sharded by `(sourceUID, deploymentID)`. Deliveries with no deployment ID go to a shard chosen by source UID. Within a shard, order is arrival order. A full queue returns `503 Service Unavailable` with `Retry-After`, and the rejection is counted in metrics.

**Rationale**: The 150 ms p99 target (SC-003) rules out database writes on the request path. Sharding by deployment gives the ordering that the `deploy.started` then `deploy.finished` pair needs, without a lock across the whole pool. It also keeps "two deliveries with the same `deployment_id` at the same moment" to one window (Edge Cases).

**Known trade-off (accepted risk)**: Accepted deliveries that are still in memory are lost on a crash or restart. This is the cost of meeting FR-036. Mitigation: the queue is short and drains in under 5 s (FR-037), and the crash window is logged. A durable outbox is the alternative if the risk is not acceptable; it would add a write to the request path. **Review item.**

**Alternatives considered**:
- **Synchronous write before 202**: rejected. It breaks SC-003 under database load.
- **External queue (Kafka, NATS)**: rejected. Adds infrastructure that Grafana does not run.

**Rate limit**: An in-process token bucket per source UID, sized to 600/min by default. The bucket is per instance. In an HA deployment the effective limit is N × 600/min. This is recorded in the plan as an approximation.

**Verify in tasks**: how existing background services are registered (`registry.BackgroundService`) and whether the worker pool can use the existing service lifecycle for graceful drain.

## 7. Deploy windows and silences (FR-018 to FR-022, Edge Cases)

**Decision**: Windows are stored in `change_deploy_window` with a unique key `(org_id, source_uid, deployment_id)`. A `deploy.started` either inserts a window or, if one is open, sets `ends_at = now + window` and updates the silence. The silence is created through `MultiOrgAlertmanager.CreateSilence` in each target org, and its ID is stored. `deploy.finished` or `deploy.failed` expires the window by setting the silence's end time to now through `UpdateSilence`. The silence stays listed on the Silences page with its comment `Created by change source <name> for deployment <id>` and a link to the event.

**Rationale**: Expiring a silence (setting its end) rather than deleting it keeps the history visible on the Silences page, which matches FR-022 and the US5 wording "silence expires immediately". The unique key makes concurrent `deploy.started` safe even across instances.

**Alternatives considered**:
- **Delete the silence on finish**: rejected. Removes history and the link.
- **Keep windows in memory**: rejected. Loses windows on restart and breaks FR-020 and FR-021.

**Missing Alertmanager**: If the target org has no Alertmanager configured, the event is still stored. The silence error is written into `change_event_detail.silence_error` (Edge Cases).

**Silence matchers**: The event's labels, excluding Grafana's internal change labels (`source`, `kind`, `change`) (FR-018). Labels with empty values are dropped.

**Verify in tasks**: `CreateSilence` on `MultiOrgAlertmanager` takes an org ID and a `models.Silence`. Confirm that a silence created by a background identity passes the silence access check, or call the store below the authorization layer as a service path.

## 8. Enrichment (FR-029 to FR-035)

**Decision**: After an event is stored, enrichment runs in a separate worker queue. Each commit reference (up to 20 per event) is looked up in a cache keyed by `(host, repository, commit)` with a 24-hour TTL. On a miss, the provider client calls the REST API for the commit and the associated PR or MR. The client has a 10 s timeout and does not follow redirects. Requests go only to hosts on the allowlist (`github.com`, `gitlab.com`, plus instance configuration). Non-success responses store the first 2 KB of the body as `enrichment_error`.

**Rationale**: Enrichment is slow and external, so it must never block the event (Edge Cases). Caching per commit meets SC-010. Restricting redirects and hosts meets FR-031 and removes the SSRF and token-leak path.

**Alternatives considered**:
- **Derive the API host from event content and allow any host**: rejected by the spec (FR-031).
- **Durable enrichment cache in the database**: deferred. An in-memory bounded LRU gives the same per-instance guarantee. HA can share the cache later if SC-010 needs a cluster-wide guarantee.

**Verify in tasks**: the GitHub and GitLab REST endpoints for commit, pull request and merge request, and the self-managed host derivation (FR-030) including port.

## 9. Lifecycle, retention and purge (FR-026 to FR-028, US7)

**Decision**: Disable sets `state = disabled`, and the ingest handler returns `410 Gone` for any delivery to a disabled source. Delete sets `state = deleted` and `deleted_at`. Deliveries to deleted sources are accepted and processed (FR-028). A background job runs once a day and permanently removes sources deleted more than 30 days ago, with their secret rows and deploy windows. Restore clears `deleted_at` and refuses if the name is now taken in the org.

**Rationale**: Follows the spec's resolution of the Goal 5 vs. FR-028 conflict (Assumptions). Keeping deleted sources' secrets for 30 days is required so their deliveries can be authenticated.

**Alternatives considered**: Reject deliveries to deleted sources. Rejected by FR-028 and the restore-without-gap requirement (SC-006).

## 10. Permissions and roles (FR-041 to FR-045)

**Decision**: Two new actions, `changesources:read` and `changesources:write`, and two fixed roles, a source reader and a source writer. Both actions are granted to Org Admin by default. Reading events uses the existing `annotations:read`. Adding the Changes query to a dashboard uses the existing dashboard edit permission. File provisioning of sources is limited to server administrators (FR-045).

**Rationale**: Follows the accesscontrol pattern used for other fixed roles (`pkg/services/accesscontrol/`). It gives platform teams the source management permissions FR-042 requires without granting Org Admin.

**Verify in tasks**: the existing fixed-role registration pattern and the role-to-user assignment defaults in `pkg/services/accesscontrol/`.

## 11. Multi-organization fan-out (FR-023 to FR-025, US6)

**Decision**: `also_post_org_ids` is stored with the source. Each accepted event is written as an annotation in the source's org and in each listed org, with identical labels, and each org gets its own deploy window. At save time, the editing user must be an Org Admin in each listed org (spec Assumptions). Ownership stays with the source's org, so a source keeps working after its creator leaves (FR-025).

**Rationale**: Identical labels in every org (SC-009) follow from writing one label set and fanning it out. Checking admin rights at save time prevents a user from writing into an org they can only view.

**Alternatives considered**: Check permissions at delivery time. Rejected, since the delivery has no user.

## 12. Frontend placement and pattern (Constraints, PR split)

**Decision**: The feature lives under `public/app/features/changeEvents/`, with RTK Query for data (AGENTS.md "Redux Toolkit ... RTK Query"), Emotion via `useStyles2`, and React Testing Library. Source management is under the Connections navigation. The Changes drawer is a dashboard-level component. The alert rule "Changes in the last 6h" panel is added under `public/app/features/alerting/unified/`, which has its own AGENTS.md that must be read first.

**Rationale**: Connections is where other integrations live. The drawer is shared by dashboards and Explore, so one component serves both.

**Alternatives considered**: An Administration page. Rejected because most users of the source setup are platform engineers who manage integrations, and Connections already holds those.

**Verify in tasks**: whether the navigation entry is added in `public/app/core/navtree/` (the existing alerting "deleted rules" nav is a pattern to follow) and the exact route registration in `public/app/features/`.

## 13. Metrics and logs (FR-039, FR-040; instrumentation.md)

**Decision**: Prometheus metrics with bounded labels only: `format` (github, gitlab, argocd, generic), `result` (accepted, rejected_auth, rejected_body, rejected_rate, rejected_unknown_source, rejected_disabled, dropped_unmapped, queue_full), `provider` and `status` for enrichment, plus a worker lag histogram and an open-deploy-windows gauge. No source identifier appears in labels. Each delivery logs one info line with the source UID, format and result.

**Rationale**: FR-040 forbids source identifiers in metric labels because they are unbounded. Logs keep the UID because it is not a credential.

**Verify in tasks**: the metric namespace and subsystem convention in `contribute/backend/instrumentation.md`, and that the metric names are not already registered elsewhere in `pkg/infra/metrics`.

## 14. Feature toggle and configuration (FR-035, FR-046, Assumptions)

**Decision**: A toggle named `changeEvents`, public preview stage, default off in 13.6 and default on in 14.0 GA. It is registered in `pkg/services/featuremgmt/registry.go` and generated with `make gen-feature-toggles`. Instance options under the `[change_events]` section of `conf/defaults.ini`: rate limit per minute (600), max sources per org (100, 0 for unlimited), retention days (30), enrichment enabled (true), and the enrichment host allowlist. Owner squad: to be confirmed in review; the plan uses the App Platform squad as a placeholder.

**Rationale**: The toggle controls both the visibility and the ingest path (spec Assumptions). Options in `defaults.ini` follow how other Grafana features expose instance settings.

**Verify in tasks**: the exact `pkg/setting` section pattern for the options, and the codeowners file for the owner squad.

## 15. Explicit items I did not resolve (spec-level, carried to review)

- **Mapping of GitHub `push` to the default branch**: none of the FR-007 kinds fits a code push. Proposed: kind `custom` with a label `event=push`. Product owner to confirm.
- **Argo CD `rollback`**: the plan does not produce `rollback` from Argo CD in this release. Operation phases map to `deploy.started`, `deploy.finished` and `deploy.failed`. Confirm.
- **Mapping tables** for GitHub `deployment_status`, GitLab deployment hooks, and Argo CD notification phases are proposed in `data-model.md` and need review against each tool's payloads.
- **Spec name-uniqueness wording** conflicts with the Edge Cases section. See plan.md, Security.
- **Constitution** is unratified. See plan.md, Constitution Check.
