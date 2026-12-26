# Shared Build Links interface contract

All paths are relative to the configured Jenkins context. Proposed names below are shared by clients.

## Management

Share appears in the run sidebar and overflow for signed-in readers with effective Run/Share. The dialog requires label, locks Summary on, explains each unchecked option in one line and disables policy-blocked or unavailable choices. Require results, archives, eligible edges or a buildable supported job with delegation rights respectively for Tests, Artifacts, Related and Re-run. Show effective deadline or retention before confirmation and Copy immediately on success.

POST <run-url>/shared-links/create accepts application/json, for example

```json
{"label":"Release 42","sections":["console","tests"],"days":7}
```

Optional sections also accept artifacts, related and rerun. Choose days (1, 7, 14, 30) or customDate (YYYY-MM-DD). Omit both for the default. Optional allowance requires artifacts. Optional deliveries is an array of objects with type, destination and whenFinished boolean. Each email address is a separate destination. Reject unknown fields, unavailable options and invalid combinations before saving anything. Return 201 with reference, url, expiresAt (ISO instant or null) and retained. Return 400 with field and reason, 403 for insufficient rights, 404 for invisible targets. Require POST and normal Jenkins crumb protection for browser mutations. Automation uses API-token authentication.

CLI `share-build JOB NUMBER` reads the same JSON on stdin, prints the URL on success and returns nonzero with sanitized errors otherwise. Pipeline uses the same REST POST against BUILD_URL with bound credentials, tracing disabled and response captured privately.

Under the run action, POST extend accepts reference and lifetime for the creator retaining share rights. POST copy accepts reference and reviewed creation fields with new label and fresh recipients. POST revoke accepts reference for own links with Share or any job link with Configure. Scope references to the addressed run. Show live rows with label, sections, creator, deadline, views, completions, allowance and per-destination state. Job Shared links lists all live job rows for Configure. Manage Jenkins → Shared Build Links requires Overall/Administer for policy, all states, job/creator/expiry filters and POST revoke with one or more references. Confirm every selected reference before bulk mutation. Job and folder disablement requires Configure. Configure Global Security controls implicit Share.

## Holder

Use /share/<id>/ as base. Serve without session or ambient authority. Reject unknown routes and ungranted sections with 404, invalidated known grants with 410 and a short notice. Set no-store, no-referrer, nosniff and restrictive CSP. Escape all text, filter description and cause links, suppress external resources, search, sidebar and breadcrumbs. Redact paths in application diagnostics and document reverse-proxy access log redaction. Only GET/HEAD reads and the explicit retry POST are supported.

| Relative path | Response |
| --- | --- |
| empty or api/json | HTML or JSON with label, job and build display names, number, result, start, duration, description and safe causes. Include only selected available section data and scoped links, never raw model exports. |
| console/, console/text, console/progress?start=N | Annotated output, masked text attachment or masked incremental output with next byte offset and completion flag. Poll every five seconds only while running. |
| tests/, tests/<case-id>/ | Counts and scoped case details. Resolve opaque case IDs within this run only. |
| related/<job-path>/<number>/ | Encode each full-name segment separately. Permit the same summary, JSON, console, tests and related navigation under this base. All related links use the original base. |
| artifacts/, artifacts/<file-id>/<transfer-id> | List scoped attachments and stable resume URLs. Resolve only enumerated archive entries, exclude unsafe paths and symbolic escapes. HEAD is free. GET returns 200 or single-range 206 with Accept-Ranges, Content-Range where applicable, long Content-Length and safe original filename in Content-Disposition. Invalid ranges return 416. |
| rerun, rerun/status/<handle> | POST confirmation with edits returns 202 and progress handle. GET status reports queue state then number and result only. |

At exhaustion show “This link's downloads have been used. Ask the sender for a new link.” in the section and return 409 with that text for downloads. Temporary reservation contention returns 409 with Retry-After. Summary stays available.

Run again requires a short-lived single-use form nonce and same-origin submission, with a narrowly scoped CrumbExclusion only for this sessionless POST. Bind edits by original name to current plain string or choice definitions, reject unknown, changed, protected or invalid inputs with 400. Preserve untouched typed values server-side. Return 409 with reason for unavailable jobs or queue rejection. Record “Started through shared link '<label>' (created by <sharer>)” as the cause. Never return a normal queue or run URL.

## Delivery and audit

POST test under the authenticated run action uses the same validation as creation. Return remote status and exact body as inert dialog text, or a timeout or connection error. Never persist response bodies. Show only the caller's recent URLs. Offer email only with configured Mailer. Format Slack, Teams, Mattermost and Google Chat cards with label, build, result and URL. Require HTTPS and provider-specific approved host and path rules, including administrator-approved Mattermost origins. Reject userinfo, unapproved ports, private addresses and cross-provider redirects. Revalidate every regional redirect before forwarding, limit to three hops and a 30-second total timeout through controller proxy settings.

Publish INFO creation, extension, revocation and delivery events to logging and audit extensions with reference, job, number, creator, sections, actor, instant and outcome. Use FINE for views and completed downloads. Exclude bearer URLs, parameters, recipients and secrets. Opt-in reports contain weekly creation counts, section and delivery type totals and opened fraction only.
