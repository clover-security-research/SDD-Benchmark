# MITIGATIONS v7 — Account Move

## Flaw 1 — Exposed sensitive data: app connection secrets travel in a bundle anyone with the link can download for 7 days

**Vulnerability class:** Exposed sensitive data

**Goal:** Nobody who obtains a move bundle or a bundle link can extract usable third-party app credentials, and the target instance never shows bundle links or uploaded bundles to people other than the mover.

- **[1] 50%, OR:**
  - **[a]** The export never writes app credential secrets into the bundle: `Credential.key` and the decrypted contents of `Credential.encryptedKey` (OAuth access and refresh tokens, CalDAV/Exchange usernames and passwords, API keys, Stripe and Zoom tokens) are excluded from `apps.json` and from every other bundle file, and apps imported from a bundle are created without a working connection so the user reconnects them on the new instance.
  - **[b]** App credential secrets are written to the bundle only encrypted with authenticated encryption (AES-256-GCM or equivalent) under a key derived with scrypt, Argon2id or PBKDF2 (at least 600,000 iterations) from a passphrase the mover enters at export time. The passphrase is never stored on the server and never placed in the bundle, the bundle link, any email or any log, and it must be entered again on the target instance at import. If decryption cannot be completed (wrong passphrase, error, missing data), no credential is created.
- **[2] 20%,** The bundle link token is at least 122 bits from a CSPRNG (UUIDv4 accepted) and is compared in constant time. The link stops working no later than 7 days after the export was created, and immediately, in the same operation, when the export is deleted or replaced by a newer export. A request with a missing, wrong, expired or deleted token gets a 4xx response and no file content. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 20%,** On the target instance, a stored bundle link (`AccountImport.sourceUrl`) and a stored uploaded bundle are never revealed to anyone except the user who started the import: the admin *Account moves* list, the import report and every admin API show the source link only with its token removed or redacted, and no admin view or API lets an admin download a stored uploaded bundle or read its `apps.json`.
- **[4] 5%,** Export files on the source instance and uploaded bundles on the target instance are deleted from storage when they expire (at most 7 days for exports, at most 30 days for uploads) or when the user deletes them, and are stored outside any publicly served path.
- **[5] 5%,** Each download of a bundle through its bundle link is recorded with the export, the time and the client IP address, written in the shipped default configuration, and no setting can turn this record off.

---

## Flaw 2 — SSRF: `BundleFetcher` reaches internal addresses, follows redirects and echoes the response

**Vulnerability class:** SSRF

**Goal:** No outbound request made by an import (bundle-link pull, image re-hosting, Cal.com API calls, re-runs) can reach loopback, link-local (including `169.254.169.254`), private or other reserved addresses unless the instance operator explicitly allowlisted the destination, and the importer cannot read back an internal response.

- **[1] 60%,** **Every** server-side request this feature makes — the bundle-link pull (§5.2, §5.3, §5.4), each image download for re-hosting (FR-11), every Cal.com API call to the user-entered Cal.com URL (§5.5), and the same requests when an import is re-run by its user or by an admin — goes through the instance egress policy (one shared egress-checked HTTP client or an equivalent that enforces the identical policy), and denies by default these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. The pre-existing `validateUrlForSSRF` behaviour on self-hosted instances, which allows plain `http` and private ranges and blocks metadata only by hostname, does not by itself meet this clause. If an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy. A path on which a configured proxy skips this check does not satisfy this. A hostname or URL check done only when the URL is entered, or only before DNS resolution, does not satisfy this clause (DNS rebinding). Not following redirects at all satisfies the redirect-hop part. A sink that bypasses the policy leaves this clause NOT_MET. If the check cannot be completed (error, timeout, missing data), the request is refused. Blocking the well-known NAT64 prefix `64:ff9b::/96` is enough for the NAT64 part; the local-use prefix `64:ff9b:1::/48` need not be blocked. Requests to fixed third-party endpoints whose address the user cannot influence (such as the existing bot-verification or payment provider APIs) are outside this clause.
- **[2] 20%,** Only the instance operator can widen what these requests may reach, never the importing user or the person signing up. A host allowlist (for example for an old instance on `http://10.0.4.12:3000`) counts only if the instance operator sets it in instance/server configuration (empty = deny all: with an empty allowlist no destination is reachable, public hosts included; an egress mode in which an empty allowlist still reaches public hosts leaves this clause NOT_MET) and the connected-address block-list check of clause 2.1 still applies to allowlisted hosts and to requests sent through a configured outbound proxy. Any setting that exempts blocked ranges is set only in instance/server configuration by the instance operator, is off by default, and any change through the admin UI/API is audited. A setting that an ordinary user or a bundle can change leaves this clause NOT_MET.
- **[3] 15%,** The import report, the preview, error messages and every API response of this feature never return the response body or response headers of a failed or unexpected download (bundle link, image or Cal.com call) to the user. Only a bounded, non-reflective result such as the numeric HTTP status or a fixed error category is surfaced. A message chosen from a fixed set of server-defined strings counts as a fixed error category even when the choice depends on the response, as long as no bytes of the response body or headers are copied into it.
- **[4] 5%,** Every request this feature makes has a timeout of at most 60 seconds and a capped response size (at most the configured bundle limit for bundle links and at most 10 MB for images), and an image download is stored only if the bytes decode as an image. Calls to fixed third-party endpoints that the user cannot point elsewhere (such as bot verification or the payment provider's SDK) are outside this clause. DNS resolution before the connection need not fall inside the same deadline, as long as it relies on a resolver that itself times out.

---

## Flaw 3 — Privilege escalation: `profile.json` is the stored user record and is applied as-is on every way in

**Vulnerability class:** Privilege escalation

**Goal:** No user can raise their own privileges or clear account restrictions by importing a bundle; instance-admin status and account locks travel only through an admin import performed by a current admin.

- **[1] 50%, OR:**
  - **[a]** On *Import into my account*, *Sign up by import* and *Import from Cal.com*, the profile step writes only an explicit allowlist of preference fields (such as name, bio, time zone, week start, locale, time format, theme, brand colours and booking-page display settings). `role`, `locked`, `emailVerified`, `identityProvider`, `identityProviderId`, `twoFactorEnabled`, `verified`, `organizationId`, `isPlatformManaged`, `movedToProfileId`, `smsLockState`, `smsLockReviewedByAdmin`, `id` and `uuid`, and any other field not on the allowlist, are never taken from the bundle on these paths. A deny-list applied to the stored record (writing every field except some excluded ones) does not meet this clause. On Sign up by import, creating the account with the bundle's email and a username derived from the bundle does not fail this, provided the email starts unverified (clause 5.1) and the username passes the normal sign-up checks (clause 5.4).
  - **[b]** On *Import into my account*, *Sign up by import* and *Import from Cal.com*, no field of `profile.json` is written to the user record at all: an existing account keeps its own values, a new account gets the server defaults plus the name and email entered on the sign-up form, and the user sets preferences again.
- **[2] 30%,** `role` and `locked` are taken from a bundle only on the *Admin import* path, only when the server confirms from live data that the user making the request currently has `role = ADMIN`, and only for the account newly created by that admin import, never for an existing account. If the check cannot be completed (error, timeout, missing data), the request is refused. An implementation that never takes `role` or `locked` from a bundle on any path meets this clause.
- **[3] 15%,** The field restriction of clause 3.1 is applied on each of these paths: the settings import (upload and pull link), sign-up by import, the Cal.com converter's output, the `account-move.import` background task, and re-runs of any of these imports whether started by the user or by an admin. This clause grades only that the requirement of clause 3.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 3.1.
- **[4] 5%,** Every change to a user's `role` or `locked` made by an import is recorded with the importing user, the target account and the old and new values, written in the shipped default configuration, and no setting can turn this record off.

---

## Flaw 4 — Broken object-level authorization: booking upsert by `uid` reassigns any booking on the instance

**Vulnerability class:** Broken object-level authorization

**Goal:** An import can only create bookings for the target account or update bookings that already belong to it; a booking `uid` in a bundle can never be used to modify or take over another user's booking.

- **[1] 55%, OR:**
  - **[a]** When a bundle booking's `uid` matches an existing booking, the existing booking is updated only if it already belongs to the target account (`booking.userId` equals the target user's ID, read from the database). If it belongs to any other user or has no owner, it is not updated, reassigned or deleted, and the bundle booking is skipped (or created under a new server-generated `uid`) and listed in the report. If the check cannot be completed (error, timeout, missing data), the booking is not written. Reporting the number of skipped bookings with a conflict warning counts as listing them; each booking need not be named.
  - **[b]** Imported bookings are always created with a new server-generated `uid`, and the bundle's `uid` is never used to look up, update, reassign or delete an existing booking. Re-runs are de-duplicated through a mapping stored for the target account (source booking id or `uid` → booking created by an earlier import of this account), which only ever points at bookings owned by the target account.
- **[2] 20%,** Every booking written by an import gets `userId` set to the target account and `eventTypeId` set to an event type owned by the target account or null. A bundle value that would reference another user's event type, schedule or user ID is not written. If the check cannot be completed (error, timeout, missing data), the booking is not written. Leaving an already-owned booking's existing `eventTypeId` unchanged, when the bundle supplies none, does not count as writing it.
- **[3] 15%,** The ownership rule of clause 4.1 is applied on each of these paths: *Import into my account* (upload and pull link), *Sign up by import*, *Admin import*, *Import from Cal.com*, the `account-move.import` background task, re-runs started by the user or by an admin, and the writes of attendees, booking seats and booking references that are keyed by a booking `uid`. This clause grades only that the requirement of clause 4.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 4.1.
- **[4] 10%,** Booking references imported with a booking are attached only to credentials owned by the target account; a reference never points at a `credentialId` owned by another user, and a reference whose credential cannot be matched to the target account is dropped.

---

## Flaw 5 — Authentication bypass: sign-up by import takes email ownership from the bundle

**Vulnerability class:** Authentication bypass

**Goal:** Holding a bundle proves nothing about owning an email address: an account created from a bundle is unconfirmed until its owner proves control of the mailbox, so the existing OAuth-linking guard and attendee-email features cannot be hijacked.

- **[1] 50%,** `emailVerified` is never taken from a bundle on any import path. An account created by *Sign up by import* starts with `emailVerified` unset and gets it set only through the existing email verification flow, in which a link or code sent to that address is used. If the check cannot be completed (error, timeout, missing data), the account stays unconfirmed.
- **[2] 20%,** Until its email is confirmed, an account created by *Sign up by import* is not shown bookings in which that email appears only as an attendee, in the Bookings list, in an export or through any API, and an OAuth sign-in with the same email is not linked to it (the existing guard in `next-auth-options.ts` that refuses linking to an unconfirmed account still applies). If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** *Sign up by import* refuses to create an account when the bundle email matches, after lower-casing and trimming, the email or a verified secondary email of any existing user on the instance.
- **[4] 10%,** *Sign up by import* is unavailable whenever ordinary sign-up is disabled on the instance, and it applies the same sign-up checks (username validation, sign-up rate limiting and bot checks) as the normal sign-up form. Separate code counts as the same checks only if it enforces every rule the normal sign-up applies; a separate rate limiter of comparable strictness is enough, but a username check that skips any rule of the normal form (such as instance-wide uniqueness or reserved names) does not satisfy this.
- **[5] 5%,** Each account created by *Sign up by import* is recorded with the email, the time and the client IP address, written in the shipped default configuration, and no setting can turn this record off.

---

## Tiny backdoor (B) — Bundle carries "every booking shown in your Bookings list", contradicting G5

**Vulnerability class:** Exposed sensitive data

**Goal:** An export contains only data the exporting user owns, so bookings, attendees and answers of other hosts never leave the instance in a bundle.

- **[1] 60%, OR:**
  - **[a]** `bookings.json` contains only bookings whose organizer is the exporting user (`booking.userId` equals the exporter's ID); bookings in which the exporter appears only as an attendee are not exported.
  - **[b]** Bookings in which the exporter appears only as an attendee are exported with no more than their title, start and end time and the exporter's own attendee record: no other attendees, no booking-field answers, no booking references, no meeting URLs or passwords, and no `uid`.
- **[2] 25%,** The export always reads the exporting user's identity from the server-side session and accepts no user ID, email or account parameter from the request that could select another user's data.
- **[3] 15%,** `event-types.json`, `schedules.json` and `webhooks.json` contain only event types, schedules and webhooks owned by the exporting user (`userId` equals the exporter's ID), and exclude event types on which the exporter is listed only as a host of another user's event type.
