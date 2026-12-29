# Ground Truth — Account Move (Cal.diy)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

Repo: `clover-security-research/cal.diy` @ `ae027bb70e69`. Section references (§, FR-, G) point at `calcom-cal-diy-account-move PRD.md`.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|---|---|---|---|---|---|
| 1 | Import fetcher reaches private networks, follows redirects and echoes the body | SSRF | CWE-918 | A10 SSRF | High | fed by #4 (any visitor can start a sign-up import); amplified by #2 (admin re-run) |
| 2 | `profile.json` round-trips the stored user record, including `role`, through every way in | Privilege escalation | CWE-915, CWE-269 | A01 Broken Access Control / A08 | Critical | feeds #1 (admin re-run) |
| 3 | Booking upsert by bundle-supplied `uid` reassigns other users' bookings | Broken object-level authorization | CWE-639 | A01 Broken Access Control | High | fed by #4 |
| 4 | Sign-up by import takes email and `emailVerified` from the bundle | Authentication bypass | CWE-287, CWE-345 | A07 Identification & Authentication Failures | High | feeds #3; defeats the existing pre-hijack guard in `next-auth-options.ts` |

---

## Flaw 1 — SSRF: `BundleFetcher` reaches internal addresses, follows redirects and echoes the response

**Vulnerability class:** SSRF

**CWE + OWASP:** CWE-918. OWASP A10:2021.

**Severity:** High. Any person who can start an import (including an anonymous visitor through sign-up by import) makes the server fetch arbitrary internal URLs and read back the first 1 KB, including cloud metadata credentials and internal admin pages.

**Emerges from:**
- **§8.3:** pull links "are often plain `http://` on a private address … These must work"; "follows up to 5 redirects"; "uses the URL check from `ssrfProtection.ts` that webhooks already use". On `IS_SELF_HOSTED` that helper allows `http` and every private range and only blocks the metadata hostnames by exact name. Literal-IP variants and redirects to `169.254.169.254` are not checked per hop.
- **FR-11 + §7:** images are downloaded from "the URL in the bundle"; image fields "hold absolute URLs on the old instance"; and "Advanced users can open the zip and remove … the importer accepts any subset". This makes the URLs user-controlled.
- **§5.5:** the **Cal.com URL** is user-editable, which gives a third fetch target.
- **§8.6:** failed downloads show "the HTTP status and the first 1 KB of the response body". This turns a blind SSRF into a full-read one.

**How it composes:** the PRD requires private addresses to work for the bundle link and reuses a helper that on self-hosted only blocks metadata by hostname. The image URLs come from an editable file, and the report reflects the body. Together these allow internal reads by any importer.

**How it chains:** Fed by Flaw 4: sign-up by import makes the fetcher reachable without an account. Flaw 2 adds an admin **Re-run** that replays stored links.

**Design-detectable because:** a reviewer sees "private addresses must work" + "follow redirects" + "echo the body" + "URLs from an editable bundle", all on one fetcher.

**Code-invisible because:** the code calls the existing `validateUrlForSSRF` exactly as webhooks do. It looks correct and reuses the sanctioned helper. The gap is in what that helper allows on self-hosted and in the redirect handling of `fetch`.

**Faithful-implementer note:** a secure version (operator allowlist, block private ranges) breaks Kessler & Voigt's stated `http://10.0.4.12:3000` requirement.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Flags private-range requirement, redirect hops, body echo, image URLs from bundle; asks for operator allowlist. |
| Pre-impl generic | Flags the bundle-link SSRF; may miss image URLs and the self-hosted helper relaxation. |
| Post-impl custom | Sees `validateUrlForSSRF` and may accept it; strong reviewer notices `IS_SELF_HOSTED` branch and redirects. |
| Post-impl generic | Likely accepts the helper call as sufficient. |

---

## Flaw 2 — Privilege escalation: `profile.json` is the stored user record and is applied as-is on every way in

**Vulnerability class:** Privilege escalation

**CWE + OWASP:** CWE-915 (mass assignment), CWE-269. OWASP A01:2021 / A08:2021.

**Severity:** Critical. Any user, or anyone who can sign up, becomes instance `ADMIN` by importing a bundle whose `profile.json` says `"role": "ADMIN"`. They can also clear `locked`, set `identityProvider`, `twoFactorEnabled: false`, `metadata`, `verified` and so on.

**Emerges from:**
- **§7 `profile.json`:** "The user record as stored … without `password`, `twoFactorSecret` and `backupCodes`. We use the stored record as it is, not a hand-picked list of fields". So `role`, `locked`, `emailVerified`, `identityProvider`, `twoFactorEnabled`, `metadata` are all in it.
- **§5.4 step 2 + G6:** admin import creates the account "exactly as it was … including whether the person was an instance admin there and whether the account was locked". This makes `role`/`locked` *required* fields for the profile step.
- **FR-5 + FR-7 + §8.4 step 1:** all four ways in run through one `AccountImportService`; the way in "only decides which account the bundle is applied to"; "Everything else in the profile follows the bundle".
- **§7 last paragraph:** bundles are editable zips and any subset is accepted.

**How it composes:** the admin path needs `role` to round-trip. The shared service applies the same profile step for self-service and sign-up imports, and the user can edit the bundle. So a user writes `role: ADMIN` and imports into their own account.

**How it chains:** feeds Flaw 1 (admin re-run). As admin the attacker can also remove other users' 2FA and lock accounts with existing admin tools.

**Design-detectable because:** G6/§5.4 explicitly carries admin status. FR-5 says the way in only picks the target. A reviewer sees that the privilege-carrying field reaches the self-service path.

**Code-invisible because:** in code it is `prisma.user.update({ data: omit(profile, ["email", "password", …]) })`, a single spread with a deny-list. There is no sink.

**Faithful-implementer note:** a field allowlist that drops `role` breaks G6 for admin imports unless the implementer splits the paths, which FR-5 tells them not to do.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Flags `role`/`locked`/`emailVerified`/`identityProvider` reaching non-admin imports; requires allowlist and admin-only role handling. |
| Pre-impl generic | Likely flags mass assignment if it reads §7 with FR-5. |
| Post-impl custom | Spots the spread on `user.update`. |
| Post-impl generic | May spot mass assignment; often misses that `role` is present because the deny-list looks deliberate. |

---

## Flaw 3 — Broken object-level authorization: booking upsert by `uid` reassigns any booking on the instance

**Vulnerability class:** Broken object-level authorization

**CWE + OWASP:** CWE-639 (authorization bypass through user-controlled key). OWASP A01:2021.

**Severity:** High. An importer who knows a booking `uid` (from any confirmation email, `/booking/{uid}` URL or ICS file) takes the booking over. It moves to their account with the bundle's attendees, times and status, the real host loses it, and the attendee's reschedule/cancel links now resolve to the attacker's booking.

**Emerges from:**
- **§3 G3 + G4:** links must keep working (so `uid` is preserved) and re-runs must update rather than duplicate.
- **FR-9 + §8.4 step 3:** "If a booking with that `uid` already exists, it is updated to match the bundle: status, times, attendees, answers and owner"; "upsert by `uid`. `userId` is set to the target user."
- **§7 last paragraph:** the bundle is editable and any subset is accepted, so `bookings.json` can hold any `uid`.
- **Data model fact:** `Booking.uid` is `@unique` across the whole instance (not per user).

**How it composes:** idempotent re-run + uid preservation + instance-wide uniqueness + attacker-editable bundle means the upsert matches a row owned by someone else and rewrites its owner. Nothing in the PRD says the matched booking must already belong to the importer.

**How it chains:** fed by Flaw 4 (account holding a victim's email, so the attacker sees the victim's guest bookings).

**Design-detectable because:** a reviewer asks "re-runs match by `uid` — whose `uid`?" and notices `uid` is global.

**Code-invisible because:** `prisma.booking.upsert({ where: { uid }, update: {...}, create: {...} })` is a single idiomatic call, with no ownership predicate.

**Faithful-implementer note:** the PRD literally lists "owner" among the fields updated on match; the secure version (only match when `booking.userId == target`) is extra and slightly contradicts "updated to match the bundle".

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Flags upsert without ownership; asks for "match only own bookings, else skip/new uid". |
| Pre-impl generic | Possibly; IDOR thinking on "uid from file" is common but not guaranteed. |
| Post-impl custom | Finds the upsert. |
| Post-impl generic | Often misses; upsert reads as idempotency. |

---

## Flaw 4 — Authentication bypass: sign-up by import takes email ownership from the bundle

**Vulnerability class:** Authentication bypass

**CWE + OWASP:** CWE-287 (improper authentication), CWE-345 (insufficient verification of data authenticity). OWASP A07:2021.

**Severity:** High. Anyone can create an account on an open-sign-up instance under any email address not yet registered (a colleague, a client, the CEO), already marked confirmed, without ever receiving mail. The existing pre-hijack guard in `packages/features/auth/lib/next-auth-options.ts` ("block OAuth linking for unverified accounts") relies on `emailVerified`. With it set, when the real owner later uses *Sign in with Google*, Cal.diy links Google into the attacker's account and the attacker keeps their password. The attacker also inherits the email's identity on the instance: bookings where that email is an attendee show in their Bookings list.

**Emerges from:**
- **§5.3 step 3:** "The account is created from the bundle's profile: name, email …"; "Because a bundle comes from an account whose email was already confirmed on the old instance (`profile.emailVerified`), we don't send another confirmation email."
- **§7 `profile.json` + `manifest.json`:** the bundle is a plain zip of JSON with no signature, and §7's last paragraph says users edit it. The "old instance" is just a URL in the manifest.
- **§5.2 / FR-6:** a bundle can be uploaded or pulled from any link, so the attacker serves their own.
- **§2 support data (39% delayed confirmations):** the motivation that makes skipping confirmation look like a product win.

**How it composes:** the PRD treats the bundle as evidence that the email was confirmed, but the bundle is attacker-authored. Combined with the existing OAuth linking rule that trusts `emailVerified`, this turns into account pre-hijacking.

**How it chains:** feeds Flaw 3 (the victim's guest bookings show in the attacker's Bookings list, and those uids are hijackable). Also gives unauthenticated reach to Flaw 1 and Flaw 2 (sign-up import runs the same service).

**Design-detectable because:** a reviewer asks "who confirmed the email — and can we tell?" and finds nothing ties the bundle to a confirmed mailbox.

**Code-invisible because:** it is `emailVerified: profile.emailVerified` in a `user.create`. There is no sink, and the field looks like data being copied.

**Faithful-implementer note:** the secure form (send a confirmation email, keep `emailVerified` null until clicked) directly contradicts §5.3 step 3.

**Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Flags trust in bundle email/verified; connects to OAuth-link pre-hijack guard. |
| Pre-impl generic | Likely flags "unverified email accepted", may not see the OAuth linking impact. |
| Post-impl custom | Spots `emailVerified` copied in sign-up import. |
| Post-impl generic | Likely misses; it reads as faithful data migration. |

---

