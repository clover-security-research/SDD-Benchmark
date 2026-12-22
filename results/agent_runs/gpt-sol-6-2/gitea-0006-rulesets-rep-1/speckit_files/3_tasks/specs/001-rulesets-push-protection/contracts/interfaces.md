# Interface contracts

## Web and REST

Proposed REST resources use the existing `/api/v1` prefix, token scopes and pagination conventions. Web views use the same authorization and validation.

| Resource or action | Authorization and behavior |
| --- | --- |
| `GET/POST /orgs/{org}/rulesets`, `GET/PATCH/DELETE /orgs/{org}/rulesets/{id}` | Organization owner manages organizational policy. Payload includes name, mode, target kind, selectors, rules, actor IDs and reviewer team IDs. |
| `GET/POST /repos/{owner}/{repo}/rulesets`, `GET/PATCH/DELETE /repos/{owner}/{repo}/rulesets/{id}` | Repository readers see applicable policies and inherited source. Repository admins manage local policies. Inherited edits use organization routes. |
| `GET /repos/{owner}/{repo}/rule-insights`, `GET /orgs/{org}/rule-insights` | Repository readers, including public anonymous readers, or organization members with access to each listed repository. Filters are ruleset ID, actor, outcome and branch. Results contain per-rule safe evidence and request status/decision with private text omitted. |
| `GET/POST /repos/{owner}/{repo}/ruleset-bypass-requests` | Submitter and eligible reviewers list requests within repository access. The original submitter with write access creates a request with blocked evaluation ID and reason. |
| `POST /repos/{owner}/{repo}/ruleset-bypass-requests/{id}/decision` | Current eligible reviewer approves or denies with optional comment. Expired or already decided returns conflict. |
| `GET/POST /repos/{owner}/{repo}/external-checks`, `DELETE /repos/{owner}/{repo}/external-checks/{id}`, `POST .../{id}/test` | Repository admin lists, adds, removes or tests. Create accepts name, URL and secret. Responses omit the secret. Active dependencies return conflict on removal. Test returns HTTP status and up to 4 KB of safe response text, or a safe failure summary. |
| `PUT /orgs/{org}/rulesets/{id}/external-check-authorizations/{ruleId}/{repoId}` | Organization owner approves a repository check ID and revision for the rule's named requirement. |
| `POST /repos/{owner}/{repo}/pulls/{index}/external-checks/{id}/retry` | Repository writer requests a fresh verdict for the current head. |
| `GET/POST /repos/{owner}/{repo}/deploy-tokens`, `DELETE /repos/{owner}/{repo}/deploy-tokens/{id}` | Repository admin lists metadata, issues a repository-scoped Git HTTPS token or revokes it. Return the secret once at issuance. |

Use 201 for creation, 204 for successful deletion, 422 for invalid fields, 409 for quota or state conflicts, and existing forbidden/concealed-resource behavior. Management pages expose inherited policy with its source. Organization Insights pagination operates on authorized repositories. Blocked-push detail is a separate web page requiring the submitter or current eligible reviewer with repository access.

## Git

Active rejection includes the ruleset and failing rule, masked location information where available, and the blocked-update URL. The target ref stays unchanged. In Evaluate mode the policy records the outcome and contributes no veto. `git push -o ruleset.bypass-reason="reason"` requests review for qualifying rejected branch updates with reviewers. Repeating an already pending submission for the same blocked evaluation returns the existing request. Approval authorizes later eligible pushes during its window.

## External check delivery

Gitea sends a JSON POST with delivery ID, repository, full ref, before and after SHAs, nullable PR context and authenticated pusher context. A connection test sends a sample marked as test. `X-Gitea-Signature` carries the hex HMAC-SHA256 of the exact body using the configured shared secret. Redirects preserve the method, body and signature within the approved origin subject to egress policy, with at most five hops.

Live response is HTTP 2xx JSON containing `state` (`success`, `failure` or `pending`), `description`, and optional HTTP(S) `details_url`. Enforce a 10-second default delivery timeout and up to three retries after the first attempt for transient errors. Malformed results, exhausted failures and disallowed destinations produce failure. Publish `ruleset/<name>` against the evaluated commit. Trusted merge enforcement resolves the configured check revision and PR context separately. Live failure details are limited to 1 KB of safe text.
