# Contract: Messages, notifications, settings and UI routes

## Site settings (`config/site_settings.yml`, area `experimental`, next to existing `dsa_*`)

| Setting | Type | Default | Client | Validation |
|---|---|---|---|---|
| `dsa_appeals_enabled` | bool | `false` | yes | – |
| `dsa_appeals_group` | group | `"2"` (moderators) | no | must exist |
| `dsa_appeals_category_moderators` | bool | `true` | no | – |
| `dsa_appeal_window_days` | integer | `180` | no | `min: 180`, `max: 3650` |
| `dsa_appeals_register_enabled` | bool | `true` | yes | – |
| `dsa_out_of_court_dispute_bodies` | objects (`name` ≤200 required, `url` required http(s)) | `[]` | no | – |

`Dsa::Appeals.enabled?` ⇔ `dsa_reporting_enabled && dsa_appeals_enabled` (FR-001). Descriptions in `config/locales/server.en.yml` (`site_settings.*`), sentence case.

## Decision messages (FR-009)

`Dsa::AppealInstructions.message_options` contract:

| Condition | Returned options |
|---|---|
| Appeals active, decision context open, appealable type | `{ body_suffix_key: "system_messages.moderation_appeal_link", reference:, appeal_deadline: (localised date), appeal_url: "<base>/appeals/<ref>?code=<code>", access_code: }` |
| Otherwise, `dsa_moderation_appeal_email` set | today's `{ body_suffix_key: "system_messages.moderation_appeal_instructions", email: }` |
| Otherwise | `{}` |

New translation `system_messages.moderation_appeal_link` (server.en.yml):

> Case reference: **%{reference}** · Case access code: **%{access_code}**
> You can appeal this decision until %{appeal_deadline}. [Appeal this decision](%{appeal_url})
> If someone helps you with your appeal, you can forward them this message.

Applies to: `post_hidden`, `post_hidden_again`, `flags_agreed_and_post_deleted(_for_responders)`, queued-post rejection, `silenced_by_staff` (via `UserSilencer`), `account_suspended` email (options passed in job args), and the new notice outcome email. Chat decisions are unchanged.

## Emails (new templates, `config/locales/server.en.yml`)

| Mailer method | Template key | To | Content |
|---|---|---|---|
| `DsaNoticeMailer#outcome` | `dsa_notice_outcome` | each notice submitter | "no action" outcome, reference, access code, deadline, appeal link |
| `DsaAppealMailer#verification` | `dsa_appeal_verification` | email being verified | 6-digit code, 30 min expiry, reference |
| `DsaAppealMailer#reply_digest` | `dsa_appeal_reply_digest` | accountless parties (hourly max) | count of new messages, link, unsubscribe link – **no message bodies or author identities** |
| `DsaAppealMailer#outcome` | `dsa_appeal_outcome` | accountless parties (always) | outcome, reason, "applied/pending" state, out-of-court bodies; signed "The %{site_name} moderation team" |
| `DsaAppealMailer#manual_action_required` | n/a (system PM to appeals group) | appeals group | reference + link to reviewer case page |

Emails to accountless parties are rendered in `party.locale` (FR-046).

## Notifications (`Notification.types[:dsa_appeal]`)

`data` JSON (never contains a reviewer identifier):

```json
{ "reference": "DSA-2026-000123", "kind": "reply | outcome | outcome_successful | filed | assigned | outcome_failed", "display_username": "The Example moderation team" }
```

Recipients: `reply` → account-holding parties (for team/other-party messages) and the assignee/routed eligible reviewers (for party messages); `filed` → routed eligible reviewers; `outcome`/`outcome_successful` → account-holding parties ("Your appeal was successful" for successful affected member, FR-042); `outcome_failed` → appeals group. Frontend renderer `frontend/discourse/app/lib/notification-types/dsa-appeal.js` links to `/appeals/<ref>` (parties) or `/review/appeals/<id>` (reviewers).

## MessageBus

Channel `/dsa-appeals/<statement_id>`, `user_ids:` signed-in parties + reviewers with access. Payload `{ "type": "message" | "status", "id": <message id?> }` only.

## Frontend routes (`frontend/discourse/app/routes/app-route-map.js`)

| Route | URL | Template | Access |
|---|---|---|---|
| `appeals.index` | `/appeals` | enter reference + access code | anyone |
| `appeals.mine` | `/my-appeals` | My appeals list | signed-in or appeal mode |
| `appeals.register` | `/appeals/register` | public register (year/outcome filters) | anyone (setting) |
| `appeals.case` | `/appeals/:reference` | Decision panel, status, thread, composer, evidence, case file button; join flow when no access | parties |
| `review.appeals` | `/review/appeals` | Appeals tab (filters: status, decision type, age) | reviewers |
| `review.appeal` | `/review/appeals/:id` | Reviewer case: Decision panel, thread, evidence, timeline, notes, pick up/reassign, Decide modal | reviewers |

Components (`frontend/discourse/app/components/dsa-appeals/`): `decision-panel.gjs`, `case-status.gjs`, `thread.gjs`, `message.gjs`, `evidence-card.gjs`, `reply-form.gjs` (FormKit with `composer` control + upload), `join-form.gjs` (FormKit email → code), `case-timeline.gjs`, `party-history.gjs`, `register-table.gjs`, `appeal-mode-layout.gjs`; modals `modal/dsa-appeal-decide.gjs`, `modal/dsa-appeal-reassign.gjs`, `modal/dsa-notice-no-action.gjs`. Nav: new `DNavItem` "Appeals" in `components/reviewable/nav.gjs` when `currentUser.can_see_dsa_appeals_queue`. Service `services/dsa-appeal-mode.js` reads preloaded `dsaAppealMode`. CSS block `.dsa-appeal` (BEM) in `app/assets/stylesheets/common/components/dsa-appeals.scss`. Client strings under `js.dsa_appeals.*` in `config/locales/client.en.yml`, sentence case, placeholders not concatenation.

`CurrentUserSerializer` gains `can_see_dsa_appeals_queue` (boolean) and the `Fields` interface/type test for the current user model is updated in the same change (CLAUDE.md "Model types follow the server").
