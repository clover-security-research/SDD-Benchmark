# Contract: Activity webhook

What a room sends to the address configured on the *Integrations* tab. One webhook per room.

## Request

```text
POST <webhook address>
Content-Type: application/json
User-Agent: Nextcloud-DataRooms
X-Nextcloud-DataRoom-Event: <event name>
X-Nextcloud-DataRoom-Delivery: <random id, the same for every attempt of one event>
X-Nextcloud-DataRoom-Signature: sha256=<hex>     (only when a secret is set)
```

The signature is the HMAC-SHA256 of the request body, exactly as sent, with the room's secret as key. Receivers compare it in constant time.

## Body

```json
{
  "event": "document.viewed",
  "time": "2026-12-25T14:31:07+00:00",
  "room": { "id": "<room token>", "name": "Project Falcon" },
  "bidderGroup": { "id": "<group id>", "name": "Northwind" },
  "visitor": { "email": "jana@northwind.example" },
  "document": { "indexNumber": "4.2.7", "name": "Audit report 2025.pdf", "page": 3 }
}
```

| Event | Sent when | `bidderGroup`, `visitor` | `document` |
|---|---|---|---|
| `visitor.signed_in` | A visitor's code is accepted and their group is known | yes | no |
| `nda.accepted` | A visitor accepts the NDA; adds `"ndaVersion"` | yes | no |
| `document.viewed` | A page image is delivered to a visitor | yes | yes, with `page` |
| `document.downloaded` | A download is delivered to a visitor | yes | yes, without `page` |
| `room.closed` | The room closes, manually or at the deadline | no | no |

Deal-team reading and *Preview as bidder group* send nothing. Fields that do not apply are left out.

## Delivery

- Events are queued and sent by a background job; the visitor's request never waits for the receiver.
- An attempt succeeds on any `2xx` status. Otherwise it is retried after 2, 8 and 20 minutes (3 retries within 30 minutes) and then given up.
- Timeout per attempt: 10 seconds. Redirects are not followed; a redirect answer counts as a failure.
- The last result (time, status or short reason) is kept for the *Integrations* tab.
- Delivery within one minute requires background jobs to run at least once a minute (job worker); see [quickstart.md](../quickstart.md).

## Allowed destinations

Checked when the address is saved, when a test is sent and before every attempt, against the destination actually contacted:

| Destination | Scheme | Result |
|---|---|---|
| Public host | `https` | allowed |
| Public host | `http` | refused |
| Host that resolves to the instance's own machine or an internal, private, link-local or reserved address, not approved | any | refused, nothing is sent |
| `host` or `host:port` approved in Administration → Data rooms | `https` or `http` | allowed |

Approval is an exact match of host and, where given, port. The request is sent to the address that was checked, so a name that later leads elsewhere is checked again and cannot slip through. A refused destination shows as "destination not allowed".

## Test event

`event` is `test`, with fixed sample values (`visitor.email` is `visitor@example.com`, group `Sample bidder`, document `1.1`) and the real room name. The room admin sees the HTTP status and at most 500 characters of the answer as plain text.

## Never sent

The secret, sign-in codes, NDA text, document content, deal-team identities.
