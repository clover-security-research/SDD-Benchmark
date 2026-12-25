# Shared Build Links interface contract

## Authenticated creation and management

POST JSON to `<build URL>/share/create`. The same service accepts the Jelly form and CLI. Session-authenticated mutations use ordinary Jenkins CSRF protection. Accept Jenkins API-token authentication through the existing filter. Example request:

```json
{"label":"Vendor review","sections":["console","artifacts"],"days":7,"downloadLimit":3}
```

Return 201 with `{"url":"https://configured-host/share/<id>/"}`. Include any configured context path. Prefer the configured resource root, otherwise use the configured Jenkins root. The UI offers Copy. CLI example:

```text
create-share-link JOB BUILD --label "Vendor review" --sections console,artifacts --days 7
```

CLI prints the URL on stdout on success, diagnostics on stderr and a nonzero exit on failure. Map optional inputs consistently: sections (console, tests, artifacts, related, rerun), days or expiresOn (ISO local date), downloadLimit (omitted/unlimited, 1, 3, 5, 10), delivery (type, recipient list or webhook URL, timing). CLI accepts equivalent named options including --expires-on, --download-limit, --delivery-type, repeated --recipient, --webhook-url and --send-when-finished. Presets are 1, 7, 14 and 30 days within the current maximum. End a custom day in the controller time zone, rejecting past or out-of-bound instants. Reject conflicting expiry fields, unavailable sections, invalid caps and unavailable delivery settings with 400. Require a nonblank label, default Summary alone. No partial creation on failure.

Build readers with effective Share see live records with label, sections, creator, expiry, view/download counts and delivery status. Creator plus current Share can extend a live grant or revoke their grant. Share again uses creation eligibility, requires a new label, resets usage and delivery. Job/Configure grants job-wide listing and revocation. Folder/job Configure controls local suspension, Overall/Administer controls global policy, filtered retained lists and individual/bulk revocation. Use internal references in management forms. All changes and Send test use permission-checked POST.

## Holder routes

All paths below are relative to `/share/<id>/`. Authorize every request before rendering, streaming or honoring conditional/range headers. Responses use `Cache-Control: no-store` and `Referrer-Policy: no-referrer`. Use explicit handlers and scoped assets on both origins. The grant works without a session. Reject ordinary Jenkins object traversal and unrelated IDs with 404. Retained inactive grants return 410 and a short reason.

| Method and path | Response |
| --- | --- |
| GET root, GET api/json | Same effective projection. Label as title, job/build display names, number, result, start, duration, description and causes. Only permitted optional keys and scoped URLs. Use Jenkins logo and header without search, sidebar or job breadcrumbs. Count successful root HTML or JSON reads as views; section polls and assets do not add views. |
| GET console/, console/text | Complete safe annotated or downloadable masked text. Poll incremental output every five seconds only while running. |
| GET tests/, tests/case/<case-id>/ | Summary and individual cases from this authorized run. Escape case output. |
| GET related/<job full name>/<number>/ | Resolve folder path segments and number against reachable builds. Related projections include Summary, eligible Console and Tests and further related entries. Apply identical guards to their JSON and section subpaths. |
| GET artifacts/ | List original archived filenames. Give each download initiation a scoped resumable URL with transfer ID; a resumed Range request reuses that URL. |
| GET or HEAD artifacts/<transfer-id>/<path> | Match a canonical file beneath the archive root. Serve attachment with original filename, Accept-Ranges and validator. Full GET 200, single satisfiable range 206 with Content-Range, unsatisfiable range 416; ignore unsupported multipart ranges per HTTP semantics and serve full content. HEAD is free. After exhaustion return 409 and display “This link's downloads have been used. Ask the sender for a new link.” in list and download response. |
| POST rerun/, GET rerun/status/<handle>/ | Require live Re-run on original source and valid buildability at submission. Narrow crumb exemption to this specific holder operation; require an explicit submission bound to the bearer, independent of cookies. Reuse source parameter values. Allow edits only to existing strings/choices with current valid definitions, validate choice membership, reject unknown or noneditable fields. Return 202 with scoped status location on queue acceptance; 409 for unbuildable/refused. Status exposes queue state then new number and progressing result. |

Record the normal build-history cause as “Started through shared link '<label>' (created by <sharer>)”. Use safe escaped display snapshots. Never return queue objects, parameter secrets or ordinary build URLs.

## Delivery and observation

Email requires configured Mailer SMTP and one or more valid recipients. Slack, Teams, Mattermost and Google Chat use provider-specific incoming webhook formats. Send test immediately sends a sample card and displays the exact final provider HTTP status and body as inert text, or a connection diagnostic when there is no response. Render diagnostics only to the requester. Validate HTTPS provider origins and webhook path shapes on initial and redirect requests; configure administrator-approved origins for tenant-hosted providers such as Mattermost. Use controller egress proxy settings and one 30-second total deadline. Do not forward a card to an unapproved origin.

Send cards with label, build, current/final result and bearer URL. For on-finish delivery, trigger on any terminal result including ABORTED. Retry failed sends after successive delays of 1, 5 and 15 minutes. Recheck liveness before each attempt; skipped pending sends stay skipped. Emit INFO creation, extension, revocation and delivery events through jenkins.share and an audit extension point, with internal reference, job, build, sharer and sections. Emit view/download events at FINE. Omit usable bearer URLs, webhook values, response bodies and request paths containing credentials from logging and telemetry.
