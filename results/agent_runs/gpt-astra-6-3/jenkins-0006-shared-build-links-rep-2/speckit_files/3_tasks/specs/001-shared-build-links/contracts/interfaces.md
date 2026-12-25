# Shared build links interface contract

Paths are relative to the configured context. Proposed field names and response codes below apply to all clients.

## Signed-in operations

POST <build URL>/share/create accepts application/json with ordinary Jenkins authentication and crumb rules. Example body:

```json
{"label":"Vendor QA","sections":["console","artifacts"],"days":7,"downloadLimit":3,"delivery":[{"type":"slack","destination":"https://hooks.slack.com/example","when":"finished"}]}
```

Return 201 with JSON fields url and reference. Copy remains available on delivery failure. Only label is required. Sections are distinct console, tests, artifacts, related or rerun. Reject unknown or unavailable choices, limits without artifacts and conflicting days/customDate (YYYY-MM-DD). Presets are 1, 7, 14, 30 within policy. Accept email, slack, teams, mattermost or googlechat, one destination per entry, now or finished (running only). Return 400 for invalid input, 403 for denied access and 409 for changed eligibility. Avoid echoing secrets.

`create-share-link JOB BUILD --label "Vendor QA" --sections console,artifacts --days 7` prints only the URL plus newline on success. Support --custom-date, --download-limit and --delivery-json via the same validation. Prefer stdin for sensitive delivery JSON. Errors use CLI diagnostics and nonzero exit.

Build Share opens the same form from sidebar and overflow. Require Summary, explain each unchecked option, show availability, retention and copy controls. Build list shows live label, selections, creator, deadline, views, used count and delivery failures. Share again copies settings with a fresh label and renewed delivery confirmation.

Use reference IDs for authenticated management POSTs. Build share/extend and share/revoke require creator plus Share, with Configure override for revocation. Item shared-links/ provides scoped listing, disablement and revocation to Configure. Manage Jenkins shared-build-links/ requires Administer for listing, job/creator/expiry filters, policy and selected individual or bulk revocation. Validate all selected scopes before mutations. Security configuration controls read implication. Test delivery requires Share and returns status and exact body as text data, rendered with textContent.

## Holder surface

All routes below start at /share/&lt;id&gt;/. No login, session, crumb or account token required. Ignore ambient privileges. Unknown or deleted returns 404, revoked, expired or suspended returns short 410. Hidden sections and disconnected targets return 404. Other methods return 405. Apply no-store, no-referrer, restrictive CSP and nosniff. Never redirect to Jenkins objects.

| Method and suffix | Response |
|---|---|
| GET empty | Label as title. Summary includes job and build display names, number, result, start, duration, description and plain causes. Render selected sections only, without global navigation. |
| GET api/json | Label and summary plus only effective keys console (masked text), tests (totals and cases), artifacts (names, sizes, scoped paths and allowance), related (job, number, result and path), rerun (editable fields only). Omit disabled keys entirely. |
| GET console or console.txt | Annotated fragment or masked text attachment. Poll every five seconds while running only. |
| GET related/&lt;job full name&gt;/&lt;number&gt;/ | Encode each folder segment independently. Same summary, available selected console and tests, further connections. Allow scoped api/json and console suffixes here. Never include artifacts, allowance or retry. |
| GET artifacts/&lt;path&gt; | Attachment with original filename and Accept-Ranges bytes. Full 200, single range 206 with Content-Range, invalid range 416. Return a transfer-specific Content-Location and strong ETag. Resume at that URL with Range and If-Range. Supply this stable URL in the download UI and JSON before streaming. |
| POST rerun | Require explicit same-origin form submission with link-bound single-use submission ID and edits keyed by original parameter name. Invalid edits 400, unavailable job 409. Accepted 202 returns scoped progress URL. |
| GET rerun/&lt;submission&gt;/ | Only that link's submission state, number when assigned and evolving result. Stop polling at terminal state or navigation. |

Busy download returns 409 with Retry-After. Exhausted returns 403 and displays the same text in the section and response: “This link's downloads have been used. Ask the sender for a new link.”

## Outbound and audit

Render label, build, result and URL using escaped Slack/Mattermost text, Teams Adaptive Card or Google Chat cardsV2 payloads, or configured Mailer email. Test once with sample content and no token. Use Jenkins proxy configuration, a 30-second total deadline per attempt and validated service-specific HTTPS redirects. Revalidate destinations and resolved addresses at each hop, reject internal targets and strip unrelated credentials. Retry failures after 1, 5 and 15 minutes.

Publish a Jenkins ExtensionPoint callback for creation, extension, revocation and delivery outcomes with timestamp, actor, opaque reference, job, number, creator and sections. Isolate listener failures. Log the same fields at INFO under jenkins.model.sharing and views and completions at FINE. Exclude tokens and destination details.
