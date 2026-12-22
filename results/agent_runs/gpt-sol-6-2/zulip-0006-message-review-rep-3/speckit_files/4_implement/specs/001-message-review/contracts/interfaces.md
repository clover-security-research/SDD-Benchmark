# Proposed Message Review interfaces

Paths below are relative to /api/v1 unless stated otherwise. Follow Zulip's standard success/error envelope and publish the eventual schema in OpenAPI.

## Authenticated clients

| Endpoint | Contract |
| --- | --- |
| POST /messages | Client opts in with `supports_message_review=true`. Ordinary response is unchanged. Held success has `held_message_id`, `status: pending`, and `version`, with no ordinary message ID. Legacy sends that would be held return `MESSAGE_REVIEW_CLIENT_UPGRADE_REQUIRED` and persist nothing. Cap failures return `MESSAGE_REVIEW_PENDING_LIMIT`. |
| GET /message_review/items | View selector sender or queue, stable oldest-first cursor by original send time and held ID, bounded page size, authorized pending count. Sender view includes minimal recent outcomes. |
| GET /message_review/items/{id} | Current authorized projection, with reviewer-only history when authorized. Review content and attachments use private no-store responses. Inaccessible IDs use the same response as unknown IDs. |
| PATCH /message_review/items/{id} | Sender only, expected version and editable topic/content with existing upload references. Returns current sender projection. |
| POST /message_review/items/{id}/actions | Claim, release, transfer (target user and optional note), approve, reject (optional reason), approve_and_trust, or withdraw. Decisions carry expected version. Withdrawal returns restoration payload to the sender. On an authorized stale action, return a stable conflict code and require refresh. |
| POST /message_review/bulk | Approve or reject, up to 50 unique item IDs with expected versions and optional rejection reason. Return one ordered result per item including success, skipped or failed and a safe reason code. Inaccessible entries expose no item facts. |
| GET /message_review/items/{id}/attachments/{attachment_id} | Current item authorization plus attachment association required for preview and download. |
| Existing channel, realm and user settings APIs | Extend with review policy, group selectors, classifier mode/default and reviewer notification flags. Only authorized admins can test effective classifier settings through a dedicated action using sample content. Return status, elapsed milliseconds and a plain-text preview capped at 2,000 characters. |

Register support independently via client capabilities and advertise realm availability. Use `message_review` events with a content-free invalidation signal. Explicit recipients include previously authorized clients when a removal is needed. On registration and reconnect use an authorized snapshot/refetch, with normal event replay to cover races. A snapshot response never includes content the requester does not currently have permission to see. Normal delivery uses ordinary message events.

## Web and mobile behavior

Channel **Permissions** uses the standard group picker. The sender sees a separate pending row in the applicable feed with **Waiting for review** or **In review**, and edit and withdraw controls. Successful withdrawal offers **Restore to compose box** without overwriting compose or automatically saving a draft.

Reviewers see a sidebar count and the **Review queue** with channel, topic, sender, original send time, current content, attachments, claim state, classifier status or reason and permitted history. Controls follow server permissions, identify the trust target, and surface per-item bulk outcomes. Mobile consumes the same queue and action contracts. Both clients clear revoked rows, thumbnails and any in-memory item views.

## Email and push

Reviewer pushes contain counts and channel names only. Reviewer digests identify channel, topic and sender and provide separate **Open**, **Approve**, **Reject** and eligible **Approve & trust** actions. Waiting email offers **View** and **Withdraw**. Use a signed-out HTML landing GET and explicit CSRF-protected POST. Serve without caching or referrer propagation. Recheck item, action, recipient, claim and version at confirmation. Open/View can show the authorized current item. Mutations bound to a prior revision require a fresh authorization and explicit confirmation. Replays by eligible recipients show minimal final status. Item files on signed-out pages use the same short-lived scoped view and live authorization.

## Classifier

POST JSON to the effective approved destination with held reference and version, realm/channel IDs, channel name, topic, source text, sender ID, role and account age, and attachment names and sizes. Response is JSON with verdict approve, reject or review and optional bounded reason. Malformed responses and timeouts leave human review available. Schedule one retry after 30 seconds for connection or service-side failures if the same version remains eligible. Apply destination restrictions to tests and all attempts. Tests use synthetic content only.
