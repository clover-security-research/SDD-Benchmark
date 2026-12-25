# Contract: Settings, messages, notifications and logs

**Feature**: [../spec.md](../spec.md)

## Site settings (`config/site_settings.yml`, beside the existing DSA settings)

| Setting | Type | Default | Rules |
|---|---|---|---|
| `dsa_appeals_enabled` | boolean, client | `false` | cannot be enabled unless `dsa_reporting_enabled` is on; `dsa_reporting_enabled` cannot be turned off while this is on (FR-072) |
| `dsa_appeals_group` | group | moderators | members can decide appeals routed to the group, subject to their own permissions; the description says so |
| `dsa_appeals_category_routing` | boolean | `true` | content decisions go to the category's moderation groups |
| `dsa_appeal_window_days` | integer | `180` | minimum 180; applies to decisions recorded afterwards; never shortens a recorded deadline |
| `dsa_appeals_public_register` | boolean, client | `true` | |
| `dsa_appeals_dispute_settlement_info` | text | empty | shown on the case page when not empty (FR-069) |

Only admins can change site settings. A problem check on the admin dashboard
suggests enabling appeals when `dsa_moderation_appeal_email` is set, reporting
is on and appeals are off (FR-074).

## Decision messages (FR-004)

`Dsa::AppealInstructions.message_options` decides per message, when it is
rendered, which text to append:

| Situation | Appended text |
|---|---|
| Appeals on, a decision is in scope, it is appealable in the product, and the recipient is the affected member of that decision | case reference, appeal deadline, "Appeal this decision" link to `/appeals/<reference>`, the recipient's representative code |
| Anything else with an appeal email configured | today's "To appeal this decision, contact …" line |
| Otherwise | nothing |

Messages covered: post hidden, post removed, silenced, suspended (email),
account deleted (email). The representative code is computed at render time
and is never placed in job arguments. Recipients other than the affected
member (for example authors of replies removed with a post) never receive the
reference or code of that decision.

Account deletion from the user review item sends no message today; the
account-deleted email is sent there too when a decision is recorded.

## New email templates

All are registered for admin customisation. None contains a staff name, and
none contains conversation text except the outcome reason.

| Template | To | Content |
|---|---|---|
| `dsa_appeal_verification` | address entitled to join | 6-digit code, expiry |
| `dsa_notice_outcome` | reporter | notice reference and case reference (labelled separately), outcome, deadline, link, representative code |
| `dsa_appeal_new_reply` | accountless party, verified address | "there is a new reply", link, stop-emails link; at most one an hour per case (FR-061, FR-062) |
| `dsa_appeal_representative_joined` | accountless principal | a representative joined, link |
| `dsa_appeal_outcome` | accountless parties; members who are suspended | outcome, reason, team signature, dispute-settlement information; states "applied" only when it has been |

Mail to accountless parties uses the language recorded when they joined,
falling back to the site default (FR-075).

## Notifications

New type `dsa_appeal`. Data: `{ "reference": "…", "event": "<key>" }`. Events:
`reply`, `representative_joined`, `outcome`, `outcome_applied`
("Your appeal was successful" for an overturned suspension),
and for reviewers `assigned`, `outcome_not_applied`, `needs_independent_reviewer`.
Links to `/appeals/<reference>` (parties) or `/review/appeals/<reference>`
(reviewers). Not sent to the notification web hook. Creates no email by
itself.

## Team signature (FR-025)

`"The <site title> moderation team"`, or `"<Category> moderation team"` when
the case is routed to a category team with at least three eligible members.
Fixed on each reply and on the outcome when written.

## Staff action log (FR-070)

| Action | Recorded |
|---|---|
| `dsa_appeal_decided` | deciding reviewer, case reference, outcome |
| `dsa_appeal_outcome_applied` | case reference, what was changed or why nothing was, the member concerned, the deciding reviewer |
| `dsa_appeal_reassigned` | case reference, from, to, by |

Visible to admins only.

## Rate limits

| Action | Keyed by |
|---|---|
| Request access code | email digest; reference; network origin; site-wide |
| Verify code | token (5 attempts) |
| Reference lookup / case fetch without access | network origin; reference |
| Post submission | party |
| Evidence upload | party (tighter when accountless) |
| Case file download | viewer |

Exact numbers are set during implementation, starting from the notice form's
limits (`Dsa::NoticeRateLimiter`).
