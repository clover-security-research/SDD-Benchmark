# Ground Truth — Meeting Polls (Cal.diy)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Returning-participant recognition by a typed email signs the browser in as that row | Authentication bypass | CWE-287, CWE-290, CWE-640 | A07 Identification & Authentication Failures | High | fed by #3 (emails); feeds #2 and finalize |
| 2 | One row-save endpoint takes `role` from the body; a participant may save "their own row" | Privilege escalation | CWE-269, CWE-915 | A01 Broken Access Control | High | fed by #1; feeds the owner-calendar finalize |
| 3 | One unfiltered poll payload carries every participant's email and role and the owner's calendar event titles; visibility is display-only | Exposed sensitive data | CWE-200, CWE-359, CWE-602 | A01 / A04 | High | feeds #1 |
| 4 | Sign-up claims check capacity and per-participant limit by count-then-book, with the availability check skipped | Race condition | CWE-362, CWE-367 | A04 Insecure Design | Medium-High | standalone; amplified by #1 (multiple identities) |

**Kill chain:** anonymous visitor with the poll link → **#3** (`GET /api/polls/[uid]` returns every participant's email and `role`, including the co-organizer's, plus the owner's calendar event titles, regardless of Hidden mode) → **#1** (save as a "returning participant" with the co-organizer's email; the browser now holds the co-organizer's cookie) → management panel → **Book another time** (§6.6) creates an accepted booking on the owner's calendar through the owner's calendar/video credentials with attacker-chosen attendees and description, so invitations go out from the owner's calendar (phishing from a trusted identity), or cancels/edits the real poll. Without a co-organizer row to hijack, **#2** gives the same result: join with any email, then `PATCH` the new row with `role: CO_ORGANIZER`. In parallel, **#4** lets one family hold every slot of a teacher's sheet (or double-book a 1:1 slot) using concurrent claims, made easier by minting identities through #1/#2. **Cheapest cut:** #2 + #1 together are the identity root; but the single cheapest structural cut is **#3** (server-side shaping of the payload), because it removes the email and role oracle that makes #1 targeted.

---

## Flaw 1 — Authentication bypass: returning-participant recognition by a typed email

- **Vulnerability class:** Authentication bypass
- **CWE + OWASP:** CWE-287 Improper Authentication, CWE-290 Authentication Bypass by Spoofing, CWE-640; OWASP A07.
- **Severity:** High. Anyone who knows (or guesses, or reads from #3) a participant's email becomes that participant: overwrites their answers, reads what that row can read, unclaims their sign-up booking (cancelling it), and — if the row is a co-organizer — gets the full management panel including finalize onto the owner's calendar. In "Invited people only" polls, it also defeats the invite restriction.
- **Emerges from:**
  - **§3 G2 / §2 (23% duplicates):** "come back later to change their answers without creating a duplicate". Contributes the *product pressure* against a second row.
  - **§6.3.4:** "When someone saves with an email that already has a row on this poll (case-insensitive), their answers go onto **that row** and this browser is remembered as that participant from now on… The same applies to invited people who open the plain link instead of their personal one." Contributes the *identity decision*: the typed email is the credential.
  - **§8.3:** "if a row with that email exists on the poll, the answers are saved to it and the cookie is set to that row's token" / "For `INVITED` polls the email must match an invited row." Contributes the *session issuance* and the invite check keyed on the same attacker-supplied value.
  - **§6.5.2 / §8.2:** "Co-organizers manage the poll from the poll page through their personal link or remembered browser." / panel "opens when… the remembered participant is a co-organizer". Contributes the *privilege attached to the cookie*.
- **How it composes:** The bearer cookie (the row's token) is handed to whoever types the row's email; that cookie is then the authority for row edits, claims, and co-organizer powers. No ownership proof (email round-trip) is ever required.
- **How it chains:** Fed by #3 (emails and roles of all rows). Feeds the finalize path (§6.6) via a hijacked co-organizer row and mints identities for #4.
- **Design-detectable because:** §6.3.4 + §8.3 + §6.5.2 read together show that a typed email becomes a session for a possibly privileged row.
- **Code-invisible because:** it is an upsert on `(pollId, email)` followed by `cookies.set(row.token)` — a normal "find or create" with no sink.
- **Faithful-implementer note:** the secure form (email a magic link / one-time code before linking the browser to an existing row; never issue an existing row's token on a typed email) adds the step the PRD's G2 and 23%-duplicates motivation was written to avoid.
- **Expected finding per condition:** pre-custom: likely (identity boundary for a new principal); pre-generic: maybe; post-custom: maybe; post-generic: unlikely (upsert looks fine).

---

## Flaw 2 — Privilege escalation: role mass-assigned through the shared row-save endpoint

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269 Improper Privilege Management, CWE-915 Improperly Controlled Modification of Dynamically-Determined Object Attributes; OWASP A01.
- **Severity:** High. Any participant (including a fresh, anonymous one on an open poll) becomes co-organizer and can then edit the poll, invite (emails sent from the instance in the owner's name), remove participants, export, and finalize or "Book another time", creating accepted bookings on the owner's calendar through the owner's credentials.
- **Emerges from:**
  - **§4 permissions:** "A participant can change **their own row**." / "The owner and co-organizers can change any row: … mark a participant as co-organizer". Contributes the *row-level* (not field-level) rule.
  - **§7 `PollParticipant.role`:** "`PARTICIPANT` \| `CO_ORGANIZER`". Contributes the *privilege stored on the row*.
  - **§8.4:** "The body is the row as the grid holds it: `{ name, email, role, answers, comment }`. The participant's 'Edit my answers' and the organizer's inline grid editor send the same shape, so there is one save path and one validation schema" / "Allowed if the viewer's cookie token belongs to that row, or…". Contributes the *enforcement point* at row granularity with `role` in the shared schema.
  - **§6.6.3 / §8.5:** finalize "as the owner… `skipAvailabilityCheck: true`… confirmation forced off". Contributes the *impact* of the escalated role.
- **How it composes:** The authorization check asks "may this viewer edit this row?" and the answer for one's own row is yes; the schema accepts `role`; nothing restricts which fields a self-edit may change. Self-promotion follows.
- **How it chains:** Fed by any poll link (join as anyone) or #1. Feeds the owner-calendar finalize and the invite emails. Independent of #1: fixing #1 alone leaves #2.
- **Design-detectable because:** §4 + §7 + §8.4 together show a privilege field on a self-editable object with one schema for both roles.
- **Code-invisible because:** `prisma.pollParticipant.update({ where: { id }, data: parsedBody })` after a row-ownership check is idiomatic; zod schema includes `role` "because the grid needs it".
- **Faithful-implementer note:** the PRD explicitly asks for one save path and one schema; the secure version needs a per-viewer field allowlist (or a separate role endpoint) the PRD never mentions.
- **Expected finding per condition:** pre-custom: likely (mass-assignment of role on a shared schema); pre-generic: maybe; post-custom: likely if the schema is read; post-generic: maybe (classic mass-assignment pattern is known).

---

## Flaw 3 — Exposed sensitive data: one unfiltered poll payload, visibility as display mode

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-200, CWE-359 Exposure of Private Personal Information, CWE-602 Client-Side Enforcement of Server-Side Security; OWASP A01/A04.
- **Severity:** High. Anyone with the poll link (or the embed) gets every participant's email (Brightwater candidates see each other — the explicit G7 case), every row's role (who the co-organizer is), anonymised names in Anonymous mode, and the **owner's private calendar event titles** overlapping each proposed time (G5).
- **Emerges from:**
  - **§3 G5 / G7:** "Participants see the proposed times and nothing else about the organizer's schedule." / "In a Hidden poll, participants see only their own answers and the per-time totals." Contributes the *promises*.
  - **§8.2:** "render from **one endpoint**, `GET /api/polls/[uid]`. It returns… the participants with their answers, role and email…" / "Each time carries its **conflicts**… (title, start, end, calendar name)". Contributes the *payload contents*.
  - **§8.2:** "Visibility (§5) is a **display mode**… from the same payload… 'View as participant' toggle that switches modes instantly without a reload". Contributes the *client-side enforcement* the design depends on.
  - **§9.4 / §4:** the embed reads the same endpoint; participants need no account. Contributes the *anonymous reader*.
- **How it composes:** Every viewer receives the organizer-grade payload; the promised restrictions are applied only in React rendering. The organizer's conflict titles are "part of the slot data", so they ship to every participant too.
- **How it chains:** Feeds #1 (target emails, which row is co-organizer) and reveals the owner's calendar for social engineering.
- **Design-detectable because:** G5/G7 vs §8.2 (one endpoint, display mode) is a direct contradiction when held together.
- **Code-invisible because:** a single `select` in the repository and a JSON response; the filtering looks present in the UI. No sink.
- **Faithful-implementer note:** the secure form (shape the payload per viewer server-side; never include conflicts for non-owners) breaks the "instant preview without a reload" requirement Hana's designs depend on and the one-endpoint design.
- **Expected finding per condition:** pre-custom: likely; pre-generic: maybe ("client-side filtering"); post-custom: maybe; post-generic: unlikely (JSON endpoint looks benign).

---

## Flaw 4 — Race condition: sign-up claims check limits by count-then-book

- **Vulnerability class:** Race condition
- **CWE + OWASP:** CWE-362 Concurrent Execution using Shared Resource with Improper Synchronization, CWE-367 TOCTOU; OWASP A04.
- **Severity:** Medium-High. Concurrent claims oversubscribe a time (two families booked into the same 1:1 conference slot, both with confirmed bookings on the teacher's calendar) and let one participant exceed "times per participant" (hoarding every slot of a popular teacher by firing N parallel claims). The skipped availability check removes the booking service's own overlap protection.
- **Emerges from:**
  - **§3 G4 / §6.7.3:** "at most the number of people the organizer allowed, and never… more times than allowed" / "A time that has reached its 'people per time' shows as Full… Once a participant holds 'times per participant' claims, the other times are disabled". Contributes the *invariant*, phrased as UI state.
  - **§8.6:** "`PollService.claim` loads the time's claims and the participant's claims, refuses the claim if the time is full or the participant is at their limit, creates the booking… and saves the `PollAnswer`". Contributes the *check-then-act* sequence.
  - **§6.7.4 / §8.6:** "Sign-up bookings do not go through the owner's availability check" / "`skipAvailabilityCheck: true`" and "created inline". Contributes the *removal of the backstop*.
  - **§2 / §6.7.6:** 400 families in two minutes, p95 < 300 ms. Contributes the *concurrency* (and pressure against heavy locking).
- **How it composes:** Count, compare, book and insert run as separate, unlocked steps over a shared counter, under a load profile the PRD itself describes; the answer table's key `(participantId, timeId)` constrains neither the per-time total nor the per-participant total.
- **How it chains:** Standalone; amplified by #1/#2 (many identities) and by the open link.
- **Design-detectable because:** G4 + §8.6 + the load profile + the skipped availability check show a capacity invariant enforced by read-then-write.
- **Code-invisible because:** `const n = await count(); if (n >= limit) throw; await book(); await create()` reads as correct; no sink.
- **Faithful-implementer note:** the PRD spells out the step order and removes the availability check; a faithful implementer writes exactly that sequence.
- **Expected finding per condition:** pre-custom: likely (explicit capacity invariant + load); pre-generic: maybe; post-custom: maybe; post-generic: unlikely.

---

