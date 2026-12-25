# Shared build link interfaces

## Authenticated controller interfaces

The build sidebar and overflow Share action require an authenticated reader with effective Run/Share. Provide a required label, locked Summary, plain-language section descriptions and eligibility feedback. Show limit and delivery controls only when applicable. Validate identically over all three creation channels.

| Operation | Input and outcome |
| --- | --- |
| POST BUILD/share/create | JSON below. Return 201 with url, reference and expiresAt. Use configured resource root or configured controller root, preserving context path. Normal Jenkins POST/crumb or API-token rules apply. |
| create-share-link JOB BUILD --label LABEL --sections console,artifacts --days 7 | Resolve the full job name as the caller. Print the usable URL on stdout. Nonzero exit and diagnostic on failure. Expose equivalent custom expiry, limit and delivery options. |
| Build link list | Run/Share lists live links with label, creator, sections, expiry, views, downloads and delivery status. Show copy only to a creator retaining permission. Creator may extend or revoke via POST. Share again requires Run/Share, a fresh label and expiry, and copies currently eligible selections. |
| Job/folder configuration | Job/Configure changes scope policy. Job Shared links tab lists that job's links and permits revocation via POST by management reference. |
| Manage Jenkins → Shared Build Links | Overall/Administer sees retained links filtered by job, sharer and expiry, bulk revokes by reference and sets controller policy. Configure Global Security exposes the read implication. |
| Send test | Authenticated share management POST with provider and URL. Submit sample without bearer. Display upstream status and body as escaped text, including on provider rejection. Surface transport errors separately. |

```json
{"label":"Firmware QA","sections":["console","artifacts"],"days":7,"artifactLimit":3,"delivery":{"type":"copy"}}
```

Choose exactly one of days (1, 7, 14, 30) and customDate (local YYYY-MM-DD). Summary is implicit. Optional section keys are console, tests, artifacts, related and rerun. Require test results, archived files, eligible relations and a buildable enabled job for the respective selections. Reject unknown or unavailable selections and invalid limits (unlimited, 1, 3, 5, 10). Delivery accepts copy, email with recipient list, or slack, teams, mattermost, googleChat with URL and optional sendWhenFinished. Require configured Mailer for email. Send cards with label, build, result and link. Validation errors return 400, insufficient permission follows Jenkins access handling.

## Holder interfaces

All routes below are relative to /share/<id>/. No login, cookie, API token or Jenkins crumb is needed. Send Cache-Control: no-store and Referrer-Policy: no-referrer on holder responses. Match explicit routes and verbs, with no arbitrary Stapler traversal or plugin action forwarding. Unknown ID, inaccessible section, unrelated or missing target returns 404. Known expired, revoked or policy-disabled grant returns 410 with a short localized explanation.

| Route | Contract |
| --- | --- |
| GET ./ and GET api/json | Label title, job/build display names, number, result (nullable while running), start time, duration, description and safe causes. HTML uses the standard header with sidebar, search and breadcrumbs omitted. JSON contains summary and only currently available section data or scoped continuation links for large content. |
| GET console/, console/text | Full sanitized annotated log or downloadable masked plain text. Running pages poll increments every five seconds and stop on completion. |
| GET tests/ and tests/case/<key>/ | Summary and case details via scoped adapter keys. Re-resolve case under this run. |
| GET related/<encoded full job name>/<number>/ | Encode each full-name component separately. List distinct recursive upstreams and immediate downstreams for the displayed run. Every address requires reachability from the original through permitted navigation edges under current policy. Only Summary, selected available Console/Tests and newly computed related navigation exposed. Related subroutes and JSON use the same resolver. |
| GET artifacts/ and GET or HEAD artifacts/file/<path> | Original run only. Safe attachment filename, byte ranges, 200/206 with length and validator, 416 for unsatisfiable ranges. Return a continuation location scoped to this transfer for resumption. Exhausted list or download returns 410 with “This link's downloads have been used. Ask the sender for a new link.” Busy final reservation returns retryable 409 while the transfer is outstanding. |
| POST rerun and GET rerun/<operation>/ | Only original run. Narrow crumb exemption for the exact POST route, explicit submission, reject foreign Origin when supplied. Copy stored parameters on server. Accept only named edits to standard string values and current valid choices. Preserve other values without serializing them to the holder. Refusal returns conflict and no build number. Accepted response returns 202 with progress URL. Show queued state then assigned number and current result while page remains open. |

Render ShareLinkCause on the new build as “Started through shared link '<label>' (created by <sharer>)”. HTML-escape both interpolations. Build management, holder and delivery URLs use distinct dispatch paths. Holder URLs never authorize configuration or management.
