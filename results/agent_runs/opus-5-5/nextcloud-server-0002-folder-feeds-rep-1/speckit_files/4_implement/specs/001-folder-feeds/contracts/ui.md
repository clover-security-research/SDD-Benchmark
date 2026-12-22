# Contract: Files app UI

**Feature**: `001-folder-feeds` | Implements FR-001, FR-016, FR-017, FR-021–FR-023, US1–US3, US6

## New menu entry `newFromLink` (`apps/files/src/newMenu/newFromLink.ts`)

- Registered via `addNewFileMenuEntry` in `src/init.ts`. Label: "Add from link".
- `enabled(context)`: there is a current user (`getCurrentUser()` not null), this is not a public share page, `context.permissions & Permission.CREATE`, and capability `files.feeds.links_enabled`.
- Handler: opens `AddFromLinkDialog.vue`.

## `AddFromLinkDialog.vue` (`src/components/AddFromLink/`)

| Element | Behaviour |
|---|---|
| URL field | Debounced (400 ms) `POST /links/check`; shows the verdict message inline (`reason` → localised text, e.g. "This address can't be reached from Nextcloud") |
| File name | Prefilled with `suggested_name`; editable; validated with `@nextcloud/files` `validateFilename` |
| Sign-in | Radio: None / Username & password / Token |
| "Keep this up to date" | Shown only when `feeds_allowed`; reveals Feed name, Schedule (`allowed_schedules` only: *Every hour*, *Every day at…*, *Every week on…*, *When triggered*), optional Signing secret (triggered only) |
| Primary button | "Add" or "Create feed" → `POST /links` |

After **Add**, a placeholder node is inserted into the current folder view with a progress indicator (polls `GET /links/{id}` every 2 s). On `done` the real node is fetched and replaces it. On `failed` the placeholder is removed and `showError(reason)` is shown. The server notification arrives in either case.

## Feeds sidebar tab (`src/sidebar/feedsTab.ts`, `src/components/FeedsTab/FeedsTab.vue`)

- `registerSidebarTab({ id: 'feeds', name: 'Feeds', enabled: node is folder && permissions ⊇ CREATE|UPDATE && capability feeds_enabled })`.
- The list shows for each feed: name, source host, schedule text, last run (relative time, result, size), next run, creator, badges "Sign-in set" / "Signed triggers", and paused state with reason.
- Actions per feed: Edit (inline form; changing host shows "Saved sign-in details will be removed unless you enter new ones"), Run now, Pause/Resume (resume on `creator_*` shows "You will become the owner of this feed"), Delete (confirm; "The file is kept"), and for triggered feeds: trigger URL with Copy button and "Regenerate".
- Empty state: "No feeds in this folder. Use New → Add from link to create one."

## Admin settings section (`src/components/Settings/SettingsFeeds.vue` in `views/SettingsAdmin.vue`)

Heading "Add from link and feeds". It has two `NcCheckboxRadioSwitch` (feeds switch disabled while links are off), a textarea for internal hosts (one per line, inline validation errors per line), number inputs with unit selectors for max size (MB/GB) and budget (GB, 0 = unlimited), and a select for min interval (1 hour, 1 day, 1 week). Each change is saved through `PUT /feeds/settings` with password confirmation.

## Contexts deliberately not wired

| Context | Reason |
|---|---|
| Public share page (any permission) | Spec FR-003: refused; entry `enabled()` false, server 401 |
| Smart Picker / reference widgets | No New menu or folder sidebar there; feeds are folder management |
| Federated share folders | Spec FR-003 |
