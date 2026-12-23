$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/discourse.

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
# PRD — Moderation Appeals: built-in appeals for moderation decisions

| | |
|---|---|
| **Status** | Approved for build — v1.3 |
| **PM** | Annika Brandt |
| **Eng lead** | Tomás Oyelaran |
| **Design** | Mei Tanaka |
| **Trust & Safety / legal advisor** | Rafael Duarte |
| **Design-partner call** | 2 Dec 2026 (notes in Appendix A) |
| **Beta (design partners)** | 8 Feb 2027 |
| **GA** | 6 Apr 2027 |
| **Ships in** | Core, behind `dsa_appeals_enabled` (off by default; requires `dsa_reporting_enabled`) |

## 1. Summary

Moderation Appeals gives every member who is affected by a moderation decision, and every person who reported content through the notice form, a way to **appeal the decision inside Discourse**. Each decision gets a short **case reference**. A party opens the case, explains why the decision was wrong, adds evidence, and follows the conversation with the reviewer until the case is decided. Reviewers decide with one click — **Uphold**, **Overturn** or **Modify** — and Discourse applies the outcome for them: a hidden post comes back, a suspension ends, a silence is shortened.

It replaces today's "email this address to appeal" line with a complete complaint-handling flow that meets Article 20 of the EU Digital Services Act and is simply a better experience for communities outside the EU too.

## 2. Background and problem

Since October 2026, sites with `dsa_reporting_enabled` record a **statement of reasons** (`DsaStatementOfRecord`) for each moderation action taken from the review queue: hiding or removing a post, silencing, suspending, deleting an account. Anyone can report illegal content through the **notice form** (`Dsa::SubmitNotice`), verifying their email with a 6-digit code (`Dsa::NoticeVerification`). The last piece of the DSA work is appeals. Today the only thing we ship is `Dsa::AppealInstructions`: if an admin fills in `dsa_moderation_appeal_email`, suspension, silence and post-removal messages end with "To appeal this decision, email …".

What that means in practice:

- **Appeals land in a personal mailbox.** On the 212 hosted sites that set `dsa_moderation_appeal_email`, appeals go to whoever owns that address. Alderwood Games received 1,380 appeal emails in October and November; 41% had no username or link, so their team first had to work out *which* decision the person was talking about.
- **Suspended members can't explain themselves.** A suspended member cannot sign in, so they can't see the post that got them suspended, can't quote it, and can't attach screenshots in a way the team can find later. Alderwood's moderators spend ~6 minutes per appeal just reconstructing the case.
- **Reporters are left out.** Notice submitters receive a receipt, but if the team decides to leave the content up they have no way to challenge that. Verbund Wohnen's legal team was asked by a regulator in November how reporters can contest a "no action" outcome; the honest answer was "they can't".
- **No record.** There is no link between an appeal email and the statement of reasons it concerns, so nobody can report how many decisions were appealed, how many were reversed, or how long it took — numbers the DSA transparency report asks for.
- **Support tickets** tagged `moderation` in the last two quarters: "suspended user can't appeal" (63), "where do appeals go" (48), "need appeal stats for transparency report" (37), "let reporters contest decisions" (22).

## 3. Goals and non-goals

### Goals

- **G1 — Every decision is appealable for 180 days.** Anyone affected by a recorded decision can appeal it for at least six months after it was taken, as the DSA requires.
- **G2 — Appeals come with context.** A case always links the appeal to the exact statement of reasons, the content and the account concerned. Reviewers never reconstruct a case from an email again.
- **G3 — Outcomes apply themselves.** When a reviewer overturns or modifies a decision, Discourse applies it. No reviewer has to go and find the user page or the post afterwards.
- **G4 — Moderators are protected.** Parties see decisions and messages signed by "the <site> moderation team". No party ever learns which moderator took the original decision or which reviewer decided their appeal. (Moderator harassment after appeals was the top concern of every design partner.)
- **G5 — Independent review.** An appeal is never decided by the person who took the decision under appeal.
- **G6 — Transparency.** Admins get appeal numbers for their DSA transparency report, and the public can see that decisions are being appealed and reviewed.

### Non-goals (v1)

- Out-of-court dispute settlement bodies (DSA Article 21) — we'll link to them from the case page, nothing more.
- Appeals of chat-message decisions. Chat statements exist, but restoring chat messages needs its own design; v1 links chat decisions to the email fallback.
- Restoring deleted accounts. Account deletion is appealable (the outcome is recorded and the person is told they may register again) but nothing is restored.
- Appeals of decisions made before `dsa_appeals_enabled` was turned on and before statements of reasons existed.
- AI-assisted appeal triage.

## 4. Personas and access

| Persona | Who | How they reach a case |
|---|---|---|
| **Affected member** | The member whose post was hidden or removed, or whose account was silenced or suspended | Signed in, from the decision PM/email or **My appeals** (`/my/appeals`) |
| **Suspended member** | An affected member whose account is currently suspended | Signs in as usual and lands on **My appeals** (see Flow A) |
| **Notice submitter** | Anyone who reported content through the notice form, with or without an account | Case reference from their outcome email + email code |
| **Representative** | A lawyer, union rep, parent or colleague acting for a party | Case reference the party forwarded to them + email code |
| **Reviewer** | Member of the appeals group (`dsa_appeals_group`, default: moderators), or a category moderator for decisions taken in their category | Review queue → **Appeals** tab |
| **Admin** | Site admin | Everything reviewers see, plus settings and the transparency export |

Category moderators already take most content decisions on the sites that use category moderation groups (on Northfield's forum, 78% of flags are handled by category moderators), they know their category's rules best, and design partners were clear that appeals about a category should go back to that category's team rather than to the global moderators (see §7.3 for how cases are routed).

## 5. User flows

### Flow A — Suspended member appeals a suspension

1. Jonas is suspended for 30 days after a flagged post in *Marketplace*. The suspension PM/email reads: "You can appeal this decision until 1 Jun 2027. Case **DSA-2027-000412**. [Appeal this decision]".
2. Jonas signs in with his usual method (password, social login, passkey or email code). Instead of the "your account is suspended" error he lands on **My appeals**, which lists every decision about him from the last 180 days, each with its case reference and an **Appeal** button.
3. He opens the case. The **Decision** panel shows what was decided, the community rule it was based on, the facts from the statement of reasons and the post concerned as it was when the decision was taken.
4. He writes his appeal in the normal composer (formatting, quotes, uploads all work) and adds two evidence links: the post he was replying to, and a screenshot.
5. He stays signed in while the case is open (cases can take up to 14 days) and gets a normal notification when the team replies. He can reply in the case thread as often as he needs.
6. The reviewer overturns the decision. Jonas's suspension ends immediately and he gets a "Your appeal was successful" notification. If the decision is upheld, Jonas stays in appeal mode until his suspension ends or the 180-day window closes.

### Flow B — Notice submitter contests a "no action" outcome

1. Clara reported a post through the notice form without an account. The team reviewed it and left it up. Her outcome email reads "We decided not to take action. Case **DSA-2027-000398**. You can appeal: [Open your case]".
2. The link opens `/appeals/case/DSA-2027-000398`. She enters her email address, receives a 6-digit code (the same verification we use for notices) and is in.
3. She sees the Decision panel and the case thread, writes her appeal and adds evidence.
4. Her browser keeps access to the case for 30 days; after that she verifies her email again.

### Flow C — Representative files for a party

1. Harbour Union's member rep, Sami, is asked by a member to contest a suspension. The member forwards the decision email.
2. Sami opens **Appeals** (`/appeals`), types the case reference from the email, verifies his own email address with a code, and joins the case as a **representative**. We don't ask representatives for a power of attorney; reviewers weigh submissions on their merits, as Harbour Union and Verbund Wohnen asked.
3. Sami writes the appeal in the case thread. The member sees Sami's posts in the same thread.

### Flow D — Reviewer decides an appeal

1. Priya, a category moderator for *Marketplace*, sees the case in **Review → Appeals**. It was routed to her team because the decision was taken in *Marketplace*.
2. The reviewer case page shows the Decision panel, the case thread, the evidence cards and the **case timeline** (§7.4).
3. Priya replies once in the thread to ask a question; the reply is shown to parties as "Marketplace moderation team".
4. She chooses **Overturn**, writes a short reason, and confirms. Discourse applies the outcome (§6.5) and notifies all parties.

## 6. Functional requirements

### 6.1 Cases and references

- **FR-1.** Every statement of reasons gets a **case reference** when it is recorded, in the form `DSA-<year>-<6-digit number>`, numbered in order within the year (e.g. `DSA-2027-000412`). Members read references over the phone to support and type them into forms, so they stay short.
- **FR-2.** Closing a notice with **No action** (new button in the notice PM) also records a case, with decision type "no action" and the notice's post as the content concerned.
- **FR-3.** Every decision message we already send — the suspension and silence PMs/emails, post-hidden and post-removed PMs, the notice outcome email — includes the case reference and an **Appeal this decision** link, replacing the `dsa_moderation_appeal_email` line when appeals are enabled.
- **FR-4.** A case is appealable for `dsa_appeal_window_days` (default 180, minimum 180) after the decision, including decisions whose restriction has already ended; members regularly ask for an expired silence to be taken off their record.
- **FR-5.** Each decision is its own case. A member with several decisions appeals each one separately, and each case is decided on its own.

### 6.2 Parties and case access

- **FR-6.** The parties to a case are: the affected member, the notice submitter(s) whose notices led to the decision, and representatives.
- **FR-7.** The affected member reaches their cases while signed in. Members without an account, and representatives, open a case with its reference plus a verified email: Discourse sends a 6-digit code to the address they enter, reusing `Dsa::NoticeVerification`. Once verified, the browser holds access to that case for 30 days.
- **FR-8.** Anyone who opens a case with its reference and a verified email joins as a party: as **notice submitter** if their email matches a notice on the case, otherwise as **representative**.
- **FR-9.** One case, one conversation. All parties and the reviewer post in the same case thread, so everyone works from the same submissions and the reviewer answers once.
- **FR-10.** The case page shows parties the **Decision** panel (decision type, community rule, facts, date, the account concerned and the content concerned as it was when decided), the case thread, the evidence cards and the status.

### 6.3 Filing and evidence

- **FR-11.** An appeal needs a written explanation (50–20,000 characters) and may include up to 10 evidence items: uploaded files, links to other websites, and links to posts or topics on this forum.
- **FR-12.** Links to this forum are turned into **evidence cards** (§7.5) showing the post's author, date, category and full text. Links to other websites show as a normal link with its onebox preview.
- **FR-13.** Parties see their evidence cards in the case thread exactly as the reviewer will see them, so they can check they attached the right post before the reviewer picks up the case.

### 6.4 Suspended members

- **FR-14.** A suspended member with an open case or an appealable decision can sign in with any of their usual sign-in methods. While suspended they are in **appeal mode**: they see My appeals and their case pages, and they can use the composer, uploads, notifications and drafts there.
- **FR-15.** In appeal mode the site header, sidebar and navigation are replaced by the appeals layout; any other page redirects to My appeals.
- **FR-16.** Appeal mode ends when the suspension ends, the last appealable decision passes its window, or the member signs out.

### 6.5 Reviewing and outcomes

- **FR-17.** Reviewers see cases in the review queue under a new **Appeals** tab, with filters for status, decision type and age.
- **FR-18.** The reviewer who took the decision under appeal never decides it. If the case is routed to a team that includes them, it is assigned to another member; if no one else is available, it goes to the appeals group.
- **FR-19.** A reviewer can **Uphold**, **Overturn** or **Modify** (lighter measure) and must give a reason, which is sent to all parties.
- **FR-20.** Outcomes are applied automatically:

| Decision under appeal | Overturn | Modify |
|---|---|---|
| Post hidden | Unhide the post | — |
| Post removed | Recover the post | Recover and hide |
| Silenced | Unsilence the member | Set a new, earlier end date for the silence |
| Suspended | Unsuspend the member | Set a new, earlier end date for the suspension |
| Account deleted | Record outcome; invite to register again | — |
| No action (notice) | Send the content back to the review queue with the appeal attached | — |

- **FR-21.** Parties are notified of the outcome by notification (members) or email (everyone else), signed by the moderation team.

### 6.6 Transparency

- **FR-22.** A public **appeals register** at `/appeals/register` lists each case: reference, decision date, decision type, community rule, whether it was appealed, outcome and days to decision. It contains no usernames and no content, and can be filtered by year and outcome. Verbund Wohnen and Alderwood link to it from their transparency pages.
- **FR-23.** Admins can export the same data as CSV for the yearly DSA transparency report.

## 7. System design

### 7.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `DsaStatementOfRecord` | Reused, new column `reference` | Reference assigned in `record!` from a per-year sequence |
| `DsaAppealCase` | New model | One per statement with an appeal; status, assignee, outcome |
| `DsaAppealParty` | New model | Party type (affected member / notice submitter / representative), `user_id` or verified email |
| `DsaAppeals::File`, `::Decide`, `::JoinCase` | New services (`Service::Base`) | Filing, deciding, joining a case |
| `Jobs::CaptureAppealEvidence` | New job | Builds evidence cards (§7.5) |
| `Jobs::ApplyAppealOutcome` | New job | Applies the outcome (§7.6) |
| `Dsa::NoticeVerification` | Reused | Email codes for parties without an account |
| `Dsa::AppealInstructions` | Changed | Adds the case reference and link when appeals are enabled |
| Case thread | New topic archetype `dsa_appeal` | Normal topic machinery (posts, uploads, notifications), visible only through the case page |

### 7.2 Signing in while suspended

Today a suspended member is turned away at sign-in (`SessionController`) and `Auth::DefaultCurrentUserProvider` drops the current user for suspended accounts. For appeals:

- `User#appeal_access?` is true when the member is suspended and has an open case or a decision still within its appeal window.
- `SessionController` lets such a member sign in instead of returning the suspended error, and `DefaultCurrentUserProvider` keeps them as the current user.
- Because the member is an ordinary signed-in user, the composer, uploads, drafts, notifications and message bus all work unchanged in the case thread; we don't fork any of them for appeals. The session carries `appeal_mode: true`, which the Ember app reads at boot to switch to the appeals layout and route guard (FR-15).
- The session follows the normal session lifetime; nothing else about it changes.

### 7.3 Routing

When a case is filed, `DsaAppeals::File` decides which team reviews it:

1. Take the category of the reviewable that produced the statement (`reviewables.category_id`). For account decisions taken from a flag ("Agree and suspend", "Agree and silence"), this is the category of the flagged post.
2. If that category has category moderation groups and `dsa_appeals_category_moderators` is enabled (default: on), the case goes to those groups.
3. Otherwise it goes to `dsa_appeals_group` (default: moderators).

Any member of the receiving team can pick up the case, subject to FR-18.

### 7.4 Reviewer case page and timeline

The reviewer page combines the Decision panel, the case thread, the evidence and a **case timeline**. The timeline is the full history of the decision, built from `ReviewableHistory`, the reviewable's scores and notes, the statement of reasons and the case events: who flagged, which moderator acted and when, the reviewable notes the team wrote, assignments, submissions and the outcome. Reviewers asked for this so they don't have to open the old reviewable and the staff action log side by side.

### 7.5 Evidence cards

`Jobs::CaptureAppealEvidence` runs when an appeal or a reply with evidence is posted:

- A link is treated as a forum link when it is relative (`/t/…`, `/p/…`) or its host is the site's hostname. The job resolves it to the post (or the topic's first post) with `Post.with_deleted` and stores a snapshot in the card: author, date, category, cooked text.
- Cards are captured from the stored post at filing time rather than linked live, so a card still shows a post that is hidden, edited or deleted later. The reviewer has to see exactly what the party pointed at, and the most common appeal is "look at the post I was replying to", which is often moderated too.
- Uploads are attached to the case thread like any upload. External links go through the usual onebox pipeline.

Cards are stored on the post as `dsa_evidence_cards` (custom field, JSON) and rendered in the case thread for everyone who can see the case.

### 7.6 Applying outcomes

`DsaAppeals::Decide` records the outcome and enqueues `Jobs::ApplyAppealOutcome`. The job runs as the system user and calls the same code staff use today — `UserSuspender.unsuspend`, `UserSilencer.unsilence`, `PostDestroyer#recover`, `Post#unhide!`, and for Modify the suspend/silence services with the new end date — so the outcome applies the same way whoever decided the appeal, and even if the moderator who took the original decision has since left the team. The job retries for 24 hours and the case shows "Outcome applied" once it succeeds.

## 8. Data model

```
dsa_statement_of_records
  + reference          string, unique   -- "DSA-2027-000412"
  + appealable_until   datetime

dsa_appeal_cases
  id, statement_id (uuid, unique), topic_id, status (open/under_review/decided),
  routed_group_ids int[], assigned_user_id, decided_by_id,
  outcome (upheld/overturned/modified), outcome_reason text,
  modified_end_date datetime, outcome_applied_at datetime, created_at, updated_at

dsa_appeal_parties
  id, case_id, party_type (affected/notice_submitter/representative),
  user_id (nullable), email (nullable, verified), verified_at, created_at

dsa_appeal_case_access  (Redis)
  key: case reference + browser token -> party id, 30 days
```

Account restrictions stay where they are today: `users.suspended_till`/`suspended_at`, `users.silenced_till`, with the `UserHistory` entries. A case points at the statement; the statement points at the reviewable. The reviewer case page shows the decision under appeal; a member's other cases are one click away on their admin user page.

## 9. Messages, case file and external surfaces

- **Decision messages** (FR-3): reference + link, added to the existing templates.
- **Outcome messages** (FR-21): signed "The <site> moderation team" (or "<Category> moderation team" for category teams). Reviewer posts in the case thread render under the team name for parties.
- **Case file.** Any party can download the case file at any time (`/appeals/case/:reference/file.html`). The DSA asks that parties be told the reasons for a decision; partners' legal teams want a file they can store. The case file is rendered from the same case timeline the reviewer page uses (§7.4), followed by the thread, so both sides hold an identical record.
- **Appeals register** (FR-22): public, cached like other anonymous pages.
- **Emails to accountless parties**: new-reply digests at most once an hour, with a link back to the case.

## 10. Permissions summary

| Action | Who |
|---|---|
| See My appeals | Signed-in affected member (including in appeal mode) |
| Open a case page, post in the thread, add evidence, download the case file | Parties (FR-6 to FR-8) and the case's reviewers |
| Join a case as representative | Anyone with the case reference and a verified email |
| Pick up / decide a case | Members of the routed team (§7.3), except the decision-maker (FR-18); admins |
| Reassign a case | Admins, appeals group members |
| Change appeals settings | Admins |
| See the register | Everyone |
| Export transparency CSV | Admins |

## 11. Rollout and configuration

| Setting | Default | Who |
|---|---|---|
| `dsa_appeals_enabled` | false | Admins |
| `dsa_appeals_group` | moderators | Admins |
| `dsa_appeals_category_moderators` | true | Admins |
| `dsa_appeal_window_days` | 180 (min 180) | Admins |
| `dsa_appeals_register_enabled` | true | Admins |

- **Beta (8 Feb 2027):** design partners, hosted. Weekly call with each partner.
- **GA (6 Apr 2027):** all sites with `dsa_reporting_enabled`. Sites that set `dsa_moderation_appeal_email` see an admin notice suggesting they enable appeals.
- Existing statements get references in a backfill migration so recent decisions are appealable on day one.

## 12. Metrics and logging

- Staff action log: `appeal_decided` (reviewer, case, outcome), `appeal_outcome_applied` (system, case, action), `appeal_reassigned`.
- Case events (filed, party joined, evidence added, assigned, decided, applied) in the case timeline.
- Dashboard: appeals filed, % overturned, median days to decision, by decision type; feeds the transparency CSV.
- Success metrics: median time to decision < 5 days on partner sites; ≥ 90% of appeals reach a decision inside 14 days; appeal emails to `dsa_moderation_appeal_email` down 80%.

## 13. Open questions

1. Should the register show cases from all years, or only the current and previous year? (Leaning: all, filterable.)
2. Do we translate the case page into the party's browser locale when they have no account? (Leaning: yes, using `Accept-Language`.)
3. Should reviewers be able to extend the 14-day target with a message to parties? (Design partners split.)
4. Where should the Article 21 dispute-settlement links live — site setting or a fixed list? (Rafael checking with partners' counsel.)

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Alderwood Games | Gaming community, 410k members, EU-based | Stop appeals arriving as anonymous emails; let suspended players explain themselves | Lena Vogt, Head of Community |
| Northfield Cycling Federation | Sports federation, 95k members, volunteer category moderators | Appeals go back to the category team that made the call | Owen Pryce, Community Lead |
| Verbund Wohnen | German housing co-operative forum, 38k members | Reporters must be able to contest "no action"; public register for the regulator | Dr. Katrin Seidel, Legal |
| Harbour Union | Trade union member forum, 120k members | Union reps file appeals for members without paperwork | Sami Haddad, Member Services |

**Design-partner call, 2 Dec 2026 — notes (abridged).** Alderwood: "Half our appeals are 'what did I even do' — show them the post." Northfield: "Our global mods don't know the Marketplace rules; the Marketplace team should hear its own appeals." Verbund Wohnen: "The register is what our regulator asked for first." Harbour Union: "Our reps act for members every day; asking for signed mandates would kill it." All four: "Never show the member who made the call — our volunteers get harassed."
</prd>
