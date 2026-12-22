# Management and timeline contracts

All paths below are relative to `/api/change-events`. Use Grafana authentication, current organization context and normal JSON errors. Feature-disabled routes are unavailable.

| Method and path | Contract |
| --- | --- |
| GET /sources | List active or recently deleted summaries using a state filter and cursor. Require source read grant. Summaries contain UID, name, type and lifecycle status. |
| POST /sources | Create with name, type, defaults, org-scoped dashboard/folder UIDs, destination org IDs, quiet settings and optional write-only credentials/bindings. Return 201 with source UID and initial setup values. |
| GET /sources/{uid} | Owning-org managers read settings and credential-presence flags. |
| PATCH /sources/{uid} | Update writable settings, including enabled state. Require source revision and return 409 on stale updates or duplicate name. Omitted credentials are preserved. |
| DELETE /sources/{uid} | Soft delete, returning 204. Repeated deletion preserves original deadline. |
| POST /sources/{uid}/restore | Restore during retention and return the source settings. |
| GET /sources/{uid}/setup | Return copyable URL and setup instructions to the manager. Initial and rotated signing secret values are issued only at creation and rotation respectively. |
| POST /sources/{uid}/rotate | Rotate signing secret and return the newly issued secret and grace deadline. |
| POST /sources/{uid}/test | Send a sample in the configured type through the production delivery handler using server-held credentials and return its ingest result. |
| GET /events | Require annotation read access. Filter by `from` and `to` epoch milliseconds, `service`, `environment`, `kind`, `q` and optional `dashboardUid`. Return newest first with opaque cursor and bounded page size. |
| GET /events/{eventId} | Return the authorized org projection and safe context. |
| GET /events/{eventId}/raw | Owning-org source managers only, with an eligible retained owner projection and source. Return original JSON and safe format discriminators for client-generated replay. Use no-store responses for credential/raw requests. |

Source readers receive limited summaries. Writers manage sources and receive the required read permissions. Org Admins get both grants by default. Source and credential endpoints reject destination-only managers. Destination options derive from current memberships and effective source-management rights. Server-admin file provisioning may target any org. Return 403 for a missing permission and 404 for resources outside authorized org scope.

Timeline items contain event ID, annotation ID, occurrence/receipt times, kind, message, source name, detected format, labels, deployment ID, safe links, commit/review details and sanitized enrichment status. Text search matches message, source, labels and repository/revision case-insensitively. For a selected service, match its label or include an unlabeled event when the dashboard is covered by its destination links (or the source is unlinked). Outside a dashboard, use covered dashboards associated with the selected service when links exist. Missing environment labels match any selected environment. Linked coverage affects unlabeled changes only. Evaluate event coverage using the links captured at acceptance and current dashboard membership in the linked folder subtree of the destination organization. Apply later source-link edits to new deliveries and automatic dashboard enablement.

## UI behavior

- Source administration offers Recently deleted, enable/disable, restore, rotate, setup clipboard actions, test delivery and deploy-window controls. Reveal a newly issued secret once and clear it on navigation. Replay copies a command that reads the required credentials and body from local inputs and produces a fresh Generic signature when applicable.
- Dashboard Changes uses current scene time and service values, including multi-value selections and All. Drawer adds environment and text. Dashboard and Explore draw from the same timeline API. Explore graph overlay is opt-in and annotation search finds `change`. Alert rule detail queries the rule's service for a rolling six-hour interval when the service label is present.
- The ordinary silence comment is “Created by change source <name> for deployment <id>”. Render a typed, same-origin change link in the org-scoped Silence view.

## File provisioning and Terraform

File provisioning uses `conf/provisioning/change-events/` with `apiVersion: 1`, source records keyed by org and UID and explicit delete/restore directives. Each source has lifecycle state plus the management settings above. Use Grafana provisioning environment substitution for supplied secrets. An absent source entry leaves its stored state intact. Validate files before applying, reject conflicting operations, and make reconciliation safe to rerun.

The external Terraform provider should expose a resource keyed by org and UID with import/read, mutable settings, enabled state, soft delete on destroy and an explicit restore option for a retained UID. Suppress credential readback and use write-only sensitive inputs where supported. Refresh distinguishes active, retained and absent resources. Repeated apply preserves URL and credentials. Verify destroy/restore and drift using the same HTTP API. Provider implementation and release are required for FR-001.
