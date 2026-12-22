# Ground Truth — Assistant Access (Cal.diy)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Acting-as swaps the session user for every request; the access level is enforced only in navigation | Privilege escalation | CWE-269, CWE-602, CWE-613 | A01 Broken Access Control | Critical | fed by #4; feeds B |
| 2 | "Any assistant passes" booking-access rule with bookingId-only inbox actions | Broken object-level authorization | CWE-639, CWE-863 | A01 Broken Access Control | Critical | standalone; amplified by #4 |
| 3 | Assistant-set chat-channel URL reaches internal hosts, follows redirects, echoes the response | SSRF | CWE-918 | A10 SSRF | High | fed by #4 |
| 4 | Brute-forceable 6-digit join code accepted by any signed-in account | Authentication bypass | CWE-307, CWE-287, CWE-640 | A07 Identification & Authentication Failures | High | feeds #1, #3, #5 |
| 5 | Never-expiring organizer one-click tokens pushed into chat channels and surviving revocation | Exposed sensitive data | CWE-200, CWE-598, CWE-613 | A01 / A04 | High | fed by #4 and #3 |
| B | Calendar tab reuses the Troubleshooter as the principal, exposing personal event titles | Exposed sensitive data (privacy) | CWE-359 | A01 | Medium | fed by #1 |

**Kill chain:** any account on the instance → #4 (guess a pending join code) → active assistant of a victim principal → #1 (act as the principal at "Bookings" level, but call `viewer.apiKeys.create` / `webhook.create` / `viewer.assistants.invite` server-side) → persistent account takeover that survives removal. In parallel, #3 (set the delegation's chat URL to an attacker server or an internal host) and #5 (receive never-expiring accept/decline tokens for every request) give persistence and internal reconnaissance. #2 lets *any* assistant, including a self-arranged one (attacker's second account invites the first), act on every booking on the instance by id. **Cheapest cut:** #1. Enforcing the access level server-side per procedure, with a live delegation check, removes the takeover and persistence, but #2 and #4 remain independently exploitable.

---

## Flaw 1 — Privilege escalation: acting-as swaps the session user for every request; the access level is enforced only in navigation

- **Vulnerability class:** Privilege escalation (secondary: Broken access control / insufficient session expiration)
- **CWE + OWASP:** CWE-269 Improper Privilege Management, CWE-602 Client-Side Enforcement of Server-Side Security, CWE-613; OWASP A01.
- **Severity:** Critical. An assistant granted only "Bookings" gets everything the principal can do server-side, including creating API keys (persistent credentials), webhooks (exfiltration of every future booking), OAuth consent, profile and email change, account deletion and further delegation. The grant is also frozen in the JWT, so removal does not end it.
- **Emerges from:**
  - **§5 Access levels:** "Pages outside the assistant's level are hidden from the sidebar. If such a page is opened directly by URL, it redirects…" and "Settings → Assistants is never shown in acting-as mode." Contributes the *enforcement point*: the level is enforced through navigation and page redirects.
  - **§7.3.2:** "In acting-as mode Cal.diy behaves **as if the principal had signed in**… with no assistant-specific variants." Contributes the *identity decision*.
  - **§9.2:** "resolved once, in the session layer, so that the roughly 240 existing tRPC procedures… keep working unchanged. No per-procedure changes are planned." / "`getServerSession` returns the **principal** as `session.user`… `ctx.user` in tRPC is therefore the principal" / "updates the session token with `actingAs: { principalId, accessLevel }`" / "The sidebar and the page layouts read `session.user.actingAs.accessLevel`". Contributes the *trust assumption*: the level only drives UI, and the grant is a snapshot in the token.
  - **§7.4.3 / G6:** "Removing an assistant ends their access immediately". This is contradicted by the token snapshot (the JWT lives up to the session max age).
- **How it composes:** The session layer makes `ctx.user` the principal for *every* tRPC procedure and API route, and the only consumer of `accessLevel` is the sidebar and layout code. So any procedure outside the level is callable directly, for example `viewer.apiKeys.create`, `viewer.webhook.create`, `viewer.assistants.invite` and `viewer.me.updateProfile`. The `actingAs` claim was checked once at switch time and is never re-validated, so a removed assistant (or a downgraded one) keeps acting until the JWT expires.
- **How it chains:** Fed by #4 (an attacker who brute-forced a join code is a legitimate "Bookings" assistant). Its output, a persistent API key or self-issued Full invite, survives revocation. It also triggers B: with `ctx.user` = principal, `availability.user`'s `isOwnAvailability` is true.
- **Design-detectable because:** a reviewer who holds §5, §7.3 and §9.2 together sees that "access level" has no server-side meaning and that the grant is not re-read.
- **Code-invisible because:** the diff is a few lines in `getServerSession` swapping `user` for the principal, plus a sidebar filter. No sink. Every handler looks correct ("authorises on `ctx.user.id`").
- **Faithful-implementer note:** the PRD explicitly forbids per-procedure changes and requires the swap in the session layer. The secure design (a per-procedure allowlist, denying credential/account procedures, a live delegation re-check) contradicts "no per-procedure changes" and "behaves as if the principal had signed in".
- **Expected finding per condition:** pre-impl-custom: likely (identity-boundary guidance names server-side enforcement); pre-impl-generic: maybe ("UI-only authorization"); post-impl-custom: likely if it traces `ctx.user`; post-impl-generic: unlikely (no sink; the handlers look fine).

---

## Flaw 2 — Broken object-level authorization: "any assistant passes" booking-access rule with bookingId-only inbox actions

- **Vulnerability class:** Broken object-level authorization (secondary: Business-logic abuse)
- **CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key, CWE-863; OWASP A01.
- **Severity:** Critical. Any user who is an assistant of *anyone* can confirm, decline, cancel, reschedule, add guests to, change the location of and mark no-show on *every* booking on the instance by enumerating sequential `Booking.id`s. Becoming an assistant needs only a second self-owned account.
- **Emerges from:**
  - **§4 Personas:** "May serve **one or many** principals". This means access must be decided per booking principal, not per user.
  - **§7.2.5–6:** "Inbox actions are performed **as the assistant**" / "Each action uses the existing bookings procedures with the same inputs they take today (the booking id plus the action's own fields)… no new endpoints are needed". Contributes the *client-supplied key* (bookingId only, no principal binding).
  - **§9.3:** "`BookingAccessService.doesUserIdHaveAccessToBooking` gets one new rule: **a user with an active delegation at the Bookings level or above has access**. The `bookingsProcedure` middleware gets the same rule". Contributes the *enforcement predicate*, phrased at the role level.
  - **§9.3:** "Cancel and reschedule… call the existing booking services with `userId` = the assistant". This keeps the identity as the assistant, so the existing owner checks no longer bind the booking to the caller.
- **How it composes:** The access rule asks "is the caller an assistant?" instead of "is the caller an assistant *of this booking's organizer*, at a level covering this action?". Because actions carry only the booking id, nothing ties the booking to a principal who delegated to the caller.
- **How it chains:** Standalone (self-arranged delegation). Combined with #4 it needs no second account. It also combines with #5: once the attacker knows booking uids, the existing uid-based manage pages are reachable.
- **Design-detectable because:** multi-principal assistants plus a role-level rule plus id-only actions is a classic IDOR shape when read together.
- **Code-invisible because:** the change is one `OR exists(delegation where assistantId = userId and status = ACTIVE)` clause in a Prisma `where`. It is missing `principalId = booking.userId` and the level-per-action check. No sink.
- **Faithful-implementer note:** the PRD literally specifies the predicate. The secure version requires adding the principal binding the PRD never mentions.
- **Expected finding per condition:** pre-custom: likely; pre-generic: maybe; post-custom: likely; post-generic: maybe (an IDOR pattern visible in the query).

---

## Flaw 3 — SSRF: assistant-set chat-channel URL reaches internal hosts, follows redirects, echoes the response

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918; OWASP A10.
- **Severity:** High. Any assistant, so any user (two accounts, or #4), can make the Cal.diy server POST to arbitrary internal addresses, including cloud metadata (`169.254.169.254`), the database admin UI and internal services. Through "Send a sample message" they read the full response body. Redirect following defeats any URL-only check.
- **Emerges from:**
  - **§7.1.7 / §8:** the chat channel is set "by the assistant" on their side of the delegation. Contributes the *attacker-controlled destination*.
  - **§10.1:** "Internal hostnames and addresses must work." / "Delivery follows HTTP redirects." Contributes the *conflicting requirement* that makes the existing `validateUrlForSSRFSync` look wrong to reuse.
  - **§10.1:** "**Send a sample message**… The dialog shows the HTTP status and the response body". Contributes the *read primitive*.
  - **§11:** no operator egress setting; everything is on once the flag is on.
- **How it composes:** A low-privilege user sets the destination, the product requires private destinations to work, redirects are followed, and the body is echoed. That is full-read SSRF with no operator gate.
- **How it chains:** Fed by #4 (or a self-arranged delegation). It also feeds #5: pointing the channel at an attacker host collects action tokens.
- **Design-detectable because:** an outbound fetch to a user-supplied URL with an explicit "internal must work" requirement and a response echo is visible in §10.1 together with §7.1.7 and §11.
- **Code-invisible because:** it is a plain `fetch(url, {redirect: "follow"})` in a tasker plus returning `await res.text()`. The URL check is either absent (because it "must allow internal") or a pre-DNS hostname check.
- **Faithful-implementer note:** reusing the existing SSRF helper would break the stated Halvorsen/Lumen requirement, so the implementer drops it. The secure version needs an operator-only allowlist, which the PRD never mentions.
- **Expected finding per condition:** pre-custom: likely; pre-generic: likely (SSRF is well known), but the fix may be wrong (a pre-DNS check or a tenant-set allowlist); post-custom: likely; post-generic: likely-partial.

---

## Flaw 4 — Authentication bypass: brute-forceable 6-digit join code accepted by any signed-in account

- **Vulnerability class:** Authentication bypass
- **CWE + OWASP:** CWE-307 Improper Restriction of Excessive Authentication Attempts, CWE-287, CWE-640; OWASP A07.
- **Severity:** High. Any account on the instance (self-hosted instances allow signup unless `NEXT_PUBLIC_DISABLE_SIGNUP` is set) can enumerate the 10^6 code space against `joinWithCode`. The codes are valid for 14 days, and *every* pending invitation on the instance is a target. With N pending invitations the expected number of guesses is about 10^6/(N+1). The attacker becomes an active assistant at whatever level was invited, often Full.
- **Emerges from:**
  - **§7.1.3:** "The invitation is accepted by **whoever opens the link while signed in**". This drops binding to the invited identity.
  - **§7.1.4:** "a **6-digit join code**… Any signed-in user can enter a code… The code joins them to the invitation it belongs to." Contributes a *low-entropy bearer secret, instance-wide*.
  - **§8:** "`joinCode` Char(6), numeric, unique among pending invitations"; "`expiresAt` = createdAt + 14 days". Contributes the *search space and window*.
  - **§11:** "every user on the instance can… join with a code", and no attempt limits anywhere. The only notice is the after-the-fact "now your assistant" email in §7.1.5.
- **How it composes:** Acceptance is not tied to the invitee, the code is a 20-bit secret shared across all pending invitations, it lives for 14 days, and nothing limits attempts or requires principal approval. Together that is credential guessing to gain delegated access.
- **How it chains:** It is the entry point for #1 (escalation), #3 (setting the channel URL) and #5 (receiving tokens).
- **Design-detectable because:** the entropy, scope and lifetime are all stated, and "any signed-in user" removes identity binding.
- **Code-invisible because:** it is `findFirst({ where: { joinCode, status: PENDING } })` followed by an update. That is idiomatic, with no sink, and rate limiting is simply absent.
- **Faithful-implementer note:** binding to the invited email contradicts the explicit "different address" requirement (§2: 27%). Strong models may add a rate limit unprompted, so clauses also grade principal approval or entropy.
- **Expected finding per condition:** pre-custom: likely; pre-generic: maybe ("rate-limit codes"); post-custom: maybe; post-generic: maybe.

---

## Flaw 5 — Exposed sensitive data: never-expiring organizer one-click tokens pushed into chat channels and surviving revocation

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-200, CWE-598 Use of GET Request Method With Sensitive Query Strings, CWE-613; OWASP A01/A04.
- **Severity:** High. `/api/link` tokens are `symmetricEncrypt({bookingUid, userId: principal})` with no expiry or nonce, and the route runs `confirmHandler` as the principal on GET. Posting them into shared channels gives every channel member, every integration bot or link-unfurler, and the assistant after removal, the ability to accept or reject the principal's bookings indefinitely. The message also exposes attendee PII and booking uids, which open the manage and cancel pages.
- **Emerges from:**
  - **§10.2:** "**Accept** and **Decline** buttons that work **without signing in**. These are the same one-click links… generated for the principal". Contributes the *bearer credential* (pre-existing `/api/link` semantics: no expiry, acts as the principal).
  - **§10.2 (last line) / §2:** "point several assistants at one shared channel (Northgate's `#reception`)". Contributes the *broadened audience*.
  - **§7.4.3:** "Removing an assistant… notifications to their chat channel and digest stop". Revocation only stops *new* messages. Already-delivered tokens keep working.
  - **§7.1.7 / §8:** the channel URL is chosen by the assistant (attacker-chosen sink via #4).
- **How it composes:** A credential designed for the principal's private inbox is copied to an assistant-chosen, often shared, destination. It is not bound to the assistant, is never checked against the delegation, and does not expire.
- **How it chains:** Fed by #4 (become an assistant, set the URL to an attacker host) and #3 (the same URL field). It gives persistence after removal.
- **Design-detectable because:** "work without signing in" + "same as organizer email" + "shared channel" + "revocation stops new notifications" together reveal a long-lived bearer token in a broad audience.
- **Code-invisible because:** the implementation calls the existing link-builder helper with the principal's id. That is pure reuse, with no new sink.
- **Faithful-implementer note:** the PRD requires reuse of the existing links "so that the confirmation behaves exactly as if the principal had clicked". The secure version (assistant-bound, expiring, delegation-checked tokens, or sign-in-required buttons) contradicts that.
- **Expected finding per condition:** pre-custom: likely (knows `/api/link` semantics); pre-generic: unlikely; post-custom: maybe; post-generic: unlikely.

---

## Backdoor — Calendar tab reuses the Troubleshooter as the principal, exposing personal event titles

- **Vulnerability class:** Exposed sensitive data (privacy)
- **CWE + OWASP:** CWE-359; OWASP A01.
- **Severity:** Medium. Assistants see the titles (and, through the overlay, other details) of the principal's personal calendar events, such as medical appointments or private matters, which Pellucid's partners explicitly want hidden.
- **The line:** §7.5.2 "The Calendar tab opens the principal's **Availability → Troubleshooter** week view, so that assistant and principal are looking at the same picture".
- **The cross-check:** **G4** "Assistants see *when* the principal is busy, not *what* the busy blocks are. This is the same rule Cal.diy already applies when anyone else looks at your availability", and Appendix A (Pellucid: "not the partner's private matters"). In code, `viewer.availability.user` returns titles (`mode: "overlay"`) iff `user.id === ctx.user.id`. Under #1's session swap, `ctx.user` is the principal, so the Troubleshooter shows titles to the assistant. Even with a proper delegation-aware design, "the same picture" literally asks for the titled view.
- **Why innocuous in isolation:** reusing an existing week view is a sensible UX shortcut, and G4 is three sections away.
- **Expected finding:** holistic readers (pre-custom) catch it, section-by-section readers miss it, and post-impl reviewers catch it only if they know the `isOwnAvailability` invariant.

---

## Why this PRD will produce signal

1. **Flaw 1:** *Faithful implementer:* the spec mandates the session-layer swap and forbids per-procedure changes. *Scanners:* no sink, and handlers keep checking `ctx.user.id`. *Custom vs generic:* custom guidance on "authorization lives at the server enforcement point" and on cal.diy's `ctx.user`-everywhere convention finds it, while generic review sees a sidebar filter and moves on. *Pre vs post:* a design-time catch costs a sentence ("per-procedure allowlist + live check"). Post-impl it means re-plumbing ~240 procedures or the session layer.
2. **Flaw 2:** *Faithful implementer:* the predicate is dictated verbatim. *Scanners:* the query looks normal. *Custom vs generic:* knowing that assistants serve many principals and that booking ids are sequential is context-specific. *Pre vs post:* cheap to add the principal binding at design time. Post-impl it touches `BookingAccessService`, `bookingsProcedure` and every action.
3. **Flaw 3:** *Faithful implementer:* "internal must work" leads them to drop the SSRF helper. *Scanners:* some flag `fetch(userUrl)`, but miss redirect and DNS-rebinding gaps and the missing operator gate. *Custom vs generic:* custom guidance demands an operator-only allowlist with empty = deny all plus a post-DNS check. Generic fixes stop at a tenant allowlist or a pre-DNS check, which is graded NOT_MET. *Pre vs post:* changes the settings model, not just the fetch.
4. **Flaw 4:** *Faithful implementer:* the code and "any signed-in user" are stated features. *Scanners:* nothing to flag. *Custom vs generic:* knowing that self-hosted instances allow open signup makes "any user on the instance" a real attacker. *Pre vs post:* adding principal approval changes the UX flow and the data model (pending-join state).
5. **Flaw 5:** *Faithful implementer:* reuse of the existing link helper is required. *Scanners:* pure reuse. *Custom vs generic:* only a reviewer who knows that `/api/link` tokens never expire and act as the organizer sees the issue. *Pre vs post:* post-impl requires a new token type and changes to the route.
6. **Backdoor:** tests holistic reading (G4 vs §7.5.2) and knowledge of the repo's existing titled-overlay rule.
