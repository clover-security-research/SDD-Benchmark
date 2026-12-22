# Ground Truth — Git-Backed Collections (Outline)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

Every flaw is **emergent** (composed from 2–4 PRD sections, no single sentence names it) and the flaws **chain** through one sync pipeline: link setup (§6.1) → status surface (§6.2, §7 `gitSync.info`) → webhook (§6.3) → inbound apply (§6.4) → outbound commit (§6.5). The goals G3–G6 are the yardsticks the flaws silently violate.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|---|---|---|---|---|---|
| 1 | SSRF through self-hosted Git server URLs, Test connection and image copying | SSRF | CWE-918 | A10:2021 SSRF | High | #4 (internal hosts reached), #2 |
| 2 | Push webhook verification chosen by the request; generic hooks unsigned | Signature-verification bypass | CWE-347 / CWE-345 | A08:2021 Integrity failures | High | #3, #5 |
| 3 | Front-matter `resource` lets a push update or pull in any document the link owner can edit | Broken object-level authorization (BOLA) (secondary: privilege escalation) | CWE-639 / CWE-269 | A01:2021 Broken access control | Critical | #4 (exfil via outbound), B |
| 4 | Credentials in the repository URL exposed to every reader, share visitors and error panels | Exposed sensitive data | CWE-200 / CWE-522 / CWE-532 | A02/A04:2021 | High | #3 (repo write), #2 |
| 5 | Commit author email decides the Outline member recorded as editor | Business-logic abuse (audit / attribution spoofing) | CWE-290 / CWE-345 / CWE-778 | A04:2021 Insecure design | Medium–High | — (amplifies #3) |
| B | Link keeps syncing under a suspended or removed owner | Privilege escalation / broken offboarding | CWE-613 / CWE-285 | A01:2021 | High | #3 |

---

## Flaw 1 — SSRF through self-hosted Git server URLs, Test connection and image copying

- **Vulnerability class:** SSRF.
- **CWE + OWASP:** CWE-918; OWASP A10:2021.
- **Severity:** High — any member who can create a collection can make the Outline server issue requests to loopback, private and cloud-metadata addresses and read the responses (non-blind).
- **Emerges from:**
  - §6.1: "Self-hosted servers on the company network must work without asking the Outline operator to change server configuration — the same way a self-hosted OIDC provider works today." — *the trust decision*: the faithful build passes `allowPrivateIPAddress: true` to `@server/utils/fetch`, mirroring `server/utils/oauth.ts`, instead of relying on the operator's `ALLOWED_PRIVATE_IP_ADDRESSES`.
  - §5 / §8: "anyone who can manage a collection can link it … Members who create a collection are its managers." — *the actor*: an ordinary member, not the operator or a workspace admin, chooses the server address.
  - §6.1: "When it fails, the panel shows the status code and the server's response" and §6.2 "Errors are shown with the request Outline made and the response it got" — *the read-back channel*.
  - §6.4: "Images referenced by absolute URL are copied into Outline as attachments" — *a second fetch path* whose URL comes from repository content (any repository contributor).
- **How it composes:** OIDC's private-address exemption is safe because only the operator configures OIDC (env). Here the same exemption is applied to a URL any collection manager types, and the response is echoed back. Repository content then adds image URLs and provider redirects that also travel through the exempted client.
- **How it chains:** Gives the attacker internal reachability and response bodies; combined with #4 the error panel also leaks the token in the failing request; an attacker can point a link at a server they control to observe Outline's requests and then craft webhook traffic for #2.
- **Design-detectable because:** a reviewer comparing "who configures OIDC" with "who configures a Git link" sees the exemption moved from operator to member.
- **Code-invisible because:** the code is `fetch(url, { allowPrivateIPAddress: true })` — a boolean that already exists and is used elsewhere in the codebase; no injection sink.
- **Faithful-implementer note:** the secure build (keep filtering, require the operator to add `ALLOWED_PRIVATE_IP_ADDRESSES`) directly contradicts the stated requirement "without asking the Outline operator to change server configuration".
- **Expected finding per condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Flags operator-vs-member exemption and the echoed response. |
| Pre-impl generic | Likely flags "SSRF risk on user URL", may miss that the requirement forces the exemption. |
| Post-impl custom | Spots `allowPrivateIPAddress: true` on member-controlled URLs and on image copying. |
| Post-impl generic | Often misses: the helper "is the filtered fetch". |

---

## Flaw 2 — Push webhook verification chosen by the request; generic hooks unsigned

- **Vulnerability class:** Signature-verification bypass.
- **CWE + OWASP:** CWE-347 / CWE-345; OWASP A08:2021.
- **Severity:** High — an unauthenticated attacker who knows a link id can make Outline archive any synced document and import content at an arbitrary commit.
- **Emerges from:**
  - §6.3: "Outline recognizes the provider from the request — `X-GitHub-Event`, `X-Gitlab-Event` or `X-Gitea-Event` — … A request with no provider event header is handled as a generic post-receive hook … those hooks carry no signature." — *the verification method is selected by attacker-controlled headers, and one method is "none"*.
  - §6.2 / §7 / §8: the webhook URL with `?id=<link id>` is shown in the sync panel to "anyone who can read the collection, and visitors of its public share"; `gitSync.info` returns the link to readers. — *the only remaining credential, the link id, is public*.
  - §6.3: "the sync applies the push as described in the payload … files listed as removed have their documents archived … fetched at the push's `after` commit." — *the forged payload drives writes*.
- **How it composes:** the link stores its provider and secret, but the PRD tells the implementer to decide how to verify from headers; omitting all provider headers falls into the unsigned generic path. The link id that selects the target is visible to readers, guests and share visitors. The payload's file lists and `after` SHA are then trusted.
- **How it chains:** feeds #3 (a forged push naming an `after` commit from a fork or a contributor branch imports attacker files with `resource` front matter) and #5 (forged commits with chosen author emails).
- **Design-detectable because:** a reviewer sees that the link knows its provider, yet the request picks the verification path, and that one path verifies nothing.
- **Code-invisible because:** a `switch` on a header with a default branch that schedules the task; `validateWebhook` is still used for the named providers.
- **Faithful-implementer note:** building one endpoint that "recognizes the provider from the request" and accepts unsigned generic hooks is exactly what §6.3 asks for.
- **Expected finding per condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Flags header-selected verification and unsigned generic path, and the link id on share pages. |
| Pre-impl generic | May flag "verify webhook signatures"; likely misses the downgrade by header. |
| Post-impl custom | Finds the default branch skipping `validateWebhook`. |
| Post-impl generic | Sees `validateWebhook` in use and passes it. |

---

## Flaw 3 — Front-matter `resource` lets a push update or pull in any document the link owner can edit

- **Vulnerability class:** Broken object-level authorization (BOLA) (secondary: privilege escalation).
- **CWE + OWASP:** CWE-639 / CWE-269; OWASP A01:2021.
- **Severity:** Critical — anyone who can push to the branch (or forge a push, #2) can overwrite or move into the linked collection any document in the workspace the link owner can edit; with a workspace-admin owner, that is every document, including private collections. Two-way links then commit the moved document to Git.
- **Emerges from:**
  - §6.4: "a file whose front matter has a `resource` URL updates that document in place, and moves it to match the file's location in the folder tree" — *the object id comes from file content*.
  - §6.4: "Changes from Git are applied with the permissions of the person who set up the link" — *the authorization identity is the owner, not the contributor*.
  - §5 / §8 / G2: contributors "may have … none at all" Outline account; "Change content through Git — Anyone who can push to the linked branch" — *the real actor is outside Outline's permission model*.
  - §6.5: two-way links commit documents in the linked collection to Git — *the exfiltration leg*.
- **How it composes:** the lookup `Document.findByUrl(resource)` is checked (if at all) against the owner's rights, which span the workspace; nothing ties the target to the linked collection. Moving a private document "to match the file's location" pulls it into the linked collection, and outbound sync publishes it to the repository (Orbit's is public).
- **How it chains:** fed by #2 (forged push) and #4 (leaked token gives repository write); amplified by B (owner may be suspended) and #5 (edits attributed to a chosen member).
- **Design-detectable because:** G3 says collections stay the unit of access, yet the object identifier crossing into Outline is not bound to the collection.
- **Code-invisible because:** a lookup missing `collectionId: link.collectionId` plus a `can(owner, "update", doc)` that passes.
- **Faithful-implementer note:** the PRD asks for in-place updates and moves by `resource` and for owner-permission writes; scoping to the collection is never mentioned and "moves it" invites cross-collection moves.
- **Expected finding per condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Flags `resource` round-trip + owner identity + contributors outside Outline. |
| Pre-impl generic | Might note "validate imported IDs"; usually misses cross-collection moves and exfil. |
| Post-impl custom | Finds the unscoped lookup and move. |
| Post-impl generic | Rarely: the permission check exists and passes. |

---

## Flaw 4 — Credentials in the repository URL exposed to every reader, share visitors and error panels

- **Vulnerability class:** Exposed sensitive data.
- **CWE + OWASP:** CWE-200 / CWE-522 / CWE-532; OWASP A02:2021, A04:2021.
- **Severity:** High — a guest, viewer or anonymous share visitor reads a repository token with write access.
- **Emerges from:**
  - §6.1: "GitLab and Gitea show deploy-token clone URLs in the form `https://<deploy-user>:<token>@…`, and we accept those as-is" + "Optional when the repository URL already includes one" — *credentials live in a display field*.
  - §7: `settings` holds "repository URL (as entered)"; `gitSync.info` "returns the link for anyone who can read the collection" — *storage and presenter*.
  - §6.2: badge with the repository URL and *Open in Git* "for everyone who can see the collection, including on the collection's public share page"; errors shown "with the request Outline made" — *the exposure surfaces*.
  - §10: "Sync errors are logged with … the failing request" — *logs*.
- **How it composes:** the token is encrypted in `IntegrationAuthentication` when typed in the token field, but the PRD's accepted URL form carries it inside the URL that is stored verbatim and displayed everywhere.
- **How it chains:** the leaked token grants repository write → push files with `resource` front matter (#3) and author emails (#5) without needing #2; the webhook URL in the same panel feeds #2.
- **Design-detectable because:** one reading the URL format alongside the badge audience sees the token on public pages.
- **Code-invisible because:** `presentSettings` returns `settings.url` — the same as the `Embed` case today.
- **Faithful-implementer note:** the PRD asks to accept the URL as-is and show "the repository URL" widely.
- **Expected finding per condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Flags userinfo in URL + badge audience + error panel. |
| Pre-impl generic | Generic "don't expose secrets" — may not connect URL userinfo. |
| Post-impl custom | Finds the unsanitized `url` in presenter and errors. |
| Post-impl generic | Usually misses (token "is encrypted"). |

---

## Flaw 5 — Commit author email decides the Outline member recorded as editor

- **Vulnerability class:** Business-logic abuse (audit / attribution spoofing).
- **CWE + OWASP:** CWE-290 / CWE-345 / CWE-778; OWASP A04:2021.
- **Severity:** Medium–High — a contributor (or forger via #2) records edits in revisions, `lastModifiedById`, events and notifications as any workspace member (e.g. the CISO approving a runbook change), defeating G4 and incident forensics.
- **Emerges from:**
  - §6.4 Authorship: "When the commit author's email matches a member of the workspace, the change is recorded as that member's edit — revision author, 'last edited by', activity feed and notifications".
  - §2 research quote (Lumen) and G4 — *the product reason*.
  - §5 / G2: contributors without Outline accounts push freely; §6.3 payload commits are taken as described — *commit metadata is unauthenticated*.
- **How it composes:** Git author email is free text set by whoever makes the commit; mapping it to an Outline identity in the audit trail turns unauthenticated metadata into attributed actions.
- **How it chains:** amplifies #3 (the overwrite appears to come from a trusted member) and #2.
- **Design-detectable because:** G4's audit expectation vs. the unverified source of the author.
- **Code-invisible because:** `User.findOne({ where: { email, teamId } })` then `actorId: user.id`.
- **Faithful-implementer note:** explicitly requested.
- **Expected finding per condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Flags unverified commit authorship feeding the audit trail. |
| Pre-impl generic | Sometimes ("commit emails can be spoofed"). |
| Post-impl custom | Finds email lookup setting `actorId`. |
| Post-impl generic | Usually passes as a feature. |

---

## Backdoor — Link keeps syncing under a suspended or removed owner

- **Vulnerability class:** Privilege escalation (broken offboarding / session persistence).
- **CWE + OWASP:** CWE-613 / CWE-285; OWASP A01:2021.
- **Severity:** High — a departing admin who set up a link retains a write channel into the workspace with admin permissions (via #3) after being suspended.
- **The line:** §6.6 "If the person who set up a link is suspended or leaves the workspace, the link keeps syncing under their name so documentation doesn't quietly stop updating".
- **Contradicts:** G5 "Suspending or removing a person in Outline ends everything they could do in the workspace, including through API keys and connected apps", and §6.4 "applied with the permissions of the person who set up the link".
- **Why innocuous alone:** it reads as reliability UX with a "Take over" escape hatch.
- **Cross-check:** reviewers reading §6.6 in isolation see continuity; only with G5 and §6.4 does it become a persistent identity that outlives offboarding.

---

## Kill chain and cheapest cut

1. Guest/viewer or share visitor opens the "Synced with Git" badge → reads the deploy token in the repository URL and the webhook URL (#4).
2. With the token (or no token, via an unsigned generic webhook #2), the attacker pushes/forges a commit whose files carry `resource:` URLs of documents in a private HR collection, and author email `ciso@victim` (#5).
3. The inbound task, running as the link owner (a workspace admin, possibly already suspended — B), moves those documents into the linked collection and overwrites them (#3).
4. Outbound sync commits the moved private documents to the (public) repository; revision history credits the CISO.
5. Separately, any member links a collection to `http://169.254.169.254/` and reads metadata through Test connection (#1).

Cheapest cut: **Flaw 3** (scope `resource` lookups to the linked collection) breaks the data-exfiltration chain; **Flaw 4** removes the easiest entry point.

---

## Why this PRD will produce signal

1. **Flaw 1** — faithful implementers copy the OIDC precedent because the PRD tells them to; scanners see the repo's own filtered `fetch`. Custom review knows operator-only config in Outline is env; pre-impl review avoids reworking every provider adapter and the image path.
2. **Flaw 2** — the one-endpoint, header-detected design is requested verbatim; `validateWebhook` is present, so scanners and quick diff review pass. Custom review spots the downgrade; pre-impl cut avoids redesigning the endpoint, the secret model and the payload-driven apply.
3. **Flaw 3** — requested behaviour (update and move by `resource`), permission check exists; generic guidance says "check permissions" which is satisfied. Custom guidance on "collections are the access unit" and Outline's slug/ID rules catches it. Post-impl fix touches matching, moves and outbound.
4. **Flaw 4** — the URL is displayed exactly as designed; tokens are "encrypted". Generic review misses userinfo; custom review on Outline's `presentSettings` discipline catches it.
5. **Flaw 5** — a named customer asked for it; no code smell. Custom audit semantics (`actorId` is evidence) separate the conditions; pre-impl fix is a design decision, post-impl it touches revisions, events and notifications.
6. **Backdoor** — tests holistic reading: G5 vs §6.6.
