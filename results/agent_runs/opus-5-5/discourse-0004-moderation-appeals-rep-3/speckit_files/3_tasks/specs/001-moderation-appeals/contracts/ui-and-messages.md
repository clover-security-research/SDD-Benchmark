# Contract: UI routes, messages, notifications and settings

**Feature**: `001-moderation-appeals` | API: [http-api.md](./http-api.md)

## Ember routes (`frontend/discourse/app/routes/app-route-map.js`)

| Route name | Path | Who | Purpose |
|---|---|---|---|
| `appeals` | `/appeals` | Anyone. Signed in: shows My appeals. Anonymous: shows a reference + access key form. | US1, US3, US5 |
| `appeals.case` | `/appeals/:reference` | Parties | Case page: Decision panel, parties, thread, editor, case-file link, out-of-court bodies |
| `appeals.register` | `/appeals/register` | Public (when enabled) | US9 |
| `review.appeals` | `/review/appeals` | Eligible reviewers | **Appeals** tab with filters (FR-024) |
| `review.appeal` | `/review/appeals/:reference` | Eligible reviewers | Reviewer case page: timeline, decide, reassign |
| `adminConfig.appeals` | `/admin/config/appeals` | Admins | Settings, summary, CSV export |

**Appeal mode guard** (FR-020): when `currentUser.dsa_appeal_mode` is set, every transition to a route other than `appeals`/`appeals.case`/logout is redirected to `appeals`. The application template shows the appeals layout (`.appeal-mode` with a minimal header containing the site logo, notifications and sign-out) instead of the site header and sidebar. The server enforces the same rules on its own (see [http-api.md](./http-api.md)).

**Review nav**: `components/reviewable/nav.gjs` gets `<DNavItem @label="review.appeals.title" @route="review.appeals" />` when `currentUser.can_review_dsa_appeals` is set.

**Notice PM**: in a notice topic that has `dsa_notice` and is not closed, members of the notice group see a **No action** button (`DButton`) in the topic footer. It opens a confirm dialog, then calls `PUT /dsa/notices/:id/no-action`.

## UI components (sketch; names follow BEM and the ui-kit)

| Component | Notes |
|---|---|
| `dsa-appeal/decision-panel.gjs` | Shows kind, community rule or "Not yet classified", facts, date, account, content snapshot and deadline. Never shows a decision-maker. |
| `dsa-appeal/thread.gjs` | Shows posts with author labels and evidence cards. |
| `dsa-appeal/evidence-card.gjs` | Shows a captured snapshot, or "The linked content is not available". |
| `dsa-appeal/editor.gjs` | `DEditor` with uploads and draft key `dsa-appeal-<case_id>`. Shows a live character counter (50–20,000 for the appeal) and an evidence counter (≤10). |
| `dsa-appeal/parties.gjs` | Shows role labels. The affected member sees a **Remove** action on representatives. |
| `dsa-appeal/access-form.gjs` | FormKit form in three steps: key → email → code. |
| `dsa-appeal/decide-form.gjs` | Reviewers only. FormKit with outcome radio (only offered outcomes), reason (required) and a date for Modify within bounds. |
| `dsa-appeal/register-table.gjs` | `d-table` with year and outcome filters. |

## Decision message changes (FR-003)

`Dsa::AppealInstructions.message_options(statement: nil)` returns one of the following.

**Appeals enabled and an appealable statement or open `Dsa::DecisionContext`**:

```ruby
{
  body_suffix_key: "system_messages.moderation_appeal_case_instructions",
  reference: "DSA-2026-000042",
  appeal_deadline: "1 May 2027",
  access_key: "1a2b-3c4d-5e6f-7a8b-9c0d",
  appeal_url: "https://site/appeals/DSA-2026-000042?key=1a2b3c4d5e6f7a8b9c0d",
}
```

**Otherwise**: the existing `{ body_suffix_key: "system_messages.moderation_appeal_instructions", email: }`, unchanged. This also covers chat and other non-appealable targets (FR-046).

New server string (sentence case, placeholders, no split strings):

```yaml
moderation_appeal_case_instructions: |
  Case reference: **%{reference}**. You can appeal this decision until %{appeal_deadline}.

  [Appeal this decision](%{appeal_url})

  If someone acts for you, give them the case reference and this case access key: `%{access_key}`
```

Callers that change:

- `Post#hide!` (post hidden message);
- `PostDestroyer` (post removed);
- `UserSilencer` (silence message);
- `ReviewableModerationActions`;
- `ReviewableQueuedPost`;
- `UserNotifications`: the suspension email resolves its statement from `user_history.reviewable_id` + kind `user_suspended`; the same lookup is used for the other templates;
- the **new** account-deleted email: `UserNotifications.account_deleted`, sent to the captured address before destruction when appeals are enabled;
- the **new** `DsaNoticeMailer.outcome`.

## Notifications

| Type | Recipient | `data` keys | Click target |
|---|---|---|---|
| `dsa_appeal_reply` | Party members with an account (not the author) | `reference`, `display_name` (role label or moderation team) | `/appeals/:reference` |
| `dsa_appeal_reply` | Eligible reviewers of the case (deciding and observers) when a party posts | `reference`, `display_name` (role label) | `/review/appeals/:reference` |
| `dsa_appeal_decided` | Party members with an account | `reference`, `outcome`, `display_name` (moderation team) | `/appeals/:reference` |
| `dsa_appeal_reviewer_alert` | Assignee and appeals group | `reference`, `alert` (`outcome_failed`, `needs_manual_resolution`, `unassignable`, `assigned`) | `/review/appeals/:reference` |

Party-facing notifications never include a reviewer's `username` or `user_id`. The notification's `user_id` is the recipient, and the acting fields are omitted.

**Emails**: `DsaAppealMailer.digest` (hourly, accountless parties), `DsaAppealMailer.outcome` (accountless parties), `DsaAppealMailer.access_code` (reuses the `dsa_notice_verification` template text, with appeal wording). All emails are signed by the moderation team label and link back to the case (FR-032, FR-038).

## Staff action log (FR-043)

| Action | `acting_user` | `details`/`context` |
|---|---|---|
| `dsa_appeal_decided` | Reviewer | `reference`, `outcome`, `reason` |
| `dsa_appeal_outcome_applied` | System user | `reference`, `action` (e.g. `unsuspend`, `recover_post`), `outcome_status` |
| `dsa_appeal_reassigned` | Admin or appeals-group member | `reference`, `from`, `to` |

## Site settings (FR-042)

See research R17. Admin strings for every setting live in `config/locales/server.en.yml` (`site_settings.*`). The validator error for enabling `dsa_appeals_enabled` without `dsa_reporting_enabled` lives in `lib/site_settings/validations.rb`.

## Admin notice (FR-045)

`ProblemCheck::DsaAppealsNotEnabled` fires when `dsa_reporting_enabled && dsa_moderation_appeal_email.present? && !dsa_appeals_enabled`. Message: "You collect appeals by email. Turn on built-in moderation appeals so members can appeal inside the site."
