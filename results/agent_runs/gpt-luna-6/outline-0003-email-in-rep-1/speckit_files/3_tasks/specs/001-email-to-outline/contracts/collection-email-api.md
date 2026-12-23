# Collection Email API Contract

The implementation uses Outline's authenticated RPC route conventions, request schemas, presenters, and policy checks.

## Address management

### collections.emailAddress.create

Input: collectionId.

Requires collection email management permission and effective workspace/deployment availability. Creates one active address. Returns the new formatted email address and its status. Repeating create while an active address exists returns the existing active address.

### collections.emailAddress.rotate

Input: collectionId.

Requires collection email management permission. In one transaction, marks the old address replaced and issues a new address. Messages sent to the old address are rejected and recorded as disabled_address/replaced where the retained address mapping permits.

### collections.emailAddress.disable

Input: collectionId.

Requires collection email management permission. Marks the active address disabled. Does not delete delivery history or change the collection's sharing/access settings.

## Address visibility

An authorized collection detail response may include emailAddress with address and status for an active address. The field is omitted from public/share presenters and from responses to users who cannot read the collection. Collection address mutation is not available through a general collection update payload.

## Delivery history

### collections.emailDeliveries.list

Input: collectionId, optional limit, optional offset.

Requires collection email management permission. Returns newest-first collection-address records with id, receivedAt, senderEmail, subject, status, safe outcomeDetail, SPF/DKIM/DMARC verdicts, and optional documentId/page link. The server enforces a hard receivedAt >= now minus 30 days cutoff regardless of pagination input. Comment-reply deliveries are not collection history. The response never returns raw MIME, attachment bytes, provider secrets, or webhook signatures.

## Workspace control

teams.update accepts emailIntakeEnabled only for workspace administrators. Setting false suppresses collection intake and omits email Reply-To addresses from comment notifications. The effective feature gate also requires server configuration; a Team setting cannot enable an unconfigured deployment.

## Comment reply

Comment notification messages include a Reply-To address of the configured inbound domain with an opaque thread token. Standard Message-ID, References, and In-Reply-To values remain intact. The inbound handler accepts replies only from an active workspace account authorized to comment on the referenced document.
