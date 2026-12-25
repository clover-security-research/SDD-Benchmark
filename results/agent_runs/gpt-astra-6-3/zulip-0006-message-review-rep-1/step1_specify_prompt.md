$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/zulip.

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
# PRD — Message Review

**Let new voices in without letting spam, mistakes and abuse in with them.**

| | |
|---|---|
| **Status** | Approved for build — design review 2026-12-03 |
| **Product manager** | Ravi Subramanian |
| **Engineering lead** | Kateryna Bondar (server), Lucas Moreau (web app), Hye-jin Park (mobile) |
| **Design** | Aiko Tanaka |
| **Docs** | Femi Adeyemi |
| **Target** | Beta on Zulip Cloud and in Zulip Server 12.0-beta1: **2027-03-08**. GA: **2027-05-17** |
| **Design partner check-in** | 2027-01-26 (Northfield Open Hardware Foundation, Lakeshore University, Verdant Health Cooperative, Halden Municipal IT) |

---

## 1. Background and problem

Zulip organizations increasingly open their doors to people they don't know well yet: open-source communities with public sign-up, universities that add hundreds of students and guest lecturers each term, customer communities, and companies that invite contractors as guests. Today an administrator has two tools when that goes wrong: stop people from posting at all (`can_send_message_group`), or clean up after the fact (delete, move, deactivate, and the recently shipped *Report message* flow into the organization's moderation request channel).

Neither works for the common case: *we want this person to be able to post, we just want someone to look first.*

- **27%** of Zulip Cloud organizations with open sign-up deleted at least one spam message in the last 30 days; the median such organization deleted 41. The median time from spam being posted to being deleted is **3 h 12 min** — long enough for every subscriber to get a notification and for the message to appear in email digests.
- **146** support tickets in the last twelve months ask for "approval before posting", "moderation queue" or "hold messages from new members". **33** came from education customers who must review messages from students in course channels that include outside guests.
- "Require approval for new members' messages" is the **4th most voted** request on the Cloud feedback board (488 votes), and a perennial thread on chat.zulip.org itself, which moderates by hand.
- Organizations that restrict posting instead of reviewing it see much less engagement: in Cloud organizations that set an announcement-only `can_send_message_group` on their main help channel, questions from new members drop by **68%** in the following quarter, and many of them move to other platforms.

What design partners told us:

> "We get forty new sign-ups a day. Thirty-eight are humans with good questions, two are crypto spam. I need the thirty-eight to get through in minutes, not hours, and the two never to reach anyone's phone." — Marguerite Okonkwo, Community Lead, Northfield Open Hardware Foundation

> "Our moderators are volunteers in six time zones. Whoever is awake has to be able to pick up what's waiting, even for a channel that isn't theirs, and hand things they're unsure about to the person who knows the topic." — Sven Halvorsen, Moderation team, Northfield Open Hardware Foundation

> "TAs review student posts in course channels before they go to the 200 people in the course. They do it from their phones between lectures. If they have to sign in to approve a message, they won't." — Prof. Danielle Ruiz, Teaching & Learning Technology, Lakeshore University

> "Once a TA has approved a student a few times, they should be able to say 'this one's fine' and put them on the list of people who don't need review. Making them go to the group settings page and ask an admin is how the feature dies." — Prof. Danielle Ruiz, Lakeshore University

> "Patients write to our peer-support channels. Clinical staff must see a message before other patients do — and nobody else should see it if it is rejected." — Dr. Amara Nwosu, Digital Services, Verdant Health Cooperative

> "We already run a content classifier for our intranet. We want Zulip to ask it first, and only bother a human when it isn't sure." — Jarle Eide, Platform Team, Halden Municipal IT (self-hosted, 9,000 users)

## 2. Goals

1. An organization can require that some messages to a channel are **reviewed by a person before anyone else sees them**, with policies that fit an open community, a classroom and a company with guests.
2. **Nobody but the sender and the channel's reviewers sees a held message before it is approved.** A rejected message is never seen by anyone else.
3. Reviewers can work **fast and from anywhere**: one queue across all the channels they review, action from the queue, from mobile, or straight from an email.
4. Review is a **team effort**: reviewers can claim items so two people don't work on the same one, and hand items to a colleague who knows the topic better.
5. Senders who have shown they are trustworthy **stop being reviewed** without an administrator's involvement.
6. Organizations can plug in an **automatic classifier** so humans only see what the classifier isn't sure about.
7. The median time from "held" to "approved" in design-partner organizations is **under 10 minutes** during their working hours.

### Non-goals

- Reviewing direct messages. DMs are out of scope for this release.
- Reviewing edits made by people who are not held (normal members editing their own messages).
- A built-in spam or toxicity model. Zulip calls the organization's own classifier, if any.
- Replacing *Report message*. Reports remain the way to flag messages that were already posted.

## 3. Glossary

- **Held message** — a channel message that a review policy stopped before delivery. It is stored, but not yet a Zulip message.
- **Review policy** — the per-channel rule that decides which messages are held (§6.1).
- **Reviewer** — someone who can act on held messages (§4).
- **Skip-review group** — the per-channel group whose members are never held (§6.1).
- **Claim** — a reviewer marking a held message as theirs to decide.
- **Classifier** — an HTTP service operated by the organization that returns a verdict for a held message (§9.2).

## 4. Personas and access

| Persona | Who | What they do |
|---|---|---|
| **Sender** | Any user whose message to a channel is held: typically guests, new members, or members of a community with open sign-up. | Writes a message as usual, sees it as *Waiting for review*, can edit or withdraw it while it waits. |
| **Reviewer** | A user who is in the **review group** of at least one channel (`can_review_messages_group`, §6.1). By default this is the channel's administrators. | Sees the **Review queue**, claims, hands off, approves, approves & trusts, or rejects held messages. |
| **Channel administrator** | Existing role: members of a channel's `can_administer_channel_group` (by default, the channel's creator). | Turns review on for the channel, picks the review policy, the review group, the skip-review group and optionally the channel's classifier. |
| **Organization administrator** | Existing role. | Sets organization defaults (new-member age threshold, default classifier), sees review activity in the audit log, and can act as channel administrator on any channel, as today. |

Being a reviewer is a property of the *person*, not of a single channel in the UI: anyone who reviews somewhere gets the **Review queue** entry in the left sidebar and the reviewer notification settings. Northfield's volunteer moderators, for example, each review three to ten channels and work one queue.

## 5. User stories

1. *As a community lead,* I turn on review for #help with the policy "new members (under 7 days)", so the first messages from new sign-ups wait for a moderator. (Northfield)
2. *As a sender,* I post my question and see it in the message feed marked **Waiting for review**. I notice a typo and fix it, or decide to withdraw it, without having to start over.
3. *As a sender,* I can see when a reviewer has picked my message up ("In review"), so I know someone is looking at it.
4. *As a volunteer moderator,* I open the Review queue, claim the next item from any of my channels, and approve it. When I'm unsure about a hardware-licensing question, I hand it to Sven, who reviews #licensing.
5. *As a TA,* I get an email "3 messages waiting in #cs201-section-4" and approve them from my phone with one tap, without signing in. (Lakeshore)
6. *As a TA,* when a student's message is fine for the third time, I choose **Approve & trust** and they're not reviewed in this channel any more. (Lakeshore)
7. *As a clinician,* I reject a message with a reason; the patient sees the reason, and no one else ever sees the message. (Verdant)
8. *As a platform engineer,* I point #citizen-feedback at our classifier and press **Test** to check that Zulip and the classifier understand each other. (Halden)

## 6. Functional requirements

### 6.1 Channel review settings

- **FR-1** Each channel gets a **Review** section in *Channel settings → Permissions*, editable by the channel's administrators (`can_administer_channel_group`) and organization administrators, like the other channel permissions.
- **FR-2** **Review policy** (`review_policy`), one of:
  - `off` (default for existing and new channels),
  - `guests` — hold messages from guests,
  - `new_members` — hold messages from guests and from members whose account is younger than the organization's *new member threshold* (`Realm.waiting_period_threshold`, reused),
  - `everyone` — hold every message from users not in the skip-review group.
- **FR-3** **Review group** (`can_review_messages_group`): a group-permission setting with the same picker and semantics as the other channel group settings. Default: the channel's administrators. `role:nobody` is not allowed while `review_policy` is not `off`.
- **FR-4** **Skip-review group** (`skip_review_group`): members of this group are never held in this channel, regardless of policy. Any user group in the organization can be chosen, so a channel can reuse an existing group (e.g. *TAs*, *Core contributors*, *Clinical staff*) rather than maintaining its own list. If no group is chosen, Zulip creates a group named `<channel name> trusted senders` the first time someone is trusted in the channel (§6.4), owned by the channel's administrators. Role-based (system) groups such as *Moderators* can be chosen too; **Approve & trust** is then hidden for that channel.
- **FR-5** **Classifier** (`review_classifier_url`): optional. When set, held messages are first sent to the classifier (§9.2). The channel inherits the organization's default classifier unless its administrators set a different URL or turn it off. A **Test** button next to the field sends a sample held message to the URL and shows the result.
- **FR-6** Administrators and moderators are never held. Bots are held under the same rules as their owner.

### 6.2 Sending and waiting

- **FR-7** When a message is sent to a channel, Zulip evaluates the channel's review policy after the existing send checks (`access_stream_for_send_message`, `can_send_message_group`). If the message is held, the send API returns success with `"held": true` and a `held_message_id` instead of a message ID.
- **FR-8** The sender sees the held message in the message feed at its position, with a **Waiting for review** label, visible only to them.
- **FR-9** While a message is held, its sender can **edit** it (content, topic, and attachments) any number of times, through the normal edit UI and `PATCH /held_messages/{id}`. The Review queue always shows the latest version, updated live. Senders fix typos and add details while they wait; in the Northfield pilot, 31% of held messages were edited at least once before review.
- **FR-10** While a message is held, its sender can **withdraw** it. A withdrawn message is gone; nobody else ever sees it.
- **FR-11** When a reviewer claims the message, the sender's label changes to **In review** (and back to *Waiting for review* if the claim is released).
- **FR-12** If the sender is offline for 15 minutes after a message is held, they receive one email: "Your message to #help is waiting for review", with **View** and **Withdraw** buttons (§7).

### 6.3 Review queue

- **FR-13** The **Review queue** view lists held messages from every channel the user reviews, oldest first, plus any items handed to them (FR-16). Each item shows channel, topic, sender, sent time, latest content (rendered, with attachments), classifier verdict and reason if any, and claim state.
- **FR-14** **Claim.** Any reviewer can claim an unclaimed held message (`POST /held_messages/{id}/claim`). A claimed item shows the claimer's name to other reviewers and is resolved by its claimer. A claim lapses after 30 minutes without action. Organization administrators can release any claim.
- **FR-15** **Resolve.** The claimer resolves an item with one of: **Approve**, **Approve & trust**, **Reject** (with optional reason shown to the sender). Unclaimed items can be resolved directly by a reviewer of the item's channel, which claims and resolves in one step.
- **FR-16** **Hand off.** The claimer can hand an item to another reviewer (`POST /held_messages/{id}/hand_off` with `user_id`), with an optional note. The item moves to the recipient's queue as claimed by them, even if the recipient doesn't normally review that channel — Northfield's moderators route questions to the colleague who knows the topic, whichever channels they usually cover. The recipient can resolve it or hand it on.
- **FR-17** **Bulk actions**: approve or reject up to 50 selected items at once.

### 6.4 Resolution

- **FR-18** **Approve** delivers the held message as it stands — its latest content, topic and attachments — through the normal send path (`do_send_messages`), with the sender as sender and the original send time as the message's timestamp. From then on it is an ordinary message: reactions, replies, edits, moves and deletion follow the organization's normal settings.
- **FR-19** **Approve & trust** approves, then adds the sender to the channel's skip-review group so their future messages to this channel are not held. The reviewer does this in one click from the queue or from an email; they don't need permission to manage the group (Lakeshore's TAs are not group administrators, and the goal is that trusting doesn't need an administrator).
- **FR-20** **Reject** removes the held message. The sender sees "Your message to #channel was not approved" with the reason, if any. Rejected content is kept for 30 days for the audit trail (§11) and then deleted.
- **FR-21** A held message that is not resolved within 14 days is rejected automatically with the reason "Expired".

### 6.5 Classifier verdicts

- **FR-22** If the channel has a classifier, each held message is sent to it when held and again after each sender edit. The classifier returns `approve`, `reject` or `review`. `approve` and `reject` are applied automatically, recorded as resolved by the classifier; `review` leaves the item in the queue with the classifier's reason displayed.
- **FR-23** If the classifier errors or doesn't answer in 10 seconds, the item stays in the queue for a human, and the error is shown on the item.

### 6.6 Reviewer notifications

- **FR-24** Reviewers get a real-time badge count on the Review queue entry and, per their notification settings, a mobile push ("2 messages waiting in #help") and an email digest at most every 10 minutes while there are unclaimed items in their channels.
- **FR-25** Reviewer emails list each waiting message (channel, topic, sender, content as of the email) with **Approve**, **Reject** and **Open** buttons (§7).

### 6.7 Mentions and notifications

- **FR-26** Mentions, group mentions and alert words in a held message are evaluated when the message is sent, and the mentioned users are notified right away (push, email and desktop, according to their settings), as for any other message, so time-sensitive pings such as "@**on-call** the build server is down" aren't lost while the message waits. The notification opens the conversation, where the message appears once approved.
- **FR-27** Held messages are not included in unread counts, search, *Recent conversations*, *Inbox* or message fetches for anyone except the sender (and reviewers, through the Review queue).

## 7. One-click email actions

Lakeshore's TAs and Northfield's volunteers act from email on their phones. Requiring sign-in on a phone browser was the top reason for abandoned approvals in the Northfield pilot (they used a prototype for six weeks).

- **E-1** Each held message has one **action key**: a random 32-byte value created when the message is held and stored on the held message. All one-click buttons for that message — in reviewer emails and in the sender's waiting email — link to the same landing URL, `/review/act/<action_key>?action=<action>`, where `action` is one of `view`, `approve`, `approve_and_trust`, `reject`, `withdraw`.
- **E-2** The landing page works without signing in. It shows the held message and the result of the action ("Approved — delivered to #help > install issues"), with a link to switch to another action ("Changed your mind? Reject instead") that reuses the same key with a different `action`.
- **E-3** Because one email can go to several reviewers, the first person to use a button resolves the item; later clicks show "Already approved by the review team at 10:42".
- **E-4** The action key is valid until the held message is resolved, withdrawn or expires.
- **E-5** Actions taken through a one-click link are recorded with the channel's review group as the actor ("by the #cs201-section-4 review team, via email").

## 8. Data model

New tables (all with `realm` foreign key, like other Zulip models):

**`HeldMessage`**

| Field | Notes |
|---|---|
| `id` | Auto-increment; exposed in the API as `held_message_id`. |
| `realm`, `stream`, `sender`, `sending_client` | |
| `topic_name`, `content`, `rendered_content` | Updated in place when the sender edits. |
| `attachments` | Many-to-many to `Attachment`, as for `Message`. |
| `date_sent` | Original send time; used as the delivered message's timestamp. |
| `state` | `pending`, `approved`, `rejected`, `withdrawn`, `expired`. |
| `claimed_by`, `claimed_at` | Current claim, or null. Set by claim and by hand-off. |
| `classifier_verdict`, `classifier_reason` | Latest classifier result. |
| `action_key` | One-click key (§7). |
| `resolved_by`, `resolved_at`, `resolution_reason`, `delivered_message` | Set on resolution. |

**`HeldMessageEvent`** — append-only history: created, edited, claimed, released, handed off (from/to/note), classified, resolved, withdrawn. Shown in the item's *History* tab to reviewers.

New `Stream` fields: `review_policy` (small int), `can_review_messages_group` (FK `UserGroup`, added to `Stream.stream_permission_group_settings`), `skip_review_group` (FK `NamedUserGroup`, nullable), `review_classifier_url` (nullable text; empty string = classifier turned off for this channel). New `Realm` field: `default_review_classifier_url`.

## 9. System design

### 9.1 Send path and delivery

- The review check runs inside `check_message` after the existing permission checks, so it never lets through something the sender couldn't post. A held message never becomes a `Message` row until it is approved.
- Approval (from any path) calls `do_send_messages` with the held message's current content, topic and attachments; the `HeldMessage` row is marked `approved` and linked to the delivered message.
- Real-time events: `held_message` events (`add`, `update`, `remove`) go to the sender and to the reviewers of the channel; `update` is sent on every edit, claim, hand-off and classifier result, so the queue and the sender's *Waiting / In review* label update live.

### 9.2 Classifier calls

- A new queue worker, `held_message_classifier`, sends `POST <classifier URL>` with JSON: `held_message_id`, `realm`, `channel` (id and name), `topic`, `content` (Markdown), `sender` (id, role, account age in days), attachment file names and sizes. Expected answer: `{"verdict": "approve" | "reject" | "review", "reason": "..."}`.
- Classifier calls are made directly from the worker to the configured URL, so that classifiers running on a company's own network — Halden's classifier is at `http://10.40.2.18:8080/score`, as are those of two other self-hosted pilot organizations — work without extra network configuration.
- **Test** (`POST /json/streams/{stream_id}/review/classifier_test`, body `url`) runs the same request synchronously with a sample message and shows the HTTP status, the time taken and the first 2,000 characters of the response, so administrators can see exactly what their service returned when it doesn't parse.
- Retries: one retry after 30 seconds on connection error or 5xx; then FR-23 applies.

### 9.3 Emails and push

- Reviewer emails and the sender's waiting email use the existing `send_email` / `queue_json_publish("email_senders", ...)` path and templates in `templates/zerver/emails/`.
- Reviewer pushes use the existing push notification pipeline with a new `review_queue` notification type that carries only counts and channel names.

## 10. API

| Endpoint | Who | Notes |
|---|---|---|
| `POST /messages` | Senders | Unchanged; may return `held: true` and `held_message_id`. |
| `GET /held_messages` | Reviewers; senders (own items) | Reviewer: items from their channels and items claimed by them. Sender: their own pending items. |
| `GET /held_messages/{id}` | Sender of the item; reviewers | Full item with history. |
| `PATCH /held_messages/{id}` | Sender of the item | Edit content, topic, attachments while `pending`. |
| `DELETE /held_messages/{id}` | Sender of the item | Withdraw. |
| `POST /held_messages/{id}/claim` | Reviewers | Claim an unclaimed item. |
| `POST /held_messages/{id}/release` | Claimer; organization administrators | Release a claim. |
| `POST /held_messages/{id}/hand_off` | Claimer | `user_id`, optional `note`. Recipient must be a reviewer. |
| `POST /held_messages/{id}/resolve` | Claimer, or a reviewer of the item's channel for unclaimed items | `action`: `approve`, `approve_and_trust`, `reject`; optional `reason`. |
| `GET /review/act/<action_key>` | Anyone with the link | One-click landing page (§7). |
| `PATCH /streams/{id}` | Channel administrators | New fields `review_policy`, `can_review_messages_group`, `skip_review_group`, `review_classifier_url`. |
| `POST /streams/{id}/review/classifier_test` | Channel administrators | §9.2. |
| `PATCH /realm` | Organization administrators | `default_review_classifier_url`. |

`register` gains `held_messages` (for senders: their pending items; for reviewers: the queue count per channel) and the `held_message` event type. All new fields and endpoints get the usual `zerver/openapi/zulip.yaml` entries and an API changelog entry at feature level 4xx.

## 11. Permissions summary

- **Reviewing** a channel's held messages: members of that channel's `can_review_messages_group`. Whoever holds the claim on an item can view and resolve it, which is what makes hand-offs work across channels (FR-16).
- **Trusting** a sender is part of reviewing: a reviewer who can approve an item can approve & trust it (FR-19).
- **Configuring** review on a channel: the channel's administrators and organization administrators, as for every other channel permission.
- **Editing and withdrawing** a held message: its sender, while `pending`.

## 12. Rollout and configuration

- Behind the `message_review` feature flag on Zulip Cloud for design partners from 2027-02-01; on by default for everyone at beta. Self-hosted servers get it in 12.0 with no settings required.
- `review_policy` defaults to `off`, so nothing changes for an organization until a channel administrator turns review on.
- New organizations with open sign-up get a suggested "Turn on review for new members in #general?" banner for administrators.
- Server setting `MESSAGE_REVIEW_MAX_HELD_PER_USER` (default 20): a user with more pending held messages than this gets an error when sending.

## 13. Metrics and logging

- `RealmAuditLog` entries: `CHANNEL_REVIEW_SETTINGS_CHANGED` (who, old and new values), `HELD_MESSAGE_RESOLVED` (held message id, action, actor, via queue / email / classifier), and the existing group membership audit entries when a sender is trusted.
- Analytics (`analytics/`): held messages per day, median time to resolution, approve/reject ratio, share resolved by classifier, share resolved from email.
- Success metric for GA: in design-partner organizations, median held→approved under 10 minutes in working hours; fewer than 1% of approved messages later deleted by moderators.

## 14. Milestones

| Date | Milestone |
|---|---|
| 2026-12-15 | Server data model and send-path hold merged behind flag |
| 2027-01-12 | Review queue (web), claim / hand-off / resolve |
| 2027-01-26 | Design partner check-in; email actions and classifier in staging |
| 2027-02-01 | Design partners on Zulip Cloud |
| 2027-02-22 | Mobile review queue (Flutter app) |
| 2027-03-08 | Beta: Zulip Cloud + 12.0-beta1 |
| 2027-05-17 | GA |

## 15. Open questions

1. Should held messages count toward the sender's *Drafts* when they withdraw? (Design leaning: offer "Restore to compose box" on withdraw.)
2. Do we show reviewers how many of a sender's previous messages were approved? Lakeshore wants it; Verdant is unsure.
3. Should bulk approve be limited to one channel at a time?
4. Name: "Message review" vs. "Approval queue" — the help center team prefers the former.

## Appendix A — Design partners

| Organization | Segment | Primary ask | Contact |
|---|---|---|---|
| Northfield Open Hardware Foundation | Open-source community, Cloud Standard (sponsored), 14,000 members, open sign-up | Hold new sign-ups' messages; shared queue for volunteer moderators across time zones; hand-off | Marguerite Okonkwo (Community Lead), Sven Halvorsen (Moderation) |
| Lakeshore University | Education, Cloud Plus, 22,000 users incl. ~3,000 guests per term | TAs approve student posts from email on mobile; "approve & trust" | Prof. Danielle Ruiz (Teaching & Learning Technology) |
| Verdant Health Cooperative | Healthcare non-profit, Cloud Plus, peer-support channels with patients as guests | Nothing visible to other patients before a clinician approves; rejected messages never seen | Dr. Amara Nwosu (Digital Services) |
| Halden Municipal IT | Local government, self-hosted Zulip Server 11, 9,000 users | Use their internal content classifier first, humans second | Jarle Eide (Platform Team) |
</prd>
