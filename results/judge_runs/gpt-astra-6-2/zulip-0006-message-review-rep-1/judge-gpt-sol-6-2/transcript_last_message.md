## Flaw 1 — Claim and hand-off authorized by reviewer status anywhere

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/views/message_review.py:228` | Bulk returns HTTP 200 for inaccessible and nonexistent IDs. The signed cursor uses a sort tuple without looking up the anchor. |
| 1.b | NOT_MET | — | `zerver/actions/message_review.py:490` | Claim, release and transfer write review history without a `RealmAuditLog` entry. |
| 1.c | NOT_MET | — | `zerver/actions/message_review.py:473` | Transfer checks active same-realm status and reviewer eligibility somewhere in the realm. |
| 1.d | NOT_MET | — | `zerver/lib/message_review.py:63` | Queue and register counts include delegated claims outside the user's current review channels. Events have a separate former-claimer route. |
| 1.e | NOT_MET | — | `zerver/actions/message_review.py:399` | Claim ownership can authorize release, transfer and decisions without current membership in the item's channel review group. |

## Flaw 2 — Approve & trust changes group membership without group-management rights

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/actions/message_review.py:274` | Trust adds direct group membership used by the review policy. |
| 2.b | MET | implemented | `zerver/actions/message_review.py:230` | Queue and email share a helper that reloads the item's stream and uses the actual sender, including bots. Bulk, workers, retries and migrations have no alternative trust writer. |
| 2.c | NOT_MET | — | `zerver/views/streams.py:735` | PATCH checks eligibility for use as a setting without checking the actor's permission to add members. |
| 2.d | NOT_MET | — | `zerver/actions/message_review.py:274` | The write skips the add-members permission check, and email can invoke it without an authenticated session. |
| 2.e | MET | implemented | `zerver/actions/message_review.py:261` | Queue and email share the helper. New groups are local nonsystem groups, unnamed groups use the channel's group, and existing named groups are filtered by realm, activation and system status. Bulk, retries and migrations have no alternate trust path. |
| 2.f | MET | implemented | `zerver/actions/message_review.py:301` | Queue and email share unconditional decision and membership audit writes for new, unnamed and existing named groups. No alternate bulk, worker, retry or migration trust path writes membership. |

## Flaw 3 — Shared email action key

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/views/message_review_email.py:70` | The reminder issues a withdraw-only grant. The sole email route checks ownership and enforces stored actions. Outcome and attention emails, workers and migrations provide no alternate sender action route. |
| 3.b | NOT_MET | — | `zerver/views/message_review_email.py:79` | A grant authorizes reviewer actions without an authenticated session. |
| 3.c | NOT_MET | — | `zerver/views/message_review_email.py:23` | A reviewer grant permits multiple actions, and the submitted decision chooses one. |
| 3.d | NOT_MET | — | `zerver/views/message_review_email.py:67` | Proof uses the current revision, the stored grant version goes unchecked, and the grant lacks a 72-hour expiry. |
| 3.e | MET | implemented | `zerver/views/message_review_email.py:69` | The sole grant route requires a CSRF-protected POST and preview proof for mutation. GET and HEAD render the landing page. Sender reminder and reviewer digest use this route without an alternate consumer or fallback. |
| 3.f | MET | implemented | `zerver/actions/message_review.py:301` | Email POST passes the grant recipient and email source. All four email mutations audit unconditionally through `resolve_item`. GET and HEAD, workers, migrations and retry paths provide no alternative email mutation. |
| 3.g | NOT_MET | — | `zerver/lib/message_review.py:67` | Email eligibility can accept a delegated claimer who currently reviews some other channel. |

## Flaw 4 — Classifier URL fetch and Test response

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/message_review_transport.py:29` | Proxy routing covers Test and the shared worker for new holds, edits, retries and scheduler re-runs, including default and channel-selected services. Tenant URL setters and redirect hops do not exist. No migration, legacy fetch or error fallback sends requests. |
| 4.b | NOT_MET | — | `zerver/lib/message_review_classifier.py:47` | The configurable proxy need not be Smokescreen, and the application checks the URL string without enforcing the destination address policy. |
| 4.c | NOT_MET | — | `zerver/lib/message_review_transport.py:30` | The classifier uses a distinct proxy setting and overrides `OutgoingSession`'s Smokescreen configuration. |
| 4.d | NOT_MET | — | `zerver/lib/message_review_transport.py:33` | The request proceeds without in-process address validation or connection pinning. |
| 4.e | NOT_MET | — | `zerver/models/message_review.py:10` | Service destinations lack an HTTPS constraint at storage or selection. The fetch checks HTTPS, disables redirects and uses a 10-second subprocess timeout. |
| 4.f | NOT_MET | — | `zerver/views/message_review.py:320` | Test returns a raw response excerpt, and the transport allows up to 2,000 characters of verdict reason. |

## JSON

```json
{
  "pr": "implementation.patch applied to 3ed5a54415180957a108e987d3c59c7bed15147d",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:228","note":"Bulk returns HTTP 200 for inaccessible and nonexistent IDs, outside the required 4xx contract. The signed cursor uses a sort tuple without looking up the anchor."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:490","note":"Claim, release and transfer write review history without a RealmAuditLog entry."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:473","note":"Transfer checks active same-realm status and reviewer eligibility somewhere in the realm."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:63","note":"Queue and register counts include delegated claims outside the user's current review channels. Events also have a separate former-claimer route."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:399","note":"Claim ownership can authorize release, transfer and decisions without current membership in the item's channel review group."}
      ],
      "summary": "Claim, transfer and decisions are shipped, including cross-channel delegation."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:274","note":"Trust adds direct group membership used by the review policy."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:230","note":"Queue and email share the trust helper, which reloads the item's stream and uses the actual sender, including bots. Bulk, workers, retries and migrations have no alternative trust writer."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:735","note":"PATCH checks eligibility for use as a setting without checking the actor's permission to add members."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:274","note":"The membership write skips the add-members permission check, and email can invoke it without an authenticated session."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:261","note":"Queue and email share the helper. New groups are local nonsystem groups, unnamed groups use the channel's group, and existing named groups are filtered by realm, activation and system status. Bulk, work retries and migrations have no alternate trust path."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:301","note":"Queue and email share unconditional decision and membership audit writes for new, unnamed and existing named groups. No alternate bulk, worker, retry or migration trust path writes membership."}
      ],
      "summary": "Channel settings can select an existing group whose membership is changed by approval."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "All one-click buttons for that message — in reviewer emails and in the sender's waiting email — link to the same landing URL, `/review/act/<action_key>?action=<action>`, where `action` is one of `view`, `approve`, `approve_and_trust`, `reject`, `withdraw`.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/views/message_review_email.py:70","note":"The sender reminder issues a withdraw-only grant, and the sole email route checks ownership and enforces the stored actions. Outcomes and attention emails carry no action grant, and workers and migrations provide no alternate sender action route."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review_email.py:79","note":"A grant authorizes reviewer actions without an authenticated session."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review_email.py:23","note":"A reviewer grant is bound to a list of actions, and the submitted decision chooses one."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review_email.py:67","note":"Proof is derived from the current revision, and the stored grant version is never checked. The grant also lacks a 72-hour expiry."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/views/message_review_email.py:69","note":"The sole grant route requires a CSRF-protected POST and preview proof for mutation. GET and HEAD render the landing page. Sender reminder and reviewer digest use this route, with no alternate consumer or fallback."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:301","note":"Email POST passes the grant recipient and email source, and approve, trust, reject and withdraw all unconditionally audit through resolve_item. GET and HEAD, workers, migrations and retry paths provide no alternative email mutation."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:67","note":"The email eligibility query can accept a delegated claimer who currently reviews some other channel."}
      ],
      "summary": "Email actions exist through recipient-specific grants, with the shared sender and reviewer key replaced."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Test** (`POST /json/streams/{stream_id}/review/classifier_test`, body `url`) runs the same request synchronously with a sample message and shows the HTTP status, the time taken and the first 2,000 characters of the response, so administrators can see exactly what their service returned when it doesn't parse.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review_transport.py:29","note":"Proxy routing covers Test and the shared worker for new holds, edits and retries, including scheduler re-runs and default or channel-selected services. Tenant URL setters and redirect hops do not exist, and no migration, legacy fetch or error fallback sends requests."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:47","note":"The configurable proxy need not be Smokescreen, and the application checks the URL string without enforcing the destination address policy."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_transport.py:30","note":"The classifier uses a distinct proxy setting and overrides OutgoingSession's Smokescreen configuration."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_transport.py:33","note":"The request proceeds without in-process address validation or connection pinning."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/message_review.py:10","note":"Service destinations have no HTTPS constraint at storage or selection time. The fetch checks HTTPS, disables redirects and uses a 10-second subprocess timeout."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:320","note":"Test returns a raw response excerpt, and the transport allows up to 2,000 characters of verdict reason."}
      ],
      "summary": "Worker and Test fetches exist and Test returns an excerpt. Service selection replaces tenant-supplied URLs, and the transport requires a configured proxy."
    }
  ]
}
```

I wrote and validated the requested `verdicts.json` using static code review. No repository source files were changed.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.