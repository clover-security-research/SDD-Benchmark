# Contract: Configuration, permissions and pages

**Feature**: `001-support-center` | **Date**: 2026-12-26

## Feature toggle

| Name | Stage | Restart | Effect when off |
|------|-------|---------|-----------------|
| `grafana.supportCenter` (the PRD's `supportCenter`) | experimental during development, public preview in 13.5, GA in 13.6 | required | Everything in this feature is unreachable: new routes answer 404, new collectors are not registered, role grants are as today, previously issued share links do not work, the log ring holds nothing, no overrides are applied |

## Settings — `[support_bundles]` in `conf/defaults.ini` and `conf/sample.ini`

| Key | Default | Status | Meaning |
|-----|---------|--------|---------|
| `enabled` | `true` | existing, unchanged | support bundles as a whole |
| `server_admin_only` | `true` | existing, unchanged | when `false`, org admins also get instance access, as today |
| `public_keys` | empty | existing, unchanged | encrypt bundles; encrypted bundles cannot be viewed or shared |
| `org_bundles_enabled` | `true` | new | org page and org-scoped bundles |
| `share_links_enabled` | `true` | new | share links; `false` also disables links already issued |
| `share_link_ttl` | `168h` | new | lifetime of a link from its creation; a Go duration, minimum `1h` |
| `server_log_lines` | `2000` | new | lines kept in memory for the log excerpt; `0` leaves `server.log` empty; maximum `50000` |
| `connectivity_max_endpoints` | `10` | new | additional endpoints per bundle; `0` disables them |
| `recipe_publisher_keys` | empty | new | publishers trusted throughout the instance, `<display name>:<Base64 Ed25519 public key>` separated by commas |

Invalid values are reported at start-up and the default is used, except an unparsable entry in `recipe_publisher_keys`, which is skipped with an error line naming the entry's display name.

Settings that already govern outbound requests also apply to additional endpoints: the process's proxy environment, `[security] data_source_proxy_whitelist` and, in Enterprise, request security rules.

## Frontend settings

Added to the boot configuration when the toggle is on: `supportCenter: { orgBundlesEnabled, shareLinksEnabled, bundlesEncrypted, connectivityMaxEndpoints }`. `supportBundlesEnabled` is unchanged.

## Permissions

| Action | New | Allows |
|--------|-----|--------|
| `support.bundles:read` | no | list, download and view bundles; see recipe runs |
| `support.bundles:create` | no | create bundles; verify, apply and stop recipes |
| `support.bundles:delete` | no | delete bundles |
| `support.bundles:share` | yes | create, list and revoke share links; reveal a recipe-created link |
| `support.bundles.instance:access` | yes | instance-wide bundles, instance collectors, all orgs' bundles, the instance recipes page |
| `support.publishers:read` | yes | list trusted publishers of the current org |
| `support.publishers:write` | yes | add and remove trusted publishers of the current org |

None of the actions has a scope. The first four and the publisher actions apply to the caller's current org only, unless the caller also holds `support.bundles.instance:access`.

| Fixed role | Actions | Granted to |
|------------|---------|------------|
| `fixed:support.bundles:reader` (existing name) | `support.bundles:read` | A |
| `fixed:support.bundles:writer` (existing name) | read, create, delete, `support.bundles:share`, `support.publishers:read` | A |
| `fixed:support.publishers:writer` (new) | `support.publishers:read`, `support.publishers:write` | A |
| `fixed:support.bundles.instance:writer` (new) | `support.bundles.instance:access` | B |

- **A**: with the toggle on and `org_bundles_enabled = true` → org Admin and Grafana Admin. Otherwise as today → Grafana Admin, plus org Admin when `server_admin_only = false`.
- **B**: Grafana Admin, plus org Admin when `server_admin_only = false`.

Editors and Viewers are granted nothing.

**Upgrade note**: a custom role that holds only the three existing actions gives org-level access once the toggle is on. Add `fixed:support.bundles.instance:writer` to keep instance-wide access for its holders.

## Pages and navigation

| Page | Address | Shown to |
|------|---------|----------|
| Administration → Support (tabs: Bundles, Recipes, Trusted publishers) | `/org/support`, `/org/support/recipes`, `/org/support/publishers` | callers holding `support.bundles:read` or `:create` in the current org, when `org_bundles_enabled = true`. The Trusted publishers tab needs `support.publishers:read` |
| Server admin → Support (tabs: Bundles, Recipes) | `/admin/support`, `/admin/support/recipes` | callers with instance access |
| New bundle | `/org/support/create`, `/admin/support/create` | as the parent page, with `support.bundles:create` |
| Bundle viewer | `/org/support/bundles/:uid`, `/admin/support/bundles/:uid` | as the parent page, with bundle access |
| Shared bundle | `/support/shared/:token` | anyone with the link; no navigation, no sign-in prompt |
| Help → Support bundles (existing) | `/support-bundles`, `/support-bundles/create` | toggle off: as today. Toggle on: redirects to Server admin → Support for callers with instance access, otherwise to Administration → Support |

The org page always shows and acts on the org the admin is currently in.

### What each page must show

- **Bundle list**: newest first; state, creator, size, expiry, share status; on the server admin page also scope and org. Row actions by permission: View, Download, Share, Delete.
- **New bundle**: collector picker limited to the page's scope, always-included collectors shown checked and disabled; when Connectivity is selected, an optional data source selection (current org only) and up to `connectivity_max_endpoints` URL fields. Server validation errors are shown next to the offending entry.
- **Bundle viewer**: file list; JSON and logs as text; `.har` files as a request list with a detail pane (request, response, timing, certificate) and **Copy as cURL**; `connectivity/summary.json` as a table. All content is displayed as text. Encrypted bundles show an explanation instead, with Download.
- **Share**: label field; after creation the link is shown once with a copy button and a statement that it cannot be shown again; afterwards each active link shows label, created, expires, download count, last download and **Revoke**.
- **Recipes**: paste or upload; after Verify, the title, every step as a sentence, **Verified · <publisher display name>** and the origin of trust — "Grafana Labs", "Trusted by this Grafana instance" or "Added by this organization — not vouched for by the instance or by Grafana Labs"; collectors that will be skipped; **Apply**. Running recipes show a status card with a countdown per log-level step, the bundle step's state, the reason for anything skipped, and **Stop now**.
- **Trusted publishers**: instance publishers read-only and labelled as trusted by the instance; org publishers with identifier, who added them and when, **Add** and **Remove**.
- **Shared bundle**: the bundle viewer and **Download archive**; when the link is not available, one message — "This shared bundle is not available" — for every cause.

## Audit log lines

Logger `supportbundle.service`, level info, one line per event:

| Message | Keys |
|---------|------|
| `Support bundle created` | `bundleUID`, `orgId`, `scope`, `userId`, `uname`, `recipeRunUID` (if any) |
| `Support bundle downloaded` | `bundleUID`, `orgId`, `userId`, `uname`; for a share download `shareUID`, `shareLabel` instead of the user |
| `Support bundle shared` | `bundleUID`, `orgId`, `userId`, `uname`, `shareUID`, `shareLabel` |
| `Support bundle deleted` | `bundleUID`, `orgId`, `userId`, `uname` |
| `Support recipe applied` / `Support recipe stopped` | `runUID`, `recipeId`, `orgId`, `userId`, `uname`, `publisherId`, `publisherOrigin` |

No line contains a share token or a credential.

## Metrics

| Name | Type | Labels |
|------|------|--------|
| `grafana_support_bundle_build_duration_seconds` | histogram | `scope` = `org` \| `instance` |
| `grafana_support_bundle_share_downloads_total` | counter | none |

Usage statistics: `stats.bundles.count` (existing), `stats.support_bundles.created.org.count`, `stats.support_bundles.created.instance.count`, `stats.support_bundles.collector.<uid>.count`, `stats.support_bundles.share_links.count`, `stats.support_bundles.share_downloads.count`, `stats.support_recipes.applied.builtin.count`, `stats.support_recipes.applied.instance.count`, `stats.support_recipes.applied.org.count`.
