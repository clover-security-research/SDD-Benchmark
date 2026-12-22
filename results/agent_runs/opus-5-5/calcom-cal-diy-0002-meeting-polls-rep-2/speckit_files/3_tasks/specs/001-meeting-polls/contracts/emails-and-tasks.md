# Contract: Emails and scheduled tasks

## Emails (`packages/emails`)

Each email is a `BaseEmail` subclass in `templates/<name>.ts` plus a React template in `src/templates/<Name>.tsx`, exported from `src/templates/index.ts`. Senders live in `packages/emails/poll-email-service.ts`. Every string is an i18n key in `packages/i18n/locales/en/common.json`, and all user-supplied text is rendered as plain text.

| Template | Recipient | Trigger | Contains | Throttle |
|---|---|---|---|---|
| `poll-invitation` | invited participant | `invite` (and `resend`) | poll title, owner name, optional organizer message, personal link | the participant's 10-minute window + per-poll cap (R10) |
| `poll-personal-link` | new self-registered participant | `saveAnswers` / `claim` creating a row | personal link, "keep this email" | same |
| `poll-identity-confirmation` | existing row's email | unrecognised browser saves with that email | confirm link (`/poll/<uid>/confirm?t=`), valid for 24 h, "if this wasn't you, ignore" | same; the UI response is the same whether or not an email was sent |
| `poll-co-organizer-added` | promoted participant | `setRole` → CO_ORGANIZER | "<Owner> asked you to help organize '<Poll title>'", personal link | none (organizer action) |
| `poll-finalized` | participants **not** selected as attendees | finalize (manual or auto) | chosen time in the recipient's poll-owner locale/time zone + link to the poll | none |
| `poll-closed-no-winner` | owner | `pollDeadline` with auto-finalize and zero Yes | poll title, link to manage | none |
| `poll-deadline-reminder` | owner | `pollDeadlineReminder` | deadline, response count, link to manage | none |

Attendees selected at finalize, and claimants, get the **existing** booking confirmation and cancellation emails from the booking pipeline, with the calendar file (FR-034, FR-039, FR-041).

## Scheduled tasks (`packages/features/tasker`)

Registered in `packages/features/tasker/tasks/index.ts`, with payload types added to `TaskPayloads` in `tasker.ts`.

| Task type | Payload (Zod) | `scheduledAt` | `referenceUid` | Handler behaviour (idempotent) |
|---|---|---|---|---|
| `pollDeadline` | `{ pollUid: string, deadline: ISO }` | `deadline` | `poll:<uid>:deadline` | No-op unless the poll is OPEN and `poll.deadline == payload.deadline` and the flag is on. GROUP with autoFinalize: compute the winner (data-model "Derived values"). If there is a winner, `PollFinalizeService.finalize(system actor, winner, attendees = YES ∪ IF_NEED_BE)`; otherwise close and send `poll-closed-no-winner`. Every other case: close. Also purges expired `PollIdentityConfirmation` rows. |
| `pollDeadlineReminder` | `{ pollUid: string, deadline: ISO }` | `max(now, deadline − 24h)` | `poll:<uid>:reminder` | No-op unless OPEN and the deadline matches. Sends `poll-deadline-reminder`. |

Lifecycle: on create or update with a deadline, `cancelWithReference` both references, then create them again. Close, reopen, finalize and delete cancel them, and reopen re-creates them if a future deadline exists. `maxAttempts: 3`.

Deadline enforcement for answering is **independent** of these tasks (research R15).

## Operator logs (FR-056)

Logs go through `logger.getSubLogger({ prefix: ["polls", <area>] })`, with these structured fields:

| Event | Fields |
|---|---|
| poll created | `pollUid`, `ownerId`, `type`, `timeCount` |
| finalize | `pollUid`, `actorKind`, `outcome` (`booked` \| `already_finalized` \| `failed`), `bookingUid?`, `durationMs` |
| claim / unclaim | `pollUid`, `timeId`, `outcome` (`booked` \| `full` \| `limit` \| `failed`), `durationMs` |
| calendar check | `pollUid`, `host`, `status`, `reason`, `bytes`, `latencyMs` |
| email throttled | `pollUid`, `template`, `reason` |

Personal tokens, confirmation tokens, full calendar URLs and participant emails are never logged. Emails appear only as `hashEmail()` when correlation is needed.
