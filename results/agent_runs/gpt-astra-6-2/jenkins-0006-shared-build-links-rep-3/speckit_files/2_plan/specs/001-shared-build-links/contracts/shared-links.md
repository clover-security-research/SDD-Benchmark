# Shared build link interface contract

## Creation and management

Authenticated POST requests use Jenkins' usual CSRF protection. The sidebar, overflow action, CLI and JSON share validation. The dialog starts with Summary, explains each option in one line, and disables unavailable options. Console requires the feature switch, Tests needs results, Artifacts needs accessible archived files, Related needs an eligible connection and Re-run needs Job/Build and a buildable supported job. Honor any configured artifact permission when delegating. Recheck availability on submission.

`POST <build URL>/share/create` accepts application/json. Example:

```json
{"label":"Firmware release","sections":["console","artifacts"],"days":7,"downloadLimit":3}
```

Offer 1, 7, 14, 30 days or a custom duration within controller policy. Accept an explicit custom expiry instant as an alternative to days. Exactly one lifetime choice is required. The allowance defaults to unlimited and accepts 1, 3, 5 or 10. Reject unknown fields/sections, unavailable options and conflicting lifetimes with 400. Use ordinary Jenkins permission responses for unauthorized management requests. Return 201 with JSON fields url, reference, sections and expiresAt (null for retention). Choose the configured resource root first, otherwise the configured Jenkins root, preserving the context path. Show Copy immediately, independently of notification success.

`create-share-link JOB BUILD --label LABEL --sections console,artifacts --days 7` resolves folder-qualified jobs, accepts equivalent expiry, allowance and optional delivery inputs, writes the URL to stdout on success and uses normal Jenkins CLI error exits. Delivery input on all channels carries provider, destinations and timing (immediate or on completion).

| Management surface | Operations and authority |
|---|---|
| Build Share and live link list | Authenticated effective Run/Share. Show label, sections, creator, expiry/retention, views, downloads and delivery state. Creator retaining Share may POST extension or revocation. Share again revalidates copied options and new label under caller's rights. |
| Job Shared links and scoped controls | Job/Configure lists and revokes any grant on that job and controls job suspension; folder Configure controls its subtree. |
| Manage Jenkins → Shared Build Links | Overall/Administer lists all retained records filtered by job, sharer and expiry, with individual/bulk POST revocation. Edit global enablement, maximum and section availability. Configure Global Security hosts the Read implication. |
| Delivery dialog | Authenticated sharer can send a test, select private recent destinations, deliver immediately or defer a running build. Render exact provider status and body as escaped inert text only to requester. Email accepts multiple addresses when Mailer is configured. Cards carry label, build, result and URL. |

## Holder routes

All paths below are relative to `/share/<id>/`. No login, cookie, crumb or other credential is required. Validate canonical path segments before routing; reject ambiguous encodings and traversal. Return 404 for unknown IDs, unavailable sections or out-of-scope targets. Known suspended, expired and revoked links return 410 with a localized reason. Apply checks equally to GET, HEAD, range, JSON and POST. Mark holder responses private/no-store, suppress referrers, serve artifacts as attachments, and avoid external assets and raw bearer logging.

| Method and path | Result |
|---|---|
| GET root or api/json | Title is the escaped label. Summary contains job and build display names, number, result, start, duration, description and safe cause descriptions. HTML omits login, sidebar, job breadcrumbs and search. JSON projects the same enabled sections, with holder-local URLs. |
| GET console, consoleText, tests, tests/case/<case-id> | Selected masked console with safe annotations, plain text, test summary and escaped case details respectively. Poll console every five seconds only during a running build. |
| GET related/<job full name>/<number>/ | Encode each folder/name segment separately. Resolve the final number against an eligible connected run. Show all eligible upstream ancestors and immediate downstream consumers of this run with name, number and result. Repeat the scope check for nested JSON, Console and Tests. No artifact or queue routes on relatives. |
| GET artifacts and GET/HEAD artifacts/file/<path> | List direct holder-local download links with an opaque transfer correlation value unique per download intent. Resume with the same URL. Reopening the listing can start a fresh intent. Use Content-Disposition with original filename, Content-Length, Accept-Ranges and stable ETag. Support 200 whole file, 206 with Content-Range, 416 invalid range and If-Range behavior. Stream only regular, contained archive entries and verify file version before merging progress. Serialize competing requests for the same intent when necessary. |
| POST rerun and GET progress/<attempt> | Require explicit JSON POST, reject foreign Origin when supplied, disallow cross-origin reads and exempt only this exact holder POST from crumbs. Revalidate grant, buildability and supported current parameter definitions. Preserve original noneditable values privately, including secrets. Accept only string edits and current offered choices. Submit a parameterized queue item with normal QueueItemAuthenticator behavior, no creator impersonation. Return 202 with holder-local progress URL; show queue state, then run number and result. GET never schedules. |

An in-progress reservation can resume while other slots are reserved. If all remaining slots are busy, respond with a retryable conflict. Once exhausted, return 410 for every file request and replace the artifact listing with “This link's downloads have been used. Ask the sender for a new link.” Other sections remain usable. Render re-run cause text on the ordinary run page as “Started through shared link '<label>' (created by <sharer>)”.

## Operator output

Use jenkins.share at INFO for creation, extension, revocation and delivery and publish immutable equivalent events through a Jenkins ExtensionPoint. Include correlation reference, job, number, sharer and sections. Views and completed downloads use FINE. Never include redeemable URLs, webhook secrets or recipient details. Add weekly creation totals, section and delivery-type counts and fraction opened to the existing opt-in UsageStatistics payload. Use fixed weekly cohorts and send aggregate values only.
