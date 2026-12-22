# Contract: Site settings and admin notices

Added to `config/site_settings.yml` next to the existing `dsa_*` settings (area `experimental`). Descriptions go in `config/locales/server.en.yml` under `site_settings.*`, in sentence case. Follow the `discourse-site-settings` skill.

| Setting | Type | Default | Client | Constraints |
|---|---|---|---|---|
| `dsa_appeals_enabled` | bool | `false` | yes | Validator `validate_dsa_appeals_enabled`: cannot be turned on unless `dsa_reporting_enabled`. `validate_dsa_reporting_enabled` is extended so reporting cannot be turned off while appeals are on. |
| `dsa_appeals_group` | group | `"2"` (moderators) | no | Must exist. Falls back to admins at runtime if the group is missing or empty (like `dsa_notice_group`). |
| `dsa_appeals_route_to_category_moderators` | bool | `true` | no | Effective only with `enable_category_group_moderation`. |
| `dsa_appeal_window_days` | integer | `180` | no | `min: 180`, `max: 3650` |
| `dsa_appeals_register_enabled` | bool | `true` | yes | |
| `dsa_out_of_court_dispute_bodies` | objects | `[]` | no | Schema: `name` (string, required, max 200), `url` (string, required, must be http(s), max 2,048), `description` (string, optional, max 500) |

Runtime helper: `Dsa::Appeals.enabled?` returns `SiteSetting.dsa_reporting_enabled && SiteSetting.dsa_appeals_enabled`.

When appeals are disabled after use, see [research.md R20](../research.md#r20-settings-fr-002).

## Admin notices (problem checks)

| Check | Condition | Message key |
|---|---|---|
| `ProblemCheck::DsaAppealsAvailable` | `dsa_reporting_enabled` and `dsa_moderation_appeal_email.present?` and `!dsa_appeals_enabled` | `dashboard.problem.dsa_appeals_available`: "You have an appeal email configured. Enable built-in appeals so members can appeal moderation decisions inside the forum." (with a link to the settings) (FR-003) |
| `ProblemCheck::DsaAppealOutcomeFailures` | any case with `application_status = failed` | `dashboard.problem.dsa_appeal_outcome_failures`: "%{count} appeal outcomes could not be applied automatically." (with a link to `/review/appeals?status=decided&application=failed`) (FR-040) |

Both are registered in `CORE_PROBLEM_CHECKS` (`app/models/problem_check.rb`).
