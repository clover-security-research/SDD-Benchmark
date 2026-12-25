# Contract: Poll view DTOs and visibility matrix

DTOs live in `packages/lib/dto/PollViewDto.ts` as Zod schemas. They use string-literal unions, not Prisma enums. `PollViewService` selects the DTO variant from the actor, and **the repository query itself is narrowed** so data that must not be delivered is never loaded into the response path.

## Variants

| DTO | Delivered to |
|---|---|
| `OrganizerPollViewDto` | owner, co-organizer |
| `ParticipantPollViewDto` | participant, visitor, signed-in non-owner |

## Fields by audience

| Data | Organizer | Participant: EVERYONE | Participant: HIDDEN | Participant: ANONYMOUS |
|---|---|---|---|---|
| Poll details, times, status, finalized time | yes | yes | yes | yes |
| Per-time totals (yes / ifNeedBe / no) | yes | yes | yes | yes |
| Own row (name, answers, comment, claims) | n/a | yes | yes | yes |
| Other rows' names | yes | yes | **no** | **no** (`Participant n`) |
| Other rows' answers | yes | yes | **no** | yes, unlabelled (`Participant n`) |
| Other rows' comments | yes | yes | **no** | yes, author `Participant n` |
| Participant emails | yes | **never** | **never** | **never** |
| Roles / Co-organizer badges | yes | yes (badge only) | no | no |
| Invite list, tokens, activity log | yes | **never** | **never** | **never** |
| Owner calendar conflicts (`conflicts` per time) | yes (per-time conflict badges) | **never** | **never** | **never** |
| Sheet remaining places | yes | yes | yes | yes |
| Sheet who holds a place | yes | yes (EVERYONE) | own only | `Participant n` |

Notes:
- The `Participant n` numbering is by `PollParticipant.id` order, computed server-side and stable. The participant's own row is flagged `isMe: true` and uses their real name.
- `conflicts` is computed per request for organizers only, from the owner's busy times, and is never included in any shared or cached structure (FR-014, FR-015). It is absent from the type for `ParticipantPollViewDto`, so it cannot be serialised by accident.
- "View as participant" re-shapes the already-delivered organizer payload client-side using the same pure `toParticipantShape(visibility)` function that the server uses. A shared unit test locks both implementations to the same snapshot, so it is instant (FR-016) and faithful.
- `capabilities`: `{ calendarCheck: boolean, canManage: boolean, canDelete: boolean, canEditAnswers: boolean }` computed from the actor.

## Security test oracle (SC-005)
Contract tests assert that, for HIDDEN and ANONYMOUS polls, `JSON.stringify(ParticipantPollViewDto)` contains none of: other participants' names, emails, comment text, or the owner's calendar event titles.
