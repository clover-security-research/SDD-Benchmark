# Client contract for Message Review

These proposed operations use the existing authenticated Zulip REST API under
`/api/v1`, with form parameters, JSON-encoded structured parameters, integer
IDs, Unix timestamps in seconds, and the usual `result` and `msg` envelope.
Web and mobile use the same authorization and transitions. Email actions and
the outbound classifier have separate contracts.

## Send and reconcile

Use `POST /messages` with the ordinary channel send parameters. Clients
advertise support for the alternate response with `allow_message_review=true`.
The server validates access and posting before applying the channel's policy.
For an immediate delivery the existing success body and `id` remain valid.
For a hold the success body looks like this:

```json
{"result":"success","msg":"","held":true,"held_message_id":812}
```

The held ID belongs to a separate namespace. An unsupported client attempting
a send that requires review receives a client-upgrade error before creating a
hold. Existing clients can continue to send DMs and permitted ordinary channel
messages. A supported client can send through this endpoint without registering
an event queue. A sender at the pending limit receives
`MESSAGE_REVIEW_LIMIT_REACHED` only for a send that would be held.

Associate the sender's optimistic echo with the returned held ID, using the
originating queue's existing `local_id` correlation when the event arrives
first. Merge events and responses idempotently. Render the sender's pending
row at its submission position, separate from ordinary message-ID indexes.
On approval replace that row with the ordinary delivered message, reconciling
either arrival order by its delivered ID. Ordinary fetches, search, unread
state, Recent conversations and Inbox contain only delivered messages.

## Item and queue operations

Use `/message_review/items` as the collection. The paths below are relative to
this collection. The server derives sender, reviewer, organization and decision
channel from authenticated context. Every request rechecks current access.

| Method and path | Input and result |
| --- | --- |
| GET collection | Required `scope=mine\|queue`. Return pending items owned by the sender or currently reviewable by the caller, respectively. For queue reads include individually delegated items. Sort by original submission time and held ID ascending. Return an opaque continuation cursor for the last pair. Reapply authorization for each page. |
| GET `/{id}` | Return the permitted current projection with available actions. Sender detail includes current editable Markdown while pending. Terminal access follows retention and audit rules. |
| GET `/{id}/history` | Return append-only entries in sequence order with action, time, actor type and permitted details. Include edits, transfer parties and note for reviewers. Omit reviewer-only notes and internal classifier errors from sender projections. |
| PATCH `/{id}` | Sender supplies expected `version` and changed topic and/or Markdown, including upload references. Validate the proposed revision as a unit. Increment content version, keep submission time and current claim, return the new sender projection. |
| POST `/{id}/withdraw` | Pending sender only, including while claimed. Return withdrawn outcome. The initiating interactive client can offer **Restore to compose box** using its local content. Withdrawal alone creates no draft. |
| POST `/{id}/claim` | A current channel reviewer claims an available item. Return current owner and lease deadline. |
| POST `/{id}/activity` | Authenticated current claimer reports active interaction with the item to renew its 30-minute lease. Background polling, digest opens and list refreshes do not renew it. |
| POST `/{id}/release` | Claimer or organization administrator releases. End the item-level grant, publish availability and update sender status. |
| POST `/{id}/transfer` | Claimer supplies `user_id` and optional `note`. New owner must currently review a channel in this organization. Transfer only this item and start a new lease. |
| POST `/{id}/decide` | Supply `version` and `decision=approve\|reject\|approve_and_trust`, plus optional rejection `reason`. Atomically claim-and-decide if available, or require current ownership. Revalidate posting before publishing. Trust also requires an eligible editable-membership skip group or an unset group. Return outcome, decision time, and delivered ID when published and visible to the requester. |
| POST `/bulk_decide` | Supply `decision=approve\|reject` and 1–50 distinct `{held_message_id,version}` entries across channels, with optional rejection reason. Validate the envelope before acting. Independently transact each item in request order and return one success or error in that order. Never divulge inaccessible item state. |

A pending reviewer projection contains held ID, content version, state,
channel ID and display name, topic, sender ID and display name, original time,
rendered content, authorized file links and metadata, classifier status and
reason/error, claimer ID, lease expiry and permitted actions. Detail and file
reads apply the same item-level permissions for a delegated reviewer outside
the channel. Queue availability and the badge include only currently eligible
items. The sender sees **Waiting for review** or **In review**, then a private
decision or the delivered message. A rejected sender receives “Your message
to #channel was not approved” and any sender-facing reason.

Use an indistinguishable inaccessible/missing response for item enumeration.
For a permitted viewer, a stale revision, competing claim, elapsed lease or
closed item returns a conflict with a refreshed permitted state or terminal
outcome and time. Recheck current eligibility before exposing conflict
details. Invalid selections, unknown decisions and cross-organization group or
transfer inputs fail validation. Publication denied by current posting rules
leaves the item pending and gives an authorized reviewer the reason.

## Settings and synchronization

Extend channel creation/read/update (including `PATCH /streams/{stream_id}`)
with review policy (`off`, `guests`, `new_members`, `everyone`), reviewer
permission group, optional skip-review group and classifier selection
(`inherit`, `disabled`, or configured service). Reuse Zulip's group-setting
representations and group pickers. Default reviewers follow the channel's
administrators. Reject a combined update that would enable review with Nobody.
Apply changes atomically. Channel and organization admins see **Review** in
**Channel settings → Permissions**. Organization admins set the default
classifier via organization settings and use the existing waiting period.
Use `PATCH /settings` for personal reviewer push and email digest booleans.
Expose safe display identifiers for classifier services to authorized clients.

Extend `POST /register` with an optional `message_review` client capability
and event type. Supply the caller's own pending projections, authorized
per-channel queue counts and reviewer eligibility (even with zero pending),
plus personal preferences. Use item-scoped counts for delegated work outside
the reviewer's channels. Keep private channel metadata scoped to active grants.

Through `GET /events`, send a `message_review` event with operation
`add`, `update` or `remove`, the held ID, affected scope and change sequence.
For queue viewers, an add/update invalidates cached detail and prompts an
authorized fetch. Avoid queuing held content that could be replayed after
revocation. Deliver personalized count/eligibility updates, including zeros
on loss of access. On removal discard local held content and attachment links;
the sender may receive the ordinary published ID for reconciliation.
A fresh registration reconstructs sender rows and counts. Test registration
while an edit, delegation or closure occurs by comparing folded events with
a fresh snapshot. Clients re-register on a lost queue and ignore obsolete
updates. Keep the Review queue visible to eligible reviewers when it is empty.

Publish these shapes and examples in `zerver/openapi/zulip.yaml`, including
register and live events. Run `tools/create-api-changelog` for the matching
`api_docs/unmerged.d/` entry and reference its assigned placeholder in each
OpenAPI Changes note. Verify the supported mobile release against the same API,
including signed-out email, narrow screens, reconnection and delegated access.
