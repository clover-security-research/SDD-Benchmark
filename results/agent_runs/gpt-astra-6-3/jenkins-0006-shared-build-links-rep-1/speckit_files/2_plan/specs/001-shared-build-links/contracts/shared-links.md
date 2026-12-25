# Proposed shared link interfaces

All paths are relative to the configured context. Management uses normal Jenkins authentication, POST and crumb enforcement with existing API token rules. Deny unauthorized operations with 403 or normal item concealment. Return field errors with 400 and no partial creation.

## Creation and management

POST `<run-url>shared-links/create` with application/json. CLI equivalent is `share-build JOB NUMBER` with the same JSON on stdin. Both return the same object (HTTP 201 or CLI stdout and exit zero). CLI errors use stderr and nonzero exit.

```json
{"label":"Vendor A","days":7,"sections":["artifacts"],"downloadLimit":3}
```

```json
{"reference":"<audit-reference>","url":"<configured-root>/share/<id>/","expiresAt":"<UTC-instant>"}
```

Use resource root if configured, otherwise Jenkins root. Reject missing trusted root. Show Copy once. Require signed-in read and effective Share. Require exactly one of integer days (1, 7, 14, 30 within policy) or local date `expiresOn` (YYYY-MM-DD) for dated links. Retained builds omit both and return null expiry. Dialog preselects seven days capped by policy, previews expiry and explains retention. Summary always included. Default sections empty. Explain each checkbox in one line. Reject unknown, disabled or unavailable flags. Require reports for tests, archived files for artifacts, eligible edges for related and buildable enabled job with delegated build authority for rerun. Console requires enabled policy. Optional downloadLimit only for artifacts, omitted means unlimited, otherwise 1, 3, 5 or 10.

- Build Shared links lists live entries for effective sharers with reference, label, flags, creator, deadline or retention, views, downloads and delivery status. Under `shared-links/<reference>/` POST extend with new lifetime or revoke as creator retaining Share. POST duplicate as an authorized sharer with new label and current valid settings. Show Share in sidebar and overflow only when enabled and authorized.
- Job Shared links lists live job entries for Item.CONFIGURE and permits POST revoke within that job. Job or folder configure permits local disable only within its scope. Global Security controls the read implication.
- Manage Jenkins → Shared Build Links requires ADMINISTER for listing all states, filtering by job, creator and expiry interval, changing settings and POST revoke of one or selected references. Recheck scope on every mutation. Audit events contain event type, reference, job, number, creator, sections, actor, timestamp and applicable outcome. Lists and events omit secrets.

## Holder

GET `/share/<id>/` and its `api/json` child share one projection. Ignore session privileges. Set private no-store, no-referrer, nosniff and restrictive CSP. No generic Stapler traversal, controller chrome, search or external assets. Unknown/deleted identity or inaccessible child returns 404. Expired, revoked or disabled link returns 410 with short reason. Apply these checks before conditional, range and progress responses. Count only successful HTML landing opens.

JSON includes label and summary (jobDisplayName, buildDisplayName, number, result, startedAt, durationMillis, description, causes as text). Running result may be null. Optional keys below exist only when visible. Use scoped relative child links and no raw Jenkins objects.

| Key | Child interface and behavior |
|---|---|
| console | GET console?start=byteOffset returns masked annotated chunk, next offset and complete flag every five seconds while active. GET console.txt downloads masked text. |
| tests | Totals and case links to GET tests/<caseId>/ for escaped details scoped to this run. |
| related | Job, number and result with GET related/<job full name>/<number>/ using encoded path segments. Reject ambiguous paths. Repeat projection and child routes relative to that page with only Summary, eligible Console, Tests and onward related navigation. |
| artifacts | File names and scoped GET artifacts/<fileId> attachment URLs. Support GET 200, single byte Range 206 with Content-Range, 416 for invalid ranges, HEAD without charge, original safe filename and opaque continuation via Transfer-Id response/request header. Return 409 for temporarily reserved capacity. At exhaustion replace list with message and return 403 on file requests. |
| rerun | Editable original string and choice fields and current options only. POST rerun with edits and single-use form nonce returns 202 and scoped progress URL. GET progress/<handle> returns status, number when assigned and result only. |

Exhaustion text is “This link's downloads have been used. Ask the sender for a new link.” Reject unknown edits, invalid choices, changed incompatible definitions or unbuildable jobs with an explanation before queueing. Only exact holder retry POST gets a narrow CrumbExclusion with independent nonce validation and same-origin form checks. GET never schedules. Normal cause text is “Started through shared link '<label>' (created by <sharer>)”.

## Delivery

Creation forms may include delivery with timing now or finished (running builds only) and a destinations array of channel and address pairs. Channels are email via configured Mailer, slack, teams, mattermost and googleChat. Offer only the current user's five recent webhook choices by private reference. Authorized POST to the build's shared-links/test sends a sample immediately and renders exact HTTP status and body as inert text to that sender only.

Use provider-specific JSON cards with label, build, result and URL. Use Jenkins proxy-aware HTTP transport with a 30-second deadline. Validate HTTPS destination and every bounded manual redirect against provider rules or administrator-approved self-hosted origins. Reject credentials in authority and unapproved internal endpoints. Preserve POST only for supported redirects. Never log addresses or response bodies. Finished delivery includes aborted results. See [delivery state](../data-model.md).
