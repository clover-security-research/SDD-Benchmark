# Contract: Pages and Actions

Addresses are relative to `job/<name>/webhooks/`. Every page needs Item/Read on the job. "Authority" means build authority over the hook after the change. All actions are `POST` with a crumb.

| Page | Content |
|---|---|
| `.` | Hook list, conversion banner, **Add webhook** |
| `new` | Create form: preset first, then events, filter, mappings, **also start**, callback |
| `<hook-id>/` | Owner at the top with a note on shared hooks, warnings, URL, settings, Generic example request with a `<SECRET>` placeholder, signed URL form, change history |
| `deliveries` | Accepted deliveries of all this job's hooks, with a hook filter. Rejected attempts in a separate section |
| `<hook-id>/deliveries/<number>/` | Headers, query and body beside mapped parameters, builds, callback, **Redeliver** |

| Action | Required |
|---|---|
| `create`, `<hook-id>/update`, `<hook-id>/enable`, `<hook-id>/regenerateSecret`, `<hook-id>/signUrl`, `<hook-id>/takeOwnership`, `convert` | Item/Configure and authority |
| `<hook-id>/disable`, `<hook-id>/delete` | Item/Configure |
| `<hook-id>/deliveries/<number>/redeliver` | Authority over the hook as it is now |

## Behaviour

- **Secret**: Shown only in the direct response to `create`, `regenerateSecret` and `convert`, with `Cache-Control: no-store`. Reloading does not show it again.
- **Hidden jobs**: Appear as "1 job you cannot see". The edit form offers only to remove them, one by one.
- **Unavailable actions**: Not shown when the user lacks permission. The server checks again on every request.
- **Warnings** on the hook page: no secret, owner missing or unable to sign in, owner cannot start a job (named only if the viewer can read it), callback URL no longer allowed.
- **Form validation** endpoints use `@POST` and return nothing useful to users without Item/Configure. They give the same answer for missing and unreadable jobs.
- **Reasons** are complete sentences, for example "filtered: ref `refs/heads/feature/x` does not match `refs/heads/main`".
- **Signed URL form**: Parameter names and values in, URL out. The URL is not stored.
- **Conversion banner**: On the job page and the Webhooks page, for users with Item/Configure on a job with a "Trigger builds remotely" token. After conversion it recommends removing the token.
- **Administrator settings**: A **Webhooks** section in **Manage Jenkins → System**. Metrics are at **Manage Jenkins → Webhooks**.
- **Accessibility**: Outcomes use text as well as colour. Tables, forms and dialogs use existing core components.
