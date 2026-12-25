# Contract: Messages, Notifications and Settings

All text lives in `config/locales/server.en.yml` or `client.en.yml`, in sentence case. Other languages come from the translation process.

## Decision messages

A suffix is appended through the existing `body_suffix_key`, so customised templates keep working.

| Condition | Suffix |
|---|---|
| Appeals on and the decision is appealable | `system_messages.dsa_appeal_instructions`: `reference`, `deadline`, `access_code`, `appeal_url` |
| Otherwise | today's `moderation_appeal_instructions`, if an email is configured |

`appeal_url` = `<base_url>/appeals/case/<reference>#code=<access_code>`. The deadline uses the recipient's language and time zone. Notices to people who replied to a removed post keep the fallback line: no decision concerns them.

## Emails (`DsaAppealMailer`)

| Email | To | Contains the access code |
|---|---|---|
| `verification` | address entered | no |
| `notice_outcome` | notice submitter | yes, their own side's |
| `new_reply` | parties without an account; also suspended members | **no** |
| `representative_joined` | represented party without an account | no |
| `outcome` | parties without an account | no |
| `registration_invited` | outcome for a deleted account, when overturned | no |

- `new_reply`: at most one per party per hour. It never includes message text.
- Emails are signed by the team, have no reply-by-email address, and are sent in the party's stored language.
- They are sent even if the address belongs to a suspended account, because these are legal notices.

## Generic decision message

`system_messages.dsa_decision_recorded`, sent when no other message was (R5). It gives the decision type, rule, date and the appeal suffix.

## Notifications

One new type, `dsa_appeal: 46`, with `data: { reference, event }`.

| Event | Recipient |
|---|---|
| `reply`, `outcome`, `representative_joined` | affected member |
| `filed`, `party_replied` | assignee, or eligible reviewers of the routed team |
| `assigned` | new assignee |
| `application_failed` | routed team |

Party events contain no acting user. In appeal mode unread events appear as markers in My appeals. Notifications of this type are not sent to webhooks.

## Staff action log

New `UserHistory` actions, all staff actions: `dsa_appeal_decided: 141`, `dsa_appeal_outcome_applied: 142`, `dsa_appeal_reassigned: 143`, `dsa_notice_closed_no_action: 144`. Re-check that the numbers are free when implementing.

## Site settings

| Setting | Type | Default | Client | Rule |
|---|---|---|---|---|
| `dsa_appeals_enabled` | bool | false | yes | requires `dsa_reporting_enabled`; reporting cannot be switched off while it is on |
| `dsa_appeals_group` | group | moderators (`2`) | no | description notes that non-staff members cannot decide account appeals |
| `dsa_appeals_category_moderators` | bool | true | no | effective only with category moderation enabled |
| `dsa_appeal_window_days` | integer | 180 | no | minimum 180 |
| `dsa_appeals_register_enabled` | bool | true | yes | |
| `dsa_dispute_settlement_bodies` | objects (`name`, `url`) | `[]` | no | https URLs |

## Admin notices (`ProblemCheck`)

| Check | Shown when |
|---|---|
| `dsa_appeals_suggested` | an appeal email is set, reporting is on and appeals are off |
| `dsa_appeal_without_reviewer` | an open case has no eligible reviewer; shows the reference only |
