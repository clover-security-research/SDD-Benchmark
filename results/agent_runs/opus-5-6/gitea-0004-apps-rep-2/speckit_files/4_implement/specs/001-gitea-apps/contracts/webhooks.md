# Contract: App webhooks

Decisions: [R12](../research.md#r12-webhooks). Delivery headers, timeouts, outgoing-request rules and history are those of repository webhooks.

## Request

`POST` to the app's webhook URL with `Content-Type: application/json`, the usual `X-Gitea-Event`, `X-Gitea-Event-Type` and `X-Gitea-Delivery` headers, and `X-Gitea-Signature`: HMAC-SHA256 of the body with the app's webhook secret, in hex.

The payload is that of the repository webhook plus:

```json
{ "installation": { "id": 77, "account": { "id": 9, "login": "halvard" } } }
```

Repositories the app can't see are left out: `parent` and the `repo` of a pull request's `head` are `null` if they are private and not covered. `projects` of an issue is always left out.

## Subscribed events

An event is delivered when all of these hold at the time it occurs **and** immediately before it is sent, including redelivery:

- the feature is enabled, the app and the installation are not suspended;
- the installation covers the repository (for `member`: is on the organization);
- the installation has approved the event;
- the installation has at least *read* for the category.

| Event | Actions, as in repository webhooks | Category |
|---|---|---|
| `push`, `create`, `delete` | – | contents |
| `pull_request` | opened, edited, closed, synchronized, labels, assignees, milestone, review requested, … | pull requests |
| `pull_request_review` | approved, rejected, comment | pull requests |
| `issues` | opened, edited, closed, labels, assignees, milestone, … | issues |
| `issue_comment` | created, edited, deleted | issues, or pull requests when on one |
| `release` | published, updated, deleted | releases |
| `status` | – | commit statuses |
| `repository` | created, deleted | metadata |
| `member` | added, removed | organization members |

`repository` with action `deleted` is delivered although the repository no longer exists when it is sent, but cannot be redelivered. For a *Selected* installation it is sent only if the repository was selected.

### `member` payload

```json
{
  "action": "added",
  "member": { "id": 21, "login": "lena" },
  "organization": { "id": 9, "login": "halvard" },
  "sender": { "id": 3, "login": "marcus" },
  "installation": { "id": 77, "account": { "id": 9, "login": "halvard" } }
}
```

It is new, applies only to organization membership and is offered only to apps. Email addresses are left empty.

## Lifecycle events

Sent whenever the app has an active webhook with a URL, regardless of subscriptions.

| `X-Gitea-Event` | `action` | When | Extra fields |
|---|---|---|---|
| `installation` | `created` | Installed | `repository_selection`, `repositories` (selected only), `permissions`, `events` |
| `installation` | `deleted` | Uninstalled, or app or account deleted | – |
| `installation` | `suspended` | Suspended by an owner; instance-wide suspension sends one per installation that was active | – |
| `installation_repositories` | `added` | Repositories became covered by a change of selection | `repository_selection`, `repositories_added` |
| `installation_repositories` | `removed` | Repositories left the selection, including by transfer or deletion | `repository_selection`, `repositories_removed` |

Repositories are given as `id`, `name` and `full_name`. All have `installation` and `sender`. Creating a repository under an *All* installation is announced by the `repository` event, not here.

`suspended` and `deleted` are the only deliveries made after access has ended. There is no event for unsuspending or approving a change.

## Deliveries page

App settings list recent deliveries as for repository webhooks, with the account they concern. **Redeliver** on one that is no longer eligible is refused with "This event can no longer be delivered to this app."; nothing is sent.
