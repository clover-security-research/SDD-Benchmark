# Contract: UI Routes, Navigation and Widget Frame

## apps/web (React Router config: `apps/web/app/routes/core.ts`)

| Route | File | Who | Notes |
|---|---|---|---|
| `:workspaceSlug/dashboards` | `app/(all)/[workspaceSlug]/(projects)/dashboards/page.tsx` (+ `layout.tsx`) | workspace members incl. guests | List of viewable dashboards. Empty state with a *New dashboard* CTA (FR-055) for admins and members. Workspace admins get an "All dashboards" admin tab backed by `dashboards/admin/` |
| `:workspaceSlug/dashboards/:dashboardId` | `…/dashboards/[dashboardId]/page.tsx` | V | View/edit mode toggle (E only), filter bar (personal for viewers, *Save as default* for E), ⋯ menus, Share dialog, Digests panel (E), Present button |
| `:workspaceSlug/dashboards/:dashboardId/present` | `…/dashboards/[dashboardId]/present/page.tsx` | V | Full screen, no app chrome (outside the sidebar layout), polls `data/` every 5 min. On 404 or 403 shows "You no longer have access" and stops (FR-012, US7-2) |
| `:workspaceSlug/settings/dashboards` | `app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/dashboards/page.tsx` | WA | Internal sources (read-only notice when the instance disallows them), digest sender name, allow public dashboards, activity feed |

**Settings navigation**:
- Add `"dashboards"` to `TWorkspaceSettingsTabs` (`packages/types/src/settings.ts`).
- Add an entry to `WORKSPACE_SETTINGS` / `GROUPED_WORKSPACE_SETTINGS` under `FEATURES` (`packages/constants/src/settings/workspace.ts`) with access `[ADMIN]`.
- Add an icon in `apps/web/components/settings/workspace/sidebar/item-icon.tsx`.

**Sidebar** (FR-055):
- Add an item `{key: "dashboards", labelTranslationKey: "workspace_dashboards", href: "/dashboards/", access: [ADMIN, MEMBER, GUEST]}` to `WORKSPACE_SIDEBAR_STATIC_NAVIGATION_ITEMS` in `packages/constants/src/workspace.ts`, with the icon `DashboardsOutline`.
- It is rendered only when `currentWorkspace.dashboards_enabled`.

**Store, service and types**:
- Store: `apps/web/store/workspace-dashboard/` (`workspace-dashboard.store.ts`, `widget.store.ts`, `digest.store.ts`), registered on `CoreRootStore` as `workspaceDashboard`, also in `resetOnSignOut`. Hook: `apps/web/hooks/store/use-workspace-dashboard.ts`.
- Service: `packages/services/src/workspace-dashboard/` (`WorkspaceDashboardService`, extends `APIService`).
- Types: `packages/types/src/workspace-dashboard/` (`TWorkspaceDashboard`, `TWorkspaceDashboardWidget`, `TWidgetResult`, `TPublicDashboard`, `TDashboardDigest`, …).
- Constants: `packages/constants/src/workspace-dashboard.ts` (widget types, limits `MAX_WIDGETS=24`, `MAX_DIGESTS=5`, `MAX_EXTERNAL_RECIPIENTS=20`, grid `COLS=12`, `ROW_HEIGHT=80`, refresh intervals).

**Components**: `apps/web/components/workspace-dashboards/`
- `list/`
- `grid/` (react-grid-layout wrapper, edit mode only)
- `widget-editor/` (Plane-data form with project picker from `project-options/`, external form with masked "Value stored" header field and Test connection)
- `filters/`
- `share-modal/` (access level, members, public toggle and rotate for A, copy link and embed for E)
- `digests/`
- `present/`
- `drill-in-modal/`

## apps/space (React Router config: `apps/space/app/routes.ts`)

| Route | File | Notes |
|---|---|---|
| `dashboards/:anchor` | `app/dashboards/[anchor]/page.tsx` (+ `layout.tsx` with a server `loader` that validates the anchor and fetches `meta/` for the OG title) | Read-only public page. Polls every 5 min. Headers per [public-api.md](./public-api.md#frame-and-response-headers) |
| `dashboards/embed/:token` | `app/dashboards/embed/[token]/page.tsx` | Chrome-less, framable |
| `dashboards/unsubscribe/:token` | `app/dashboards/unsubscribe/[token]/page.tsx` | Confirmation that auto-POSTs the token, then shows "You've been unsubscribed from <dashboard>" |

Store: `apps/space/store/public-dashboard.store.ts`. Service: `apps/space/services/public-dashboard.service.ts`. Any failure renders the generic "This dashboard is not available" (US6-7).

## apps/admin

| Route | File | Notes |
|---|---|---|
| `dashboards` | `app/(all)/(dashboard)/dashboards/page.tsx` + `form.tsx` | Three toggles (see [settings.md](./settings.md)). The sidebar entry goes in `apps/admin/hooks/use-sidebar-menu/core.ts` |

## Shared widget frame: `@plane/blocks/dashboards` (`packages/blocks/src/dashboards/`)

```ts
type TWidgetSurface = "app" | "public";
type WidgetFrameProps = {
  surface: TWidgetSurface;
  widget: { title: string; type: TWidgetType; display: TWidgetDisplay; position: TGridPosition };
  data: TWidgetRenderData;            // the public projection shape; app adds optional extras below
  extras?: {                          // surface === "app" only
    rows?: TTableRow[];               // Table rows (≤50)
    partialNote?: boolean;            // FR-020
    errorDetail?: { status: string; excerpt: string };  // owners/editors only (FR-032)
    onSegmentClick?: (segmentKey: string) => void;      // drill-in (FR-022)
    onDownloadCsv?: () => void;       // FR-021
  };
  t: (key: string, params?: Record<string, unknown>) => string;
};
```

**⋯ menu contract** (FR-021, FR-047):
- With `surface="app"`, the menu has *View as table*, *Download PNG* and *Download CSV*.
- With `surface="public"`, it has *View as table* and *Download PNG* only. With `surface="public"` the component ignores `extras` completely, and a unit test asserts this.

**PNG**: `useWidgetPng(ref)` calls `html-to-image.toPng`. The filename is `${slug(title)}.png`.
