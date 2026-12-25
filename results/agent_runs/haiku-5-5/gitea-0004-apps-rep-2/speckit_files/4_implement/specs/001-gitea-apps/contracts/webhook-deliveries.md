# Contract: App webhook deliveries

**Feature**: [spec.md](../spec.md) | **Research**: [R9](../research.md)

## Which events are delivered

For each event that occurs on a repository, the app receives one delivery per covered
installation when all of the following hold:

- the event is in the app's subscribed events (FR-023);
- the installation belongs to the repository's owner (the account);
- the installation selects all repositories, or the repository is in its selection;
- the installation and the app are not suspended (FR-015, FR-017);
- the app has a webhook URL.

**Lifecycle events are delivered whether or not subscribed** (FR-026): `installation`
(created, deleted, suspended, unsuspended) and `installation_repositories` (added,
removed, changed).

Lifecycle events are also delivered for a suspended installation, because the suspension notice is how
the app learns that deliveries have stopped. They are not delivered while the app itself is suspended or
has no webhook URL. A change between "all repositories" and "selected repositories" is sent as
`installation_repositories` with action `changed` and no repository lists, because the coverage change
is not a list of repositories.

## Request

- Method and content type follow the repository-webhook defaults (`POST`, JSON).
- Headers follow the existing webhook headers: the event name, a delivery UUID and the
  signature header computed with the app's webhook secret (FR-025).
- The receiver verifies the signature with the webhook secret the owner set. A signature
  mismatch is the receiver's refusal, not a Gitea error.

## Payload

The payload has the same shape as the repository webhook for the same event, plus one
top-level object:

```json
{
  "installation": {
    "id": 123,
    "account": { "id": 45, "login": "acme" }
  }
}
```

The `installation.id` is the installation's ID. `account` identifies the owner the
installation covers. A receiver uses this to find the installation's tokens without
calling the API (FR-024).

Lifecycle payloads use the same `installation` object and describe the change:
`action` (`created`, `deleted`, `suspend`, `unsuspend`, `added`, `removed`) and, for
repository changes, the repositories added or removed.

## Delivery history and redelivery

- The owner sees the recent deliveries with their outcome in app settings (FR-025). The
  history uses the existing webhook history view and retention rules (A-8).
- Redelivering a past delivery sends the same stored payload again and adds a new entry
  to the history (User Story 5, scenario 4). Redelivery does not re-check permissions:
  the stored payload is replayed as it was first sent.
- A delivery for an installation that has since been suspended or uninstalled is not
  sent. Its history entry shows the refusal reason.

## Ordering and retries

- Each delivery is for one installation and is sent once per covered installation
  (SC-005). Retries follow the existing webhook queue behavior.
- No ordering guarantee across events, same as repository webhooks.
