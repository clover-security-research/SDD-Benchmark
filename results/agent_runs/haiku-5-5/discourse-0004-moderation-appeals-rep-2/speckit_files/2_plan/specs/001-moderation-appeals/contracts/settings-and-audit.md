# Contract: Settings, Messages and Audit Records

**Feature**: [spec.md](../spec.md) | **Research**: [research.md](../research.md) | **Date**: 2026-12-23

## Site settings

Defined in `config/site_settings.yml`, in the existing `experimental` area beside the DSA settings. Access in Ruby as `SiteSetting.<name>`, and in JavaScript with `@service siteSettings`.

| Name | Type | Default | Client | Rule |
|---|---|---|---|---|
| `dsa_appeals_enabled` | bool | `false` | yes | Off by default. Validator refuses `true` unless `dsa_reporting_enabled` is on (FR-043). |
| `dsa_appeal_window_days` | integer | `180` | no | `min: 180` (FR-004). |
| `dsa_appeals_group` | group | `"1"` | no | Appeals team. Same default as `dsa_notice_group`. |
| `dsa_dispute_settlement_body_links` | objects | `[]` | yes | Admin-configured list of `{ name, url }` (FR-048). Empty by default. Schema validated like `dsa_community_rules`. |

Existing settings reused: `dsa_reporting_enabled`, `dsa_moderation_appeal_email` (mailbox fallback, FR-045), `enable_category_group_moderation` (routing, FR-027), `set_locale_from_accept_language_header` (FR-049).

Admin notice (FR-045): shown when `dsa_moderation_appeal_email` is non-empty and `dsa_appeals_enabled` is off. Wording suggests enabling appeals. Implemented as a problem check in `app/services/admin_notices`.

Translations: every new setting has a `description` i18n key in `config/locales/server.en.yml` (repository rule for settings).

## Decision message wording

- **Appeals on** (`dsa_appeals_enabled`, `dsa_reporting_enabled`): every decision message (post hidden, post removed, silenced, suspended, account deleted, notice outcome) includes the case reference, the last day to appeal, and an **Appeal this decision** link, in place of the mailbox line (FR-003). The message is produced by `Dsa::AppealInstructions` (existing choke point), which returns the appeal body suffix instead of the mailbox suffix.
- **Chat-message decisions**: keep the mailbox instruction (FR-003, non-goal in v1).
- **Appeals off**: messages revert to the mailbox instruction (FR-047).
- Sentence case for strings. Placeholders for dynamic values (`%{reference}`, `%{deadline}`, `%{url}`), never split strings.

## Party-facing signatures

- Decision outcome notifications and emails are signed `The %{site} moderation team` or `%{category} moderation team` for category teams (FR-033).
- Reviewer messages in the thread show the team name, never a reviewer name (FR-034).

## Staff action log

Written through `StaffActionLogger` as custom entries (`UserHistory` `custom_staff`, with `custom_type` set to the event name):

| Event (`custom_type`) | Written when | Actor | Fields |
|---|---|---|---|
| `appeal_decided` | A reviewer decides a case | Reviewer | Case reference, outcome, reason length (not the text) |
| `appeal_outcome_applied` | Outcome is applied, or fails for the last time | System | Case reference, action applied, result |
| `appeal_reassigned` | Case is reassigned | Reviewer or admin | Case reference, previous and new assignee ids |

Staff log entries are visible to admins only. Party views never read them (FR-046, FR-035).

## Case timeline events

Stored in `dsa_appeal_events` and shown in the reviewer case page (FR-036). Party views show only the events in the allowlist below, with team names and no individual identities.

| Event | Party view | Reviewer view |
|---|---|---|
| `filed` | yes | yes |
| `party_joined` | yes (role label only) | yes (with identity) |
| `evidence_added` | yes | yes |
| `assigned` | yes (team name) | yes (with assignee) |
| `reassigned` | no | yes |
| `decided` | yes (outcome and reason) | yes |
| `applied` | yes ("Outcome applied") | yes |
| `apply_failed` | yes ("Outcome not yet applied") | yes |

## Notifications and email

- Members with an account: notification type `custom`, with a translated title and body. No new notification type is added (D10).
- Parties without an account: `DsaAppealMailer` (new class, same pattern as `DsaNoticeMailer`). New replies are sent at most once per hour per case (FR-050), with a link back to the case.
- Verification codes: existing `DsaNoticeMailer.verification`, unchanged.

## Retention and privacy

- Access grants: deleted after `expires_at` by a daily cleanup job. Only the SHA-256 digest of the token is stored (D6).
- Verification tokens: Redis, 30 minutes, same as notices (D6).
- Register data: derived from decision records. Usernames, emails, and content never leave the case tables through the register or the export (FR-039, FR-040).
