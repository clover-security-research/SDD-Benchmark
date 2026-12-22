# Contract: UI routes, components and site settings

**Feature**: `001-moderation-appeals` | Related: [http-api.md](./http-api.md), [research.md](../research.md) R-9, R-16, R-18, R-19

## 1. Ember routes

Routes are added in `frontend/discourse/app/routes/app-route-map.js`. Every route has a matching Rails `get` route so a hard reload boots the app.

| URL | Route name | Template | Notes |
|---|---|---|---|
| `/appeals` | `appeals.index` | `templates/appeals/index.gjs` | Reference, access code and email form, then a `DOtp` code step (FormKit). Hides the sidebar, like `report-illegal-content` |
| `/appeals/cases/:reference` | `appeals.case` | `templates/appeals/case.gjs` | Party case page. If the viewer has no access, shows the join form prefilled from `?code=` |
| `/appeals/register` | `appeals.register` | `templates/appeals/register.gjs` | Public register with year and outcome filters. Uses a `d-table` style responsive table |
| `/my/appeals` | `my-appeals.index` | `templates/my-appeals/index.gjs` | List of cases |
| `/my/appeals/:reference` | `my-appeals.case` | reuses the case page components | |
| `/review/appeals` | `review.appeals` | `templates/review/appeals.gjs` | Renders `<ReviewableNav />` and the list with filters |
| `/review/appeals/:reference` | `review.appeal` | `templates/review/appeal.gjs` | Reviewer case page |

**Review queue nav**: `components/reviewable/nav.gjs` gets a `<DNavItem @route="review.appeals" @label="review.appeals.title" />`. It is shown when `siteSettings.dsa_appeals_enabled && currentUser.can_review_dsa_appeals`. `can_review_dsa_appeals` is a new `CurrentUserSerializer` attribute, included only when appeals are enabled. Its value is true for admins, appeals-group members, and category moderators of at least one category when category routing is on.

## 2. Components

Components live in `frontend/discourse/app/components/dsa-appeals/` and use BEM block `dsa-appeal-*`.

| Component | Purpose |
|---|---|
| `decision-panel.gjs` | Decision type, community rule, facts, date, account concerned, content snapshot (cooked, through `htmlSafe` of server-sanitized `cooked`) and status |
| `case-thread.gjs` | Messages. The author is a role label or the team name, with no avatars for team or parties |
| `evidence-card.gjs` | Forum-post snapshot, or the "no longer public" note |
| `message-form.gjs` | FormKit form with a `composer` field, a `UppyUpload` attachment list, a character counter (50 to 20,000), a draft autosave call to `/appeals/cases/:reference/draft` for members, and `KeyValueStore` for guests |
| `access-form.gjs` | Reference, access code and email, then the `DOtp` code step |
| `timeline.gjs` | Party or full timeline |
| `review/decide-form.gjs` | Uphold, Overturn or Modify radio. Modify is hidden when not in `available_outcomes`. Reason is required. `DDateTimeInput` for `modified_until` limited to `(now, current end)` |
| `review/assign-form.gjs` | Reassign, limited to `eligible_assignees` |
| `case-file-download.gjs` | Link to the `case-file` endpoint |

**Post menu**: the notice PM's first post gets a "No action" button through the existing post-menu registry. It shows only when the post serializer exposes `dsa_notice_id` and `can_close_dsa_notice` (R-11).

**Strings**: all strings are in `client.en.yml` under `js.dsa_appeals.*`, in sentence case.

## 3. Appeal mode client behaviour

- **Boot**: `ApplicationLayoutPreloader` preloads `appealModeUser` when `env["discourse.appeal_mode_user"]` is set. There is no `currentUser` in that case.
- **Service**: a new `service:appeal-mode` (`frontend/discourse/app/services/appeal-mode.js`) exposes `active` and `user`.
- **Header and sidebar**: `controllers/application.js` sets `showSiteHeader = false` and `showSidebar = false` when `appealMode.active`. The body class is `appeal-mode`.
- **Redirects**: the application route `beforeModel` and a `router.on("routeWillChange")` guard redirect any target other than `my-appeals.*` and `appeals.case` to `my-appeals.index`.
- **Layout**: a minimal header shows the site logo, "Your appeals" and "Sign out". Sign out calls the existing `DELETE /session/:username`.
- **Sign-in responses** with `appeal_mode: true` go to `window.location = redirect_url`. These are handled in `controllers/login.js`, `code-login-form.gjs`, `email-login` and the `auth-complete` initializer.

## 4. Site settings

Settings go in `config/site_settings.yml`, under the existing DSA block, all with `area: "experimental"`. Descriptions go under `site_settings.*` in `server.en.yml` and use `{{setting:...}}` tokens.

| Setting | Type | Default | Client | Constraints |
|---|---|---|---|---|
| `dsa_appeals_enabled` | bool | `false` | yes | `validator: DsaAppealsEnabledValidator`. It can be turned on only when `dsa_reporting_enabled` is on. Error: "You must first enable {{setting:dsa_reporting_enabled}} before enabling this setting." |
| `dsa_appeals_group` | group | `"2"` (moderators) | no | Must be an existing group |
| `dsa_appeals_route_to_category_moderators` | bool | `true` | no | Applies only when `enable_category_group_moderation` is on |
| `dsa_appeal_window_days` | integer | `180` | no | `min: 180`, `max: 3650` |
| `dsa_appeals_register_enabled` | bool | `true` | yes | |
| `dsa_appeals_dispute_settlement_bodies` | objects (`name`, required, at most 200 characters; `url`, required, `type: string` with URL validation) | `[]` | no | Shown on the case page only when set |

**Admin notice**: `ProblemCheck::DsaAppealsDisabled` is registered in `ProblemCheck::CORE_PROBLEM_CHECKS`. Its message key is `dashboard.problem.dsa_appeals_disabled`, with a link to the appeals settings.
