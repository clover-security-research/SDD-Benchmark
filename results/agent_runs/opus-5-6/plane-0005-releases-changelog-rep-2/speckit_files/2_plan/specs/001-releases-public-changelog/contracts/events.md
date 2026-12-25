# Contract: Webhook, email and notifications

## Webhook `release.published`

Sent once per webhook with `release = true` that was active at publishing. Not sent for renames, corrections or archiving, or for releases without public content. It uses the existing envelope and `X-Plane-Signature`. `X-Plane-Event` is `release.published`. `X-Plane-Delivery` is the same on every retry.

```json
{ "event": "release.published", "action": "published",
  "webhook_id": "…", "workspace_id": "…", "workspace_slug": "acme",
  "data": {
    "name": "Web", "version": "3.8.0",
    "url": "https://sites.example.com/spaces/acme/changelog/web-3-8-0-k7m2q9xd",
    "published_at": "2027-03-22T08:00:00Z",
    "sections": [{ "name": "New", "intro_html": "…", "notes": [{ "html": "…" }] }] },
  "activity": null }
```

`activity` is always null, because it would name a person. Retries stop if the release has been archived. In the webhook form, "Release published" is a separate choice. Existing webhooks stay opted out, including those set to all events.

## Subscriber email

| Message | When | Notes |
|---|---|---|
| Confirm subscription | New or unsubscribed address | Link valid 48 h, token in the fragment |
| Release published | Once per confirmed subscriber per release | Public content only, one recipient per message |

- Release emails carry `List-Unsubscribe: <https://…/api/public/changelog/unsubscribe/{token}/>` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click`, and a visible link to the Space page.
- Subject: `{changelog title}: {name} {version}`, with line breaks removed.
- Images use the public image address, so they stop loading after archiving.
- Templates: `apps/api/templates/emails/changelog/`. Autoescape stays on. Only fields that hold HTML (public) are marked safe.
- The connection comes from `get_email_configuration()`. Without a mail host, `email_updates_enabled` is false.

## Notifications to Plane users

`Notification` with `entity_name = "release"` and `entity_identifier` set to the release id. `data` holds release id, name, version, event and actor. It contains no work-item details.

| Event | Receiver | Email too |
|---|---|---|
| Review requested | Eligible approvers | Yes |
| Approved | Owner, editors | No |
| Sent back, with comment | Owner, editors | Yes |
| Approval withdrawn | Owner, editors | Yes |
| Edited after approval (grouped, 5 minutes) | Approvers | No |
| Published without review | Approvers | Yes |
| Published release corrected | Approvers | No |
| Change request submitted | Eligible approvers | Yes |
| Scheduled release held, with reason | Owner | Yes |
| Item left the release (deleted or archived project) | Owner | No |

Receivers are filtered by their current workspace role when the notification is created.
