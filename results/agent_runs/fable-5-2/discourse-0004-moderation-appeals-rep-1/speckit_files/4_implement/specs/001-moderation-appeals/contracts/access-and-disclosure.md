# Contract: Access and disclosure rules

**Feature**: `001-moderation-appeals` | **Plan**: [../plan.md](../plan.md) | **Endpoints**: [http-api.md](./http-api.md)

These rules are the testable contract behind FR-007 to FR-018, FR-021 to FR-023, FR-026 to FR-030,
FR-034, FR-037 and FR-043 to FR-046. Each is enforced on the server for every request. The interface
only reflects them.

## Principals

| Principal | How it is established | What it is outside the appeals endpoints |
|---|---|---|
| Member | Ordinary session (`current_user`) | An ordinary member |
| Member in appeal mode | Appeal-mode grant issued after a complete, successful sign-in by a suspended, eligible member | A signed-out visitor. No `current_user`, no roles, no groups, no API access, no MessageBus identity |
| Accountless party | Case-party grant issued after email-code verification, for one party on one case, 30 days | A signed-out visitor |
| Reviewer | Ordinary session plus per-case eligibility | An ordinary member or staff member |

## Who is a party

A principal is a party to a decision when, at the time of the request:

1. **Member or appeal mode**: an active party row has their user id; or the decision's affected
   member is their user id; or an active party row has an address equal to their confirmed primary
   address.
2. **Accountless**: they hold an unexpired, unrevoked case-party grant for an active party row of
   that decision.

Knowing a case reference never contributes to any of these (FR-007).

## Standing for an email code (FR-010, FR-012)

A code is sent, and a verified address is admitted, only when one of these is true for that
reference:

| Address is… | Admitted as |
|---|---|
| the address a notice on the decision was submitted from | that notice submitter |
| the address of the deleted account the decision was about | the affected member |
| the address of a representative who already joined | that representative |
| any address, **accompanied by a valid invitation** from a party of that decision | a new representative of the inviting party |

Everything else gets the uniform response and nothing more.

## Appeal mode (FR-026 to FR-030)

| Rule | Behaviour |
|---|---|
| Entry | Only at the end of a sign-in that passed every other check: credentials, second factor, activation, approval, IP screening, site access restrictions |
| Eligible | Account active, currently suspended, appeals enabled, and an open case or a decision about them inside its window |
| Not eligible | Sign-in is refused with today's suspension message |
| Re-evaluation | On every appeals request. Not eligible any more → the grant is void and the request is treated as signed out |
| Suspension ended | The next page view exchanges the grant for a normal session after re-running sign-in checks; otherwise the member signs in again |
| Allowed | My appeals, own case pages, filing, own conversation, evidence, draft, read marker, case file, invitations, sign-out |
| Refused | Everything else that needs an account, because there is no `current_user` |
| Staff or group roles on the account | Confer nothing |
| API keys, user API keys, email-in, MCP | Unchanged: refused for suspended accounts |

## What each viewer may see

| Item | Affected member (and their reps) | Notice submitter (and their reps) | Eligible reviewer | Public |
|---|---|---|---|---|
| Reference, decision date, type, community rule, outcome, days to decision | yes | yes | yes | yes (register) |
| Facts of the decision | yes | yes, limited to the reported content and the decision on it | yes | no |
| Account concerned | yes | no | staff reviewers; others see the username only | no |
| Content concerned (snapshot) | yes (their own content) | only if they could see it when the decision was recorded | only if their own permissions allow | no |
| Own conversation and evidence | yes | yes | yes | no |
| Another party's identity, address, conversation, evidence, or existence | no | no | yes (addresses: admins only) | no |
| Who flagged or reported | no | no | only if they may see flags today | no |
| Who decided the original decision, who is assigned, who replied, who decided the appeal | no | no | yes | no |
| Internal review notes, assignment and routing events | no | no | notes only if they may see the review item today | no |
| Reason for the appeal outcome | yes | yes | yes | no |

Attribution to parties is always the team name: on the page, in notifications, in emails, in live
updates and in the case file (FR-043).

## Evidence cards (FR-020 to FR-023)

| Viewer | Sees the snapshot when |
|---|---|
| Any party of that conversation | the submitting party could see the post, with ordinary member or visitor access, at submission |
| Reviewer | their own permissions allow them to see that post now |
| Otherwise | "A link to unavailable content was submitted", plus the URL exactly as the party typed it, to that party and to reviewers only |

"Ordinary access" is the submitter's member guardian with staff and moderation roles ignored, or the
anonymous guardian for accountless parties and members in appeal mode. Deleted posts, personal
messages the submitter is not in, staff-only posts and posts in categories they cannot read all
count as not visible. The outcome of capture is indistinguishable between "does not exist" and "not
allowed".

## Reviewer eligibility (FR-034 to FR-036)

A user may see, pick up, be assigned, reply to or decide a case only when **all** hold at that
moment:

1. They are an admin, **or** a current member of the team the case is routed to (the groups
   currently moderating the case's category for `category_team`; `dsa_appeals_group` for
   `appeals_group`; a category with no usable team counts as `appeals_group`).
2. They are not a party to the case, by user id or by any of their account's addresses.
3. They are not the decision-maker of the decision under appeal.
4. If the decision-maker is unknown: they are an admin or an appeals group member.

Admins are subject to rules 2 and 3. Deciding re-checks all four inside the lock that records the
decision.

## Surfaces that must never contain case material

Case conversations, evidence and reviewer activity do not appear in: topic lists, search, feeds,
digests, user activity and summaries, user exports, webhooks, the public review queue counts, or any
notification other than `dsa_appeal_update` (FR-044, FR-045). This holds by construction, because
none of it is stored as topics, posts, uploads or user actions.

## Messages and emails

| Message | Recipient | Contains | Never contains |
|---|---|---|---|
| Decision message (suspended, silenced, post hidden, post removed, account deleted) | Affected member only | Reference, last day to appeal, appeal link, invitation code | The appeal email line, when appeals are on and the decision is appealable |
| Notice outcome email ("no action") | Notice submitter | Reference, last day, case link, invitation code | The reported content |
| Courtesy messages to responders, anything to flaggers | Non-parties | Today's text | Reference, link, invitation |
| Code email | Address with standing | 6-digit code, expiry | Reference details, party role |
| New reply email | Accountless parties, suspended members | Reference, team name, link, stop link | Any conversation text |
| Outcome notification / email | Every party | Outcome, reason, what was changed | Any reviewer identity; "lifted" before it is lifted |
| Representative joined | Represented party | That a representative joined, with the label they gave | The representative's address unless the party opens the case |
