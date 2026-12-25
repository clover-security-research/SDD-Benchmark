# Contract: Realtime events

| Event | Audience | Payload |
|---|---|---|
| `acknowledgements.progress` | everyone with read access to the document (document/team room) | `{ requestId, documentId, round, confirmed, total }` only |
| `acknowledgements.response` | managers only (owners/admins), joined via a policy-checked channel | one report row incl. status, method, recordedBy, typedName, ip, userAgent |
| `acknowledgements.mine` | the confirming user's own room | their own response |
| `acknowledgementRequests.update` | document readers | request in non-manager visibility shape; managers also get the full shape on the managers channel |

Guarantees: no per-person field ever appears in a payload sent to a non-manager (SC-005); progress delivered within 5 s (SC-004). Tested by asserting recipients and payload keys per event in `WebsocketsProcessor` tests.
