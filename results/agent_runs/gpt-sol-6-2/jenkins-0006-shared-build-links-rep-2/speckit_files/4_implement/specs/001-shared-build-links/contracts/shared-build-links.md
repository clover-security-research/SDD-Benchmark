# Shared Build Links Interface Contract

Paths are relative to the configured Jenkins context root. The build path is the standard Jenkins URL for a specific run.

## Creation and management

| Surface | Contract |
| --- | --- |
| Build Share action and POST `{build}/share/create` | Authenticated with Job/Read and effective Run/Share. Submit label, expiry preset or custom date, optional section IDs and optional artifact cap. Summary is implicit. Return HTTP 201 with `id`, `url` and `expiresAt`; provide 400 for invalid choices and 403 for insufficient permission. Use standard Jenkins CSRF handling. |
| CLI `share-build JOB BUILD --label LABEL --expiry DAYS_OR_DATE [--sections LIST] [--download-cap N]` | Same service and validation, URL on stdout, ordinary CLI errors and exit codes. Use a comma-separated list of `console,tests,related,artifacts,rerun`. |
| Pipeline | Call the CLI or POST from a Pipeline with explicitly bound credentials for an authorized user. Capture the URL as a return value and keep it out of console logs unless the author chooses to disclose it. Example transport in the quickstart. |
| Build list | Effective Run/Share sees live records with label, sections, creator, expiry, views and completed downloads. Creator can extend or revoke their live link. Share again opens creation with a required fresh label and expiry. |
| Job and controller lists | Job/Configure lists live shares for the job and revokes any of them. Overall/Administer lists retained shares, filters by job, sharer and expiry, and revokes individually or in bulk. Mutations use authenticated POST. |
| Delivery dialog | Select Mailer recipients or an approved Slack, Teams, Mattermost or Google Chat destination ID. Show up to five recent approved IDs by safe display name. Test delivery returns provider status and sanitized detail. Create remains successful if delivery fails. Deferred and retry status appears in the build list. |

## Holder surface

Base URL is `/shared-build/{token}/` on the resource root if configured, otherwise on the main root. Resolve every request against the token, source existence, current policies and selected sections. Responses use `Cache-Control: no-store` and `Referrer-Policy: no-referrer`. Holder HTML uses local assets and omits Jenkins navigation and unrelated links.

| Relative path | Method and response |
| --- | --- |
| Base | GET renders label and Summary with job/build display names, number, result, start, duration, description and causes. Section controls reflect current authorization and content availability. |
| `status.json` | GET projects the same authorized summary, live status and section payloads or scoped section URLs. Use offset/page arguments for bounded console and test data. |
| `console`, `console.txt` | GET provides annotated progressive HTML with cursor and completion status, or equivalently masked plain text. The page polls every five seconds during the run and stops when finished. |
| `tests` | GET returns summary and individual cases when present through the optional test provider. |
| `related`, `related/{jobFullName}/{buildNumber}/` | GET lists links with names, build numbers and results. Encode the job full name reversibly as a path component and validate the exact decoded identifier. Related pages apply the same HTML, JSON, Console, Tests and relationship rules, with Summary always present. |
| `artifacts` | GET lists safe artifact paths, preserving original filenames. |
| `artifacts/transfer` | POST allocates a transfer URL bound to one artifact. Validate a scoped form token. |
| `artifacts/transfer/{id}/{filename}` | GET returns 200 for a full file, 206 for a satisfiable single range or 416 for an unsatisfiable range. Preserve Content-Disposition filename and stable range metadata. HEAD returns metadata without charging. Retry/resume uses the same transfer URL and the same file identity. |
| `rerun`, `rerun/{handle}/status.json` | POST queues an explicit submission with a one-time, action-bound form token, allowing edits only to approved string and choice fields. Prevent unrelated queue coalescing with a submission-specific queue action. Return a short-lived holder handle and expose only the new build number and result via GET when available. Use page-local state plus a best-effort leave invalidation and idle expiry. |

Unknown tokens, deleted sources and inaccessible sections or related targets return 404. Retained expired, revoked and suspended shares return 410. Exhausted artifact listing and new downloads return 409 with “This link's downloads have been used. Ask the sender for a new link.” Pending admitted transfers retain their reservations until completion or expiration. Invalid rerun parameters return 400 and newly unbuildable jobs return 409 without scheduling. Scope any crumb exclusion to the exact holder POST routes that validate their own form tokens.
