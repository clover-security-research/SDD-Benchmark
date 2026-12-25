# Contract: User interface

Shown when `supportCenter` is on. All text goes through `@grafana/i18n`. Interactive elements get versioned selectors in `@grafana/e2e-selectors`.

| Route | Page | Access |
|---|---|---|
| `/admin/support` | Org bundles | read or create, `org_bundles_enabled` |
| `/admin/support/new` | New org bundle | create |
| `/admin/support/recipes` | Org recipes | create |
| `/admin/support/publishers` | Trusted publishers | `support.publishers:write` |
| `/admin/support/server`, `/server/new`, `/server/recipes` | Same, instance-wide | instance access |
| `/admin/support/bundles/:uid` | Viewer | read |
| `/support/shared/:token` | Shared viewer, no Grafana chrome | none |
| `/support-bundles`, `/support-bundles/create` | redirect | as today |

The server enforces every rule independently; the UI only avoids offering what would be refused.

## Behaviour

- **Bundle list**: state, creator, size, expiry, share status. The server page adds scope and org. Polls every 2 s only while a bundle is pending. No deprecation notice.
- **New bundle**: default collectors selected; always-included ones checked and disabled. Endpoints are listed one per row, with the limit shown. Text explains that private addresses may be blocked.
- **Share dialog**: lists the bundle's files with links to view them and warns that anyone with the link can read them until the expiry date. After creation, the URL is shown once with a copy button; it is not kept in Redux, the query cache or browser storage.
- **Encrypted bundle**: *View* and *Share* disabled with the reason; *Download* works.
- **Viewer**: file list on the left. JSON and logs as text; HAR as a request table with detail pane and *Copy as cURL*; summary as a table. Unparseable files fall back to text.
- **Recipes**: paste or upload, then preview. Shows **Verified · name** and the source of trust, steps in plain language, and a notice on log-level steps that they affect the whole server. Editing the text clears the preview and disables **Apply**. Run cards show countdowns, bundle state, **Stop now** and, when requested, **Create share link**.
- **Shared page**: same viewer plus *Download* and the expiry date. All failures show one "link not available" page with no sign-in prompt.

## Accessibility

Status is conveyed by text as well as colour. Dialogs trap focus. Countdowns are not announced on every tick. Tables and the viewer work with the keyboard.
