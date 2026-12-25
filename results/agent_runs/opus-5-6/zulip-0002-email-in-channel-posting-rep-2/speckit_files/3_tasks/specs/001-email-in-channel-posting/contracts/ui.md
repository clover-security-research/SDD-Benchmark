# Contract: Web App

Uses existing components (`settings_checkbox`, `action_button`, `dropdown_widget_with_label`, `dialog_widget`, `confirm_dialog`). All strings are translated.

## Channel settings, General tab

A new "Post by email" block, above the existing "Email address" row, shown only if `server_email_in_enabled` and the user can post in or administer the channel.

| User | Sees |
| ---- | ---- |
| Administrator who can post | Switch, address with copy button, "Replace address", outside-mail checkbox |
| Administrator who cannot post | The same without the address, and a note saying why; outside mail cannot be turned on |
| Can post, not administrator | Address with copy button if email-in is on; otherwise nothing |
| Neither | Nothing |

- State is loaded when the panel opens. Changes save at once, and the block shows the state returned by the server.
- Turning on the switch shows the address without another step.
- **Replace address** asks for confirmation, saying that the old address stops working immediately.
- **Outside mail** text: "Accept email from people without an account. Anyone who knows this address will be able to post here."
- When the status is `needs_reenabling`, a warning says that outside mail is paused because the person who enabled it can no longer post in the channel, with a "Turn on again" button.
- Fixed text: "This does not affect addresses created with **Generate email address** or replies to notification emails."
- The block updates when the user's posting or administration permission changes, using the hooks that call `update_channel_email_section`.

The existing row keeps its behavior.

## Organization settings

"Misaddressed email" beside "Moderation requests", shown only if `server_email_catch_all_available`. A dropdown of private channels plus "Disabled". Its description suggests creating a private channel named `email`. If the chosen channel has become public, a note says that routing has stopped.

## States to check

Loading, load failure, save failure, long addresses at narrow widths, light and dark themes, right-to-left layout, and keyboard use of each control.
