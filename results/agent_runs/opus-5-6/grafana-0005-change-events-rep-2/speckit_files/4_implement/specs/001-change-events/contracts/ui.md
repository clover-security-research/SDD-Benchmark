# Contract: User Interface

New code is in `public/app/features/change-events/`. All text uses `@grafana/i18n`, all interactive elements have `@grafana/e2e-selectors` entries, and nothing renders while `changeEvents` is off or the API returns `404`.

| Surface | Where | Shown to |
|---|---|---|
| **Change events** page: Sources, Recently deleted, Incoming | `/admin/change-events`, under Administration > General | `changesources:read` |
| Source form and detail | `/admin/change-events/new`, `/admin/change-events/:uid` | read, or write to edit |
| Changes drawer button | Beside the time picker, in `DashboardControls` and `ExploreToolbar` | Organization-annotation readers. Never on public dashboards |
| Changes annotation | Dashboard annotation settings, "Changes" query type | Dashboard editors |
| "Changes in the last 6h" | Alert rule detail page, when the rule has a literal `service` label | Organization-annotation readers |

## Source form must state

- Who can see events: everyone with organization-annotation read permission, including commit and PR titles from private repositories.
- With quiet mode on: any tool that can post to this source can silence alerts matching its labels.
- Labels that alerts do not carry prevent a silence from matching.
- For Argo CD: the URL is a credential, proxies may log it, and how to keep it out of Git with a secret reference.
- For an `http` connection: a token would travel unencrypted. Requires a confirmation checkbox.

**Also post to** is hidden on single-org instances. Provisioned sources are read-only.

## Credentials

Shown once in a dialog with copy buttons, after create, first enabling Argo CD, or rotate. They are held in component state only and never put in the RTK Query cache, Redux, URL or local storage. Afterwards the UI shows "Set" and any expiry of the previous credential.

## Drawer

- Filters start from the `service` and `env` variables, or from the query's labels in Explore, plus free text.
- Event details show the FR-030 fields. **View raw delivery** and **Copy as curl** appear only when `canTroubleshoot` is true, and load on demand.
- Content is rendered as React text. Links go through a shared component that renders plain text unless the URL parses as `http` or `https`, and opens with `rel="noopener noreferrer"`.
- `?changeEvent=<uid>` opens the drawer at an event. Silence comments link to `/explore?changeEvent=<uid>`.

## Interactions reported

`changes_drawer_opened` with `surface` (`dashboard`, `explore`). `has_changes_annotation` is added to the existing dashboard-loaded event. No labels, names or UIDs are sent.
