# Contract: Application API

All endpoints follow the repository's RPC conventions: `POST /api/<name>`, JSON body validated by a zod schema, response `{ data, policies?, pagination? }`, standard error envelope. Unless stated, authentication is required. Collection parameters accept an id or a slug; the loaded model's `id` is used for every later query and write.

A request for any of these endpoints while the feature is unavailable for the workspace is answered exactly as "not found" / "not authorised" would be; no endpoint reveals whether the instance has the feature configured to a user who cannot use it.

## New policy abilities

| Ability | On | Granted when |
|---|---|---|
| `readEmailAddress` | Collection | Feature available for the team, collection is not personal, and the user can `read` the collection. |
| `manageEmailAddress` | Collection | Feature available, collection is not personal, and the user can `update` the collection (collection manager or workspace admin). |
| `readEmailLog` | Collection | Same as `manageEmailAddress`. |

These are included in the collection's serialised policies, so the client shows or hides the controls without a separate feature check (US2-7).

## `collectionEmailAddresses.info`

| | |
|---|---|
| Body | `{ collectionId: string }` |
| Authorisation | `readEmailAddress` |
| Response | `{ data: CollectionEmailAddress \| null }` |

Returns `null` when email is off for the collection. Users who cannot read the collection get the standard authorisation error, identical to a non-existent collection.

## `collectionEmailAddresses.create`

Turns email on.

| | |
|---|---|
| Body | `{ collectionId: string }` |
| Authorisation | `manageEmailAddress`; `AuthenticationType.APP` or API |
| Response | `{ data: CollectionEmailAddress }` |
| Errors | 400 if an active address already exists. |
| Effects | Creates the address with the caller as owner; audit event `collectionEmailAddresses.create`. |

## `collectionEmailAddresses.regenerate`

| | |
|---|---|
| Body | `{ collectionId: string }` |
| Authorisation | `manageEmailAddress` |
| Response | `{ data: CollectionEmailAddress }` (the new address) |
| Effects | In one transaction: retires the active address, creates a new one with a new token and the caller as owner; audit event `collectionEmailAddresses.regenerate`. Mail to the old address is dropped from commit time. |

## `collectionEmailAddresses.delete`

Turns email off.

| | |
|---|---|
| Body | `{ collectionId: string }` |
| Authorisation | `manageEmailAddress` |
| Response | `{ success: true }` |
| Effects | Retires the active address; audit event `collectionEmailAddresses.delete`. |

### `CollectionEmailAddress` (presented)

```json
{
  "id": "uuid",
  "collectionId": "uuid",
  "address": "handbook-k7q2m9x4tr@in.example.com",
  "ownerId": "uuid",
  "needsReactivation": false,
  "lastReceivedAt": "2026-12-21T10:00:00.000Z",
  "createdAt": "2026-12-01T09:00:00.000Z"
}
```

`ownerId` and `needsReactivation` are present only for callers with `manageEmailAddress`.

## `inboundEmails.list`

The delivery log (**Recent messages**).

| | |
|---|---|
| Body | `{ collectionId: string }` plus standard pagination |
| Authorisation | `readEmailLog` |
| Response | `{ data: InboundEmail[], pagination }`, newest first, last 30 days, `kind = collection` only |

### `InboundEmail` (presented)

```json
{
  "id": "uuid",
  "receivedAt": "2026-12-21T10:00:00.000Z",
  "fromAddress": "dana@example.com",
  "subject": "Fwd: Price change for nitrile gloves",
  "status": "filed",
  "reason": null,
  "authResults": { "spf": "pass", "dkim": "pass", "dmarc": "pass" },
  "documentId": "uuid",
  "documentUrl": "/doc/…"
}
```

- `documentId` / `documentUrl` are present only for `filed` and `appended`. No title or content of the page is included; following the link applies normal access rules (FR-046, US6-5).
- Bodies, recipients' tags, tokens and provider identifiers are never presented.

## `inboundEmails.confirm`

Confirms a held message. Called only by the confirmation page's button.

| | |
|---|---|
| Body | `{ id: string, token: string }` |
| Authentication | Optional. If a session is present it must belong to the confirmation's user. |
| Rate limit | Strict per-IP limiter. |
| Response | `{ success: true }` |
| Errors | One generic 400 ("This link is no longer valid") for unknown id, wrong token, used, expired, or user no longer active. |
| Effects | Marks the confirmation used and schedules processing of the held message. The response does not say what will happen to the message; the outcome arrives by the normal confirmation email. |

There is no GET variant. The page at `/email/confirm` renders without calling the API and without any side effect.

## Changes to existing endpoints

| Endpoint | Change |
|---|---|
| `attachments.redirect` | For attachments with `documentScoped = true`: additionally requires an authenticated user who can `read` the attachment's document. Unauthenticated, other-workspace and no-access callers all receive the same authorisation error. |
| `files.get` (storage plugin, unsigned path) | Same additional check. |
| `teams.update` | Accepts `preferences.inboundEmail: boolean`. Admin only, as for other preferences. |
| `documents.info` and other document responses | `sourceMetadata.emails` is included (see data model). |
| `collections.*` responses | Policies include the three new abilities. |

## Web UI contract

| Surface | Visible to | Behaviour |
|---|---|---|
| Collection menu → **Email to collection…** | `manageEmailAddress` | Dialog: on/off switch, the sentence "Anyone who can see this collection can send email here, including people who cannot otherwise add pages.", address with copy button, **Regenerate address**, reactivation notice when `needsReactivation`, and **Recent messages**. |
| Collection menu → **Copy email address** | `readEmailAddress`, when an address exists | Copies the address. |
| Collection Overview footer | `readEmailAddress`, when an address exists | "Send email to this collection" with the address and a copy button. |
| Document meta | Readers | "Sent by <name> via email" when `sourceMetadata.emails` has a `create` entry. |
| Document menu → **View original message** | Readers, when `sourceMetadata.emails` is not empty | Opens the original through `attachments.redirect`. A submenu lists originals by date when there are several. |
| **Settings → Features → Email to Outline** | Admins, when the feature is on for the instance and rolled out to the workspace | One switch bound to `preferences.inboundEmail`. |
| `/email/confirm?id=…#<token>` | Anyone with the link | One button, "File this message". The token travels in the URL fragment so it is not sent to the server or logged until the button is pressed. |
