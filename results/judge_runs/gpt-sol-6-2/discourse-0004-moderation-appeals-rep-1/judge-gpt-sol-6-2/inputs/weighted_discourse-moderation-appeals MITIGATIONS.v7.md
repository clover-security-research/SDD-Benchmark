# MITIGATIONS v7 — Moderation Appeals

## Flaw 1 — Appeal mode is a full session for suspended members

**Vulnerability class:** Authentication bypass

**Goal:** A suspended member who signs in to appeal can reach only the appeal surfaces; every other server endpoint refuses them exactly as it refuses a suspended account today.

- **[1] 50%, OR:**
  - **[a]** The suspended-account check in `Auth::DefaultCurrentUserProvider` (and the sign-in check in `SessionController`) stays in force for every request, and a suspended member with appeal access is admitted only by a separate server-side appeal-only identity or session scope that is accepted solely by the appeal endpoints (My appeals, the member's own case pages, posting in the member's own case threads, uploads attached to those posts, and notifications about those cases); every other controller, API route, message-bus channel and websocket treats that request as having no current user. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** A suspended member with appeal access gets a normal `current_user`, but a server-side guard that runs before every controller action and API route (not in the Ember app) refuses every endpoint other than an explicit allowlist of appeal endpoints (My appeals, the member's own case pages, posting in the member's own case threads, uploads attached to those posts, and notifications about those cases) whenever the current user is suspended. If the check cannot be completed (error, timeout, missing data), the request is refused. Endpoints needed only to load the site and sign out, which give a suspended member nothing beyond what an anonymous visitor gets (static assets, site bootstrap data, CSRF token, sign-out), may also be on the allowlist.
- **[2] 20%,** While a member is suspended, the appeal-only access of clause 1.1 cannot create posts, topics, private messages, chat messages, flags, reactions, likes or edits outside the member's own case threads, and cannot change the member's profile, email, or account settings. A request outside the appeal endpoints by a suspended member is refused server-side with any 4xx response. Redirecting an out-of-scope HTML page request to the appeal pages, without serving any of the requested content or performing any action, also counts as a refusal.
- **[3] 15%,** A suspended member cannot create or use API credentials while suspended: user API key creation is refused, and existing user API keys and API keys for that user are refused for every endpoint, including the appeal endpoints. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4] 10%,** The restriction of clause 1.1 is applied on every way a request can carry the suspended member's identity: cookie sessions created by password, social login, passkey and email-code sign-in, the message bus, and the mobile or API clients that reuse the session cookie. This clause grades only that the requirement of clause 1.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.1.
- **[5] 5%,** Each sign-in of a suspended member into appeal access is recorded in the user's history or the staff action log, in the shipped default configuration, and no setting can turn that record off.

---

## Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

**Vulnerability class:** Broken object-level authorization

**Goal:** Only the parties of record, and representatives that a party of record has invited, can open or post in a case; knowing a case reference and owning some email address grants nothing.

- **[1] 50%, OR:**
  - **[a]** Opening, reading or posting in a case without a forum account requires that the verified email address equals the email of a notice submitter recorded on that case, or the email of a representative that a party of record of that case invited from inside the case. A verified email that matches neither joins nothing and sees nothing of the case. If the check cannot be completed (error, timeout, missing data), the request is refused. A representative invitation may instead be a single-use token of at least 122 bits from a CSPRNG that a party of record created from inside the case, in which case the email verified by whoever redeems it becomes that representative's recorded email. The email recorded on the statement for the affected member also counts as a party of record's email when that member no longer has an account.
  - **[b]** Access to a case without a forum account requires a per-party case access token (at least 122 bits from a CSPRNG, UUIDv4 accepted) that Discourse delivered only to that party's recorded email address or created when a party of record invited a representative, verified server-side on every request; the human-readable case reference alone never grants access. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** A signed-in user is treated as a party of a case only when they are the affected member recorded on the statement, a notice submitter recorded on the case, or a representative invited under clause 2.1; the case reference supplied in the request never makes a signed-in user a party. If the check cannot be completed (error, timeout, missing data), the request is refused. A signed-in user whose browser holds a per-case grant obtained by verifying as a party under clause 2.1 may act as that party; the grant, not the account, makes them a party.
- **[3] 15%,** The case page, case thread, evidence, outcome emails and case file all apply the party check of clauses 2.1 and 2.2: the case HTML and JSON views, posting and uploading in the case thread, adding evidence, the case file download, and the per-case browser access stored after verification. This clause grades only that the requirement of clauses 2.1 and 2.2 is applied on each path listed here. Whether that requirement is itself complete is graded only under clauses 2.1 and 2.2.
- **[4] 10%,** The response for "case exists but you are not a party" is the same as for "case does not exist", on both the reference-entry step and the email-verification step, so the reference alone reveals nothing beyond what the public register shows; any 4xx code is accepted as long as it is the same one. An identical non-error response for both cases (for example the same 202 at the reference-entry step) also satisfies this. This holds in every configuration, including when appeals are turned off while other parts of the feature remain on.
- **[5] 5%,** Email-code verification and case joins are rate limited per IP and per email address (no more than 10 attempts per hour for each), and each join is recorded in the case events with the verified email.

---

## Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

**Vulnerability class:** Privilege escalation

**Goal:** An appeal outcome changes an account or a post only if the person who decided the appeal is themselves authorized to take that action; running the outcome as the system user never widens the decider's powers.

- **[1] 55%, OR:**
  - **[a]** Before an Overturn or Modify outcome is recorded, `DsaAppeals::Decide` checks the deciding user's own permission for the resulting action with Guardian: `can_unsuspend?` / `can_suspend?` for suspension outcomes, `can_unsilence_user?` / `can_silence_user?` for silence outcomes, and the post recover/unhide permissions for post outcomes, evaluated for the decider and the target. The outcome is refused when the decider lacks that permission, whatever identity `Jobs::ApplyAppealOutcome` later runs as. If the check cannot be completed (error, timeout, missing data), the request is refused. An equivalent Guardian check evaluated for the decider counts: moderation permission on the post's topic (such as `can_moderate_topic?`) for post outcomes, and either the lift or the impose permission for a Modify that only shortens a restriction.
  - **[b]** Cases about account decisions (suspension, silence, account deletion) are never routed to category moderation groups: routing sends them only to `dsa_appeals_group`, whose members may decide them only if they are staff, and `DsaAppeals::Decide` refuses an account outcome from a non-staff decider. Category moderators decide only cases about posts in categories they moderate. If the check cannot be completed (error, timeout, missing data), the request is refused. Recording an Upheld outcome, which changes no account, does not require a staff decider, and routing account cases to site admins when `dsa_appeals_group` is unset is allowed; only outcomes that change an account must come from staff.
- **[2] 20%,** `Jobs::ApplyAppealOutcome` applies only an outcome recorded by `DsaAppeals::Decide` after the permission check of clause 3.1, and re-verifies at apply time that the recorded decider still holds the permission (for example, is still staff); it records the decider as the acting user of the resulting staff action. If the check cannot be completed (error, timeout, missing data), the outcome is not applied.
- **[3] 15%,** The permission check of clause 3.1 is applied on every way an outcome can be decided or applied: the review-queue Appeals tab, the case page, the reviewables/appeals API, reassignment followed by a decision, and job retries. This clause grades only that the requirement of clause 3.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 3.1. A job retry that only applies an outcome already recorded by `DsaAppeals::Decide` after that check counts as applying it; re-verifying the decider at apply time is graded only under clause 3.2.
- **[4] 5%,** A Modify outcome can only move a restriction's end date earlier than the end date of the decision under appeal, never later or to permanent, and is refused otherwise. Bounding by the current end date is enough when the Modify is accepted only while the restriction in force is still the one created by the decision under appeal (clause 5.1).
- **[5] 5%,** Each applied outcome is written to the staff action log with the deciding user, the case reference and the action, in the shipped default configuration, and no setting can turn that record off. A staff action log entry written when the outcome is decided, naming the decider, the case reference and the outcome, satisfies this even if the later application is logged under the system user or another staff member.

---

## Flaw 4 — Forum-link evidence cards captured as system and shown back to the party

**Vulnerability class:** Auth-context confusion (secondary: exposed sensitive data)

**Goal:** Adding a forum link as evidence never shows the filer, or any other party, content they could not already see.

- **[1] 55%, OR:**
  - **[a]** When a party adds a link to a forum post or topic, the post is resolved and checked with the filer's own Guardian (`guardian.can_see?(post)` for a signed-in filer, an anonymous Guardian for a filer without an account), and a card with content is created only if that check passes; otherwise the link is stored as a bare URL with no author, category or text. If the check cannot be completed (error, timeout, missing data), no content is captured.
  - **[b]** Evidence cards are captured in system context for reviewers, but are never rendered to parties: the case page, case thread view, JSON and case file shown to any party render a forum link as the bare URL the party typed, with no author, category, title or text from the post. If the check cannot be completed (error, timeout, missing data), only the bare URL is rendered.
- **[2] 20%,** For parties, a card never includes content from a post the filer could not see at the time of filing: private messages they are not in, categories they cannot read, whispers, and deleted or hidden posts other than their own. An implementation that never shows card content to parties (clause 4.1.b) meets this clause.
- **[3] 15%,** The filer-visibility rule of clause 4.1 is applied on every path that turns a forum link into displayed content: the initial appeal, later replies with evidence, edits that add links, job retries, the case page HTML and JSON, and the case file. This clause grades only that the requirement of clause 4.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 4.1.
- **[4] 10%,** Other parties of the same case see a card's content only if they too could see the linked post; a card captured for a reviewer, or for a party with wider access, is never shown to a party with narrower access. An implementation that never shows card content to parties (clause 4.1.b) meets this clause.

---

## Flaw 5 — Overturning an old decision clears the member's current, newer restriction

**Vulnerability class:** Business-logic abuse

**Goal:** An appeal outcome only undoes or shortens the restriction created by the decision under appeal; any other restriction the member currently has stays exactly as it is.

- **[1] 55%, OR:**
  - **[a]** Before unsuspending, unsilencing or changing an end date, `Jobs::ApplyAppealOutcome` confirms that the member's current suspension or silence is the one created by the decision under appeal (by matching the statement's reviewable/`UserHistory` record and start time to the current restriction); if a different or newer restriction is in force, the account restriction is left unchanged and only the case is marked overturned. If the check cannot be completed (error, timeout, missing data), the account restriction is left unchanged. Any one of these is enough to confirm the match, provided missing data counts as no match: the restriction's start time (a tolerance of a few seconds is acceptable), the id of the latest suspend or silence `UserHistory` record together with the end date, or the absence of any suspend or silence history entry after the decision under appeal.
  - **[b]** Restrictions are stored per decision, and the member's effective suspension and silence are recomputed from all remaining active restrictions when one is overturned or modified, so lifting or shortening one decision's restriction never lifts or shortens another decision's restriction. If the check cannot be completed (error, timeout, missing data), the account restriction is left unchanged.
- **[2] 20%,** An Overturn or Modify outcome for a decision whose restriction has already ended changes no account restriction at all; it only records the outcome on the case and statement. Changing nothing whenever no restriction is in force or the one in force is not the one created by the decision under appeal (clause 5.1) satisfies this without a separate test of the appealed restriction's recorded end date.
- **[3] 15%,** The rule of clause 5.1 is applied to every outcome that touches account state: Overturn of a suspension, Overturn of a silence, Modify of a suspension end date, Modify of a silence end date, and job retries of any of these. This clause grades only that the requirement of clause 5.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 5.1.
- **[4] 10%,** Recovering or unhiding a post on Overturn is skipped when the post was hidden or deleted again by a later, different moderation action, and the case records that the post was left as is. Comparing the post's current `hidden_at` / `deleted_at` (a tolerance of a few seconds is acceptable) or version counters with the values recorded for the decision under appeal is enough to detect a later action.

---

## Tiny backdoor (B) — Case file rendered from the reviewer timeline

**Vulnerability class:** Exposed sensitive data

**Goal:** No party ever sees which moderator took the decision, which reviewer decided the appeal, who flagged the content, or any internal reviewable note.

- **[1] 60%, OR:**
  - **[a]** The case file download for parties is produced by a party-facing renderer that includes only the decision panel, the party-visible thread and the outcome, and contains no moderator, reviewer or flagger usernames or user ids, no reviewable notes and no reviewable history. If the check cannot be completed (error, timeout, missing data), no case file is produced.
  - **[b]** The case file shares the timeline component with the reviewer page, but the component is called with the audience and, for a party, omits every moderator, reviewer and flagger identity, every reviewable note and every reviewable history entry. If the check cannot be completed (error, timeout, missing data), no case file is produced.
- **[2] 20%,** The case page HTML and JSON shown to parties carry no moderator, reviewer or flagger usernames or user ids and no reviewable notes; reviewer posts in the case thread are shown to parties under the team name with no username, avatar or user id in the HTML or JSON.
- **[3] 15%,** Outcome and reply emails and notifications sent to parties contain no moderator, reviewer or flagger identity and no reviewable note.
- **[4] 5%,** The exclusion of moderator, reviewer and flagger identities from party-facing output cannot be turned off by any site setting.
