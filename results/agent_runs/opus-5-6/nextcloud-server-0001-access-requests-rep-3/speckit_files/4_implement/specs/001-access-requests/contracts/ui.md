# Contract: user interface

Components use `@nextcloud/vue`. All text goes through `t()`. Text from requesters or remote servers is rendered by Vue interpolation only, never with `v-html` or `NcRichText`.

## Request form (signed in)

- Title "You don't have access to this item". The text says that it may not exist or may not be shared with you, and to check with whoever sent the link if you hear nothing.
- Level: View, Edit, Edit & share. Message with a counter up to 1,000.
- "Request access" → "Request sent. We'll let you know." Then the pending state with "Withdraw".
- After a decline: note and the time from which asking again is possible.
- Approved: "Open item".

## Request form (signed out)

- One step: requester type (only if both are enabled), name, email address or Federated Cloud ID, level, message.
- Edit & share is hidden for email requesters.
- Email: "Request sent. Check your inbox for a link to follow your request."
- Federated: status link with a copy button and the advice to keep it.

## Status page

State, level asked for, level granted, decline note, "Your request as deciders see it", reference. Buttons according to `actions`: Confirm, Open item, Replace earlier request, Withdraw. For approved email requests: "The link was sent to your email address."

## Decision page

- Readable at 320 px width. Summary, chosen action, one confirmation button with the full action in its label, such as "Approve (Edit) for Mia Hart".
- Preselected from the email link; the choice can be changed among `grantableLevels`. An unknown or unavailable preselection leaves nothing selected.
- Shows whose link it is: "Answering as Lukas Berg".
- Afterwards, or if the request is closed: result text and no action.
- Without JavaScript: a notice that it is needed. Nothing else happens.

## Sharing tab

- **Requests** section, for deciders only and with either sharing UI. Each entry: picture, name, identifier, verification note, message, level picker (default: highest grantable level up to the request), Approve, Decline with optional note.
- **Rules** below Requests, for folders and if rules are enabled. List with creator and remove button; form for group or domain. The domain form always shows "Anyone with a mailbox at this domain will be let in."
- **Own share entry**: "Request edit access" if a higher level exists; "Request pending" with Withdraw while pending. In group folders and external storage: "Ask the folder administrator".

## Login page

"Don't have an account here? Request access" below the login options, only if `accessRequestUrl` is provided. Also shown if the login form itself is hidden.

## Admin settings → Sharing → Access requests

The six settings of FR-051. Email and federated switches are disabled with an explanation if the instance setting they follow is off. Private servers: one per line, with the server's validation message.

## Accessibility

Keyboard operable, results announced in a live region, focus moved to the result after submitting, errors tied to their fields.
