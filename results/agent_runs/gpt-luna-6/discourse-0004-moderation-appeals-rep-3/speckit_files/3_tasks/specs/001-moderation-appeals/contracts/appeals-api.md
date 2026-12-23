# Moderation Appeals HTTP and UI Contract

This is the proposed core Discourse contract for the feature. It documents stable user-facing behavior and data boundaries; it is not an OpenAPI schema. All state-changing operations use POST/PUT/PATCH routes with normal CSRF protection.

## Member and party routes

| Operation | Method and path | Access |
|---|---|---|
| My cases | `GET /my/appeals` | Signed-in member; during suspension, only if at least one eligible appeal remains. |
| View a case | `GET /appeals/:reference` | Affected member, verified case party, or authorized reviewer. Unauthorized case reads do not disclose whether a reference exists. |
| Request access code | `POST /appeals/access/request-code` | Public; takes `reference` and `email`. Response is generic whether or not the reference/email combination matches. Rate-limited. |
| Verify access code | `POST /appeals/access/verify-code` | Public; takes `reference`, `email`, and six-digit `code`. On success, grants a case-scoped browser credential for up to 30 days. |
| File appeal or add message | `POST /appeals/:reference/submissions` | Affected member or verified case party. Initial filing requires 50–20,000 characters and must be before deadline; up to 10 evidence items for the appeal. Follow-up is allowed on a filed case. |
| Add evidence | Part of `POST /appeals/:reference/submissions` | Existing Upload references or validated external/community URLs. Community evidence returns its immutable snapshot. |
| Download case file | `GET /appeals/:reference/export` | Authorized party or reviewer. Party response contains only the party-visible history and conversation. |

Successful writes return the updated case representation (200 for append/update; 201 for a newly filed appeal/submission). Invalid content or evidence returns 422; a closed filing window returns 409; authentication/verification errors return 401 or 422 as appropriate. Unauthorized access is denied server-side and must not be inferred from frontend route visibility.

For browser parties without an account, the access credential is scoped to one case and party, held in a secure, HttpOnly, SameSite cookie, and expires within 30 days. The verification endpoint consumes valid codes and does not return email addresses or other party secrets.

## Reviewer routes

| Operation | Method and path | Access |
|---|---|---|
| Queue | `GET /review/appeals?status=&decision_type=&age=` | Authorized moderators/reviewers; returns only assigned or otherwise authorized cases. |
| Reviewer case view | `GET /review/appeals/:reference` | Authorized reviewer in the assigned team or appeals group; includes staff identities and relevant review notes. |
| Assign or claim | `PUT /review/appeals/:reference/assignment` | Authorized reviewer; validates routing and eligibility. The original decision-maker cannot be assigned as deciding reviewer. |
| Add reviewer reply/internal note | `POST /review/appeals/:reference/submissions` | Authorized reviewer; shared replies are party-visible and attributed to the team, internal notes are reviewers-only. |
| Decide | `POST /review/appeals/:reference/outcome` | Authorized reviewer other than the original decision-maker. Requires outcome and non-empty reason. |

Outcome values are decision-specific: `uphold`, `overturn`, and, only for removed posts, silences, and suspensions, `modify`. Hidden posts, account deletion, and no-action decisions do not offer `modify`. A successful outcome request may return `pending_application`; the API and notifications report application complete only after the moderation effect succeeds. Retry behavior is idempotent.

## Public appeals register

| Operation | Method and path | Access |
|---|---|---|
| Register | `GET /appeals/register?year=&outcome=&page=` | Public only when the public-register setting is enabled. |

Each row contains exactly the allow-listed public fields:

```json
{
  "reference": "DSA-2026-000001",
  "decision_date": "2026-01-15",
  "decision_type": "removed_post",
  "community_rule": "Community guideline label",
  "appealed": true,
  "outcome": "modified",
  "days_to_decision": 4
}
```

For a decision without a filed and decided appeal, `outcome` and `days_to_decision` are null. Filters accept year and outcome; results are paginated. The endpoint never includes usernames, account IDs, moderated content, email addresses, staff identities, or internal notes. A disabled register returns not found.

## Administrator export and configuration

| Operation | Method and path | Access |
|---|---|---|
| Register CSV | `GET /admin/appeals/register.csv?year=&outcome=` | Admin/staff capability required; returns the same columns and rows as the public register, including all pages matching the filter. |

CSV headers, in order: `reference`, `decision_date`, `decision_type`, `community_rule`, `appealed`, `outcome`, `days_to_decision`. Escape CSV values using the standard library and exclude private data by using the same allow-listed projection as the public register.

Configure through the native site-settings API/admin UI: appeals enablement (off by default and dependent on DSA reporting), appeals group (defaults to moderators), category moderator routing (enabled by default), appeal window in days (default 180, minimum 180), and public register (enabled by default). Appeals cannot be enabled if DSA reporting is disabled.

## Notification contract

Signed-in members receive a Discourse notification. Non-account parties receive case email with replies grouped to at most one digest per hour. All party-visible messages identify the site or applicable moderation team; neither original decision-maker nor appeal reviewer identity appears in party-facing case data, exports, or notifications.
