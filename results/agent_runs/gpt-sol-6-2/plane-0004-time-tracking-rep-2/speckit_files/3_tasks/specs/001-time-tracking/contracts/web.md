# Web Interface Contract

| Surface | Display and actions |
|---|---|
| Work item | Show Time when enabled or historical entries exist. Display totals, estimate/remaining where supported, and date-sorted entries with avatars, descriptions and billable state. Gate value for finance. Offer manual add, edit or delete where permitted, plus start/stop in the work-item header. |
| Global timer | Show running item and elapsed time on authenticated workspace pages. On stop, show duration, optional description and project billable default. On saving conflict, preserve state and offer correction or explicit discard. Refresh server state on workspace navigation and focus. |
| My timesheet | Current local week by default with week navigation and Monday–Sunday columns. Add searchable/direct-reference rows with identifier, title, state, priority and project. Persist empty rows and allow their removal. Distinguish cell total from the editable grid entry. Show CSV errors per row and confirm successful import. Show proposed approver, submission state and activity. |
| Approvals | Queue shows person and total/billable hours. Review groups entries by project with access-aware detail masking. Comment, reject with reason, approve or bulk approve. Show per-week outcomes and refresh. Expose reopen to workspace admins on eligible approved weeks. |
| Calendar | Manage feed and manual sync, show only host, successful sync time and safe failure text. Show available suggestions with eligible matches or an item picker. Confirm conversion and preserve its outcome on retry. |
| Reports | Sidebar saved definitions and copyable links. Provide built-in and custom filters/grouping, results and freshness. Render viewer-scoped results and finance-only currencies, rates, value, cost, margin and unpriced warnings. |
| Finance | Effective-dated rate card and currency-aware export history, file download and mark-sent actions. Display missing rates or stale status with enough detail to correct and regenerate. |
| Settings | Instance flag, workspace approver/rounding/calendar and private destinations, member billing/contractor roles, and project toggle/client/billable settings on existing settings surfaces. |

Use MobX state with server responses as the authority, existing `packages/services` clients, `packages/types` contracts, and translated labels. Maintain keyboard navigation and focus within the grid and dialogs, and expose status and row-level errors accessibly.
