# Meeting Polls Web Contracts

Proposed App Router surfaces are `/bookings/polls` for organizer list and editor, `/poll/[id]` for sharing and `/poll/[id]/embed` for embeds. A personal link exchanges its secret for a poll-scoped browser grant and redirects to a clean URL. Use no-store responses for access-dependent data and strip secret-bearing URLs from request telemetry and referrers.

| Procedure family | Caller and input | Result |
|---|---|---|
| Create/list/edit/duplicate/close/delete | Signed-in owner creates, lists and deletes. Owner or current delegate edits, duplicates and closes. Validate poll settings, slot edits and optional source event type ownership. Use revision on editor updates. | Organizer DTO, or typed authorization, validation, quota or stale revision error. A delegate duplicate belongs to the original owner and is subject to that owner's quota. |
| Invite/manage/export | Organizer provides newline addresses or name/email CSV and optional message, row corrections, role changes or removal. | Reused/new invitations with per-entry status, managed rows and activity, or CSV download with headers for name, email, role, each time and comments. Escape spreadsheet formulas. |
| Read / preview | Public poll ID plus optional verified viewer. Organizer preview takes a participant context or anonymous mode. | Times, effective state and scoped projection. Organizer reads include conflict titles, time ranges and calendar names. |
| Recover / redeem | Poll ID and email for recovery, or personal token for redemption. | Generic recovery acknowledgement, or poll-scoped session after proof. Invalid, expired or wrong-poll tokens fail without private row data. |
| Vote | Poll ID, display name, email for first entry, selected answers and comment. Membership is resolved by the server. | Own saved row, verification required, invitation required or voting closed. A new open-access guest receives a personal return link. |
| Preview / confirm booking | Organizer chooses proposed time or custom start/end. Confirm includes reviewed attendees and poll revision. | Default attendee list for proposed time, empty list for custom time. Confirm returns accepted booking ID and finalized state. Retries return the same result, and stale review is surfaced before booking. |
| Claim / unclaim | Verified eligible participant chooses a time or cancels an owned booking. | Accepted booking or existing active result, full, per-person limit, closed, or standard cancellation error. Successful unclaim works after closure when normal booking policy allows. |
| Calendar check | Poll ID and transient subscription URL or signed-in participant's own connected calendars. | Slot-level Yes/No suggestions, or localized calendar-read error plus safe diagnostic. Existing votes are retained until explicit submission. |

## Participant projection and discovery

- Everyone sees everything exposes display names, answers and permitted comments. Hidden exposes only the viewer's own row and per-time totals. Anonymous exposes other rows as stable numbered labels and suppresses their identifying fields and comments.
- All projections withhold other participants' emails and links and owner availability/conflicts. Sheets expose places remaining and the viewer's claim state. Embed uses the same projection, permissions and time-zone controls as direct access.
- Public card discovery requires an explicitly published, currently accepting, open-access group poll with a still-public source event type. Resolve the most recent eligible publication on the server. Plain links remain usable if their source event type is removed.
- Use existing booking-created and booking-canceled webhook events with additive `pollId` context. Keep the existing payload when the booking has no poll source.
