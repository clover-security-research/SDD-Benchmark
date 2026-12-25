# Contract: Activity webhook (outgoing)

What a receiver (for example a deal CRM) gets from a room that has a webhook address configured.

## Request

```text
POST <webhook address>
Content-Type: application/json
User-Agent: Nextcloud-DataRooms
X-Nextcloud-DataRoom-Event: <type>
X-Nextcloud-DataRoom-Delivery: <event id (UUID)>
X-Nextcloud-DataRoom-Signature: t=<unix time>,v1=<hex>      (only when a shared secret is set)
```

- Redirects are not followed. A 3xx answer counts as a failure.
- Time-out: 10 seconds. Any 2xx status is success; the response body is ignored for real events.
- TLS certificates are verified against the instance's certificate bundle.

## Signature

`v1` is the lower-case hexadecimal HMAC-SHA256, keyed with the shared secret, of the string
`<t>.<raw request body>`. Receivers should compare in constant time and reject requests whose `t`
is more than 5 minutes away from their clock.

## Body

```json
{
  "id": "6d0e1c0a-3d6e-4d5e-9a57-0b7c6f2f5a11",
  "type": "document.viewed",
  "time": "2027-02-04T09:31:12+00:00",
  "test": false,
  "room": { "id": 12, "name": "Project Falcon" },
  "bidderGroup": { "id": 3, "name": "Northwind" },
  "visitor": { "email": "ana@northwind.example" },
  "document": { "indexNumber": "4.2.7", "name": "Audit report 2025.pdf", "path": "4 Legal/2 Audits/Audit report 2025.pdf" }
}
```

| Field | Present for |
|---|---|
| `id`, `type`, `time`, `test`, `room` | every event |
| `bidderGroup`, `visitor` | every event except `room.closed` |
| `document` | `document.viewed`, `document.downloaded` |
| `ndaVersion` | `nda.accepted` |
| `reason` (`manual`, `deadline`, `folder_removed`, `ended_by_folder_owner`) | `room.closed` |

## Event types

| Type | Sent when |
|---|---|
| `visitor.signed_in` | a visitor completes sign-in with a code |
| `nda.accepted` | a visitor accepts the current NDA version |
| `document.viewed` | a visitor opens a document in the viewer (once per opening, not per page) |
| `document.downloaded` | a visitor downloads a document |
| `room.closed` | the room closes |
| `test` | a room admin uses *Send test event*; `test` is `true`, sample values elsewhere |

Preview as bidder group and deal-team reading send nothing.

## Delivery

- Events are queued and sent by a background job; the visitor's request never waits (FR-052).
- A failed delivery is retried 3 times: about 2, 10 and 30 minutes after the first attempt. After
  that it is marked failed and shown to room admins on the *Integrations* tab.
- Deliveries may arrive out of order and, rarely, twice; `id` is stable across retries.

## Destination rules (FR-053, FR-054)

Checked when the address is saved, when a test event is sent, and before every delivery attempt:

| Destination | `https` | `http` |
|---|---|---|
| Public host | allowed | refused |
| Private, internal, loopback, link-local or otherwise local host, approved by the instance admin for data rooms | allowed | allowed |
| The same, not approved | refused | refused |

Addresses containing a user name or password are refused. A delivery refused by these rules is not
retried and is recorded as failed with the reason "destination not allowed".
