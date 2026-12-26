# Contract: User Interface

| Address | Navigation | Visible with |
|---|---|---|
| `/admin/support` | Administration → Support, tab Bundles | `support.bundles:read` or `create`, and `org_bundles_enabled` |
| `/admin/support/new` | | `support.bundles:create` |
| `/admin/support/bundles/:uid` | | `support.bundles:read` |
| `/admin/support/recipes` | tab Recipes | `support.bundles:read` or `create` |
| `/admin/support/publishers` | tab Trusted publishers | `support.publishers:write` |
| `/support-bundles`, `/support-bundles/create` | Administration → Server admin → Support | Grafana Admin, or `server_admin_only = false`, plus the bundle actions |
| `/support-bundles/view/:uid`, `/support-bundles/recipes` | | same |
| `/support/shared/:token` | none, chromeless | anyone |

Each address is registered in Go (`hs.Index`) and in the frontend routes with the same condition. The server and client navigation trees must match.

**Behaviour**
- A bundle row shows state, creator, size, expiry and share status. The list refreshes every 2 seconds while a bundle is pending.
- The new link is shown once in a dialog with a copy button and is not kept in component state after closing or in the RTK Query cache.
- For encrypted bundles only **Download** is offered, with an explanation; for pre-feature bundles likewise.
- The recipe page shows publisher, publisher type and all steps before **Apply** is enabled. It states whether levels change for this org or the whole server and, for an org, that sign-in activity needs an instance recipe. Editing the text clears the result.
- The status card has a countdown per level change, **Stop now**, and **Reveal link** when available.
- The summary table and HAR view label probe requests as made by Grafana, not by the data source plugin.
- Viewer files are shown as text nodes only. JSON is formatted only below 5 MB. Long logs and request lists are virtualised.
- Every interactive element gets a selector in `packages/grafana-e2e-selectors`, and every string goes through `t()` / `Trans`.
