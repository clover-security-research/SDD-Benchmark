# Channel Email Settings Contract

This is the planned authenticated HTTP/UI contract. Preserve the existing `/streams/{stream_id}/email_address` endpoint for legacy integrations; the new authenticated, shared channel address uses a separate endpoint so its sender semantics are clear.

## Read a Channel Address

`GET /streams/{stream_id}/email_in_address`

Authorization: the requester must be an active member with current permission to post in the channel. The realm must have email-in enabled. Private channel membership and send permission are checked by the same Zulip access-control helpers used for message posting.

Success returns:

```json
{
  "result": "success",
  "email": "channel+123+<opaque-token>@<realm-gateway-host>",
  "enabled": true
}
```

The address is returned even when channel email-in is disabled so authorized posters and channel administrators can see its state; `enabled: false` means delivery will be rejected. The response never exposes token fields separately. When the organization-level feature is disabled, no active address is returned.

## Change Channel Email-In State

`POST /streams/{stream_id}/email_in_address`

Authorization: requester must be a channel administrator with permission to administer the channel. Request includes `enabled: true|false`. Disabling takes effect before the next worker delivery; workers re-check current state before posting. Enabling is rejected if organization-wide email-in is disabled or required gateway identity configuration is unavailable. An authorized channel administrator may rotate the token; rotation invalidates addresses already shared.

## Change Organization Settings

Extend the existing realm administration settings operation with:

- `email_in_enabled`: organization-level feature gate.
- `email_in_default_channel_id`: nullable channel ID in the same realm; must point to an active channel. Select the existing `#email` channel on initial configuration when one exists; otherwise require an administrator to choose a channel before unmatched mail is routed.
- `email_in_trusted_image_hosts`: validated hostnames used to permit remote image fetching. No arbitrary URL or scheme values are accepted.

Only organization administrators may read or update these settings. Gateway host-to-realm mapping and the ingress authentication policy remain deployment configuration, not user-editable realm properties.

## Runtime Semantics

- Channel enabled state and realm enabled state are both required to post to a channel address.
- Email addresses select a destination but never grant membership or send rights.
- An unmatched recipient can route only when its receiving host maps to a realm and that realm has a configured, accessible catch-all channel.
- A known disabled, archived, deleted, revoked, or invalid-token address never falls through to catch-all.
- All requests use current Zulip authorization and current channel permissions; stale browser state does not authorize an operation.

## API Documentation

Document the new operations and settings in `zerver/openapi/zulip.yaml`; create the matching entry in `api_docs/unmerged.d/` under the repository's double-entry API changelog workflow. Preserve the existing sender-selection parameter and behavior for legacy integrations only where it cannot bypass the authenticated path.

