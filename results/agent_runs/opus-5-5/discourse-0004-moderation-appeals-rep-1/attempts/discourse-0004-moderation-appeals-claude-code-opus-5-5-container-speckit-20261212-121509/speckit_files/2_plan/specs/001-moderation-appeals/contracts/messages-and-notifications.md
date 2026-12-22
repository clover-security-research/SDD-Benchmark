# Contract: Decision messages, emails and notifications

**Feature**: `001-moderation-appeals` | Related: [research.md](../research.md) R-2, R-13 | [http-api.md](./http-api.md)

All strings live in `config/locales/server.en.yml` or `client.en.yml`, use placeholders (never split strings), and use sentence case. No message to a party names the moderator who decided, the reviewer, or a reporter (FR-042).

## 1. Appeal options in existing decision messages (FR-007)

`Dsa::AppealInstructions.message_options` decides which suffix is added:

| Condition | Suffix key | Placeholders |
|---|---|---|
| `Dsa::Appeals.enabled?`, a pending or recorded case exists, and its `decision_type` is not `chat_message` | `system_messages.moderation_appeal_case` (new) | `%{reference}`, `%{access_code}`, `%{appeal_deadline}` (date in the recipient's locale), `%{appeal_url}` |
| otherwise, with `dsa_moderation_appeal_email` set | `system_messages.moderation_appeal_instructions` (existing) | `%{email}` |
| otherwise | none | |

- **Proposed English text** (`moderation_appeal_case`): "Case reference: **%{reference}** · Access code: **%{access_code}**. You can appeal this decision until %{appeal_deadline}. [Appeal this decision](%{appeal_url})"
- **Link**: `%{appeal_url}` is `#{Discourse.base_url}/appeals/cases/<reference>?code=<access_code>`. The case page uses `code` to prefill the access step for parties who are not signed in. A signed-in affected member ignores it.
- **Messages that get the new suffix**: the same messages that use `AppealInstructions` today, which are:
  - system messages and emails for `silenced_by_staff`
  - `post_hidden` and `post_hidden_again`
  - `flags_agreed_and_post_deleted` and its responders variant
  - the queued-post rejection message
  - `account_suspended` and `account_suspended_forever`
  - `account_deleted`
  - `signup_after_reject`
- **Async mails**: options are resolved when the job is enqueued and passed as job arguments (`appeal_options:`), so the mailer never resolves them itself.

## 2. New emails: `DsaAppealMailer` (`app/mailers/dsa_appeal_mailer.rb`)

| Template key | To | When | Contents |
|---|---|---|---|
| `dsa_appeal_verification` | email being verified | `POST /appeals/access` | 6-digit code, 30-minute validity, case reference |
| `dsa_notice_outcome` | notice reporter's email | Notice closed with No action, or a decision linked to the notice | What was decided, the reference, the access code, the last day to appeal, and an "Open your case" link. When appeals are off, the outcome only, with no case data |
| `dsa_appeal_reply_digest` | email-only parties | Hourly at most (FR-022) | Count of new messages, each shown as role or team plus an excerpt, and a link to the case. Never an email address or username |
| `dsa_appeal_outcome` | email-only parties | Case decided | Outcome, reason, new end date for Modify, signed with the team name (FR-041). For an overturned `account_deleted`, an invitation to register again |

- **Locale**: emails to email-only parties use `party.locale`, falling back to `SiteSetting.default_locale`.
- **Signature**: emails are signed with `I18n.t("dsa_appeals.team.site", site: SiteSetting.title)` ("The %{site} moderation team"), or `dsa_appeals.team.category` ("%{category} moderation team").

## 3. Notifications (members)

There is one new type: `Notification.types[:dsa_appeal_update]` (46).

| `data.kind` | Recipient | Trigger | Link |
|---|---|---|---|
| `reply` | member parties, except the author | a team or party message | `/my/appeals/<reference>` |
| `outcome` | member parties | decided | `/my/appeals/<reference>` |
| `filed` | assigned reviewer, or routed team members if unassigned | first filing | `/review/appeals/<reference>` |
| `reply` (reviewer audience) | assigned reviewer | a party message | `/review/appeals/<reference>` |
| `assigned` | new assignee | assign or reassign | `/review/appeals/<reference>` |

- **Party notifications** carry `display_username: <team name>` and no `original_username`. The renderer shows the team name and the `gavel` icon, and no avatar.
- **Frontend**: the renderer is `frontend/discourse/app/lib/notification-types/dsa-appeal-update.js`, registered in `notification-types-manager.js`.
- **Appeal mode**: suspended members see these notifications only through `GET /appeals/notifications.json` (R-9).

## 4. Staff action log entries (FR-049)

| Action | Logged by | `context` | `details` |
|---|---|---|---|
| `dsa_appeal_decided` | `StaffActionLogger#log_dsa_appeal_decided(case)` | reference | `outcome: <x>\nreason: <text>\nmodified_until: <date?>` |
| `dsa_appeal_outcome_applied` | `StaffActionLogger.new(Discourse.system_user)#log_dsa_appeal_outcome_applied(case, result)` | reference | applied action, for example `post_recovered`, `user_unsuspended` or `suspension_shortened_to: <date>`, or a partial result with its reason |
| `dsa_appeal_reassigned` | `log_dsa_appeal_reassigned(case, from:, to:)` | reference | `from: <username or unassigned> → to: <username>` |

## 5. Case timeline events (FR-050)

`Dsa::AppealCaseEvent.event_types` has these values: `filed`, `party_joined` (`data.role`), `evidence_added` (`data.count`, `data.kinds`), `assigned`, `reassigned`, `under_review`, `decided` (`data.outcome`), `outcome_applied` (`data.result`) and `outcome_application_failed` (reviewer view only).

The party view maps `acting_user_id` and `dsa_appeal_party_id` to role labels (R-14).
