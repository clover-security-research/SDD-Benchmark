# Contract: Web App UI

Shown only when `server_email_in_enabled` is true. With it false, none of
the controls below are rendered (US2 scenario 5).

## Channel settings, "General" tab

A new "Post by email" section in `web/templates/stream_settings/`, wired
from `web/src/stream_edit.ts`. State is loaded from
`GET /json/streams/{id}/email_in` when the panel opens.

| Viewer | What is shown |
| --- | --- |
| Can administer the channel | Toggle "Allow posting to this channel by email". When enabled: the address (if they can also post), a copy button, and "Generate new address" with a confirmation dialog stating the old address stops working. |
| Can post but not administer | When enabled: the address and copy button, read-only. When disabled: nothing. |
| Cannot post | Nothing. |
| Archived channel | Nothing. |

- The copy button uses the existing `ClipboardJS` pattern from
  `copy_email_address_modal`.
- The existing "Generate email address" action for legacy mirror addresses
  stays as is.
- All strings are translated (`{{t}}` / `$t`). The address is rendered as
  text, never as HTML.
- To verify per `.claude/rules/ui-testing.md`: light and dark themes, narrow
  widths (long addresses must wrap or scroll, not overflow), keyboard focus
  order, a long-string locale, and the three viewer roles above.

## Organization settings, "Organization settings" panel

A "Channel for misaddressed email" dropdown, built like the existing
`moderation_request_channel` picker in `web/src/settings_org.ts`, with a
"Disabled" option selected by default. Below it, this notice (FR-040):

> Email sent to a mistyped address may contain content intended for a
> private channel. Choose a channel that only administrators can read.

Visible to administrators only; read-only for others, as with neighboring
settings.

## Documentation surfaces

- `starlight_help/src/content/docs/message-a-channel-by-email.mdx`: finding
  the address, who may post, sending from your account address, sender
  verification, non-delivery notices.
- `starlight_help/src/content/docs/using-zulip-via-email.mdx`: replying to
  channel notifications, validity period.
- A catch-all section in the help center, linked from the setting.
- `docs/production/email-gateway.md`: `EMAIL_IN_ENABLED`, mail-server
  prerequisites for verification, `EMAIL_IN_TRUSTED_AUTHSERV_ID`, rate
  limits, residual risks.
