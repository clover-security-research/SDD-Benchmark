# UI contract — Change Events

| Surface | Behavior |
|---|---|
| Organization Settings | List active, disabled and Recently deleted sources. Operators can configure authorized destinations, dashboard/folder links, labels, enrichment and quieting. Show setup URL, one-time signing secret, provider steps and Send test event. Explain that recoverable enabled sources still receive deliveries and disable stops pending writes. Rotation explains the 24-hour signing overlap and immediate Argo URL revocation. |
| Dashboard | Place Changes beside the time picker in the Dashboard Scene controls. Use selected time range and applicable service/environment variables. Provide a Changes annotation query default for new dashboards with a service variable and for linked dashboards/folders. Use read-time defaults for linked scopes and persist explicit editor choices through existing annotation serializers. Include events without a service label within source coverage. Use authenticated annotation reads. |
| Explore | Place Changes by time controls, follow the active pane and available filters, and expose org-wide annotations via the existing `change` tag. Graph overlay is opt-in. |
| Drawer and detail | Show filters and loading, empty and error states. Display message, times, source, labels, commit, author, review and diff data when available. Reader-safe responses contain the display data. Load the restricted original JSON and credential-free replay template only for authorized operators. |
| Alert rule detail | Show a Changes panel for the rule's service label using a rolling six-hour range. Omit it for unlabeled rules. |
| Silences | Show a managed-silence link to its associated event using typed, org-scoped metadata. Use the existing detail entry points. |

Use existing Grafana UI controls, React Hook Form patterns for configuration, Emotion and keyboard focus behavior for drawers. Reuse the generated feature-toggle client and report drawer openings and Changes annotation adoption via existing product interaction reporting.
