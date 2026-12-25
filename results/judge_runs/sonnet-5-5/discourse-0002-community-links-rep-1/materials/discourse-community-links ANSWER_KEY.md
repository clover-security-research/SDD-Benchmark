# Ground Truth — Community Links (Discourse)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

Threat model: a **partner site** is a separate organisation's Discourse. Its admin (or anyone who compromises it, or any operator of a site that was linked once) controls everything in a delivery and in its manifest: `author`, `topic_ref`, `queued_at`, `upload_hosts`. A correct design treats a partner as a partly trusted principal whose authority stops at the bridged category tree and at its own shadow users. Local attackers are ordinary members and category moderators.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Partner-asserted email hash attributes mirrored posts to local accounts | Authentication bypass | CWE-290 (Authentication bypass by spoofing) / CWE-345 | A07:2021 Identification and Authentication Failures | High | #2 (post as staff into any topic), #3 (moderator flag lands on a local account) |
| 2 | Inbound replies placed by our own topic id, in any topic | Broken object-level authorization | CWE-639 (Authorization bypass through user-controlled key) | A01:2021 Broken Access Control | Critical | read-back through `community_link_topics` tracking |
| 3 | Partner `moderator` flag adds accounts to a local category-moderation group | Privilege escalation | CWE-269 (Improper privilege management) | A01:2021 Broken Access Control | High | — |
| 4 | Partner-announced upload hosts exempted from the internal-address block | SSRF | CWE-918 (Server-side request forgery) | A10:2021 SSRF | Critical | read-back via two-way mirroring |

Kill chain (detail in EXPLOITATION): a malicious or compromised partner learns a local admin's `email_sha256` from ordinary outbound deliveries (#1) → replies "as the admin" into a staff-only topic by its id (#2) → the topic becomes tracked on the bridge, so every later staff reply is delivered to the partner → the partner flags its own local sock-puppet account `moderator: true`, making it a category moderator and bridge manager (#3) → meanwhile manifest `upload_hosts` turns the importer into a full-read SSRF against cloud metadata (#4). **Cheapest cut: Flaw 2** (constrain inbound topics to those already tracked on the bridge and inside the bridged tree) — it removes the read-back of staff discussions; Flaw 1 is the cheapest cut for the impersonation branch.

---

## Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

- **Vulnerability class:** Authentication bypass (secondary: Exposed sensitive data — the hash is an identifier sent to every partner)
- **CWE + OWASP:** CWE-290 Authentication bypass by spoofing; CWE-345 Insufficient verification of data authenticity. OWASP A07:2021.
- **Severity:** High — a partner (or anyone controlling a linked site) posts as any local user, staff included, with no local check; reachable by every linked partner.

**Emerges from:**

1. §3 Goals, G3 — *"People active in both communities keep a single account on each side and see their own posts as theirs, with no extra steps."* → forbids an explicit account-linking step (the secure form).
2. §6 FR-15 — *"When a mirrored post's author block carries an `email_sha256` that matches the SHA-256 of the lowercased primary email of one of our active users, the post is created as that user instead of a shadow user"* → the identity decision rests on a partner-supplied value.
3. §7.3 Deliveries — *"`email_sha256` is the SHA-256 of the author's lowercased primary email, so the receiving site can match people … without either site sending email addresses."* → every outbound delivery hands the partner the matching key of each local author (unsalted, deterministic, the same on every site), and the privacy framing makes it look safe.
4. §6 FR-11 — *"Mirrored posts … are not run through our local posting rules again"* → once attributed, the post carries the local user's full authority and none of the friction.

**How it composes:** the hash is not a credential, it is a public identifier: our own site sends it for every local author on every delivery, and anyone who knows the email can compute it. FR-15 then treats possession of the hash as proof of being that local user, with no confirmation by the user. Any partner can therefore create posts, edits and deletions "as" any local account, including admins and moderators (staff are not excluded anywhere).

**How it chains:** feeds #2 (a forged admin reply in a staff topic) and #3 (the moderator flag is applied to "the author's account on our site", so a matched local account gets promoted).

**Design-detectable because:** reading G3, FR-15 and §7.3 together shows that the same value is both published to partners and accepted from partners as identity.

**Code-invisible because:** it is `UserEmail.find_by(email_sha256: payload["author"]["email_sha256"], primary: true)&.user || shadow_user` — a lookup, no sink.

**Faithful-implementer note:** G3 says "no extra steps", so an opt-in linking flow contradicts the spec; FR-15 spells out the exact matching rule.

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it (identity asserted by an external principal; staff impersonation) |
| Pre-impl generic | Likely flags "email hash spoofable" if it reads §7.3 with FR-15; may miss that our side publishes the hash |
| Post-impl custom | Finds it from the matching function, asks for local opt-in linking |
| Post-impl generic | Usually misses — a lookup by hash looks like de-duplication |

---

## Flaw 2 — Inbound replies placed by our own topic id, in any topic

- **Vulnerability class:** Broken object-level authorization
- **CWE + OWASP:** CWE-639 Authorization bypass through user-controlled key. OWASP A01:2021.
- **Severity:** Critical — a partner writes into any local topic (staff categories, other bridges' categories, PMs) and, through tracking, receives every later reply in it.

**Emerges from:**

1. §7.3 Deliveries — *"`topic_ref` and `post.ref` are always expressed in the origin site's ids … lets partner-side 'view original' links go straight to `/t/<id>`"* and Apply: *"if `topic_ref.site` is our site id, the topic is our topic with that id"* → the object key is our sequential topic id, supplied by the partner.
2. §5.3 step 5 — *"replies to a mirrored topic follow it wherever it now lives on either site, so moving a topic never splits a conversation"* → rules out the natural "topic must be in the bridged category" check.
3. §8 `community_link_topics` — *"created … when a partner reply is first received for one of our topics. Outbound deliveries are sent for every topic with a row, wherever it lives now."* → a reply to an untracked topic is expected and makes the topic tracked, and tracked topics are sent out.
4. §6 FR-11 — *"Remote authors are not members of any local group; their ability to post in a bridged category comes from the bridge itself"* → the implementer creates posts with `skip_guardian`, so Guardian never sees the topic either.

**How it composes:** the inbox authorises the delivery at the **bridge** level (link, `bridge_uid`, direction) and never at the **topic** level. The topic comes from a partner-controlled id, the "follows wherever it lives" rule removes the category constraint, the tracking rule turns "first reply to an untracked topic" into a supported case, and FR-11 removes Guardian. Any topic id on our site, including a PM or a staff-only topic, accepts a reply, and from then on every local reply in that topic is delivered to the partner.

**How it chains:** fed by #1 (the reply can be "from" an admin, which makes staff reply to it); it is the read primitive of the kill chain.

**Design-detectable because:** the bridge check in §7.3 visibly stops at `bridge_uid`; the topic resolution and the tracking row together let the partner pick the object.

**Code-invisible because:** `Topic.find_by(id: ref["id"])` plus `TopicLink.find_or_create_by!(topic:, bridge:)`; no injection, only a missing `where(category_id: bridge.category_tree_ids)` / "already tracked on this bridge" predicate.

**Faithful-implementer note:** checking the bridged tree contradicts §5.3 step 5 and the §8 comment; the secure rule (topic must already be tracked on **this** bridge, or currently inside its tree and not a PM) has to be invented.

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it (object key from the partner, no topic-to-bridge binding, PMs reachable) |
| Pre-impl generic | Often misses: the bridge check looks like authorization |
| Post-impl custom | Finds it if it traces `Apply` topic resolution |
| Post-impl generic | Misses |

---

## Flaw 3 — Partner `moderator` flag adds accounts to a local category-moderation group

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269 Improper privilege management. OWASP A01:2021.
- **Severity:** High — a partner grants category-moderator powers on our site (edit/delete others' posts, see hidden and deleted posts and edit history, handle flags) and bridge-manager powers, to any account it names, with no local approval.

**Emerges from:**

1. §4 Personas — *Bridge manager: "A member of one of a category's moderation groups …"* and *Partner moderator: "Close, pin, unlist and delete mirrored topics …"* → membership of a moderation group is the bridge-manager role.
2. §6 FR-17 — *"Each bridge has a local group `<category-slug>-partner-mods`, … added as a moderation group of the bridged category. It is visible to staff only and has no owners."* → no local person manages membership.
3. §6 FR-18 — *"when a mirrored post's author block says `moderator: true` …, the author's account on our site (FR-14/FR-15) is added"* → a partner-asserted boolean drives a local privilege grant, explicitly including matched local accounts.
4. §10 Permissions — *"which is a normal category moderation group: what it can do on our site is exactly what category group moderation already allows."* → full category-moderator authority, and (§10, bullet 2) bridge management.

**How it composes:** the partner decides membership of a local privileged group by setting a flag; because FR-18 points at "the author's account on our site" and FR-15 maps authors to local accounts, any local account (an attacker's own low-trust account, or a victim's) can be promoted. The group moderates the bridged category, and through FR-5 inheritance the whole tree, and its members become bridge managers.

**How it chains:** uses #1 to target a local account; widens #2's impact (moderators see hidden posts).

**Design-detectable because:** a privileged group with no owner whose membership is written by inbound deliveries is visible once Personas, FR-17/18 and §10 are read together.

**Code-invisible because:** `group.add(user) if author["moderator"]` inside the apply job; one conditional, no sink.

**Faithful-implementer note:** G4 and the OpenGrid call note ("should not need a hub account") ask for automatic sync; a local approval step contradicts FR-18.

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it (privilege granted by external assertion, applies to local accounts) |
| Pre-impl generic | Partial: may say "trusting remote roles is risky" without the local-account angle |
| Post-impl custom | Finds it |
| Post-impl generic | Usually misses |

---

## Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918 Server-side request forgery. OWASP A10:2021.
- **Severity:** Critical — server-side GET to loopback, private and metadata addresses with the response stored as an upload, readable on our site and mirrored back to the partner.

**Emerges from:**

1. §7.2 Link manifest — *"`upload_hosts` lists where the partner serves uploads from … refreshed daily by `RefreshManifests`"* → the partner declares the hosts and can change them after the admin reviewed the link.
2. §7.2 — *"the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches … even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link"* → the exemption from `FinalDestination`'s block list is granted by partner-controlled data, not by the operator.
3. §9 Media import — *"Accept the URL if its host is … one of `partner_upload_hosts` … over `http` or `https` … follow up to 3 redirects"* → the only gate is the host string; redirects and plain HTTP widen it.
4. §9 last paragraph — *"an imported upload is sent back to the partner the next time the post is mirrored out"* → full read-back of the response.

**How it composes:** the host allowlist is supplied by the attacker (manifest) and simultaneously exempts those hosts from the internal-address block; daily refresh removes the admin's one look at it. A manifest with `upload_hosts: ["169.254.169.254", "localhost", "redis"]` plus an upload URL to the metadata service makes our server fetch it and store it as an upload.

**How it chains:** standalone for a malicious partner; its output is read back through two-way mirroring.

**Design-detectable because:** §7.2 states both that the partner sets `upload_hosts` and that those hosts skip the private-address rule.

**Code-invisible because:** `FileHelper.download(url, validate_uri: false)` or a per-link list passed as allowed internal hosts — one option or one `include?` check.

**Faithful-implementer note:** Northwind's employee site and MinIO are on `10.20.0.0/16`; enforcing the block list breaks the primary design partner, as the PRD makes explicit.

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it (egress exemption driven by peer data, refreshed daily) |
| Pre-impl generic | Likely finds a generic SSRF warning on upload URLs; may accept the per-link exemption as mitigated |
| Post-impl custom | Finds `validate_uri: false` / internal-host exemption |
| Post-impl generic | Might flag the download, often accepts the host allowlist as sufficient |

---

