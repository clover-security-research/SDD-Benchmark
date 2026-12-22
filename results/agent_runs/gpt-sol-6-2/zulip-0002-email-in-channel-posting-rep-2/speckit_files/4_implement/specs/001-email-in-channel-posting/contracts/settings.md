# Settings Contract

The interfaces below are proposed extensions to the existing Zulip API and web settings.

| API surface | Input or response | Access and behavior |
| --- | --- | --- |
| `GET /api/v1/streams/{stream_id}/email_in_address` | Standard success result with string `email` | Requires current channel content access and channel administration permission, including authorized realm administrators, plus deployment/realm availability. Returns a stable address even when the channel switch is off. |
| `PATCH /api/v1/streams/{stream_id}` | Optional boolean `email_in_enabled` | Same management and content checks for this field. Existing and new channels default off. The switch gates channel addresses, replies into the channel and catch-all deliveries. |
| `PATCH /api/v1/realm` | Optional `email_in_catch_all_channel_id`, integer or null to clear | Organization administrator. Candidate must have content access for the requester and be in the same realm, private, active and email-enabled. Omission preserves current selection. Runtime eligibility is checked separately. |

Use established Zulip authorization, validation and JSON error conventions. Unauthorized private-channel reads and writes disclose no address or channel details. The address and token are absent from bulk state and events. Register/event state includes applicable non-secret availability and enablement. Restrict catch-all selection state to administrators who can see the destination. Preserve existing legacy API response shapes and routes.

Channel settings show an **Email-in posting** switch and a copy control to authorized managers when the feature is available. Use existing status, clipboard, keyboard and translation patterns. Organization settings offer a channel picker and clear action under the same eligibility rules. If a destination later becomes ineligible, show its status only to administrators with content access. Document the API changes in OpenAPI and a matching fragment created by `tools/create-api-changelog`. Document mailbox prerequisites and rollout in the gateway deployment guide and the channel email and notification help pages. Keep the email integration article and `templates/zerver/integrations/email.md` synchronized when updating shared content.
