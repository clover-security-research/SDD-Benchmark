# Contract: Webhooks

New event `service_desk` ("Desk requests") for repository, organization, user and system webhooks. It is off unless selected. "All events" does not include it; the settings page says so.

A webhook with it receives, for requests:

| `X-Gitea-Event` | `action` | When |
|---|---|---|
| `service_desk` | `created` | new request |
| `service_desk` | `replied` | public message by an agent or participant |
| `service_desk` | `escalated` | request escalated |
| existing issue and comment events | as today | only if the webhook also subscribes to them |

`service_desk` payload: `action`, `request` (`number`, `title`, `body`, `state`, `html_url`, `labels`, `source`), `comment` (for `replied`: `id`, `body`, `created_at`, `by_agent`), `escalation` (for `escalated`: `repository`, `number`, `html_url`), `repository`, `sender`.

- Contact details, participants, internal notes, reply addresses and attachment links are never included. Message text is sent as written, so anything customers put in it themselves is part of it.
- Customers' messages have the desk bot as `sender` and author, also if an account wrote them.
- Internal notes and changes to them trigger no event.
- Chat formats (Slack, Discord and others) use a one-line text with number, title and link.
- An organization's webhook can be given the event only by its owners, a system webhook only by site administrators, as today.
