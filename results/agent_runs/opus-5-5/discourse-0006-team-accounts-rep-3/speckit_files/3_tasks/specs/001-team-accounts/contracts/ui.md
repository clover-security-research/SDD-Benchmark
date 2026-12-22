# Contract: User-facing UI surfaces

Paths are under `frontend/discourse/` unless noted. All strings live in `config/locales/client.en.yml` (server strings in `server.en.yml`), in sentence case, with placeholders instead of concatenation. Components use ui-kit primitives (`DButton`, `DMenu`, `DModal`), FormKit for forms and BEM class names (`.team-account-…`).

| # | Surface | Shown to | Behaviour | Spec |
|---|---|---|---|---|
| U1 | **Composer author picker** (`app/components/composer/team-author-picker.gjs`, rendered in `composer-container.gjs` `.reply-to` area) | Writers and managers when the composer's category (new topic) or topic category (reply) is a team category, and the action is not a PM | `DMenu` with "Me" and "@Team" options. It resets to "Me" on every `composer.open()`. Choosing the team swaps the composer avatar. The selection is serialized as `as_team_account_id` via `_create_serializer`. Changing the category to a non-team category resets it to "Me" and hides it. | FR-014, US1-1/3, SC-003 |
| U2 | **Enqueued modal** (existing `modal/post-enqueued.gjs`) | Writers on review-enabled teams | Text: "Your post as @{team} is awaiting approval by a team manager." | US5-1 |
| U3 | **Edit button on team posts** (post menu) | Viewers with `post.can_edit_as_team` | Opens the composer in edit mode, loading the post with `as_team_account_id`. On review-enabled teams, writers do not get `can_edit_as_team`; the server explains on attempt. | FR-020, FR-024 |
| U4 | **"Written by @x" line** (`app/components/post/team-writer.gjs`, after cooked HTML in `post.gjs`, styled like `.post__group-request`) | Only when `post.team_writer` is present (server decides) | Small muted line: "Written by @alice" | FR-038, US8-1/2 |
| U5 | **User menu Team tab** (core tab in `app/components/user-menu/menu.gjs`, one per team in `currentUser.team_accounts`) | Writers and managers | Lists `/team-accounts/:id/notifications`. The badge includes the team's `unread_notifications`, kept current via MessageBus. Clicking marks the notification read through the team endpoint. | FR-034…036, US7 |
| U6 | **"Switch to @team" item** (`user-menu/profile-tab-content.gjs`, next to the anonymous toggle) | Teams where `can_switch` is true | POST `/team-accounts/:id/switch`, then full reload. A 2FA-required error routes to second-factor preferences. | FR-028, FR-031, FR-033 |
| U7 | **Switched banner** (`app/components/team-account-switch-notice.gjs`, mounted beside `impersonation-notice` in `glimmer-site-header.gjs`) | Sessions where `currentUser.switched_from` is set | "You are working as @{team} — Switch back" with a `DButton` that POSTs `/team-accounts/switch-back` and reloads. Present on every page, desktop and mobile. | FR-029, US6-1/2 |
| U8 | **Group "Team" tab** (`controllers/group.js` tab, `templates/group/team.gjs`, route `routes/group/team.js`) | Writers, managers and staff, when the group backs a team | Shows writers, managers, team categories, the review setting and the 30 most recent team posts with their writer. Managers and staff get a FormKit form (`CategorySelector`, review toggle). Writers see it read-only. | FR-039, US8-3/4 |
| U9 | **Group membership settings** (`groups-form-membership-fields.gjs`) | Group managers | For team groups, "Anyone can join" is disabled with a help line. Email-domain membership is disabled for moderator teams. The server enforces both. | FR-010 |
| U10 | **Admin user page** (`admin/templates/admin-user/index.gjs`, `admin/models/admin-user.ts`) | Admins | "Convert to team account" button (disabled with blocker reasons from the server) opens a FormKit `DModal` with existing group (`GroupChooser`) or new group name (prefilled `<username>-team`), plus `CategorySelector`. For team accounts, it shows a "Team account" section and a "Revert to normal account" button that opens a modal with an optional new email and "Send password reset". | FR-001, FR-007, US2 |
| U11 | **Review queue item** (`components/reviewable/queued-post.gjs`) | Managers and staff | Shows "Written by @writer for @team". Approve and reject are hidden for the writer, and the server enforces this. | FR-027, US5-2/3 |
| U12 | **Pending posts** (`user-activity/pending`) | The writer | Includes queued team posts, labelled "As @team — awaiting approval", read-only | US5-6 |
| U13 | **Sessions list** (preferences security / admin) | The team account (switched) and admins | Each switched token shows "Signed in by @{manager} via Switch" | US6-6 |

## Mobile app (FR-042)

- Web UI surfaces U1–U13 are responsive and work in the mobile web view.
- The mobile app connects through the existing user-API-key authorization page. When a switched browser session authorizes the app, the key belongs to the team account and records the manager (FR-032).
- No app-side changes are required in this repository.
