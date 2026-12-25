# Contract: Automation API, webhook and email

## Automation API (`/api/v1`, API key)

Views in `apps/api/plane/api/views/release.py`. Existing API-key sign-in and rate limit.

| Method and path | Body | Response |
|---|---|---|
| `POST /api/v1/workspaces/<slug>/releases/` | `{name, version, target_date?}` | `201` with `id`, `name`, `version`, `target_date`, `status`, `owner` |
| `POST /api/v1/workspaces/<slug>/releases/<id>/items/` | `{entries: ["WEB-12", …], confirm?: true}` | Same as [adding items in the app](./app-api.md#items-and-sections) |

- The key's user becomes the owner. Rules are identical to the app, including the single "not found or not available" result. Both use the same service functions.
- Submitting, approving, scheduling and publishing are not available here.

## Webhook: `release.published`

Sent to active webhooks with the new `release` option on, using the existing envelope, signature and retry behaviour.

```json
{
  "event": "release.published",
  "action": "published",
  "webhook_id": "…",
  "workspace_id": "…",
  "workspace_slug": "corvid",
  "data": {
    "event_id": "…",
    "has_targeted_content": true,
    "release": { "name": "Web 3.8.0", "version": "3.8.0", "slug": "web-3-8-0", "url": "https://…", "published_at": "…", "sections": [] }
  },
  "activity": null
}
```

- `release` is the public release object, plus `url`, without reactions. It is `null` when nothing in the release is untargeted, so not even the name is sent.
- `url` is `null` when the changelog is off. In that case the content is still sent, because the workspace admin configured the webhook.
- `event_id` is the same on every delivery attempt and to every webhook.
- `activity` is `null`, so no member's name or email is included.

## Emails

Templates in `apps/api/templates/emails/changelog/`. Sent with the instance's SMTP settings.

| Email | When | Contents |
|---|---|---|
| Confirm subscription | A new or unconfirmed address subscribes | Changelog title and a link valid for 48 hours |
| Release published | First publication, changelog on, untargeted content exists | Untargeted notes, link to the release, unsubscribe link |

- An already confirmed address that subscribes again receives nothing, and the page shows the same message.
- Release emails have `List-Unsubscribe: <https://…/subscriptions/unsubscribe/<token>/>` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click`.
- Each email goes to one recipient. Before each send, the task re-checks that the release is still published and the subscriber still confirmed.
- Without SMTP configured, the subscribe form is hidden.
