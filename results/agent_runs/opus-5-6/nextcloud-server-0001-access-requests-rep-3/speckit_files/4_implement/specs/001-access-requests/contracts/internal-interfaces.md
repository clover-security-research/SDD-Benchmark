# Contract: internal PHP interfaces, events and messages

## Files app event

```php
namespace OCA\Files\Event;

class InternalLinkOpenedEvent extends Event {
	public function __construct(int $fileId, bool $accessible);
	public function getFileId(): int;
	public function isAccessible(): bool;
	/** Ignored when the item is accessible */
	public function setResponse(Response $response): void;
	public function getResponse(): ?Response;
}
```

Dispatched once per `/f/{fileid}` request by a signed-in user, after the check of the user's own files and trash.

## Outbound policy

```php
namespace NCU\Http\Client;

final class OutboundPolicy {
	/**
	 * @param list<string> $allowedInternal host names, IP addresses and CIDR ranges
	 * @param bool $allowProxy whether a configured proxy may be used for hosts not in the list
	 */
	public function __construct(array $allowedInternal, bool $allowProxy = false);
}

interface IOutboundPolicyScope {
	/**
	 * Apply the policy to every request made through IClientService while the callback runs.
	 *
	 * @template T
	 * @param callable(): T $callback
	 * @return T
	 * @throws \LogicException if a scope is already active
	 */
	public function run(OutboundPolicy $policy, callable $callback): mixed;
}
```

Guarantees are listed in [research.md, R13](../research.md#r13-outbound-requests-to-other-servers-fr-042-to-fr-045-sc-009). Violations throw `OCP\Http\Client\LocalServerException`. Behaviour outside a scope is unchanged.

## Services in `OCA\Files_Sharing\AccessRequest`

| Service | Responsibility |
|---|---|
| `AccessRequestConfig` | Effective settings. The only place that reads them |
| `AccessRequestService` | Submit, confirm, withdraw, expire; one pending request per person and item |
| `DecisionService` | Claim, authorise, grant or decline, finalise. Used by all four channels |
| `DeciderService` | `getAuthority()`, `findDeciders()` |
| `ShareGrantService` | Restriction checks, raise or create the share |
| `RuleService` | Manage and evaluate rules |
| `TokenService` | Create, hash and look up status and decision tokens |
| `ItemResolver` | File ID to owner and node, or out of scope |
| `RemoteProfileService` | Bounded lookup of name and picture |
| `RequestMailer`, `RequestNotifier` | Emails and notifications |

Order in `DecisionService`, which must not change:

1. Setting for this requester type is on.
2. Load the request and resolve the item.
3. `getAuthority()` for the decider: qualifies, and may grant the level.
4. Claim.
5. Repeat steps 2 and 3, because permissions may have changed.
6. Grant or decline.
7. Finalise, record standing, dispatch the event.

## Domain event

`AccessRequestEvent` carries the request, an action, the acting user (or null), the channel and the resulting share ID.

| Action | Activity | Audit operation (`files_sharing.`…) |
|---|---|---|
| created | owner and deciders | `access_request.created` |
| approved | owner and deciders | `access_request.approved` |
| approved by rule | owner and deciders | `access_request.auto_approved` |
| declined | owner and deciders | `access_request.declined` |
| withdrawn | owner and deciders | `access_request.withdrawn` |
| expired | owner and deciders | `access_request.expired` |
| rule added, removed | owner and deciders of the folder | `access_rule.added`, `access_rule.removed` |

Audit parameters: reference, requester type and identifier, item ID, level, granted level, acting user, channel, rule ID, share ID. Tokens, messages and notes are never included. Requests for items that cannot be resolved are audited, but create no activity.

## Notifications

App `files_sharing`, object type `access_request`, object ID = request ID.

| Subject | To | Buttons |
|---|---|---|
| `access_request_new` | Deciders; priority flag for the last modifier when the owner is away | Approve (highest grantable level up to the request), Approve as View only if different, Decline |
| `access_request_approved` | Local requester; names the granted level | Link to the item |
| `access_request_declined` | Local requester; includes the note | – |
| `access_request_expired` | Local requester; no item details | – |
| `access_request_approved_by_other` | Owner, when someone else or a rule approved | Link to the item |

When a request closes, `access_request_new` is marked as processed for all users.

## Emails

| Template ID | To | Contains |
|---|---|---|
| `files_sharing.accessRequest.decider` | Each decider, separately | Requester, picture, identifier, verification notes, message, level, item name, decision links, reference |
| `files_sharing.accessRequest.confirmation` | Requester with an address | Instance name, "See your request", reference. No submitted text |
| `files_sharing.accessRequest.declined` | Email requester | Note, reference. No item name |
| `files_sharing.accessRequest.expired` | Email requester | Reference |
| `files_sharing.accessRequest.approved` | Email requester | Granted level, reference. Share link only if share mails are disabled |

The existing share-by-mail message delivers the access link. All emails set `Auto-Submitted`.
