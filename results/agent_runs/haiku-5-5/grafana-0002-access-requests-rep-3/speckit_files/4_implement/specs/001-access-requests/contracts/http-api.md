# Contract: Access Requests HTTP API

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Base path: `/api/access-requests` (org-scoped via the session org, as other `/api` routes). Every route is registered only when the `accessRequests` toggle is on (FR-049); otherwise the route is absent and the normal 404 is returned. JSON in and out. Errors use the existing Grafana error envelope `{"message": "..."}`.

Authorization column: **R** requester (any signed-in user with a valid identity, not anonymous), **A** resolved approver for the request or org admin, **PA** admin of the item's home (folder, team or data source admin) or org admin, **OA** org admin.

Input is validated on the server for every field, including identifiers, level, role, home, duration and justification (FR-054). The browser is never trusted.

## Items and access

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/item?kind=dashboard\|folder\|datasource&uid=...&orgId=...` | R | Item summary for the request page (FR-003). `orgId` is optional and names the org the link points to (US9). The summary carries `orgId` and `orgName` of the owning org. Returns the same body for a missing item and for an item the user cannot see that is not missing (no existence leak beyond today's behaviour). Missing items return 404 with a plain message. |
| GET | `/team/{teamUid}` | R | Team summary and membership policy for the request page. |
| GET | `/eligibility?kind=...&target=...&level=...&orgId=...` | R | Optional `orgId` as on `/item` (US9). A cross-org request while the instance setting is off returns `refused` with reason `cross_org_disabled`. | Returns one of `already_has_access`, `pending_exists` (with request uid), `requestable` (with policy maxima and allowed durations), `refused` (with reason, e.g. kind not allowed, elevation disabled). Used before submit (FR-004, FR-005, US1 scenarios 3 and 4). |

## Requests

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/requests` | R | Create a request (FR-001, FR-007). Body below. Returns the created or existing pending request. |
| GET | `/requests/{uid}` | R, A, OA | Card and timeline (FR-048). Others get 404. |
| GET | `/requests?scope=mine\|to-decide\|all&limit=&cursor=` | R / A / OA | Inbox lists, one page. `all` is OA only. |
| POST | `/requests/{uid}/cancel` | R | Requester cancels own pending request (FR-006). |
| POST | `/requests/{uid}/decision` | A | Body `{"outcome": "approve" \| "deny"}`. Records channel `web`. Refused when already decided (FR-015). |
| POST | `/requests/{uid}/end` | A, OA | End an active grant early; moves request to `revoked` (FR-024). Body is empty. The requester gets 403 `requester_cannot_decide`, and any other non-approver gets 403 `not_approver`. |
| POST | `/requests/{uid}/extend` | R | Opens a new request for the same access (US8). Body `{"durationSeconds": n}`, or `{}` for the original duration. Returns 201 with the new request, or 200 with `existing: true` when one is already pending. |

### POST /requests body

```json
{
  "kind": "view | edit | admin | query | member | role_editor | role_admin",
  "targetType": "dashboard | folder | datasource | team | org",
  "targetUid": "string",
  "durationSeconds": 3600,
  "permanent": false,
  "justification": "string, max 1000 chars, plain text",
  "orgId": 0,
  "home": { "type": "folder | team | datasource | org", "uid": "string" }
}
```

- `home` is required (FR-007). For `role_editor` or `role_admin`, the server verifies `home` against the requester's last dashboard context and falls back to `org` (FR-008). The client value is not trusted for elevation.
- `durationSeconds` is validated ≥ 900. Values above the cap are accepted and returned with `durationCapped: true`, `grantedDurationSeconds` set to the cap (FR-021).
- `permanent` is optional and defaults to `false`. It is accepted only for `kind` `member`, and `durationSeconds` is not used then. A permanent request on a team whose policy does not set `teamPermanentAllowed` is refused with `permanent_not_allowed` (FR-022). Its `grantedDurationSeconds` is `null`, and the grant `endsAt` is `null`.

### Response (created or existing)

```json
{
  "uid": "string",
  "state": "pending | approved | denied | expired | revoked | cancelled",
  "displayStatus": "awaiting_approval | no_eligible_approver | null",
  "existing": false,
  "kind": "...",
  "targetType": "...",
  "targetUid": "...",
  "requestedDurationSeconds": 3600,
  "grantedDurationSeconds": 3600,
  "durationCapped": false,
  "justification": "string (plain text)",
  "approvers": [ { "login": "string", "name": "string", "channels": ["email", "in_app", "slack"] } ],
  "notifiedAt": "RFC3339",
  "grant": { "startsAt": "RFC3339", "endsAt": "RFC3339", "state": "active | ended" } | null,
  "timeline": [ { "event": "string", "actor": "string | null", "channel": "string | null", "at": "RFC3339" } ]
}
```

- `approvers` and `channels` are resolved server-side (FR-003, SC-010).
- `existing: true` when a pending request for the same item and level already exists (FR-005, US1 scenario 4). The response is 200 with that request; no duplicate is created.
- Status codes: 201 created; 200 existing; 403 policy refusal (kind not allowed, elevation disabled, instance cross-org disabled); 409 already has access (FR-004) with body `{"message": "...", "reason": "already_has_access"}`; 400 invalid input; 404 unknown target (no existence leak).

### POST /requests/{uid}/decision

- 200 with the updated request when the decision is recorded or the quorum is met.
- 200 with `{"alreadyDecided": true, ...}` when the request is already decided and the outcome matches; 409 when it conflicts with the existing outcome (FR-015, US2 scenario 7). The existing outcome is always included.
- 403 if the caller is not a resolved approver and not an org admin (FR-016). The requester gets 403 for their own request, even as org admin (FR-011, SC-004).

## Policies

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/policies/{homeType}/{homeUid}` | PA | Policy with inheritance source (FR-032). |
| PUT | `/policies/{homeType}/{homeUid}` | PA | Create or replace policy (FR-033). `maxDurationSeconds` capped to instance max (FR-035). Returns the saved policy. Refused for non-admins with 403 (US6 scenario 3). |
| DELETE | `/policies/{homeType}/{homeUid}` | PA | Remove the item policy; falls back to inheritance or org default. |
| GET | `/policies/org/default` | OA | Org default policy (FR-032, FR-047). |
| PUT | `/policies/org/default` | OA | Set org default (FR-047). |

`homeType` is one of `folder`, `team`, `datasource`, `org`.

Policy body:

```json
{
  "approvers": [ { "type": "user | team", "id": 1 } ],
  "requiredApprovals": 1,
  "defaultDurationSeconds": 3600,
  "maxDurationSeconds": 28800,
  "allowedKinds": ["view", "edit"],
  "teamPermanentAllowed": false,
  "slackContactPointUid": "string | null",
  "oncallSourceId": 0
}
```

## On-call sources

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/oncall-sources` | PA / OA | List. Secrets are never returned (FR-030). |
| POST | `/oncall-sources` | OA | Create. Credentials write-only (FR-030). |
| PUT | `/oncall-sources/{id}` | OA | Update. Omitted secret keeps the stored value; a new value replaces it. |
| POST | `/oncall-sources/{id}/test` | OA | Returns response status and body from the source (FR-029, US5 scenario 5). The body is shown to OA only. |

Details of the source-specific request and response handling are in [oncall-source.md](./oncall-source.md).

## Org controls

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/settings` | OA | Org enable flag, elevation enable flag (FR-047). |
| PUT | `/settings` | OA | Update. Non-OA gets 403 (US10 scenario 4). |

## Slack

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/api/access-requests/slack/interactions` | Slack signature or resolved identity, see [slack-interactions.md](./slack-interactions.md) | Receives button clicks (FR-040..043). |

## Observability

Operators read counts and timings through the existing metrics endpoint (FR-053). No separate route.

## Error and status summary

| Code | Meaning |
|---|---|
| 200 | Read, or existing request or already-decided outcome returned |
| 201 | Request created |
| 400 | Invalid input (FR-054) |
| 403 | Not permitted for caller (role, policy, elevation disabled, cross-org disabled) |
| 404 | Unknown item or request, or a request the caller may not see (no leak) |
| 409 | Already has access; or decision conflicts with existing outcome |
| 429 | Rate limit on request creation (recommended; not in spec, decide during implementation) |
| 503 | On-call or Slack upstream unavailable where a synchronous call is required (does not block request creation; on-call failures fall back per FR-027) |

## Implementation decisions

Recorded while implementing T029, T030 and T032 to T036 in `pkg/services/accessrequest/service.go` and `pkg/api/accessrequest.go`.

- **Item lookup and missing versus forbidden.** `GET /item` returns the summary for any existing item, whether or not the caller can open it, because FR-002 says a user must not need access to open the request page. A missing item returns a plain 404. The task wording "same body for missing vs forbidden" conflicts with FR-002, so FR-002 wins. The 404 body is the default `Not Found` message, and the only existence signal is 200 versus 404.
- **Eligibility parameters.** `kind` is the item type (`dashboard`, `folder`, `datasource`, `team` or `org`), `target` is its UID, and `level` is the request kind.
- **Item reads use a service identity.** Item and folder lookups, admin holders and the folder child list are read with the service identity, so the requester's own permissions do not gate the summary (FR-002).
- **Folder child dashboards** are capped at 50 titles per request page.
- **Elevation home.** Role requests (`role_editor`, `role_admin`) always route to the `org` home. The client-supplied home is validated for shape but ignored, since the server has no trusted dashboard context. Other kinds require the client home to match the server-resolved home, otherwise 400.
- **Team membership.** `target_uid` stores the team ID. The request is routed by the team UID, and the team UID in the API is resolved server-side (FR-054).
- **Already held (FR-004).** A level is held when the requester has a direct user row, an inherited row, or a built-in role row that matches their org role, at or above the requested level. Team-granted access is not counted, so a request may be possible even when a team already gives the access. Role kinds compare against the org role.
- **Default limits without a policy.** A home with no policy allows `view` and `edit` on folders, `query` on data sources, `member` on teams, and `role_editor` and `role_admin` on the org. The default duration is one hour, capped to the instance maximum. The org default policy applies only to the org home, as decided for the migration.
- **Approver channels.** Every approver is shown with `in_app` and `email`. `slack` is added when the policy has a Slack contact point. The channel list is what the request will use, not a delivery receipt.
- **Create response.** The response omits `notifiedAt` and `grant` for now. `notifiedAt` is set by T048, and `grant` by the read paths in T047.
- **Justification.** Trimmed, at most 1000 characters, valid UTF-8, no NUL. It is stored as plain text and returned as plain text.
- **Requester.** Only user identities can request. Service accounts and anonymous callers receive 403 with reason `requester_not_a_user`. Disabled accounts are not yet checked.
- **Duplicate races.** A second insert that hits the pending unique index returns the first request (200, `existing: true`). On MySQL there is no partial index, so the duplicate check and insert are not in one transaction. This is a known gap, and it is not yet covered by a test.
- **Body size.** The create body is limited to 16 KiB.
- **Test fakes.** `pkg/services/accessrequest/accessrequesttest` holds fakes for the dependencies. Each one embeds the interface it stands in for. Policy rows are seeded directly through the database in tests, because the policy write API is part of a later story.

Recorded while implementing T031, T037 to T041 (frontend, US1).

- **Feature gate.** The UI is gated on the OpenFeature flag `accessRequests` through the generated `useFlagAccessRequests` hook (`@grafana/runtime/internal`). The lint rule forbids new reads of `config.featureToggles`. The flag is read only inside `AccessRequestsGate`, which renders only for a failure the page could replace (403 or 404 with a UID), so other not-found paths never touch the flag client.
- **Hook points.** `NotFoundOrRequest` wraps the dashboard not-found and permission-error UI in `DashboardPageError` (dashboard route only, not snapshots), the "Folder not found" branch of `BrowseFolderAlertingPage` and `BrowseFolderVariablesPage`, and the data source not-found branch in `EditDataSource` (through an optional `uid` on `EditDataSourceView`). The main browse page has no not-found branch to hook. The data source missing-rights message is an in-form info alert, not a page replacement, so it is not hooked.
- **Fallback.** `RequestPage` takes the original error UI as `fallback`. The item lookup returns 404 for a missing item, so a missing item keeps its original not-found result instead of a request page that cannot load.
- **Level and duration.** Levels are fixed per item kind (`view`, `edit`, `admin`; `query`, `admin` for data sources), then filtered by `allowedKinds` from eligibility. Durations are 15 minutes to 24 hours, filtered by `maxDurationSeconds`. The default is one hour. The server still caps and validates both.
- **Home for the request.** A dashboard routes to its folder, or to `{type: org, uid: org}` at the root. A folder routes to itself and a data source to itself. This follows the server's org home UID.
- **Justification.** Sent trimmed. Rendered as a plain text child only (FR-055). The input is limited to 1000 characters.
- **Store registration.** The RTK Query slice `accessRequestApi` is added to the root reducer and to the store middleware in `public/app/core/reducers/root.ts` and `public/app/store/configureStore.ts`, as the other API slices are.
- **E2E selectors.** `components.RequestPage` (`container`, `submitButton`, `justificationInput`) under version `13.4.0`, the current `main` version. `NotFoundOrRequest` renders no DOM of its own, so it has no selector. The Playwright journeys in `e2e-playwright/access-requests-suite/` are not written in this run.
- **Labels.** The new strings are in `public/locales/en-US/grafana.json` through `make i18n-extract`. Channel names are shown as `Grafana`, `Email` and `Slack`.

Recorded while implementing T042 to T049 (backend, US2) in `pkg/services/accessrequest/service.go`, `notify.go` and `pkg/api/accessrequest.go`.

- **Approvers are resolved again on every read and decision.** The routing for a stored request runs at read time from its stored home and requester, so a policy or admin change applies to requests that are still pending (FR-009). A disabled user is never an approver, and a disabled requester is refused at request time with reason `user_disabled` (403). A decision by a disabled user is refused with the same reason.
- **Team-granted access counts as held.** A level granted to a team the requester belongs to makes the request `already_has_access` (FR-004). This reverses the US1 note above.
- **Decision rules.** Any `deny` before the quorum denies the request. Approvals count distinct approvers, and the policy's `requiredApprovals` sets the quorum (FR-013). A decision row is unique per approver, so a second decision by the same approver is `alreadyDecided` when it matches and a 409 `conflicting_outcome` when it differs.
- **Decision responses.** A recorded decision returns 200 with the request and `alreadyDecided: false`. A decision whose outcome is already recorded returns 200 with `alreadyDecided: true`. A conflicting outcome returns 409 with `reason: conflicting_outcome`, `state` and `outcome` (the recorded outcome). A decision on a cancelled, expired or revoked request returns 409 with `reason: not_pending`. Authorization runs before any state check, so a caller who may not decide gets 403 whatever the state.
- **Decision channel.** The body's optional `channel` is `web` (the default) or `email`, and it only sets how the decision is recorded. `slack` and `oncall` return 400 until their own entry points exist. Both use the same `Service.Decide` path, which on-call will call with its own channel.
- **Refusal reasons.** `requester_cannot_decide` and `not_approver` (403). `not_org_admin` for `scope=all` (403). The refusal body is `{"message": "This action is not allowed", "reason": "..."}` for every 403 on this API. The create refusal message changed from "This access cannot be requested" to the same text.
- **Cancel.** Only the requester can cancel. Anyone else gets a plain 404. A request that is no longer pending returns 409 `not_pending`. The cancel reason is `requester_cancelled`.
- **Card visibility (FR-048).** The requester, a resolved approver and an org admin can read the card and timeline. Everyone else gets a plain 404.
- **Inbox.** `scope` defaults to `mine` and an unknown scope is a 400. `to-decide` lists pending requests where the caller is a resolved approver. `all` is for org admins. Every list response carries `toDecide`, the count of requests the caller can decide, and `toDecide` counts every pending request, not only the first batch. `limit` (1 to 200, default 200) and `cursor` (a request id, non-negative) select a page, and a bad value is a 400. When more items follow, the response carries `nextCursor`, which is passed back as `cursor`. For `mine` and `all` the next page is older. For `to-decide`, which is oldest first, the next page is newer. The old 200-request cap on reads is lifted by this paging.
- **In-app notification (research R-9).** There is no in-app store in v1. An approver is notified in-app by the request appearing in the to-decide inbox, and `toDecide` is the in-app signal. The requester sees each decision in the mine scope, with the new state.
- **Email notifications.** Approvers are emailed when a request is created, and the requester is emailed on each decision. Templates are `public/emails/access_request_created` and `access_request_decided`, in `.html` and `.txt`. Each email has one link, `<root URL>access-requests/<uid>`, which opens the request page after sign-in. The subject comes from the template, so no request text reaches an email header. The justification is not included in any email. Each send is queued asynchronously, and a failed send is logged without failing the request.
- **Timeline notified entries.** A `notified` timeline entry is written after each email batch. `notifiedAt` on the response is the entry that directly follows `created`, so a decision notification never changes it. `notifiedAt` is null when no approver had an email address.
- **Grant on approval.** The grant row is inserted in state `applying` and written before any permission changes. After the grant is applied it moves to `active`, and a `granted` timeline entry is written. If the apply fails, the error is logged and the grant stays `applying`, so the sweep (US3) retries it. The approval stands. The `active_grants` gauge is left for US3, which owns the sweep.
- **Known gaps.** A decision inserts its decision row before the request transition, and there is no transaction across them. A request that a concurrent decision settles first keeps its losing decision row, and the response reports the settled outcome. A team request has no stored name, so its title is the team ID.

Recorded while implementing T045 and T050 to T053 (frontend, US2).

- **Requester on the card.** The request view has no requester field, so the frontend reads the requester from the actor of the `created` timeline entry. Approve, deny and cancel depend on this, and the server still enforces each rule.
- **Decision controls.** Approve and deny show when the request is pending, the signed-in user is not the requester, and the user is either listed in `approvers` or an org admin (`contextSrv.hasRole('Admin')`). The requester never sees them, even as org admin (FR-011). Cancel shows only to the requester of a pending request.
- **Fresh outcome after a decision.** A decision or cancel response is the request as it now stands, so the card shows it ahead of the cached read. The mutations invalidate the `AccessRequest` tag so the list and card refresh.
- **Inbox.** The `All` tab appears only for org admins. The inbox count on `To decide` is `toDecide` from the list response, which every scope carries.
- **Routes.** `/access-requests` (inbox) and `/access-requests/:uid` (card and timeline) sit in `public/app/routes/routes.tsx`. The route table cannot read a hook, so each page reads the `accessRequests` flag and renders not-found when it is off. Email links need sign-in, so the routes have no anonymous access.
- **Labels.** State, kind and timeline labels live in `public/app/features/access-requests/labels.ts`. Unknown timeline events show the raw event name.
- **Known gaps.** The flag-off branch of the two route pages has no test. The inbox shows the list the server returns, which is capped at 200 requests on the server, and the UI has no paging.

Recorded while implementing T057, T061, T065 (card notice and lapse email).

- **Capped duration notice.** When `durationCapped` is true and `grantedDurationSeconds` is set, the card shows an info alert with the requested and granted minutes (FR-021). The duration line shows the granted minutes, as before.
- **Grant state on the card.** The card shows the grant state (`applying`, `active`, `ended`) above the access window. The grant view has no end reason, so the card does not show why a grant ended. Adding `endReason` to `GrantView` is a backend change left for later.
- **Lapse email to the requester.** A lapse (`lapsed_7d`) sends the decided email with `Status` set to `cancelled` and `CancelReason` set to the cancel reason. The template says the request expired without a decision for `lapsed_7d`, and gives the generic cancelled text for any other reason.
- **Requester-cancel email.** A requester who cancels their own request is not emailed. The `requester_cancelled` text falls through to the generic cancelled line, so nothing in the template changes if a later change starts sending it.

Recorded while implementing T088 to T094 (backend, US6) in `pkg/services/accessrequest/service.go`, `models.go`, `audit.go` and `pkg/api/accessrequest_policy.go`.

- **Policy body and view.** The request body is the contract body. The response adds `homeType`, `homeUid`, `source` (`{homeType, homeUid}` of the policy that applies, or `null` when none applies), `inherited` (true when `source` is an ancestor folder), `teamPermanentAllowed`, `slackContactPointUid` (string or `null`) and `oncallSourceId` (`0` for none). `approvers` items are `{type, id}`.
- **No policy shows the built-in defaults.** A home with no policy of its own or from an ancestor returns `source: null`, one required approval, the built-in default and maximum durations, and the kinds for the home type. The org default does not apply to folder, team or data source homes. It applies to the org home only, as in `routing.go`. The DELETE fallback is therefore the inheritance or the built-in defaults, not the org default.
- **Org home UID.** The org home always uses the stored UID `org`, so `/policies/org/default` and any other UID on `homeType=org` address the same policy. The org default cannot be deleted (400). It is replaced with PUT.
- **Who may manage a policy.** Org admins manage any policy. Item admins (folder, team or data source Admins) manage their item's policy. The org default is org admin only, and other callers get 403 with `not_org_admin` or `not_policy_admin`. The same check applies to GET, so approver lists are not visible to other users.
- **Save checks.** A save is refused with 400 and stores nothing when any of these fail: `requiredApprovals` is not 1 or 2; the default or the maximum is below 15 minutes; the default is above the maximum after the maximum is capped to the instance maximum; a kind does not apply to the home type; `teamPermanentAllowed` is set on a non-team home; an approver is not a user or team of the org; an approver is listed twice; the Slack contact point UID is malformed; the on-call source does not exist. A missing folder, team or data source is 404 for org admins.
- **Default lowered to refused.** A default above the maximum used to be lowered silently. It is now refused, so the saved values are the ones asked for. The maximum is still capped on save (FR-035), and the cap is not an error.
- **Approvers are replaced in one transaction.** The approver rows are deleted and inserted with the policy row in `savePolicy`, so a failed save leaves the old approvers. A save is validated before it is written, so a refused save changes nothing.
- **Slack contact point is format-checked only.** The service checks the UID shape but does not check that the contact point exists, because the contact point settings reader decrypts the settings. A missing contact point means Slack is not used, as in routing.
- **Audit.** A policy save or removal writes to the server log and the audit sink with the home. It writes no timeline row, because a policy belongs to no request.
- **Route order.** `/policies/org/default` is registered before `/policies/:homeType/:homeUid`, so the org default is never read as an item home.

Recorded while implementing T090, T095 and T096 (frontend, US6) in `public/app/features/access-requests/Policy/`, `public/app/features/browse-dashboards/components/` and `public/app/features/datasources/`.

- **Policy tab gate.** `PolicyTab` reads the `accessRequests` flag through `useFlagAccessRequests` and renders nothing when it is off. The mount points check the flag too, so no tab is shown. `navModel.ts` is not a component, so it reads the same flag client through `getFeatureFlagClient()`.
- **Folder placement.** Folder Permissions is a drawer, not a page. The Policy tab is a second `Tab` in that drawer, shown only when the user may set permissions (`FoldersPermissionsWrite`, the folder admin check).
- **Data source placement.** OSS has no data source Permissions page (the Permissions tab is an enterprise route), so the Policy tab links to `datasources/edit/{uid}/?page=policy`, the same mechanism as the plugin config pages. `EditDataSource` renders `PolicyTab` for that page. The nav entry uses the existing `DataSourcesPermissionsRead` check, so it sits beside Permissions and is not Pro-badged. The server still decides who may save.
- **Kinds per home.** The form offers `view`, `edit`, `admin` on a folder and `query` on a data source, the same list the server uses (`kindsForHome`).
- **Team policies are not here.** `teamPermanentAllowed` is always sent as `false`. The team Policy tab is US7.
- **Durations.** Fixed options from 15 minutes to 24 hours. The client does not know the instance maximum, so the server caps a maximum above it. A default above the maximum comes back as a 400, and the message is shown in the save error alert.
- **Approver labels.** A saved policy returns only `{type, id}` per approver, so loaded approvers show as `User {id}` or `Team {id}`. Approvers added in the form show the login or team name. Resolving names for loaded approvers is a known gap.
- **None choices.** The Slack contact point and on-call source selects use a `None` option (`''` and `0`), not a clearable select. A cleared Slack UID is sent as `null`.
- **Slack choices.** Only contact points of type `slack` from `/api/v1/provisioning/contact-points` are offered.
- **On-call source.** The on-call list comes from `GET /oncall-sources`. The create form, `OnCallSourceForm`, is mounted beside the policy form, not inside it, because nested forms are invalid HTML. It shows only to org admins.
- **Tests.** Jest and RTL cover the policy form (`PolicyTab.test.tsx`), the folder drawer tabs (`FolderPermissionsDrawerContent.test.tsx`) and the data source nav (`navModel.test.ts`). The Playwright journeys are not written in this pass.

Recorded while implementing T097 and T099 (backend, US7) in `pkg/services/accessrequest/service.go`, `grant.go` and `pkg/api/accessrequest.go`.

- **Permanent is an explicit flag.** The request body has `permanent`, not a magic duration, so `durationSeconds` keeps its ≥ 900 rule. `permanent` is refused unless `kind` is `member` (`ErrInvalid`).
- **Refused, not capped.** A permanent request on a team that does not allow it is refused with `permanent_not_allowed`. Capping it to the time-boxed maximum would silently give the requester something other than what they asked for. The time-boxed request is still accepted.
- **Permanent grants have no end.** `access_request_grant.ends_at` is nullable, and a permanent grant stores `NULL`. The sweep and the reminder queries compare `ends_at` with a time, so `NULL` rows never match and are never expired or reminded. The request keeps `granted_duration_seconds` as `NULL`, which marks a permanent request. The grant still has its snapshot, so an approver can still end it early (FR-024) and the revert removes the membership.
- **Team home.** A team request's `target_uid` is the team ID, its home is the team UID, and the approvers are the team Admins unless the team policy names approvers. The policy routes accept `homeType` `team` with the team UID (FR-034 applies: team Admins or org admins).
- **Membership grant.** Apply writes the team membership through the resource permissions service with level `Member`, as in `grant.go`. It records `team_member.was_member` first. Revert removes the membership only when the grant created it and the level is still `Member`, so a level raised separately (for example to `Admin`) is kept.

Recorded while implementing T098 and T100 (frontend, US7) in `public/app/features/teams/` and `public/app/features/access-requests/`.

- **Request control.** `TeamRequestMembership` sits above the team page content and reads the flag through `useFlagAccessRequests`. It asks `GET /eligibility` with `kind=team`, `target` = team UID and `level=member`. `requestable` shows the form, `already_has_access` shows an info alert and no form (so members are never offered a request), `pending_exists` shows a notice, and `refused` shows a warning.
- **Permanent option.** The form offers "Permanent membership" only when `GET /team/{uid}` reports `policy.teamPermanentAllowed`. Checking it hides the duration and sends `permanent: true` with no `durationSeconds`. The time-boxed body sends `permanent: false` and the chosen duration. The duration choices stop at the policy maximum.
- **Team policy tab.** The team route takes a path segment (`/org/teams/edit/:uid/:page?`), so the tab is `org/teams/edit/{uid}/policy`, not the `?page=policy` query used by data sources. It is shown to team admins (`ActionTeamsPermissionsWrite` on the team) and rendered through the shared `PolicyTab` with home `team` and the team UID.
- **Team policy form.** The team home offers the `member` kind only. The save body sends the form's `teamPermanentAllowed` on a team home. Other homes still send `false`, because the server refuses `true` on them.
- **Eligibility kind.** The client type for eligibility accepts `team` in addition to the item kinds.

Recorded while implementing T101 to T107 (backend, US8) in `pkg/services/accessrequest/` and `pkg/api/accessrequest.go`.

- **Extension link.** An extension request stores the grant it extends in `access_request.extension_of_grant_id` (data-model.md). The column is in the create-table definition, because the access request migration has not shipped. A tag starting with `EXTENDS` is read as an xorm extends tag, so the column is named `extension_of_grant_id`.
- **Extend is for the requester only.** A caller who is not the requester gets the plain 404, as cancel does, and not the 403 that T103 lists. The 403 cases are the `/end` cases. The request must be approved and its grant active. A permanent grant returns 400, because it has no end to move.
- **Extend skips the already-held check.** It runs the other create checks: requests enabled, requester enabled, kind allowed, duration limits, and the pending duplicate. A duplicate pending extension returns the existing request.
- **Extension duration.** The duration is measured from the approval, as every grant's is. A zero duration in the service, or `{}` in the body, reuses the original request's requested duration.
- **Extension approval moves the end.** The new end is the approval time plus the extension's granted duration. The end only moves later, through a conditional update on an active grant, so a repeated apply changes nothing. The timeline row `extended` is written on the original request only when the end moves.
- **Extension that outlives its grant.** An approval for an extension whose grant has already ended is refused with 409 `not_active`. A grant that ends while its extension is still approved moves the extension to `expired` or `revoked` with the grant. The sweep does this on its next pass.
- **Sweep settles extensions.** Each pass re-reads every approved extension, up to the batch size, and applies it again. That covers a crash between the approval and the grant update. An extension stays approved while its grant is active, so a backlog over the batch size would wait for the grant to end. That is an accepted limit for v1.
- **End is `RevokeGrant`.** The service method that already implements the early revert (T063) serves `POST /end`. It has the same authorization as a decision, so approvers and org admins can end a grant and the requester cannot.
- **Reminder.** The sweep sends one reminder when a grant has 15 minutes or less left. `reminded_at` is set first, conditionally, so the reminder goes out at most once, and a failed send is logged and not retried. Permanent grants have no end, so they are never reminded. The reminder timeline row uses channel `email`.
- **Reminder email template.** The reminder sends the template `access_request_reminder`, with the data `Name`, `Title`, `EndsAt` (RFC 3339, UTC) and `Link`. The template files are `public/emails/access_request_reminder.html` and `.txt`, and they use only those fields. The email's extend link is `Link`, the request page, where the Extend action is offered. No separate extend URL is sent, because the Go send path passes only these fields.
- **Reminder in-app and Slack.** The in-app signal is the request page, which computes "ends soon" from `ends_at`. It has no store, as in R-9. The Slack reminder is not sent in v1.
- **Extend and end controls (T108).** They sit on the request page (`AccessRequestDetail` in `public/app/features/access-requests/RequestPage/RequestPage.tsx`). Extend shows to the requester of an active grant and posts `{}` to `POST /requests/{uid}/extend`, so the original duration applies. The extension is a new request that goes through approval, and the card says "Extension requested" once it is queued. End shows to approvers and org admins of an active grant, never to the requester, and posts to `POST /requests/{uid}/end`. Both controls are gated by the page's `accessRequests` flag check, the same as the rest of the page.

Recorded while implementing T109 to T114 (US9, cross-organization requests).

- **Owning org as a hint.** `orgId` on `GET /item`, `GET /eligibility` and `POST /requests` names the org the link points to. Zero or absent means the requester's own org. The server never trusts it: the item is looked up in that org with a service identity, so a wrong hint finds nothing and returns 404. A negative value is 400. The request is filed under the owning org (`AccessRequest.org_id`, `Grant.org_id`, FR-044).
- **Instance setting.** `[access_requests] cross_org_requests_enabled` (default `true`, `conf/defaults.ini`). When off, an item in another org returns 404 on `GET /item`, a create returns 403 `cross_org_disabled`, and eligibility returns `refused` with the same reason (FR-046).
- **No elevation across orgs.** `role_editor` and `role_admin` are refused with 400 when `orgId` names another org, because a role is set on the requester's own org membership.
- **Role in the owning org.** Holds and built-in role matches use the requester's role in the owning org, not in their own org. A requester who is not a member has no role there.
- **Membership on approval (FR-045).** Before the access is written, the grant adds the requester to the owning org with the basic role None. `Grant.applied.org_member_before` is written as `false` only when the grant adds the membership. A snapshot without the key, including every same-org grant, has nothing to undo.
- **Membership on reversal.** The access is reverted first, then the membership is removed only if the grant added it and the role is still None. A role raised during the window is kept, as with roles (R-2).
- **Reading and cancelling a cross-org request.** The requester can read, cancel and extend their request from any org, because the lookup falls back to requester-owned requests (`visibleRequest`). Approvers and org admins act on it from the owning org. A decider who is in the owning org but viewing from another org gets 404 until they switch org. This is a known gap.
- **Owning org on the card.** `ItemSummary` returns `orgId` and `orgName`. `RequestPage` shows "Organization: <name>", passes the optional `orgId` prop to the item and eligibility queries, and sends the item's `orgId` in the create body. Omitted when the item has no `orgName`, for example in older mocks. The `NotFoundOrRequest` hook does not read `orgId` from the link yet, so a cross-org link opens the page only when the caller passes `orgId`. Wiring the link's `orgId` is a follow-up.
- **Test fakes.** The org, folder and dashboard fakes filter by org ID. `accessrequesttest.Deps.CrossOrgDisabled` turns the instance setting off in tests.

Recorded while implementing T115 to T119 (US10, org controls).

- **Org switches storage.** `access_request_org_setting` (R-11) holds `requests_enabled` and `elevation_enabled`, one row per org. With no row the defaults apply: requests on, elevation off. The store already had `getOrgSetting` and `saveOrgSetting`; the service adds `GetOrgSettings` and `PutOrgSettings`.
- **Body shape.** `GET` and `PUT /settings` use `{"requestsEnabled": bool, "elevationEnabled": bool}`. Both fields are required on `PUT`, so a body that sets one cannot reset the other. A missing field or malformed JSON is a 400.
- **Who may read and write.** Org admins only, by the requester's org role in the item's own org. Anyone else gets 403 with reason `not_org_admin`, and nothing is written.
- **Enforcement.** `evaluate` checks both flags before the request is filed, so `POST /requests`, `GET /eligibility` and `POST /requests/:uid/extend` are all refused. Disabled requests return 403 with reason `requests_disabled`, and elevation returns 403 with reason `elevation_disabled`. The route stays registered, so the 403 is the permission error, not the 404 used for the toggle-off case. Existing pending requests and active grants are not changed by the flags, so decisions, reversals and expiry still run.
- **Org policy home in the UI.** No route shows the org default policy on its own, so the org settings section embeds `PolicyTab` with the org home (`/policies/org/default`), instead of a link to a page that does not exist. The org home offers `role_editor` and `role_admin` only.
- **Org section gate.** The org details page shows the section only when the `accessRequests` flag is on and the viewer is an org admin. Both gates also apply inside the components.
