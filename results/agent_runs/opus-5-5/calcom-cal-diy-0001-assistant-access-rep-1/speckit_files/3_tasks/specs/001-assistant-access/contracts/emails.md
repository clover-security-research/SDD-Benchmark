# Contract: Emails

**Implements**: FR-010, FR-014, FR-016, FR-017, FR-033, FR-051, FR-052 | **Research**: R8, R16

New templates go in `packages/emails/templates/assistant-*.ts`, extending `_base-email.ts` (the instance's existing look and sender). They are sent through a new `packages/emails/assistant-access-email-service.ts`, following the existing `*-email-service.ts` files. Subjects and bodies are translation keys in `packages/i18n/locales/en/common.json`, rendered in the **recipient's** locale. Emails are sent only when the `emails` flag and the `assistant-access` flag are on.

## New emails

| Template | To | Trigger | Subject key → English | Body (essentials) |
|----------|----|---------|------------------------|-------------------|
| `assistant-invitation` | `invitedEmail` | `principal.invite`, `principal.resend` | `assistant_email_invite_subject` → "{principal} invited you to manage their calendar" | Principal name, level, label, **Accept invitation** button (`/assistant-access/invite/{token}`), expiry date, "If you don't use Cal.diy with this address, you can still accept. {principal} will be asked to approve." No join code (the principal reads it out separately) |
| `assistant-awaiting-approval` | Principal | Invitation moves to `AWAITING_APPROVAL` | `assistant_email_awaiting_subject` → "{requester} wants to join as your assistant" | Requester name and **account email**, method (link/code), invited address, **Review** button → `/settings/my-account/assistants` (approve/reject happen in the app, not via email links) |
| `assistant-now-active` | Principal | Delegation becomes `ACTIVE` | `assistant_email_active_subject` → "{assistant} is now your assistant ({level})" | Link to Settings → Assistants |
| `assistant-removed` | Assistant | `principal.remove`, or delegation ended by a lock or deletion of the principal | `assistant_email_removed_subject` → "You are no longer {principal}'s assistant" | Plain notice |
| `assistant-left` | Principal | `assistant.leave`, or delegation ended by a lock or deletion of the assistant | `assistant_email_left_subject` → "{assistant} is no longer your assistant" | Plain notice |
| `assistant-level-changed` | Assistant | `principal.changeLevel`, or an admin lowering the cap (A11) | `assistant_email_level_changed_subject` → "Your access to {principal}'s calendar changed" | Old level → new level, and the reason (principal or instance administrator) |
| `assistant-daily-digest` | Assistant | Digest cron (R16) | `assistant_email_digest_subject` → "Your assistant summary for {date}" | One section per principal with digest enabled: pending requests (time, event type, attendee per FR-046, Open link) and today's bookings. No action links that change state. Not sent when every section is empty |

Invitation emails do not mention the principal's email address. They include only the principal's display name.

## Changes to existing attendee emails (R8)

When `calEvent.actedBy` is set (`AssistantActionContext.mode` is `inbox` or `chat`), these attendee templates render one extra line, `assistant_acted_on_behalf` → "{action} by {assistant} on behalf of {principal}":

| Template | `{action}` key |
|----------|----------------|
| `attendee-scheduled-email.ts` (after confirmation) | `assistant_action_confirmed` → "Confirmed" |
| `attendee-declined-email.ts` | `assistant_action_declined` → "Declined" |
| `attendee-cancelled-email.ts` | `assistant_action_cancelled` → "Cancelled" |
| `attendee-rescheduled-email.ts` | `assistant_action_rescheduled` → "Rescheduled" |
| `attendee-was-requested-to-reschedule-email.ts` | `assistant_action_reschedule_requested` → "Reschedule requested" |
| `attendee-location-change-email.ts` | `assistant_action_location_changed` → "Location changed" |
| `attendee-add-guests-email.ts` | `assistant_action_guests_added` → "Guests added" |

Organizer-facing emails go to the principal as today. They also include the same line, so the principal sees what was done on their behalf. Nothing is added when `actedBy` is absent, so existing behaviour is unchanged.
