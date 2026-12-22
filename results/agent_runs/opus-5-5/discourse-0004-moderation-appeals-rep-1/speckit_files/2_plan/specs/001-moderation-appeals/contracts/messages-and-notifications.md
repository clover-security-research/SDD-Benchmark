# Contract: Decision messages, emails and notifications

## Appeal link in decision messages (FR-008)

`Dsa::AppealInstructions.message_options` returns:

| Context | Result |
|---|---|
| `Dsa::Appeals.enabled?` and inside a `Dsa::PendingDecision` (from `Reviewable#perform` or `Dsa::RecordNoActionDecision`) | `{ body_suffix_key: "system_messages.moderation_appeal_link", reference:, appeal_until:, case_url:, access_code: }`. The reference is reserved on first call (research R4). |
| Appeals disabled, or no pending decision, and `dsa_moderation_appeal_email` set | unchanged: `{ body_suffix_key: "system_messages.moderation_appeal_instructions", email: }` |
| Chat-message reviewables | Always the email form. `ReviewableChatMessage` does not open a pending decision for appeals (spec edge case). |
| otherwise | `{}` |

New i18n (server.en.yml), in sentence case with placeholders and no split strings:

```yaml
system_messages:
  moderation_appeal_link: |
    Case reference: %{reference}
    You can appeal this decision until %{appeal_until}: [Appeal this decision](%{case_url})
    If someone else will appeal for you, give them the case reference and this access code: %{access_code}
```

Every existing call site keeps calling `message_options`. The mail jobs that render later (`account_suspended`, `account_suspended_forever`, `account_deleted`) receive `dsa_case_reference` and `dsa_appeal_until` in their args, and the mailer builds the same options with `Dsa::AppealInstructions.options_for_reference`.

`case_url` is `"#{Discourse.base_url}/appeals/cases/#{reference}"`.

## New emails

| Mailer#method | To | Trigger | Content |
|---|---|---|---|
| `DsaAppealMailer.verification_code` | entered email | `request-code` | 6-digit code, 30 min validity. Does not reveal whether the case exists. |
| `DsaNoticeMailer.no_action_outcome` | notice submitter | No action | Reference, explanation that no action was taken, window end, case link. No access code is needed because their email matches. |
| `DsaAppealMailer.case_update` | accountless parties | batched replies (≤ 1 per hour per case and party) | "There are new messages in case %{reference}", with a link. No content and no author names. |
| `DsaAppealMailer.case_decided` | accountless parties, and the affected member if they have no account | decide | Outcome, reason, team signature, dispute-settlement bodies |
| `DsaAppealMailer.may_register_again` | `statement.affected_email` | Overturn of `account_deleted` | "You may register again". No data is restored. |

All templates are listed in `Admin::EmailTemplatesController` (like the `dsa_notice_*` templates) so admins can customise them. Sender: the site's notification email. Locale: `party.locale`, else `default_locale`.

## Notifications (members)

`Notification.types[:dsa_appeal_update]`:

```json
{ "case_reference": "DSA-2027-000042", "event": "filed|reply|decided|applied", "signature": "Example forum moderation team" }
```

- Recipients for party events: signed-in parties other than the author. For reviewer events: the assignee, or all routed-group members while unassigned.
- Party notifications never carry `display_username`/`username`. The client renderer (`lib/notification-types/dsa-appeal-update.js`) shows the signature or "Case %{reference}" and links to `/appeals/cases/:reference` (for parties) or `/review/appeals/:reference` (for reviewers, chosen by a `for_reviewer` flag in the data).
- Delivered through the normal notifications system. In appeal mode the menu shows only these.
