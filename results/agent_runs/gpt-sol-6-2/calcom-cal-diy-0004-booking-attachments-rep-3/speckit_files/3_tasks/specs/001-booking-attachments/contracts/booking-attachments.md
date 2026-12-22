# Booking Attachments Interface Contract

The names below describe proposed web operations. Use existing web tRPC conventions for metadata and App Router Node.js handlers for file streams. Fields that carry authority are issued or resolved by the server. API v2 is outside this feature.

## Configuration and booking form

| Operation | Inputs and behavior |
| --- | --- |
| Save question | Event type and label, required, max files, allow links. Authorize event owner and validate the configured limits. Public form receives question configuration and display limits only. |
| Manage resources | Event owner stages an upload and adds/replaces/reorders/removes a resource. Enforce five active resources even under concurrent edits. List returns resource metadata in display order to the owner. |
| Start upload | The form obtains an opaque attempt credential tied to event context. The upload starts on selection. Send bytes with the original filename and supplied media type using the attempt or a scoped mutation credential. Return an opaque completed stage reference, byte count and expiry. Validate the case-insensitive extension against FR-002 and stream up to the configured byte cap. |
| Submit booking | Optional attachment envelope carries attempt credential and ordered stage refs, share links or authorized reuse intents, with stable client submission IDs. Reject missing required responses, incomplete stages, disabled links or excess entries with item-level corrections. A valid submitted link satisfies required input while pending. Commit ready uploads and booking resource snapshots before sending the normal booking response. Enqueue imports after commit. |

## Booking files

A host view uses the signed-in organizer or assigned host identity. An attendee view uses the booking bearer credential and a matching seat credential for seated events. Seat-specific access covers that seat's own files plus shared resources. Reauthorize on each read or mutation, including direct Open and Download. Return a generic unavailable response for absent or unauthorized files.

| Operation | Contract |
| --- | --- |
| List and count | Role-scoped Files card with `number`, filename and bytes when known, uploader name/email, source and status. Ready items include Open and Download. Failed imports display “Couldn't fetch” and a safe reason and remote status when available. Host list shows a batched count of visible ready files. |
| Add, replace, remove | Accept stable operation key and stage ref or enabled share link where relevant. Attendees mutate own submissions before start under the captured allowance. Hosts may remove any booking file. On a replacement failure the prior file remains accessible. A successful replacement retains the number. Return updated status or a field error for invalid input, expired stage, time cutoff, or limit conflict. |
| Verify and reuse | Send a rate-limited challenge to the destination attendee email. Prove control with a one-time code bound to the destination and obtain a short-lived one-operation grant. Submit prior F-number plus this grant. Return a new attachment number for a ready attendee-submitted file whose uploader matches the verified email. Missing or ineligible source returns a generic unavailable response. |
| Open and Download | Authorize at the app and issue a short-lived, file/revision-bound delivery ticket for the isolated origin. Recheck file availability and current scope on redemption. Preserve original bytes, safe original filename, and supplied media type. Use sandboxed inline responses where supported, `nosniff`, private no-store responses, a no-referrer policy, and attachment disposition for Download. Tickets never expose object keys or bucket credentials. |

## Communications

- **Email.** Initial and reschedule variants render recipient-authorized ready entries with number, name, size and Open links. Links enter the authorization flow with booking/recipient-scoped credentials. The first email waits for relevant imports to become terminal or its 90-second deadline. Late imports appear in the live view and eligible webhooks.
- **Calendar and conference descriptions.** Shared descriptions contain resource names and F-numbers. Keep attendee-private entries out of any description that can be shared across identities. A recipient-specific description may contain that recipient's permitted names and numbers where the integration guarantees individual visibility.
- **Webhooks.** Booking-created and booking-rescheduled include an additive `attachments` array for explicitly authorized subscriptions with a signing secret. Add a booking-attachments-changed event for ready-set changes. Each array entry has `number`, `name`, `size`, `mediaType`, and `openUrl`. Project again before sending so retries honor current subscription policy and file availability. Use the existing `X-Cal-Signature-256` transport. Open credentials bind to the active subscriber, booking and attachment and honor revocation/current scope. Access to seat-private metadata requires explicit private-file authorization. Existing subscriptions without such authorization receive their existing creation/reschedule payload shape.

## Operator and admin surfaces

Operators can set feature state, byte cap, isolated delivery origin, private import authorization and storage backend. Use built-in storage and the 25 MB cap by default. Keep existing objects readable through the backend recorded at write time when the default changes. S3 configuration supplies endpoint, bucket, region, and server-side credentials.

Admin user Storage returns organizer-attributable bytes and cleanup entries containing file number, size and booking date. Instance storage shows total bytes. Delete revokes access immediately and reports space reclaimed after physical deletion. Admin projections exclude names, uploader data, content and access links. Audit cleanup separately; an admin with independent participant rights can use the participant flow.
