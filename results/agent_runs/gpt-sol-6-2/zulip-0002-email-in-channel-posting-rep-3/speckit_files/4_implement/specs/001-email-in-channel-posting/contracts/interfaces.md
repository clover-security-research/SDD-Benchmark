# Phase 1 interface contracts

## Mail ingress and reply

- Accept deployment-owned envelope metadata containing exactly one recipient, a stable delivery ID, raw MIME bytes, and a trusted full-mailbox verification verdict where available. Use the verified mailbox only when it matches the unique From mailbox and an active registered account in the resolved realm. Legacy gateway traffic retains its current handlers.
- Direct route syntax is `channel+<channel_id>+<token>@<gateway_host>`. Require a configured host and a valid enabled route. Reserve both native prefixes, including malformed variants, from recovery. A recognized but invalid legacy address also fails before recovery.
- Reply syntax is `reply+<reply_token>@<gateway_host>`. Issue it for the existing eligible channel notification recipient and anchor message when the destination route is enabled. Require the recipient's verified account at delivery, enforce expiry and revocation, and apply current access and topic rules.
- Unknown local parts on explicitly single-realm gateway hosts may route to the configured enabled recovery channel after normal checks. Include a visible localized misaddressed marker. Omit credentials and original recipient from the marker.
- System-generated replies and delivery reports are discarded without a post or feedback. For other failures produce feedback only with a verified safe return path for human-originated mail. Use a generic actionable reason and a correlation reference. Treat denied and unknown destinations uniformly where distinguishing them could disclose private details.

## Settings API and web UI

- Proposed `GET /api/v1/streams/{stream_id}/email_in` returns the current `enabled` value and `email_address` when provisioned. `PATCH` at the same path accepts an `enabled` boolean and returns the new state and address. First enablement provisions the route under a uniqueness guard.
- Both operations require ordinary channel access and channel administration permission. Require the deployment gate and realm admission. Use standard Zulip error envelopes and permission handling. Serve the credential via an on-demand private response marked no-store. Keep it out of general channel responses, settings events and telemetry. Show a copy control and enablement toggle in the existing channel settings area.
- Extend organization settings with nullable `email_in_recovery_stream_id`, validated on write against an enabled channel in the same realm that the administrator can access and administer. Clearing the value disables recovery. Offer eligible channels and an unset state in organization settings.
- Document new interfaces in OpenAPI and the API changelog with a feature level. Preserve legacy address management and existing outbound notification eligibility.
