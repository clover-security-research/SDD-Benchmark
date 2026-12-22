# Shared Build Links interface contracts

## Creation and management

- Build sidebar and overflow expose Share for eligible authorized users. The dialog takes label, optional sections, lifetime, optional artifact cap and optional delivery. Summary is selected, optional sections start unchecked, unavailable sections have explanations, and the default lifetime is the lesser of seven days and the current max.
- `POST <build URL>/share/create` accepts JSON with required `label`, optional `sections` (console, tests, related, artifacts, rerun), either `days` or `expiresAt` (UTC timestamp), optional `downloadLimit` (1, 3, 5, 10 or null), and optional `delivery` with channel, destination(s) and `whenFinished`. Return 201 with `url`, `expiresAt` and the audit ID. Return field errors with 400 and permission errors with 403 under normal Jenkins authentication and crumb rules.
- `create-share-link JOB BUILD --label LABEL --sections console,artifacts --days 7` returns the URL on stdout and uses normal CLI error handling. The proposed Pipeline step `createShareLink` uses the current run, accepts the same named creation options and returns the URL. Pipeline resolves an authorized initiator under the job's normal execution authorization and applies the same creation policy.
- Build link lists show live records, sections, creator, expiry, views, downloads and delivery state. The creator can extend, revoke or duplicate an eligible live record. Job Configure can list and revoke job links. Administrators can search by job, creator or expiry and revoke individually or in bulk. Mutations use POST. Global policy and job/folder switches use existing configuration surfaces.

## Holder interface

All routes are relative to `/share/<id>/`, including on the configured resource origin. Return generic 404 for unknown or deleted grants and 410 for expired, revoked or sharing-disabled grants. For a live grant, return generic 404 for missing or out-of-scope resources. Apply these checks before revealing resource metadata. Pages contain Jenkins styling with no internal navigation and no internal hyperlinks in user-generated content.

| Method and relative route | Response |
|---|---|
| GET root or `related/<job full name>/<number>/` | Job/build display names, build number, result, start, duration, description and causes, plus permitted sections. Parse the job path as encoded Jenkins name segments with an explicit terminal build number. |
| GET `api/json` on root or related page | Explicit summary projection and permitted section status/progress only. Running consoles poll every five seconds and stop at completion. |
| GET `console/` or `console/text` on root or related page | Annotated and masked console, or masked plain-text attachment. Support incremental console offsets for polling. |
| GET `tests/` on root or related page | Available summary and permitted case detail only. |
| GET `artifacts/` and `artifacts/<path>` on root | Archive list and named attachment. Support HEAD, satisfiable single byte ranges with 206 and unsatisfiable ranges with 416. Download link includes opaque transfer ID for repeat range requests and honors the artifact validator. Return 409 on exhausted capacity with “This link's downloads have been used. Ask the sender for a new link.” |
| POST `rerun` on root | Explicit submission with a short-lived, link-bound form nonce and allowed editable fields. Validate against current job definitions, reject invalid edits or unbuildable jobs and associate a 202 response with an opaque progress handle. |
| GET `rerun/<interaction>/api/json` on root | Queue state until a run exists, then its number and result/status. No general queue, job or build URL. |

Related navigation follows verified edges from the original grant and includes each reachable page's permitted related list. Root-only Artifacts and Re-run never appear on related pages. Queue the same job with retained original parameters and cause “Started through shared link '<label>' (created by <sharer>)”.

## Delivery and operations

Provide authorized dialog POST testing with a sample card and safe bounded diagnostics. Live cards contain label, build, result and URL. Email is available with configured Mailer. Chat supports policy-authorized Slack, Microsoft Teams, Mattermost and Google Chat endpoints. Recheck egress policy on redirects. Deferred delivery uses the terminal result and still-live link, including aborted runs. Failures appear in the link list. Audit operators get redacted lifecycle events with a correlation ID and no usable credential.
