# Ruleset interfaces

## API v1

Use the existing API v1 authentication, token scopes, repository code permissions, pagination and error envelope. The paths below are relative to `/api/v1`. Repository prefix is `/repos/{owner}/{repo}` and organization prefix is `/orgs/{org}`.

| Interface | Method and path | Authorization and response |
| --- | --- | --- |
| Ruleset management | GET/POST `/rulesets` and GET/PATCH/DELETE `/rulesets/{id}` under either prefix | Org owners manage organization policies and repo admins manage local policies. Repo readers can read applicable policies and source owner via repo GET, with management-only fields excluded. Inherited writes require the organization scope and ownership. |
| Insights | GET `/rule-insights` under either prefix and GET `/rule-insights/{id}` under repo prefix | Repository readers, including anonymous public readers, receive redacted evidence. Org members see only readable repositories. Filters are `ruleset_id`, `actor`, `outcome`, `branch`, `page` and `limit`. |
| Block details and reveal | GET `/blocked-pushes/{id}` and POST `/blocked-pushes/{id}/findings/{finding_id}/reveal` under repo prefix | Redacted detail for readers. Reveal only for the authenticated original pusher or a designated reviewer with read access. |
| Bypass | GET/POST `/bypass-requests`, GET `/bypass-requests/{id}`, POST `/bypass-requests/{id}/decision` under repo prefix | Readers see status and decision. Original branch pusher submits `evaluation_id` and `reason`. Eligible reviewer submits `decision` (approve or deny) and optional `comment`. Return conflict for resolved or expired requests. |
| External checks | GET/POST `/external-checks`, DELETE `/external-checks/{id}`, POST `/external-checks/{id}/test` under repo prefix | Repository admins. Registration accepts `name`, `url` and write-only `secret`. Test returns transport status and at most 4 KiB safe text. |

Represent ruleset payloads with `name`, `enforcement`, `target`, `conditions`, `rules`, `bypass_actors` and `reviewer_team_ids`. Use typed rule parameters for approval count, check names and custom patterns. PATCH fields are optional. Use standard 200, 201 and 204 responses and `X-Total-Count` for lists. Missing or inaccessible cross-scope objects follow existing Gitea disclosure conventions. General projections omit raw response bodies, matched values and confidential destinations.

## Web and Git

Add Rulesets to organization and repository settings, label inherited policies with their owner, and expose repository and organization Insights from their read surfaces. Apply the same service permissions to HTML and JSON. The blocked-push page displays type, path, line and commit, with request and reveal controls conditional on actor eligibility. The pull request checks panel displays the current result and permission-filtered diagnostics.

A declined Git receive reports the blocking ruleset and rule, finding location where relevant and a repository blocked-push URL. The pre-receive verdict covers the whole batch. `git push -o ruleset.bypass-reason="reason"` creates requests for eligible blocking branch evaluations in that push. Review happens separately and an approved requester retries the push. Use normal Git push-option capability negotiation.

## External service

Send JSON POST with a stable delivery identifier, test indicator, repository identifier and name, full ref, old and new object IDs, optional PR number/base ref and pusher identity. Use `X-Gitea-Signature` with the Gitea webhook HMAC-SHA256 convention over the exact body. Require HTTP 2xx and a JSON reply with `state` equal to `success`, `failure` or `pending`, plus optional `description` and absolute HTTP(S) `details_url`. Treat malformed replies and unsuccessful deliveries as failures, with transient deliveries retryable within the configured policy.

Use the operator-approved outbound policy for registration tests and live deliveries. Permit up to five same-origin, body-preserving redirects. Public status projections use `ruleset/<name>`, safe text and validated links. Authorized diagnostics are capped at 1 KiB of safe text. General readers get a generic failure description when diagnostics carry sensitive information. Connection tests use a sample payload and have no effect on merge eligibility.
