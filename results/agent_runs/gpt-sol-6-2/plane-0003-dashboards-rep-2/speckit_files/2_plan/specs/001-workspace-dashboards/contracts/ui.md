# Dashboard UI Contract

- Show Dashboards in the workspace sidebar when enabled. List owned and shared dashboards with action affordances derived from server capabilities. Provide manage-only administrators a route to sharing, transfer, deletion and publication actions without rendering dashboard results.
- Dashboard owners and editors can edit details, saved filters, widget settings and grid layout. Provide keyboard-accessible move and resize, a clear 24-widget limit, and conflict recovery that reloads the latest revision while preserving unsaved input for review.
- Viewers can change personal filters, duplicate, open presentation and use widget actions. Fullscreen presentation hides navigation and edit controls and refreshes every five minutes with the current viewer's filters and scope. Empty, stale and unavailable states have distinct messages.
- Render Number, Bar, Line, Pie/Donut and Table with selectors for valid measures and dimensions. Include text/tabular equivalents. Drill into supported chart segments with the current scoped filters. Tables display up to 50 rows.
- External configuration supports source testing, sanitized preview and retain/replace/clear credential controls. Show detailed sanitized failure information to owners/editors and generic warnings to other audiences.
- Digest setup displays the saved owner scope and explicitly states that widget images, inline values and raw Table attachments reach configured recipients regardless of their Plane access. Preview inclusion is optional on Send now.
- Public pages and embeds are read-only aggregate views with aggregate table/PNG/CSV actions. Publication controls show the current link and iframe code to owners and editors. Revoked or expired access uses the same unavailable screen as an unknown link.
- Provide help for building dashboards, setting up digests and embedding. Use the existing localized workspace and settings UI, Propel primitives and Blocks charts.
