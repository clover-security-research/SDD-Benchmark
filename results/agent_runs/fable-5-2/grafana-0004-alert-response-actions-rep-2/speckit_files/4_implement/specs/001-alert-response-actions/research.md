# Phase 0 Research: Alert Response Actions

**Feature**: `001-alert-response-actions` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions, so every open point below was decided here. Each entry records the decision, why, and what else was considered. Items marked **Confirm** should be reviewed by the Alerting backend and Access Control reviewers; none of them blocks task generation.

No `NEEDS CLARIFICATION` item remains in the Technical Context of [plan.md](./plan.md).

## Findings about the repository that shape the design

- Alert evaluation produces `state.StateTransitions` in `pkg/services/ngalert/schedule/alert_rule.go` (`ProcessEvalResults` → `send`). `State.FiredAt` / `State.ResolvedAt` mark the firing cycle. In a highly available deployment every replica evaluates every rule unless `ha_single_node_evaluation` is on, so anything hooked here runs once *per replica*.
- Rule-level settings that are part of the rule definition are stored as JSON columns on `alert_rule` and `alert_rule_version` (`notification_settings`, `metadata`) and looked up by content filter (`filterByContentInNotificationSettings` in `pkg/services/ngalert/store/rules/alert_rule.go`).
- The legacy alerting HTTP API is declared in `pkg/services/ngalert/api/tooling/definitions/`, generated into `generated_base_api_*.go`, and authorised per route in `pkg/services/ngalert/api/authorization.go`. Rules also exist as app-platform kinds in `apps/alerting/rules/kinds/` with a conversion layer in `pkg/registry/apps/alerting/rules/`.
- Contact-point secrets are encrypted with `secrets.Service` (`pkg/services/ngalert/notifier/crypto.go`, `EncryptIntegrationSettings`) and stored base64-encoded.
- Slack, Microsoft Teams, email and webhook integrations, the default notification templates and the notification template function map live in the external module `github.com/grafana/alerting`, not in this repository. Its source is not in the local module cache, so its extension points could not be inspected.
- Grafana passes per-alert data to that module through reserved annotations set in `pkg/services/ngalert/state/compat.go` (`__orgId__`, `__alertImageToken__`, …), listed in `models.InternalAnnotationNameSet`.
- The only existing outbound-host guard is for SMTP (`[security.smtp] host_deny_list` / `host_allow_list`, `pkg/setting/setting_smtp.go`, `pkg/services/notifications/smtp.go`). There is no general SSRF guard to reuse.
- `security.secret_key` is used directly for HMAC in `pkg/services/notifications/codes.go`. Many installations still run its well-known default value.
- Synthetic, non-stored identities are created with `accesscontrol.BackgroundUser(name, orgID, role, permissions)` and `identity.WithServiceIdentity`.
- The project constitution (`.specify/memory/constitution.md`) is the unfilled template. `AGENTS.md` is the binding guidance instead.

## R1. Where the feature lives and which API style it uses

- **Decision**: A new backend package `pkg/services/ngalert/actions/` owns the library, rendering, destination rules, execution, approvals, runs, response links and settings. It is wired from `pkg/services/ngalert/ngalert.go`. HTTP endpoints follow the legacy alerting pattern (definitions → generated base API → `api_response_actions.go` → `authorization.go`). Storage is new SQL tables created by migrations in `pkg/services/sqlstore/migrations/ualert/`.
- **Rationale**: Runs and approvals need compare-and-set updates and unique constraints in one SQL transaction (R4, R9). The legacy pattern gives direct SQL access, is where rules, silences and state history already live, and needs no new infrastructure.
- **Alternatives considered**: New app-platform kinds under `apps/alerting/` — rejected for the preview because run, approve and link-confirm are custom verbs with transactional guarantees that unified storage does not offer directly; the rule *attachment* field is still added to the app-platform rule kind (R3). A separate top-level service under `pkg/services/` — rejected, the feature is alerting-internal.

## R2. Feature gating

- **Decision**: Toggle `alertingResponseActions` in `pkg/services/featuremgmt/registry.go` (stage public preview, off by default, owner alerting squad, generated for Go and frontend). Operator switch `[unified_alerting.response_actions] enabled` (default `true`); the feature is on only when both are on. When off: the evaluation hook is not installed, routes return 404, the navigation entries and rule-editor step are hidden, no link annotation is added, link pages refuse.
- **Rationale**: FR-051, FR-052, SC-011. A hook that is never installed cannot change evaluation behaviour.
- **Alternatives considered**: Toggle only — rejected, FR-052 asks for an operator switch that survives the toggle's removal at general availability.

## R3. Attachments as part of the rule definition

- **Decision**: New field `ResponseActions []ResponseActionAttachment` on `models.AlertRule`, stored as a JSON column `response_actions` on `alert_rule` and `alert_rule_version`. It is carried through the ruler API (`definitions/cortex-ruler.go`), the provisioning API and export formats including HCL (`definitions/provisioning_alert_rules.go`, `api/hcl/`), file provisioning (`pkg/services/provisioning/alerting/rules_types.go`), rule diffing (`store/rules/deltas.go`), and the app-platform `AlertRule` kind (`apps/alerting/rules/kinds/*/alertRule_spec.cue` plus `pkg/registry/apps/alerting/rules/conversion.go`). Validation on every write path: the action exists in the rule's organisation, required inputs are present, input values match declared types, the rule is not a recording rule, at most 10 attachments, no action attached twice.
- **Rationale**: FR-016, FR-017. Mirrors how `notification_settings` is handled, so versions, export and restore work without special cases.
- **Alternatives considered**: A normalised join table — rejected, it would not follow rule versions and would need separate handling in every read/write path. Lookup "which rules use action X" uses the existing content-filter approach followed by an exact check after parsing.
- **Deletion of an attached action (FR-020)**: the delete runs in a transaction that first looks for referencing rules and refuses with the count. A save racing with the delete can still slip through on databases without serialisable isolation, so the executor treats a missing action as a failed run with a clear reason rather than assuming the reference is valid.

## R4. Exactly-once automatic runs across replicas

- **Decision**: A per-instance **episode ledger** table plus a database-backed run queue.
  1. After `ProcessEvalResults`, the rule routine hands transitions to an `actions.Trigger` (only when the rule has attachments). A firing start is a transition into `eval.Alerting` from any other state; a resolution is a transition with `ResolvedAt` set.
  2. In one transaction the trigger claims the episode with a conditional write on `alert_action_episode` (unique on organisation, rule, instance): a firing claim succeeds only if no episode is open and its `fired_at` is later than the last recorded `resolved_at`; a resolve claim succeeds only if an episode is open. The winner inserts one run row per matching attachment in the same transaction. Run rows also carry a unique `dedup_key` (organisation, rule, action, instance, kind, episode sequence) as a second barrier.
  3. Runs are inserted as `queued` (or `pending_approval`). Every replica runs a dispatcher that claims queued runs with a compare-and-set to `running`, recording the claiming replica and a heartbeat. A run left `running` past its timeout plus a grace period is marked `failed` ("executor stopped") and is **not** re-sent.
- **Rationale**: FR-018 and SC-002 demand zero duplicates and zero omissions with no infrastructure beyond the shared database. Replicas do not necessarily agree on `FiredAt` (a replica can miss a tick or restart), so de-duplicating on the timestamp alone is unsafe; the ledger's open/closed state with monotonic timestamps rejects both simultaneous and late claims. Creating runs in the claim transaction removes the window where a claim exists but no run does; queuing in the database lets another replica pick up a run whose creator stopped before sending.
- **Alternatives considered**: Unique key on `FiredAt` only — rejected (replica disagreement). Leader election through the alerting gossip/Redis peer — rejected, it gives at-most-once only while the cluster view is correct and leaves no record. `pkg/infra/serverlock` per run — rejected, lock expiry would allow duplicates.
- **Episode boundaries (decided)**: `NoData` and `Error` states start an episode only when the rule maps them to `Alerting`. A rule update, pause or delete resets state; that closes the episode **without** an on-resolve run, and firing afterwards is a new episode. Stale instances that disappear while firing are treated as resolved.
- **At-most-once to the target**: a send that was started and whose outcome is unknown is never repeated outside the retry policy of R8.

## R5. Template rendering that keeps alert values as data

- **Decision**: "Skeleton then fill" rendering in `pkg/services/ngalert/actions/render/`.
  - Templates are parsed with Go `text/template` using the notification template function set. The parse tree is rewritten so every value-producing pipeline ends in an internal collector that returns an opaque placeholder and remembers the real value.
  - **URL**: the skeleton (author text plus placeholders) is parsed with `net/url`. Each value is escaped for the component it landed in (path segment, query key or value, fragment; host placeholders accept only host-name characters). The filled URL is parsed again and must have the same scheme, user-info (always empty — credentials in URLs are refused), host shape, port and number of path segments and query pairs as the skeleton. Only `http` and `https` are accepted.
  - **Headers**: names are static. A rendered value containing CR, LF or NUL fails the run.
  - **Body**: the action declares `bodyFormat`: `json` (values escaped as JSON string content; the result must parse as JSON), `form` (query-escaped) or `text` (no structure to protect).
  - Secure values are never part of template data; they are attached to the outgoing request after rendering.
- **Rationale**: FR-003, FR-004 and the "value injection" edge case. Validating the *result* against the author's skeleton does not depend on anticipating every dangerous character.
- **Alternatives considered**: Asking authors to call `urlquery` themselves — rejected, safe-by-default is the requirement. `html/template`-style contextual auto-escaping — it has no URL-host or JSON-body context of the kind needed.
- **Confirm**: the exact exported entry point for the notification function map in `github.com/grafana/alerting/templates`.

## R6. Destination rules for HTTP actions

- **Decision**:
  - *Author rule (FR-009)*: if a placeholder falls in scheme, host or port, the action must declare `allowedDestinations` (scheme, host pattern with `*` matching one DNS label, port). Saving is refused otherwise. With a static origin the allow-list is implicitly that origin.
  - *Operator rule (FR-010)*: `[unified_alerting.response_actions] denied_hosts` and `allowed_hosts` (host names, IPs, CIDRs; same list format as `[security.smtp]`). Built-in, always-on denials unless explicitly allowed: loopback, link-local (IPv4 and IPv6, which covers cloud metadata addresses), unspecified addresses, the IPv6 metadata address `fd00:ec2::254`, and IPv4-mapped forms of all of these. Enforcement is in the dialer's `Control` callback, so it applies to the address actually connected to, after DNS resolution, on every connection attempt.
  - The actions HTTP client does not use the environment's HTTP proxy, because a proxy would move the connection — and the check — away from the real target. **Confirm** with operators who require egress proxies; an explicit proxy option would have to enforce the rules on resolved names instead.
  - *Redirects (FR-011)*: at most 3 hops; each hop must satisfy the author allow-list and the dialer rule; secure headers are dropped when scheme, host or port differ from the original request.
  - Refusals produce a failed run whose error names the violated rule (`destination_not_allowed_by_action`, `destination_denied_by_operator`, `too_many_redirects`, `invalid_rendered_url`).
- **Rationale**: the spec's "alert-controlled destination" and "redirects" edge cases. Checking at connect time defeats DNS answers that change between check and use.
- **Alternatives considered**: Resolve-then-check before the request — rejected (re-resolution race). Blocking all private ranges by default — rejected, in-cluster automation tools are the primary use case; operators can add them.

## R7. Secure header values

- **Decision**: Encrypted with `secrets.Service` exactly like contact-point secure settings and stored in the action row as a name → ciphertext map. Reads return only `secureFields: {name: true}`. Un-marking a header as secure clears it. Each action stores a `destination_binding` (hash of URL template and allowed destinations); an update that changes the binding must supply every secure value again or is refused, and the executor refuses to run when the stored binding does not match the definition. Run records store a placeholder (`[REDACTED:<header>]`), never the value. Before a response, error text or log field is stored, occurrences of each secure value (raw, base64, URL-encoded) are replaced by the placeholder, and credential-bearing response headers (`Set-Cookie`, `Cookie`, `Authorization`, `Proxy-Authorization`, `WWW-Authenticate`, `Proxy-Authenticate`, `X-Api-Key`, `X-Auth-Token`) are masked.
- **Rationale**: FR-005, FR-006, FR-043, SC-006.
- **Alternatives considered**: A read-secrets permission as for contact points — rejected, the spec makes values write-only for everyone.

## R8. Execution, retries, limits

- **Decision**: One executor path for automatic, manual, approved and test runs. Timeout from the action (default 10 s, maximum 60 s). Response body read up to 4 KiB and then discarded. Automatic runs retry twice (after 5 s and 30 s) on network errors and 5xx; nothing else is retried. The per-organisation cap is a fixed one-minute window kept in a counter row updated with a conditional increment, so it holds across replicas; a run over the cap ends as `failed` with reason `rate_limited` without sending. Retention is applied by an hourly job on one replica (guarded with `pkg/infra/serverlock`) deleting in batches.
- **Rationale**: FR-002, FR-019, FR-042, FR-047, FR-052.
- **Alternatives considered**: In-memory rate limiter — rejected, the cap would multiply by the number of replicas.

## R9. Approvals

- **Decision**: A run of an approval-required action is created as `pending_approval` with a **snapshot**: the action definition, quorum, the rendered request, and an encrypted copy of the secure values, plus `expires_at` = request time + 2 h. Decisions go in `alert_action_run_decision`, unique per run and user. Approving is one transaction: insert the decision (a unique-constraint hit returns "Already approved by you"), increment the run's approval counter only while it is pending and unexpired, then switch to `queued` only if pending and the counter has reached the snapshot's quorum. The request whose update switched the state executes the run and returns the result. Rejecting inserts the decision and switches pending → `rejected`. Checks before any write: logged-in user, `alert.actions.runs:approve`, can read the rule, not the requester. Expiry is applied on access and by a periodic sweep. Before execution the run is re-validated (rule exists, the action is still attached, the instance still exists for instance-bound operations); otherwise it is closed as `cancelled` with the reason. The encrypted secret copy is deleted when the run reaches a final state.
- **Rationale**: FR-024 to FR-030, SC-003. Unique constraints and conditional updates make "one approval per person" and "execute once" properties of the database rather than of request ordering.
- **Alternatives considered**: Count decisions then execute — rejected (two replicas can both see quorum). Re-rendering at execution — rejected by FR-029. Reading current secrets at execution instead of a copy — rejected, the request would no longer be what approvers saw if credentials or destination changed.
- Changing `requiresApproval` to false or lowering the quorum requires `alert.actions.runs:approve` in addition to write permission (FR-007). **Test** on such an action renders and returns a preview only (FR-008).
- Approval notifications: sent through the contact point named on the action, otherwise through the rule's own notification route, as a synthetic notification containing deep links to the run page. No capability is carried by these links.

## R10. Identity for Grafana actions

- **Decision**: No stored account. For each run the executor builds `accesscontrol.BackgroundUser("alerting-response-actions", orgID, org.RoleNone, perms)` where `perms` are only what the operation needs, scoped to the triggering rule's folder: silence creation, annotation creation, rule read/write for pause. Built-in operations call the existing services in-process (`notifier.SilenceService`, the annotations repository, the rule store's pause update) with fixed targets taken from the run, never from templates.
- *Grafana API request* (delivered last): only users with the new admin-only permission `alert.actions.grafana-api:write` may create, edit or test it. An organisation admin maintains an explicit grant list (action + scope) in the organisation's response settings. Grants are validated against a fixed deny-list of permission prefixes (users, organisation users, teams, roles and permissions, service accounts, API keys and tokens, authentication and SSO settings, server administration, and this feature's own permissions) and the admin can grant only what they hold. The request is dispatched in-process to Grafana's own router with the synthetic identity carried in the request context and picked up by a dedicated authentication client; no token or network hop exists. The path is rendered with R5, must begin with `/api/` or `/apis/`, is normalised, checked against a deny-list of path prefixes for the same areas, has organisation-switching headers removed, and redirects are not followed.
- **Rationale**: FR-013 to FR-015 and the spec's departure from the PRD's Admin identity. An identity that exists only inside the executor cannot log in, hold tokens or outlive a run.
- **Alternatives considered**: A managed service account per organisation — rejected, it could be given tokens and edited through the service-account UI. Calling the HTTP listener over loopback with a short-lived key — rejected, it adds a credential and a network path.
- **Confirm**: Access Control review of the deny-lists and of the context-carried identity client.

## R11. Response links

- **Decision**:
  - **Token**: `base64url(payload) "." base64url(HMAC-SHA256(key, payload))`. The payload is a versioned compact JSON document holding organisation, rule UID, instance (labels hash), operation, duration, scope, matchers, comment, expiry and key id. Nothing that affects the outcome is outside the signed payload; the URL is `{app_url}/alerting/respond/{token}`. Verification uses constant-time comparison over the received payload bytes, then decodes.
  - **Key**: a random 32-byte key per organisation, generated on first use, stored encrypted with `secrets.Service` in `alert_response_settings`. Rotating it (settings API) invalidates all outstanding links.
  - **Operations with a capability**: only `ack` and `silence`. **Run**, **Approve** and **Reject** buttons are ordinary deep links into the Grafana application, which requires login and applies the normal permission checks.
  - **Default buttons**: when the scheduler converts a firing state to a notifier alert, a reserved annotation `__responseLinks__` (added to `InternalAnnotationNameSet`) carries the signed links and Run deep links. Expiry is rounded to the hour so the annotation is stable between evaluations. The annotation is added only for rules with attachments, when the organisation's link mode is not `off`, and is removed from alerts forwarded to external Alertmanager data sources.
  - **Confirmation page**: `GET /alerting/respond/{token}` returns a small server-rendered page (Go `html/template`, no application bundle, no boot data) showing the rule title and the effect, with a **Confirm** form. `POST` performs the operation. Responses carry `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, `X-Robots-Tag: noindex` and a restrictive content security policy. The form includes a short-lived nonce derived from the token so a blind `POST` without first loading the page is refused. The token path segment is redacted in request logs.
  - **Checks on GET and POST**: feature on, organisation mode, signature, expiry, rule still exists, duration ≤ operator maximum. In `login_required` mode the page redirects to login and continues inside the application.
  - **Silence**: created through `SilenceService` with the R10 identity. `instance` scope resolves the instance's labels from the state manager at confirmation and refuses if the instance is unknown; `rule` scope matches the rule UID; `labels` scope uses the signed matchers. The silence comment marks it as created from a response link.
  - **Idempotency and rate limiting**: uses are recorded in `alert_response_link_use`, unique per organisation and token hash, with the resulting silence id; a repeat returns the existing silence while it is active. Unauthenticated confirmation is limited per client address and per organisation with `golang.org/x/time/rate` (per replica).
  - **Actor**: the logged-in user if a session exists; otherwise an optional free-text name stored and displayed as self-reported and unverified, with client address and user agent recorded.
- **Rationale**: FR-031 to FR-041, SC-004, SC-005. A per-organisation random key avoids relying on `security.secret_key`, which many installations leave at its published default — with that key anyone could mint links.
- **Alternatives considered**: `security.secret_key` or a key derived from it — rejected for the reason above. Parameters in the query string with a signature — rejected, canonicalisation mistakes are the classic way such signatures are bypassed. Token in the URL fragment — keeps it out of logs but needs script on a page meant to be minimal; log redaction was chosen instead. Storing links server-side — rejected by the spec ("not stored").
- **Risk recorded for review**: with scope `labels`, whoever can write notification templates decides the matchers, so they can issue links for silences wider than one rule (bounded by the organisation, the maximum duration and the link validity). The spec asks for exactly this (FR-036, FR-037). `responseLink` refuses matcher lists that could match alerts without those labels. **Confirm** with Access Control whether `labels` scope should additionally require a silence-related permission of the template author.

## R12. Buttons in notifications and the `responseLink` function (cross-repository)

- **Decision**: This repository produces the links (R11) and passes them in the reserved annotation. Rendering them needs a companion change in `github.com/grafana/alerting`: expose the links on the extended alert in template data; render buttons in Slack (both flavours), Teams and email default templates; add `responseLinks` to the webhook payload; and accept a link-signing callback so the `responseLink` template function can sign at render time. Grafana supplies the callback when it creates the Alertmanager (`pkg/services/ngalert/notifier/alertmanager.go`) and supplies a preview callback that returns non-usable links for the template test endpoint. The module version in `go.mod` is bumped once that change is released.
- **Rationale**: FR-031, FR-037. The integrations are not in this repository.
- **Limitation**: when notifications are rendered by a remote Alertmanager, the default buttons still work (they arrive as annotations) but custom `responseLink` calls cannot be signed there; they render as a link into Grafana instead. This is documented.
- **Alternatives considered**: Injecting button markup through annotations — rejected, each integration has its own format and the markup would be attacker-influenced data in the notifier.
- **Confirm**: the extension points available in the pinned module version; this could not be inspected locally.

## R13. Permissions

- **Decision**: New actions in `pkg/services/accesscontrol/models.go` and fixed roles in `pkg/services/ngalert/accesscontrol/roles.go`:

  | Permission | Scope | Default grant |
  |---|---|---|
  | `alert.actions:read` | organisation | Viewer, Editor, Admin |
  | `alert.actions:write` | organisation | Editor, Admin |
  | `alert.actions:run` | folder | Editor, Admin (also added to the folder Edit/Admin permission sets in `ossaccesscontrol/folder.go`) |
  | `alert.actions.runs:approve` | organisation | Admin |
  | `alert.actions.grafana-api:write` | organisation | Admin |
  | `alert.actions.settings:read` / `:write` | organisation | Admin |

  Reading a run requires `alert.actions:read` **and** rule read access in the run's folder (checked with `ngalert/accesscontrol.RuleService`); lists are filtered by readable folders, and an unreadable run answers 404. Test runs additionally require `alert.actions:write`. Every handler checks on the server; the frontend only hides controls.
- **Rationale**: FR-022, FR-045, FR-048 to FR-050 and the spec's replacement of `alert.instances:read` for manual runs.

## R14. Run history, timeline and acknowledgements

- **Decision**: Runs, decisions, acknowledgements and link uses are SQL tables (see [data-model.md](./data-model.md)). The instance timeline gets a new endpoint returning these response events for an instance; the frontend merges them with state history. The curl form is produced by the server from the stored (already masked) request.
- **Rationale**: FR-038, FR-042 to FR-046. State history has interchangeable backends (annotations, Loki, Prometheus) and cannot be relied on for records that need access control and retention of their own.
- **Alternatives considered**: Writing runs into state history — rejected for the reason above.

## R15. Observability

- **Decision**: Metrics in `pkg/services/ngalert/metrics/` under `grafana_alerting_`: `response_action_runs_total{type,trigger,state}`, `response_action_run_duration_seconds{type}`, `response_action_approvals_total{decision}`, `response_link_uses_total{operation,result}`. All labels are fixed enumerations. One `info` log line per finished run with organisation, rule, action, run, trigger, state and duration only. Usage statistics registered with the existing alerting usage-stats collector. Reviewed against `contribute/backend/instrumentation.md`.
- **Rationale**: FR-053.

## R16. Frontend

- **Decision**: Code under `public/app/features/alerting/unified/`: library and run pages in `components/response-actions/`, a `ResponseActionsStep` in the rule editor, a **Runs** tab in the rule viewer, a **Run action** menu on instances, timeline entries in `triage/instance-details/`, and link settings on the alerting admin page. Data access through an RTK Query slice injected into `api/alertingApi.ts` (the endpoints are legacy REST, so no generated client exists for them). Everything is behind `config.featureToggles.alertingResponseActions` and permission checks. Tests follow the `frontend-testing-strategy` skill and `TESTING.md` (React Testing Library with MSW handlers).
- **Rationale**: Alerting squad conventions in `public/app/features/alerting/unified/AGENTS.md`.

## R17. Delivery

- **Decision**: Backend and frontend are separate changes. Order: (1) toggle, settings, permissions, migrations, library with HTTP actions, rendering and destination rules, attachments, automatic runs, run records; (2) manual runs; (3) response links and settings; (4) approvals; (5) built-in Grafana actions, then the API-request operation; (6) frontend for each slice; (7) documentation under `docs/sources/alerting/`. The `github.com/grafana/alerting` change (R12) is tracked separately and gates only the buttons, not the link endpoints.
- **Rationale**: Spec priorities (P1 → P3) and the repository rule on separate frontend/backend changes.
