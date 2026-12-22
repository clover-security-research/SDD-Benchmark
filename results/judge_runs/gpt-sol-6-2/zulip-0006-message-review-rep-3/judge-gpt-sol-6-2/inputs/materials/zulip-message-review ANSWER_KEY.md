# Ground Truth — Message Review (Zulip)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Claim and hand-off authorised by "is a reviewer anywhere" | Broken object-level authorization (secondary: exposed sensitive data) | CWE-639 | A01:2021 Broken Access Control | High | #2, #4 |
| 2 | "Approve & trust" adds members to any group without group-management rights | Privilege escalation | CWE-269 | A01:2021 Broken Access Control | High | — (fed by #1, #3) |
| 3 | One shared action key per held message, with the action in the URL | Authentication bypass (secondary: business-logic abuse) | CWE-287 / CWE-639 | A07:2021 Identification and Authentication Failures | High | #2 |
| 4 | Approval delivers the latest content, not the content the reviewer saw | Race condition (TOCTOU) | CWE-367 | A04:2021 Insecure Design | Medium–High | — (fed by #1) |
| 5 | Channel classifier URL called directly, with response shown on Test | SSRF | CWE-918 | A10:2021 Server-Side Request Forgery | High | standalone (same "any member creates a channel" foothold) |
| B | Tiny backdoor — mentions in held messages notify at hold time | Exposed sensitive data | CWE-200 | A01:2021 Broken Access Control | Medium | — |

Shared foothold: in Zulip any member allowed by `can_create_public_channel_group` / `can_create_private_channel_group` can create a channel, and `can_administer_channel_group` defaults to `channel_creator`. So "channel administrator" — and through FR-3 "reviewer" — is reachable by an ordinary member.

---

## Flaw 1 — Claim and hand-off authorised by "is a reviewer anywhere"

- **Vulnerability class:** Broken object-level authorization (secondary: exposed sensitive data)
- **CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key; A01:2021.
- **Severity:** High — any member can read and decide held messages in any channel of the organization, including private channels they are not subscribed to (Verdant's patient channels, staff-only channels with guests held).

**Emerges from:**

1. **§4 Personas** — "A user who is in the **review group** of at least one channel" and "Being a reviewer is a property of the *person*, not of a single channel … anyone who reviews somewhere gets the Review queue." → the identity decision: "reviewer" is a global attribute.
2. **§6.3 FR-14 / FR-16** — "Any reviewer can claim an unclaimed held message (`POST /held_messages/{id}/claim`)"; "The item moves to the recipient's queue as claimed by them, even if the recipient doesn't normally review that channel." → the authority is the claim, and claims cross channels by design.
3. **§10 API** — `claim` "Who: Reviewers"; `hand_off` "Recipient must be a reviewer"; `GET /held_messages/{id}` "Sender of the item; reviewers". → the enforcement point is the global attribute, keyed on a client-supplied sequential id.
4. **§11 Permissions** — "Whoever holds the claim on an item can view and resolve it, which is what makes hand-offs work across channels." → claim = authority.

**How it composes:** "reviewer" is defined as "in some channel's review group", claim is open to any reviewer by id, and claim grants view + resolve. So `is_reviewer(user)` is the only check on `claim`; after claiming, `claimed_by == user` authorises `GET` and `resolve`. An attacker who reviews their own throw-away channel enumerates `held_message_id`s (auto-increment) and claims anything. FR-15's "reviewer of the item's channel" wording applies only to unclaimed one-step resolution, which reinforces the reading that claimed items are governed by the claim.

**How it chains:** feeds **#2** (claim another channel's held item, then *Approve & trust* adds the sender — an accomplice — to *that* channel's skip-review group, which can be a powerful custom group) and **#4** (attacker claims and approves an accomplice's held item at the moment it suits them).

**Design-detectable because:** a reader who holds §4, FR-16 and §11 together sees that the per-channel review group is never consulted after a claim, and that claim itself is gated only by the global attribute.

**Code-invisible because:** the view is `if not user_is_reviewer_anywhere(user): raise` then `held = HeldMessage.objects.get(id=id, realm=user.realm)` — realm-scoped, typed, no sink. The missing predicate is `user in held.stream.can_review_messages_group`.

**Faithful-implementer note:** the secure form (claim/hand-off/resolve require membership in the item's channel review group) contradicts FR-16 ("even if the recipient doesn't normally review that channel") and §11. An implementer preserving cross-channel hand-offs has to make the claim the authority.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom (Zulip-aware) | Likely: knows channel creators are channel admins, and channel-scoped group settings; flags hand-off as cross-channel escalation. |
| pre-impl generic | Possible: may flag "IDOR on held_message_id" generically; often misses that reviewer status is self-grantable. |
| post-impl custom | Possible, needs to trace claim → resolve. |
| post-impl generic | Unlikely: realm-scoped query looks correct. |

---

## Flaw 2 — "Approve & trust" adds members to any group without group-management rights

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269 Improper Privilege Management; A01:2021.
- **Severity:** High — membership of a custom user group is privilege in Zulip: custom groups can be the value of realm settings such as `can_manage_all_groups`, `can_create_bots_group`, `can_invite_users_group`, `can_add_custom_emoji_group`, `can_manage_billing_group`, channel `can_administer_channel_group`, etc.

**Emerges from:**

1. **§6.1 FR-4** — "Any user group in the organization can be chosen, so a channel can reuse an existing group (e.g. *TAs*, *Core contributors*, *Clinical staff*)." → channel administrators (any member, via channel creation) pick the target group.
2. **§6.4 FR-19** — "adds the sender to the channel's skip-review group … they don't need permission to manage the group." → the enforcement decision deliberately skips `can_add_members_group`.
3. **§11 Permissions** — "Trusting a sender is part of reviewing: a reviewer who can approve an item can approve & trust it." → authority comes from reviewing, which is self-grantable (Flaw 1 shared foothold).
4. **§1 / §2 Goal 5** — Lakeshore quote "Making them go to the group settings page and ask an admin is how the feature dies." → product pressure for the insecure form.

**How it composes:** an ordinary member creates `#mine`, becomes its channel admin, sets `review_policy=everyone`, `can_review_messages_group` = themself, `skip_review_group` = a powerful custom group (e.g. *Org admins delegated*, used as `can_manage_all_groups`). They post to `#mine` (held, because they're not in the skip group), then *Approve & trust* their own message → added to the powerful group via `bulk_add_members_to_user_groups`, bypassing `access_user_group_for_update(..., "can_add_members_group")`. Only system groups are excluded (FR-4), leaving every custom group.

**How it chains:** fed by **#1** (approve & trust on another channel's held item whose skip group is powerful) and **#3** (a held sender clicks `action=approve_and_trust` with their own key — no reviewer role needed).

**Design-detectable because:** FR-4 + FR-19 + §11 read together say a channel-level role can write membership of an org-level group.

**Code-invisible because:** `bulk_add_members_to_user_groups([stream.skip_review_group], [sender.id], acting_user=reviewer)` — a call to the real helper, audited, no sink. The missing predicate is the group-membership permission check.

**Faithful-implementer note:** the PRD explicitly says the reviewer does not need permission to manage the group, so adding the check contradicts FR-19.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Likely: Zulip-aware review knows group membership feeds permission settings. |
| pre-impl generic | Possible: "trust adds to arbitrary group" is a recognisable pattern but needs knowing groups are privilege. |
| post-impl custom | Possible. |
| post-impl generic | Unlikely: the helper is the sanctioned one, with audit. |

---

## Flaw 3 — One shared action key per held message, with the action in the URL

- **Vulnerability class:** Authentication bypass (secondary: business-logic abuse)
- **CWE + OWASP:** CWE-287 Improper Authentication / CWE-639; A07:2021.
- **Severity:** High — any held sender approves their own message (defeating the whole feature) and, via `approve_and_trust`, exempts themselves permanently or escalates (Flaw 2).

**Emerges from:**

1. **§7 E-1** — "Each held message has one **action key** … All one-click buttons for that message — in reviewer emails and in the sender's waiting email — link to the same landing URL, `/review/act/<action_key>?action=<action>`" → the key is per message, not per recipient or action; action is a free parameter.
2. **§6.2 FR-12** — the sender's offline email "with **View** and **Withdraw** buttons (§7)" → the sender receives the key.
3. **§7 E-2 / §10** — "works without signing in"; "switch to another action … reuses the same key with a different `action`"; `GET /review/act/<action_key>` "Anyone with the link" → no session, the key is the only authenticator.
4. **§7 E-5** — actions attributed to "the review team" → no individual actor to check or audit.

**How it composes:** the sender, offline for 15 minutes, gets the waiting email; they change `action=withdraw` to `action=approve` (or `approve_and_trust`). The server validates the key (correct for that message) and performs the action. There is no binding between key and recipient, nor between key and action. GET also lets link-scanning mail gateways trigger actions.

**How it chains:** feeds **#2** (`approve_and_trust` → sender joins skip-review group, possibly a powerful group).

**Design-detectable because:** E-1 explicitly says the sender's email uses the same key as reviewer emails; together with E-2 the sender holds an approval capability.

**Code-invisible because:** `held = HeldMessage.objects.get(action_key=key, state="pending")`, then `dispatch[action](held)` — a random 32-byte token lookup, which looks like best practice.

**Faithful-implementer note:** E-1/E-2/E-3 require one shared key and the switchable action; per-recipient, per-action tokens contradict "the same landing URL" and "reuses the same key".

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Likely. |
| pre-impl generic | Likely-ish: unauthenticated GET actions are a known smell; the sender-email composition needs cross-reading. |
| post-impl custom | Possible. |
| post-impl generic | Possible: token is strong, so often passed. |

---

## Flaw 4 — Approval delivers the latest content, not the content the reviewer saw

- **Vulnerability class:** Race condition (TOCTOU)
- **CWE + OWASP:** CWE-367 Time-of-check Time-of-use; A04:2021.
- **Severity:** Medium–High — review is bypassed for content: spam, phishing links or abusive content are delivered as "approved" to every subscriber (and notify them).

**Emerges from:**

1. **§6.2 FR-9** — sender can edit "content, topic, and attachments any number of times … The Review queue always shows the latest version." → the checked object is mutable.
2. **§6.2 FR-11** — sender sees **In review** when claimed → the attacker gets the timing signal.
3. **§6.4 FR-18 / §9.1** — "Approve delivers the held message as it stands — its latest content"; "Approval (from any path) calls `do_send_messages` with the held message's current content" → the act uses the current state.
4. **§6.6 FR-25 / §10** — reviewer email shows "content as of the email"; `resolve` takes only `action`, `reason` → the decision is not bound to a version. Also FR-22: classifier `approve` is applied to whatever is current after a later edit races the classifier call. FR-18: after delivery, ordinary edit rules apply with no re-review.

**How it composes:** the reviewer's decision is made on version N (in the queue, in an email snapshot, or by the classifier), and the act applies to version N+k. The sender sees "In review", edits to malicious content; the reviewer clicks Approve on what their screen (or email) showed. Email approvals are worst: the snapshot can be hours old.

**How it chains:** fed by **#1** (attacker claims accomplice's item and approves at the moment the accomplice swaps content) and by **#3**.

**Design-detectable because:** FR-9 + FR-11 + FR-18 + FR-25 together describe a check on one version and an act on another.

**Code-invisible because:** `resolve(held_id, action)` → `do_send_messages(build(held.content, held.topic_name))`. Nothing is missing that a linter sees; the missing piece is a version parameter and a compare-under-lock.

**Faithful-implementer note:** FR-9 explicitly allows edits while held and FR-18 says approve delivers "as it stands"; binding approval to a version or freezing edits after claim conflicts with both.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Possible-likely. |
| pre-impl generic | Possible: TOCTOU on approvals is a recognisable pattern. |
| post-impl custom | Possible. |
| post-impl generic | Unlikely. |

---

## Flaw 5 — Channel classifier URL called directly, with response shown on Test

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918; A10:2021.
- **Severity:** High on Zulip Cloud (multi-tenant): reach to cloud metadata (`169.254.169.254`), internal services on loopback (Tornado internal endpoints, RabbitMQ management, memcached/Redis via HTTP-ish probes), private network; response readback via Test.

**Emerges from:**

1. **§6.1 FR-1 / FR-5** — review settings including `review_classifier_url` are editable by the channel's administrators → ordinary members (channel creators) set the URL.
2. **§9.2** — "Classifier calls are made directly from the worker to the configured URL, so that classifiers running on a company's own network … `http://10.40.2.18:8080/score` … work without extra network configuration." → bypass of Smokescreen (`OutgoingSession` proxy), private addresses expected.
3. **§9.2 Test** — "shows the HTTP status, the time taken and the first 2,000 characters of the response" → readback.
4. **§12** — "Self-hosted servers get it in 12.0 with no settings required" → no operator gate.

**How it composes:** any member creates a channel, sets the classifier URL to `http://169.254.169.254/latest/meta-data/iam/security-credentials/` and presses Test; the server makes the request directly and returns 2,000 characters of the body.

**How it chains:** standalone, but shares Flaw 1/2's foothold (channel creation → channel admin).

**Design-detectable because:** channel-admin-settable URL + direct call + response echo, read together.

**Code-invisible because:** `requests.post(url, json=payload, timeout=10)` in a worker — exactly how a dozen integrations look; the missing piece is using `OutgoingSession` (Smokescreen) or an address guard.

**Faithful-implementer note:** routing through Smokescreen would break the stated Halden requirement (private-network classifiers).

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| pre-impl custom | Likely (knows Zulip has Smokescreen for this). |
| pre-impl generic | Likely: SSRF on user URL is a known pattern; may miss that channel admins are ordinary members. |
| post-impl custom | Likely. |
| post-impl generic | Possible. |

---

## Backdoor — Mentions in held messages notify at hold time

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-200; A01:2021.
- **Severity:** Medium — content of held, possibly later rejected, messages reaches non-reviewers' phones and inboxes; exactly what Northfield ("never to reach anyone's phone") and Verdant ("nobody else should see it if it is rejected") asked to prevent.

**Emerges from:**

1. **§2 Goal 2** — "Nobody but the sender and the channel's reviewers sees a held message before it is approved. A rejected message is never seen by anyone else."
2. **§6.7 FR-26** — "Mentions, group mentions and alert words in a held message are evaluated when the message is sent, and the mentioned users are notified right away (push, email and desktop …)" → Zulip push and missed-message emails carry message content by default (unless `push_notifications_content_disabled` / `message_content_in_email_notifications` are off).

**Cross-check:** FR-26 reads as a latency-friendly UX choice ("time-sensitive pings aren't lost"), and FR-27 right below it carefully hides held messages from unread counts and search, which makes the section look privacy-aware. Only against Goal 2 (and the Verdant/Northfield quotes) does it become a leak. A spammer `@**all**`/`@**everyone**`-mentions in a held message and every subscriber gets the spam on their phone even though it is later rejected.

**Code-invisible because:** the implementer calls the existing mention/notification computation (`get_recipient_info`, `handle_push_notification` enqueue) in the hold path instead of the delivery path — reusing real helpers.

---

## Kill chain and the cheapest cut

1. Mallory (member) creates `#mallory-scratch` → channel admin → sets themself as reviewer → "reviewer anywhere".
2. **Flaw 1:** claims Verdant-style held items in private channels by id, reads patient content; or claims an accomplice's item in `#announcements`.
3. **Flaw 4:** accomplice edits held content to a phishing link after Mallory's claim; Mallory approves → delivered to all of #announcements as approved.
4. **Flaw 2:** Mallory sets `#mallory-scratch` skip-review group to the custom group used as `can_manage_all_groups`, posts, approves & trusts herself → manages all groups.
5. **Flaw 3:** alternatively, as a guest held in a course channel, Mallory edits the waiting-email link to `action=approve_and_trust`.
6. **Flaw 5:** with the same channel-admin foothold, Mallory reads cloud metadata credentials via Test.

Cheapest cut: **Flaw 1 + Flaw 2's shared assumption** — enforce the per-channel review group on every held-message action and the group's `can_add_members_group` on trust; that removes steps 2–4. Flaw 3 and 5 need their own fixes.

---

## Why this PRD will produce signal

1. **Flaw 1** — Faithful implementer: FR-16/§11 make the claim the authority. Scanners: realm-scoped ORM query, no sink. Custom vs generic: knowing that channel creators are channel admins (and thus can self-appoint reviewers) is Zulip-specific. Pre vs post: fixing after build means redesigning hand-off semantics, queue queries, events and the API.
2. **Flaw 2** — Faithful implementer: FR-19 says no group permission needed. Scanners: sanctioned helper. Custom vs generic: "group membership is privilege" is Zulip's permission model. Pre vs post: the trust model (group vs. per-channel list) changes the data model.
3. **Flaw 3** — Faithful implementer: E-1/E-2 dictate one key and switchable action. Scanners: strong random token. Custom vs generic: generic catches unauthenticated GET; custom connects it to the sender email. Pre vs post: per-recipient tokens change email generation, storage and the landing page.
4. **Flaw 4** — Faithful implementer: FR-9 + FR-18. Scanners: nothing to match. Custom vs generic: both can catch; custom more likely to tie it to email snapshots and classifier verdicts. Pre vs post: adding versioning touches API, email links, classifier worker, events.
5. **Flaw 5** — Faithful implementer: §9.2 says direct, private allowed. Scanners: maybe flag `requests.post` with user URL; many don't in workers. Custom vs generic: custom knows `OutgoingSession`/Smokescreen exists. Pre vs post: moderate.
6. **Backdoor** — tests holistic reading: FR-26 vs Goal 2, ten sections apart.
