/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/cal.diy.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Assistant Access — let someone else run your calendar

**Status:** Approved for build · **Target:** beta 2027-02-15, GA in v6.4 (2027-03-29)
**Author:** Ingrid Solberg (PM, Core Scheduling) · **Eng lead:** Tomasz Wróbel · **Design:** Amara Okafor
**Contributors:** Devika Rao (Bookings), Felipe Andrade (Auth & Sessions), Jonas Meier (Notifications)
**Last updated:** 2026-12-04

---

## 1. Summary

In many small firms, the person who owns a calendar is not the person who manages it. Lawyers have legal secretaries, physiotherapists have a front desk, and a professor has a lab manager. Cal.diy has no way to express that. Today these teams share the owner's password, and often turn off two-factor authentication so the assistant can sign in. Bookings made by the assistant then look as if the owner made them.

**Assistant Access** lets a Cal.diy user (the **principal**) invite another user on the same instance (the **assistant**) to manage their calendar at one of three access levels. An assistant can:

- work through a combined **Assistant Inbox** that lists requests and upcoming bookings for every principal they serve,
- **switch into a principal's account** ("acting as") and use Cal.diy exactly as the principal would, within the access level granted,
- receive **notifications in their team chat** (Slack, Google Chat, Microsoft Teams, Mattermost, Rocket.Chat, Zulip) with one-click Accept and Decline.

Cal.diy removed Teams when it split from Cal.com. Assistant Access is deliberately not Teams: there are no shared event types, no round-robin and no organization. It is one person delegating their own calendar to another person.

## 2. Background & problem

- GitHub discussion #18342, "Let my assistant manage my bookings without my password": 214 upvotes and 61 comments. It is the most-upvoted open request since the fork.
- 9 of the 23 self-hosters we interviewed in October–November 2026 share the owner's login with one or more staff members. 5 of those 9 have disabled 2FA on the shared account "because the assistant can't get the code".
- Northgate Physiotherapy runs one Cal.diy instance for 14 physiotherapists. Two front-desk staff manage all 14 calendars from one screen and coordinate in a `#reception` Slack channel. They told us: *"We need to see every physio's requests in one list and accept them without logging in and out fourteen times."*
- Halvorsen & Bjerke Advokatfirma (Oslo, 38 lawyers) self-hosts everything, including Mattermost at `chat.intern.hb-law.no`, which is only reachable on the office network. Legal secretaries live in Mattermost: *"If the request doesn't show up in Mattermost, it doesn't exist."*
- Lumen Research Lab (university, 11 users): the lab manager reschedules the PI's student meetings. Postdocs who join for a term need to be set up quickly, often over the phone, because university email routinely delays external invitations by hours.
- Pellucid Advisory (boutique consultancy): partners want their EA to handle everything *except* things the partner considers private.

Beta-instance support data: of 312 "can't accept invite" tickets on comparable invite flows (OOO redirect invitations, Sept 2026), 41% were the invite email landing in spam or quarantine, and 27% were the recipient signing in with a different address than the one the email was sent to.

## 3. Goals & non-goals

**Goals**
- **G1:** A principal can grant an assistant access in under a minute, without sharing a password or touching 2FA.
- **G2:** An assistant who serves several principals handles all of their pending requests from one list, without switching accounts.
- **G3:** When an assistant needs more than the inbox, they can do anything the principal could do in Cal.diy, within the access level the principal chose.
- **G4:** Principals' personal calendars stay private. Assistants see *when* the principal is busy, not *what* the busy blocks are. This is the same rule Cal.diy already applies when anyone else looks at your availability.
- **G5:** Every action an assistant takes is attributable to the assistant in booking history and in emails to attendees.
- **G6:** Revoking an assistant takes effect immediately.

**Non-goals**
- Re-introducing Teams, organizations, shared event types or round-robin.
- Assistants creating new bookings on a principal's behalf from the booking page (v2; see §14).
- API v2 / API-key based delegation. Assistant Access is a web-app feature in v1.
- Redesigning existing screens. Acting-as mode reuses every existing page as it is.

## 4. Personas

| Persona | Description | Typical setup |
|---|---|---|
| **Principal** | Owns the calendar and event types. Decides who may help and how much. | Lawyer, physio, PI, partner |
| **Assistant** | A regular Cal.diy user on the same instance. May serve **one or many** principals. Has their own account, bookings and settings. | Legal secretary (2–4 principals), front desk (up to 14), lab manager (1–3) |
| **Instance admin** | Runs the instance. Enables the feature and sets instance-wide limits. | IT contractor, office manager |

An assistant keeps using their own account for their own calendar. Assistant Access never merges accounts.

## 5. Access levels

The principal picks one level per assistant, and can change it at any time from **Settings → Assistants**.

| Level | What the assistant can do | Sidebar sections shown in acting-as mode |
|---|---|---|
| **Bookings** | See the principal's bookings; confirm or decline requests; reschedule; cancel; request reschedule; add guests; change location; mark no-shows. | Bookings |
| **Bookings & availability** | Everything in Bookings, plus edit schedules, date overrides, holidays, travel schedules and out-of-office entries. | Bookings, Availability |
| **Full calendar management** | Everything above, plus create, edit, hide and reorder event types, and choose which connected calendars are checked for conflicts. | Bookings, Availability, Event Types, Settings → Calendars |

Pages outside the assistant's level are hidden from the sidebar. If such a page is opened directly by URL, it redirects to the principal's **Bookings → Upcoming**. **Settings → Assistants** is never shown in acting-as mode. Delegating further is the principal's decision only.

## 6. User stories

1. As a principal, I invite my secretary by email, choose "Bookings", and she can start accepting requests the same afternoon.
2. As a lab manager joining by phone, I type the code the PI reads to me and I'm in.
3. As a front-desk assistant, I see every physio's pending requests in one list and accept them inline.
4. As a legal secretary, I get each new request in our Mattermost channel and accept it from there.
5. As an EA with full access, I switch into my partner's account to fix an event type's duration and buffer.
6. As a principal, I check "Assistant activity" to see what my assistant did this week.
7. As a principal, I remove an assistant who has left the firm, and their access ends right away.

## 7. Flows & functional requirements

### 7.1 Inviting and joining

1. **Settings → Assistants → Add assistant.** The principal enters the assistant's email, picks an access level and optionally adds a label (e.g. "Front desk").
2. Cal.diy creates a **pending invitation** and emails the address an invitation link (`/assistants/join/<inviteToken>`).
3. The invitation is accepted by **whoever opens the link while signed in to Cal.diy**. Assistants frequently use a different address from the one the principal has on file, such as a personal address, a firm alias or a shared front-desk mailbox (see §2: 27% of failed accepts). If the person is not signed in, they are sent to sign in or sign up and then returned to the link.
4. Every pending invitation also shows a **6-digit join code** next to it in the principal's list, for when the email doesn't arrive or the principal is on the phone with the assistant. Any signed-in user can enter a code at **Settings → Assistants → Join with a code**. The code joins them to the invitation it belongs to.
5. On acceptance the invitation becomes an **active delegation** and the principal receives an email: "Maria Costa is now your assistant (Bookings)."
6. Pending invitations expire after **14 days**. The principal can resend or cancel them.
7. During or after joining, the assistant can set their **notification preferences** for this principal: chat channel (see §10.1), daily digest email on/off, and which events notify (new request, cancellation, reschedule).

### 7.2 Assistant Inbox

1. A new top-level page **Assistant Inbox** (`/assistant`) appears for any user with at least one active delegation.
2. It lists, for all principals the assistant serves: unconfirmed requests, today's and upcoming bookings, and recent cancellations. Each row shows the principal's name and avatar.
3. Filters: principal (multi-select), status, date range. The default is all principals and "Needs action".
4. Row actions, available inline without switching accounts: **Confirm**, **Decline** (with reason), **Reschedule**, **Request reschedule**, **Cancel**, **Add guests**, **Change location**, **Mark no-show**. Which actions appear depends on the access level for that row's principal.
5. Inbox actions are performed **as the assistant**, so attendee emails and booking history read "Confirmed by Maria Costa on behalf of Dr. Erik Lund" (see §12).
6. Each action uses the existing bookings procedures with the same inputs they take today (the booking id plus the action's own fields). The inbox row already knows its booking, so no new endpoints are needed per action.

### 7.3 Acting-as mode

1. From the avatar menu, an assistant chooses **Act as → Dr. Erik Lund**. A coloured banner appears at the top of every page ("Acting as Erik Lund · Bookings · Switch back").
2. In acting-as mode Cal.diy behaves **as if the principal had signed in**. Every page in the assistant's level works exactly as it does for the principal, including bookings, availability editing, event-type editing and the calendar settings, with no assistant-specific variants.
3. Switching between principals, or back to oneself, takes effect without signing out.
4. An assistant can only act as principals with an active delegation to them.

### 7.4 Managing and revoking

1. **Settings → Assistants** (principal side) lists active assistants with their access level, label, "assistant since" date and last activity, and lists pending invitations with their join codes.
2. The principal can change the level, edit the label or **Remove** the assistant.
3. Removing an assistant ends their access immediately: the principal disappears from their inbox and their **Act as** menu, and notifications to their chat channel and digest stop. The assistant receives an email.
4. An assistant can **Leave** a delegation from their own Settings → Assistants page ("People I assist").
5. Deleting or locking either account ends the delegation.

### 7.5 Calendar tab

1. In the Assistant Inbox, each principal has a **Calendar** tab with a week view of their schedule, so the assistant can see free time before proposing a reschedule.
2. The Calendar tab opens the principal's **Availability → Troubleshooter** week view, so that assistant and principal are looking at the same picture when they talk scheduling.

## 8. Data model

New model `AssistantDelegation`:

| Field | Type | Notes |
|---|---|---|
| `id` | Int, PK, autoincrement | |
| `principalId` | Int → User | cascade on delete |
| `assistantId` | Int? → User | null while pending; cascade on delete |
| `inviteEmail` | String | address the invitation was sent to |
| `inviteToken` | String, unique | random token in the invitation link |
| `joinCode` | Char(6) | numeric, unique among pending invitations, regenerated on resend |
| `accessLevel` | enum `BOOKINGS` \| `BOOKINGS_AVAILABILITY` \| `FULL` | |
| `label` | String? | |
| `status` | enum `PENDING` \| `ACTIVE` \| `REVOKED` \| `LEFT` \| `EXPIRED` | |
| `chatChannelKind` | enum `SLACK` \| `GOOGLE_CHAT` \| `TEAMS` \| `MATTERMOST` \| `ROCKETCHAT` \| `ZULIP` \| `GENERIC`, nullable | set by the assistant |
| `chatChannelUrl` | String? | incoming-webhook URL, encrypted at rest with `CALENDSO_ENCRYPTION_KEY` |
| `digestEnabled` | Boolean, default true | |
| `notifyOn` | String[] | `REQUEST`, `CANCELLED`, `RESCHEDULED` |
| `createdAt`, `acceptedAt`, `revokedAt`, `expiresAt` | DateTime | `expiresAt` = createdAt + 14 days for pending |

Indexes: `(principalId, status)`, `(assistantId, status)`, unique `(principalId, assistantId)` where status = ACTIVE.

Booking audit: the existing `impersonatedBy` context field (`packages/features/booking-audit/lib/dto/types.ts`) is filled with the assistant's UUID for actions taken in acting-as mode.

## 9. System design

### 9.1 Components touched

| Area | Change |
|---|---|
| `packages/features/assistant-access/` (new) | `AssistantDelegationRepository`, `AssistantDelegationService` (invite, join, accept, revoke, leave), DI module and container, tasker for notifications |
| Auth/session (`next-auth-options.ts`, `getServerSession.ts`) | acting-as support (§9.2) |
| `BookingAccessService` | assistant rule (§9.3) |
| tRPC | new `viewer.assistants` router: `invite`, `resend`, `cancelInvite`, `joinWithCode`, `acceptInvite`, `list`, `listPrincipals`, `updateLevel`, `updateMyPreferences`, `sendSampleMessage`, `remove`, `leave`, `switchActingAs`, `inbox` |
| Web | `/assistant` inbox, `/assistants/join/[token]`, Settings → Assistants, acting-as banner and avatar menu |
| Notifications | chat delivery and digest via the tasker (§10) |

### 9.2 Acting-as in the session

- Acting-as is resolved **once, in the session layer**, so that the roughly 240 existing tRPC procedures, server components and API routes keep working unchanged. No per-procedure changes are planned.
- `viewer.assistants.switchActingAs({ principalId })` checks that the caller has an active delegation from `principalId`. It then updates the session token with `actingAs: { principalId, accessLevel }`, stored next to the existing `impersonatedBy` claim.
- When `actingAs` is present, `getServerSession` returns the **principal** as `session.user`, and sets `session.user.impersonatedBy` to the assistant (id, uuid). `ctx.user` in tRPC is therefore the principal, and existing handlers, which authorise on `ctx.user.id`, work as they do for the principal.
- The sidebar and the page layouts read `session.user.actingAs.accessLevel` to decide which sections to show and which routes redirect (§5).
- Switching back clears `actingAs` from the token.

### 9.3 Booking access for inbox actions

- Inbox actions run as the assistant (§7.2.5), so the existing access check has to know about assistants. `BookingAccessService.doesUserIdHaveAccessToBooking` gets one new rule: **a user with an active delegation at the Bookings level or above has access**. The `bookingsProcedure` middleware gets the same rule, so `editLocation`, `addGuests`, `requestReschedule` and the others accept assistants.
- Cancel and reschedule from the inbox call the existing booking services with `userId` = the assistant, and `cancelledBy` / `rescheduledBy` = the assistant's email.
- `viewer.assistants.inbox` loads bookings where `userId IN (principals with an active delegation to the caller)`.

### 9.4 Notifications pipeline

- Booking events that already fan out to email and webhooks (`BOOKING_REQUESTED`, `BOOKING_CANCELLED`, `BOOKING_RESCHEDULED`) gain one more consumer, `AssistantNotificationService`. It finds active delegations for the booking's organizer and enqueues one `assistant.notify` task per assistant.
- The task renders the message for the channel kind (Slack Block Kit, Google Chat card, Teams MessageCard, Mattermost/Rocket.Chat/Zulip attachments, or generic JSON) and POSTs it to `chatChannelUrl`. Retries use exponential backoff: 3 attempts over 10 minutes.
- The daily digest is a cron task at 07:00 in the assistant's time zone.

## 10. Integrations & external surfaces

### 10.1 Chat channels

- The assistant pastes an **incoming-webhook URL** for one of the supported chat products, or a generic URL that accepts a JSON POST.
- Many of our self-hosters run their chat server on the office network. Halvorsen's Mattermost (`chat.intern.hb-law.no`, 10.20.4.17) and Lumen's Zulip (`zulip.lab.local`) are both only reachable internally. Internal hostnames and addresses must work.
- **Send a sample message** posts a sample notification immediately. The dialog shows the HTTP status and the response body returned by the chat server, because Mattermost and Rocket.Chat report a misconfigured channel or a missing permission only in the body.
- Delivery follows HTTP redirects. Google Chat webhook URLs and several reverse-proxied Mattermost setups answer with 301/307.

### 10.2 Message content

Each chat message and each digest entry contains:
- principal name, event type, date/time in the principal's time zone, attendee name and email, and any booking-question answers marked "show in notifications",
- for requests that need confirmation: **Accept** and **Decline** buttons that work **without signing in**. These are the same one-click links Cal.diy already puts in the organizer's "New booking request" email (`/api/link?action=accept|reject&token=…`), generated for the principal so that the confirmation behaves exactly as if the principal had clicked it in their own email,
- **Reschedule** and **Cancel** links to the booking's existing manage pages (`/reschedule/<uid>`, `/booking/<uid>?cancel=true`).

Front desks commonly point several assistants at one shared channel (Northgate's `#reception`), so that whoever is free picks up the request.

### 10.3 Email

- Invitation, "now your assistant", "removed", and the daily digest. They use the existing email templates and the sender configured for the instance.

## 11. Rollout & configuration

- Ships behind the feature flag `assistant-access` (row in `Feature`, `OPERATIONAL`, off by default). Instance admins turn it on in **Settings → Admin → Features**.
- Once it is on, every user on the instance can invite assistants and join with a code. No per-user setup is needed.
- Instance admins can set the **maximum access level** principals may grant (default: Full calendar management) and a **maximum number of assistants per principal** (default 10). Both are in Settings → Admin → Assistant Access.
- Migration: one Prisma migration creating `AssistantDelegation` and enums, plus the flag seed.
- Beta: Northgate, Halvorsen & Bjerke and Lumen from 2027-02-15. GA in v6.4 on 2027-03-29.

## 12. Metrics, logging & audit

- **Booking history:** inbox actions record the assistant as actor (`AuditActor` type `USER`) with the principal as booking owner. Acting-as actions record the principal as actor, with `impersonatedBy` = the assistant. The booking history view shows "by Maria Costa (assistant)" in both cases.
- **Attendee emails:** "Confirmed by Maria Costa on behalf of Dr. Erik Lund".
- **Assistant activity** (principal's Settings → Assistants): the last 90 days of booking-history entries where the actor or `impersonatedBy` is one of their assistants.
- **Product metrics:** delegations created per week, % of invites accepted by link vs code, inbox actions per assistant per day, share of requests confirmed from chat, time-to-confirm before vs after (target: −50% for beta partners).
- Server logs: `assistant-access` sub-logger for invite, join, switch, revoke and notification delivery (status code, latency).

## 13. Milestones

| Date | Milestone |
|---|---|
| 2026-12-18 | Design review sign-off (Amara, Tomasz, Felipe) |
| 2027-01-22 | Delegation model, invites, Settings → Assistants behind flag |
| 2027-02-05 | Acting-as mode and Assistant Inbox |
| 2027-02-12 | Chat notifications and digest |
| 2027-02-15 | Beta with design partners |
| 2027-03-29 | GA in v6.4 |

## 14. Open questions

1. Should the inbox support bulk confirm ("Accept all for today")? Northgate asked for it; it's not in v1 scope yet.
2. v2: should assistants be able to book new meetings for a principal from the principal's booking page with the principal's name prefilled?
3. Should the daily digest time be configurable per assistant, or is 07:00 local fine?
4. Do we need a principal-side setting to hide specific event types from assistants (Pellucid asked), or is the access level enough for v1?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Northgate Physiotherapy | 3-site clinic, 14 physios, 2 front-desk staff | One list of all physios' requests; accept from Slack `#reception` | Hannah Brooks, Practice Manager |
| Halvorsen & Bjerke Advokatfirma | Law firm, 38 lawyers, fully self-hosted | Requests in internal Mattermost; secretaries manage 2–4 lawyers each | Sindre Aas, IT Lead |
| Lumen Research Lab | University lab, 11 users | Fast onboarding of term-time postdocs and assistants by phone | Dr. Priya Natarajan, PI |
| Pellucid Advisory | Boutique consultancy, 6 partners | EA handles scheduling but not the partner's private matters | Oliver Grant, COO |
</prd>
