# Conversation and settings contract

The organizer's booking-details page and existing attendee/guest booking page render the same slot's Conversation through their own booking authorization paths. Seat views require the existing seat access credential. A booking number, reply token and claimed email grant no page access. Feed and panel operations resolve a canonical booking and viewer context server-side on every request.

| Operation | Input | Result |
| --- | --- | --- |
| Read Conversation | Existing booking locator and page access context, optional pagination cursor | Entries in stable chronological order with authorized body, safe attribution, attachment-omission count, timestamp and permitted action outcome. Unauthorized requests receive the same access response as the containing booking view. |
| Send from host panel | Existing organizer access context, plain-text body, client-generated request key | Create one entry and schedule permitted relay work using the email Conversation pipeline. Return that entry on a retry by the same actor. Validate nonblank text and the 10,000-character limit. |
| Set replies preference | Authenticated host or event-type settings editor and boolean | Persist preference through existing settings permission checks. The host setting takes precedence over the event-type value. Effective disablement closes prior tokens and stops reply headers and fan-out. |
| View inbound diagnostics | Existing operator/admin authorization | Configuration and source-specific setup instructions, plus newest 50 submissions in the 30-day window with received time, source, sender, destination, subject, sanitized diagnostics and processing status. No message body, raw credentials or secret values. |

A group with visible attendees can share participant messages to eligible slot members. For hidden seats, seat messages reach the host and the originating seat only. A host broadcast reaches all eligible seats independently, with each view and email projected for that seat. An outsider's message reaches the host only. Action outcomes and notices use the participant's permitted booking scope. Pending Confirm/Decline controls appear only for an authorized host. Use the existing booking links for actions and rescheduling, and localize UI and email copy through the existing translation catalog.
