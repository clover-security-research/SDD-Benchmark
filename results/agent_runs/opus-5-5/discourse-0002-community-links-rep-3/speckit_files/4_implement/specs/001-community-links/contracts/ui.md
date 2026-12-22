# Contract: User interface

**Feature**: `001-community-links` | See [local-api.md](./local-api.md).

All strings are translatable (`config/locales/client.en.yml`, key prefix `js.community_links.*`) and in sentence case (FR-044). Components are built from ui-kit primitives (`DButton`, `DModal`, `DPageHeader`, `AdminConfigAreaCard`, `d-table`) and FormKit. CSS uses BEM with the `.community-links-` block prefix. Files live under `plugins/discourse-community-links/assets/javascripts/discourse/`.

| Surface | Entry point | Who sees it | Contents |
|---|---|---|---|
| Admin › Plugins › Community links › Links | `add_admin_route` (new show route), route `adminPlugins.show.discourse-community-links-links` | Admins | `d-table` with columns Partner, Address, Status, Bridges, Last received, Last sent; buttons "Invite a community" and "Accept a link code" (US1, US6) |
| Invite modal | FormKit: Base address, Display name | Admins | On success, shows the code once with a copy button and the warning "This code is shown only once" |
| Accept flow | FormKit: Link code → preview card (title, logo, address) → Handle, Display name → "Link communities" | Admins | Explicit confirm step (FR-003) |
| Link detail | Same admin route, `/links/:id` | Admins | Status, "Rotate secret" (confirm dialog), "Remove link" (confirm dialog that explains the consequences), upload hosts, pending internal hosts with "Approve" / approved hosts with "Revoke" (FR-031) |
| Link activity | `/links/:id/activity` | Admins | Per-day in/out table, failures list (event, error, attempts, time), median latency (FR-043) |
| Category settings › Community links tab | `api.registerEditCategoryTab` | Bridge managers (`can_manage_community_link_bridges`) | Bridges list with status and direction; "Share with a partner" (link select → offered category select → direction radio); Accept / Pause / Resume / Remove; restricted subcategory opt-in checkboxes; partner moderators (user chooser limited to confirmed connections, suggestions list) |
| "via <partner>" badge | Value transformer / outlet near the poster name in `components/post/meta-data/poster-name.gjs` | Everyone | Small badge linking to the partner base URL (FR-037) |
| Shared-until notice | `topic-above-posts` outlet | Everyone | "This conversation was shared with %{partner} until %{date}" (US5); "This topic was moved out of the shared category" for out-of-tree copies |
| Shadow user card / profile note | `user-card-*` and `user-profile-primary` outlets | Everyone | "Member of %{partner}" linking to the remote profile (FR-033) |
| Preferences › Community links | `preferences-community-links-route-map.js` (`resource: "user.preferences"`) plus `api.addUserNavSidebarLink("preferences", …)`, following `plugins/discourse-rewind` | The current user | Pending prompts (Confirm / Decline), confirmed connections (Disconnect), request manual connection (staff) |
| Prompt notification | `custom` notification | The prompted user | "Is this you on %{partner}?" linking to preferences |
