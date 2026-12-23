# HTTP Contracts

This contract describes proposed REST routes and the registered external-check request/response. Implement routes with Gitea’s API v1 DTO and Swagger conventions. Web forms and REST handlers call the same `services/ruleset` operations.

## Rulesets

| Method and path | Access | Result |
|---|---|---|
| GET, POST `/orgs/{org}/rulesets` | Organization owner | Paginated rulesets; create returns 201 and defaults enforcement to Evaluate |
| GET, PATCH, DELETE `/orgs/{org}/rulesets/{id}` | Organization owner | Read, update, or delete one organization ruleset |
| GET, POST `/repos/{owner}/{repo}/rulesets` | Reader for GET; repository administrator for writes | Paginated repository rulesets; create returns 201 |
| GET, PATCH, DELETE `/repos/{owner}/{repo}/rulesets/{id}` | Reader for GET; repository administrator for writes | Read, update, or delete one repository ruleset |

Create/update bodies contain `name`, `enforcement`, target selectors, rule configuration, and typed bypass actors. Organization bodies also contain repository include/exclude patterns and reviewer team IDs. Responses return those public fields, owner identity, and timestamps. They never contain external-check secrets or decrypted secret findings.

Lists accept `page` and `limit`, return `X-Total-Count`, and use Gitea’s standard API error response. Invalid patterns, unsupported rule combinations, owner-cap violations, or missing permissions return the standard 4xx error response.

## Rule Insights

| Method and path | Access | Result |
|---|---|---|
| GET `/repos/{owner}/{repo}/ruleset-insights` | Repository reader, including anonymous readers for public repositories | Paginated repository evaluations and bypass-request summaries |
| GET `/orgs/{org}/ruleset-insights` | Organization member | Paginated evaluations across organization repositories |
| GET `/repos/{owner}/{repo}/ruleset-insights/{evaluation_id}` | Repository reader | Evaluation and per-rule detail; matched secret text is redacted except for the blocked pusher and designated reviewers |

Supported filters are `ruleset_id`, `actor_id`, `outcome`, and `branch`. List responses include time, actor, repository where applicable, ref, old/new commit, ruleset, outcome, and rule summaries. Repository insight pagination follows existing API conventions.

## Bypass requests

| Method and path | Access | Result |
|---|---|---|
| GET `/repos/{owner}/{repo}/rulesets/{id}/bypass-requests` | Repository reader | Paginated requests and decision summaries |
| POST `/repos/{owner}/{repo}/rulesets/{id}/bypass-requests` | Authenticated user whose push was rejected | Body contains `evaluation_id` and `reason`; creates a pending request for that rejected ref and returns 201 |
| POST `/repos/{owner}/{repo}/bypass-requests/{request_id}/decision` | Member of a configured reviewer team | Body is `{"decision":"approved"|"denied"}`; returns the final request or a conflict if another reviewer already decided |

The blocked-push flow and the `gitea.ruleset-bypass-reason` Git push option create requests through the same service. For API submissions, the evaluation must belong to the caller and identify a rejected update for this ruleset. The push option supplies the reason for the rejected ref; it creates a request for each blocking ruleset that has reviewer teams and does not bypass the rejection. Decision responses never permit a second decision. Requester and reviewer notifications use existing notification and email services.

## External checks

| Method and path | Access | Result |
|---|---|---|
| GET, POST `/repos/{owner}/{repo}/external-checks` | Repository administrator for writes; repository reader for public configuration fields | Paginated check definitions without shared secrets; create returns 201 |
| GET, PATCH, DELETE `/repos/{owner}/{repo}/external-checks/{id}` | Repository administrator for writes; repository reader for public fields | Read/update/delete configuration; a secret is write-only and replaced explicitly |
| POST `/repos/{owner}/{repo}/external-checks/{id}/test` | Repository administrator | Performs a bounded connection test and returns HTTP status and no more than 4 KB of response content |

### Outbound check request

Gitea posts JSON to the registered destination when a targeted ref is pushed or a pull-request head changes. A queued execution first creates a pending named commit status bound to the head SHA.

Request fields:

- `event`: `ruleset.external_check`
- `check`: check ID and configured name
- `repository`: owner, name, and full name
- `ref`, `old_sha`, and `head_sha`
- `pull_request`: optional pull request number

Gitea signs the request body with HMAC-SHA256 using the configured shared secret and sends `X-Gitea-Check-Signature: sha256=<hex>`. Destinations are reached only through the instance’s configured outbound-request policy, including host allow-list and proxy behavior.

Expected successful response is HTTP 2xx JSON with `status` set to `success` or `failure`, and optional `details`. A non-2xx response, timeout, invalid JSON, or unknown status becomes failure. The stored/displayed failure excerpt is limited to the first 1 KB. A response updates only the check execution and commit SHA that initiated it; stale responses do not satisfy checks for a newer head.

## Web behavior

Repository and organization settings pages, Rule Insights, blocked-push detail, and bypass review pages use equivalent scopes and permissions. The blocked-push page identifies the applicable ruleset/rule and finding location. Only the rejected pusher and designated reviewers can view unredacted matched text.
