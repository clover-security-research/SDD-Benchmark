# Contract: Authenticated sharer, owner and admin endpoints

All endpoints use normal Jenkins authentication and the normal crumb rules: session requests need a
crumb, and API-token requests are exempt through existing rules. All state-changing endpoints are
`@POST` (`org.kohsuke.stapler.verb.POST`). Errors return JSON
`{"status":"error","message":"<localised>"}` with the given HTTP status.

## Build level: `ShareBuildAction` at `<job URL>/<number>/share-build/`

Visible and usable when the feature is enabled, sharing is allowed for the job, and the user has
Run/Share (research R6).

| Method & path | Permission | Request | Response |
|---|---|---|---|
| `GET dialog` | Run/Share | — | HTML fragment for the dialog (section states, lifetimes, parameters, delivery options, recent destinations). |
| `GET sectionStates` | Run/Share | — | `{"CONSOLE":{"enabled":true},"TESTS":{"enabled":false,"reason":"This build has no test results."},…}` |
| `POST create` | Run/Share + per-section (data-model §1) | see below | `201 {"url","ref","label","expiresAt","sections":[…]}` |
| `POST sendTest` | Run/Share | `{"webhookUrl"}` | `200 {"allowed":true,"status":200,"body":"<≤2KB, escaped>"}` or `400 {"allowed":false,"message":"…"}` with no request made |
| `GET links` | Run/Share | — | Live links of this build. Own links include `url`. Other links include only `ref`, `label`, `sharer`, `sections`, `expiresAt`, `downloadsUsed`, `downloadLimit`, `views`, `deliveries:[{type,host,status}]` |
| `POST links/<ref>/extend` | sharer of link + Run/Share now | `{"days":N}` or `{"until":"yyyy-MM-dd"}` | `200 {"expiresAt"}`. `400` if beyond `max` from today. |
| `POST links/<ref>/shareAgain` | sharer of link + Run/Share + per-section, now | `{"label", "days"/"until"}` | `201` as `create` |
| `POST links/<ref>/revoke` | sharer (Run/Share), or Item/Configure on job, or Administer | — | `200` |

`create` request (form-encoded `json` parameter as in Jenkins forms, or `application/json`):

```json
{
  "label": "Vendor X – nightly",
  "sections": ["CONSOLE", "ARTIFACTS"],
  "days": 7,
  "until": null,
  "downloadLimit": 3,
  "editableStringParams": ["BRANCH"],
  "delivery": {
    "emails": ["a@example.com"],
    "webhookUrl": "https://hooks.slack.com/services/…",
    "sendWhenFinished": true
  }
}
```

Validation (all failures are `400`, and nothing is created):

- `label` is required and is 1–100 chars.
- Exactly one of `days` ∈ {1, 7, 14, 30} or `until` (a date after today) is given, and the resulting
  expiry is ≤ `maxLifetimeDays` from now. Example message: "The maximum link lifetime is 30 days."
- Each section must be eligible (data-model §1 table) and not disabled controller-wide.
- `downloadLimit` ∈ {1, 3, 5, 10} or null, and only with ARTIFACTS.
- `editableStringParams` are only allowed with RERUN, and each must be a string parameter of the
  build.
- `delivery.emails` requires a configured `SharedLinkMailSender`.
- `delivery.webhookUrl` must pass `WebhookDestinationPolicy`.
- `sendWhenFinished` requires the build to be running.

Feature disabled or sharing off for the job → `403`.

## Job and folder level: `ItemSharedLinksAction` at `<item URL>/shared-links/`

| Method & path | Permission | Response |
|---|---|---|
| `GET /` | Item/Configure | Tab: all live links for the job, or for every job under the folder (no ids). |
| `GET links` | Item/Configure | JSON list (same fields as the build `links` list, without `url`). |
| `POST revoke?ref=…` | Item/Configure | `200` |
| `POST setSharingAllowed?allowed=false\|true` | Item/Configure | `200`. Takes effect on the next holder request. |

## Controller level: `SharedLinksManagementLink` at `<root>/manage/shared-build-links/`

| Method & path | Permission | Request | Response |
|---|---|---|---|
| `GET /` | Administer | `?job=&sharer=&expiresBefore=&expiresAfter=` | Settings form + filtered table |
| `POST configure` | Administer | `enabled`, `maxLifetimeDays` (1–180), `disabledSections[]`, `webhookHostAllowlist` (one per line) | redirect back. `400` with a field message when invalid. |
| `GET links` | Administer | same filters | JSON list (no ids, no webhook URLs) |
| `POST bulkRevoke` | Administer | `refs=<ref>&refs=<ref>…` | `200 {"revoked":N}` |

## Configure Global Security

`SharedBuildLinksSecurityConfiguration` adds the checkbox **"Users with Job/Read may share builds
(Run/Share implied by Job/Read)"**, bound to `shareImpliedByRead`, default checked.

## Permission

`hudson.model.Run.SHARE`: id `hudson.model.Run.Share`, group `Run`, scope `RUN`, with description
"Create shared links that let people without a Jenkins account view this build."
