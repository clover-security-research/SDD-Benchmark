# Management Contract

Paths below are relative to the job's Jenkins URL, including folder segments when applicable.

| Surface | Authorization and behavior |
| --- | --- |
| `webhooks/` and `webhooks/api/json` | Item/Read on the source. Show hook summaries, owner, state and filters. Exclude credentials. |
| `webhooks/<hook-id>/deliveries/api/json?depth=1` | Item/Read on the source. Return time, source IP, event, delivery ID, attempt ID, original link, disposition, reason, callback outcome and permitted target details. Apply the same sanitized projections as the expanded UI. |
| Job Webhooks management | Item/Configure. Create, change settings, delete, enable/disable, take ownership, rotate and convert. Use standard Jenkins CSRF-protected POSTs. Display a generated secret only in the authorized operation result. Accept a supplied token for GitLab. |
| `POST webhooks/<hook-id>/deliveries/<attempt-id>/redeliver` | Use standard Jenkins API authentication and CSRF handling. Require Item/Read on the source and Item/Read and Item/Build on every current configured target. Require a retained authenticated original. Return 202 with a new linked delivery ID after durable admission. |
| Job configuration XML | Preserve encrypted Secret and owner on authorized export/import round trips. Validate staged updates, preserve stable IDs for the same job and reject unauthorized ownership, credential changes and ID collisions. |
| Manage Jenkins → System → Webhooks | Overall/Administer to change worker concurrency, retention, callback timeout and callback approvals. Controller metrics are available via an administrator-only JSON view. |

CLI commands use the same ACLs and validation as UI and API:

```text
list-webhooks <job>
create-webhook <job> --preset <github|gitlab|bitbucket-cloud|generic> --name <name>
delete-webhook <job> <hook-id>
redeliver-webhook <job> <delivery-id>
```

Create prints the ID and generated secret once. Redeliver prints the new ID. When a delivery ID names multiple retained authenticated originals across different hooks, CLI reports ambiguity and the caller can select the original via its job UI or API path. CLI configuration updates use Jenkins job XML updates. Job DSL and Configuration-as-Code use the supported descriptor or serialized job configuration path and share validation. Conversion creates a Generic hook using the legacy token with the converter as owner, while keeping the legacy action operational.

Redact credentials and configured sensitive selectors from headers, query, body and parameter projections. Use a safe header allowlist and recursively redact matching fields. Rejected requests expose summary fields only. Suppress callback response excerpts unless explicitly permitted. Suppress target details when the viewer lacks Item/Read on the target. Audit creation, changes, regeneration and ownership transfer using actor, time and changed field names. The global disable property removes webhook entry points and navigation.
