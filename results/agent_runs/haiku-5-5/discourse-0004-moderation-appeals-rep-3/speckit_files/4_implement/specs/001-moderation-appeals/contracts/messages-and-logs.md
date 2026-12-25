# Contract: Messages, Staff Action Log and Events

**Feature**: `001-moderation-appeals` | **Plan**: [../plan.md](../plan.md)

## Decision messages (FR-003)

Every decision message (suspension, silence, post hidden, post removed, notice outcome) carries the case
reference and an "Appeal this decision" link. When `dsa_appeals_enabled` is on, the message no longer includes
the appeal email line from `Dsa::AppealInstructions` (`lib/dsa/appeal_instructions.rb`). When it is off, the
message is unchanged (User Story 1, scenario 4).

| Message | Carries | Replaces |
|---|---|---|
| Suspension (`account_suspended` email, suspension PM) | reference, appeal link, deadline (`appeal_window_ends_at`) | appeal email line |
| Silence, post hidden, post removed (`ReviewableModerationActions.message_options`) | reference, appeal link | appeal email line |
| Notice outcome email (`DsaNoticeMailer`) | reference, "Open your case" link | none |

Appeal link: `/appeals/<reference>` (lookup and case page). The link is shown to every affected party.

Message keys live in `config/locales/server.en.yml` under `system_messages.*` and `dsa_appeals.*`. Strings use
placeholders, not concatenation, and sentence case (CLAUDE.md).

## Party notifications

**Members** (product notification, R11):

- Type: `dsa_appeal_update` (new entry in `Notification.types`)
- Data: `{ "reference": "...", "event": "reply" | "outcome" | "outcome_applied", "team_label": "..." }`
- Never contains staff identity (FR-033, FR-014).

**Accountless parties** (email, R11):

- Template: `dsa_appeal_party_update` (new mailer method on `DsaAppealMailer`)
- Sent at most once an hour per case (FR-050). Subject and body name only the team label.
- Contains a link to `/appeals/<reference>`; never the reviewer or moderator name.
- Outcome emails (FR-033) use the same template with `event: outcome` and include the outcome and reason.

## Staff action log (FR-042)

Recorded with `StaffActionLogger#log_custom`:

| `custom_type` | Logged by | Details |
|---|---|---|
| `appeal_decided` | `DsaAppeals::Decide` | `reviewer`, `reference`, `outcome`, `reason` (truncated), `case_id` |
| `appeal_outcome_applied` | `Jobs::DsaAppealApplyOutcome` (acting as system) | `reference`, `action` (for example `post_unhidden`, `suspension_ended`), `case_id` |
| `appeal_reassigned` | `DsaAppeals::Reassign` | `reference`, `from`, `to`, `case_id` |

`appeal_outcome_applied` records the system user as the actor, so the original moderator's status does not affect
it (FR-031).

## Domain events (DiscourseEvent)

For plugins and analytics, not for party display:

| Event | Payload |
|---|---|
| `:dsa_appeal_filed` | `appeal`, `party` |
| `:dsa_appeal_decided` | `appeal`, `outcome`, `reviewer` |
| `:dsa_appeal_outcome_applied` | `appeal`, `action` |

## Case file (FR-038)

Markdown. Sections, in order:

1. Header: reference, decision type, decision date, team label, appeal window end.
2. Timeline: entries with timestamps. Flagger and moderator identities are replaced by team labels, and reviewer identity by
   the team label (FR-014). Entries include filed, party joined, evidence added, assigned, decided, outcome applied.
3. Thread: posts in order, with evidence cards in the same form the reviewer sees (FR-020), without staff identity.

## Register and export columns (FR-039, FR-040)

Register (public): `reference`, `decided_at`, `decision_type`, `community_rule`, `appealed`, `outcome`, `days_to_decision`.

CSV (admin): the same columns, plus `appeal_window_ends_at`, `filed_at`, `decided_at_outcome`, `outcome_applied_at`.
No usernames or content in either.
