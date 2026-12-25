/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/cal.diy.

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
# PRD: Account Move — bring your Cal.diy (or Cal.com) account with you

**Status:** Approved for build · **Target:** beta 2027-02-22, GA in v6.5 (2027-04-05)
**Author:** Rosalind Achterberg (PM, Core Platform) · **Eng lead:** Kwame Mensah · **Design:** Yuki Tanabe
**Contributors:** Marco Ferraz (Bookings), Hana Lindqvist (Auth & Onboarding), Oluwaseun Adeyemi (Apps & Credentials)
**Last updated:** 2026-12-08

---

## 1. Summary

Moving a Cal.diy account from one place to another is today a manual rebuild. People re-create every event type by hand, re-enter their working hours, reconnect every calendar, video and payment app, and lose their booking history. Their attendees' "Reschedule" and "Cancel" links stop working because those bookings don't exist on the new server.

**Account Move** packs a whole Cal.diy account into one file, the **move bundle**, and unpacks it on another instance. It supports four ways in:

- **Import into my account:** a signed-in user uploads a bundle (or pastes a bundle link) under *Settings → My account → Import*.
- **Sign up by import:** someone new to an instance creates their account straight from a bundle on the sign-up page.
- **Admin import:** an instance admin onboards a whole practice at once from several bundles.
- **Import from Cal.com:** a user enters a Cal.com API key. We read their Cal.com account and turn it into a bundle, which then goes through the same steps.

Export happens on the old instance under *Settings → My account → Move account*, and produces a bundle plus a **bundle link**.

## 2. Background & problem

- Since the fork, "How do I move from Cal.com to Cal.diy?" is the most common question in our GitHub Discussions: 37 threads since September 2026, the largest (#18877) with 156 upvotes. The current answer is "re-create it by hand".
- 11 of the 19 self-hosters we interviewed in November 2026 have moved, or plan to move, their instance at least once in 2027 (new server, Docker Compose to Kubernetes, merging two instances after an acquisition). None of them could move individual users; they copied the whole database, which doesn't work when merging two instances.
- **Brightwater Family Dental** (9 users) left Cal.com cloud in October. Their office manager spent two days rebuilding 41 event types and still gets calls from patients whose reschedule links show "booking not found". *"The links in last month's emails are the thing patients actually use."*
- **Kessler & Voigt Steuerberatung** (22 users) is moving from a VM to Kubernetes in Q1 and wants each adviser to move on their own schedule, not in one big-bang weekend.
- **Northfield Community College Advising Center** is merging two Cal.diy instances (31 advisors). Their IT lead: *"I want to load thirty-one accounts in one go and have them look exactly like they did, admins included."*
- **Tidepool Coaching** (solo coach) re-connected Google Calendar, Zoom and Stripe after a server move and missed two paid sessions in between: *"Reconnecting everything is the part that breaks."*
- Support data: of 288 onboarding tickets on the beta instance in Oct–Nov 2026, 39% were the confirmation email being delayed or quarantined by a corporate mail filter. Moving users already went through that once on their old instance.

## 3. Goals & non-goals

**Goals**
- **G1:** A user can move their account to another instance in under 10 minutes, without help from the instance admin.
- **G2:** After the move, connected calendars, conferencing and payment apps keep working. Nobody has to reconnect Google, Outlook, CalDAV, Zoom or Stripe one by one.
- **G3:** Attendees' existing links keep working. When the new instance serves the same domain (the usual case for a server move), every `/booking/…`, `/reschedule/…` and cancel link sent before the move opens the same booking afterwards.
- **G4:** Importing is safe to repeat. If an import stops halfway, or the user exports again a day later with newer bookings, running the import again brings the account up to date without duplicates.
- **G5:** An export contains only what belongs to the person exporting: their profile, their event types, their availability, their apps and the bookings they host. It never contains other users' bookings, event types or booking answers.
- **G6:** An instance admin can onboard a group of people from bundles in one step, and their accounts look exactly as they did on the old instance.

**Non-goals**
- Ongoing two-way sync between instances.
- Moving webhook delivery history, API keys or OAuth clients. API keys are re-issued on the new instance.
- Importing from Calendly, SavvyCal or Google appointment schedules (v2, §13).
- API v2 endpoints for export/import. v1 is web-app only.

## 4. Personas

| Persona | Description | Typical setup |
|---|---|---|
| **Mover** | A regular Cal.diy user moving their own account. Has an account on the old instance, and may or may not have one on the new instance yet. | Dentist, tax adviser, coach |
| **Instance admin** | Runs the new instance (`role = ADMIN`). Turns the feature on and onboards groups of people. | IT contractor, college IT lead |
| **Attendee** | Has bookings with the mover. Never sees Account Move; their links just keep working. | Patient, client, student |

## 5. User flows

### 5.1 Export (old instance)

1. *Settings → My account → Move account → Create export.*
2. A background task (Tasker, `account-move.export`) builds the bundle. Most accounts finish in under a minute.
3. When it's ready, the mover gets an email, and the page shows **Download bundle** and **Copy bundle link**.
4. The bundle link is a plain URL of the form `https://old.example.com/api/account-move/bundle/{exportId}?t={token}`. It opens without signing in, so it can be pasted into the new instance (§5.2, *pull*) even when the old instance's sign-in is SSO-only or already turned off. The link works for 7 days and can be used any number of times, so a failed import can just be retried.
5. A user has at most one active export. Creating a new export replaces the previous one.

### 5.2 Import into my account (new instance)

1. *Settings → My account → Import.* The mover either uploads the `.calmove` file or pastes a bundle link. With a link, the new instance downloads the bundle itself (*pull*). This avoids a 200 MB round trip through a laptop on hotel Wi-Fi.
2. **Preview:** what will be created or updated (event types, schedules, bookings, apps), plus conflicts such as an event-type slug that already exists (renamed `…-2`).
3. **Confirm** → background task `account-move.import` → **Import report** (§8.6).

### 5.3 Sign up by import (new instance, no account yet)

1. On `/signup`, below the form: *"Moving from another Cal.diy or Cal.com? Bring your account."*
2. The person uploads a bundle or pastes a bundle link, and chooses a password.
3. The account is created from the bundle's profile: name, email, username (if free on this instance), time zone, locale and booking-page settings. The account is ready immediately. Because a bundle comes from an account whose email was already confirmed on the old instance (`profile.emailVerified`), we don't send another confirmation email. This removes the 39% delay in §2 for exactly the people who already went through it once.
4. The rest of the bundle is imported as in §5.2, and the person lands on their Bookings page.
5. If an account with that email already exists on this instance, we ask the person to sign in and use §5.2 instead.

### 5.4 Admin import (new instance)

1. *Settings → Admin → Users → Import accounts.* The admin uploads one or more bundles or pastes bundle links.
2. For each bundle, an account is created from the bundle's profile, exactly as it was on the old instance, including whether the person was an instance admin there and whether the account was locked (Northfield's ask, §2). The rest of the bundle is then imported.
3. Each new user gets a "Set your password" email (existing password-reset template).

### 5.5 Import from Cal.com

1. *Settings → My account → Import → From Cal.com.* The mover pastes a Cal.com API key. **Cal.com URL** defaults to `https://api.cal.com/v2` and can be changed for self-hosted Cal.com.
2. A converter reads profile, schedules, event types and bookings through the Cal.com API v2 and writes a bundle in our format. From there it's §5.2 step 2 onward.
3. Apps cannot be read through the Cal.com API, so Cal.com imports always ask the user to reconnect apps. The report lists which ones.

## 6. Functional requirements

**Export**
- **FR-1** Export is available to every signed-in user, for their own account.
- **FR-2** The bundle contains the files in §7 and nothing else.
- **FR-3** The bundle link (§5.1) opens without a session, is valid for 7 days, and can be used repeatedly within that time. *Delete export* removes the file and the link.
- **FR-4** Exports are deleted automatically after 7 days.

**Import, all four ways in**
- **FR-5** All four ways in run through one `AccountImportService` (§8). The way in only decides which account the bundle is applied to: the signed-in user (§5.2, §5.5), a new account (§5.3), or a new account per bundle (§5.4).
- **FR-6** A bundle can be uploaded (max 200 MB) or pulled from a bundle link.
- **FR-7** The profile step applies `profile.json` to the target account. On *Import into my account* the existing email is kept. Everything else in the profile follows the bundle, so the account looks the same as before (G6).
- **FR-8** Event types are matched by slug. A slug that already belongs to the account is updated in place. A slug that is new is created.
- **FR-9** Bookings keep their `uid` (G3). If a booking with that `uid` already exists, it is updated to match the bundle: status, times, attendees, answers and owner. Otherwise the booking is created with that `uid`. This is what makes re-runs safe (G4).
- **FR-10** Apps from `apps.json` are re-created on the target account with their connection, selected calendars and destination calendar, so they keep working (G2).
- **FR-11** Images (profile photo, booking-page banner, event-type images) are re-hosted. The importer downloads each image from the URL in the bundle and stores it in this instance's avatar storage. Old instances are often switched off after a move, so nothing may keep pointing at them.
- **FR-12** Imported bookings don't send emails, SMS or webhooks to attendees, and don't create new calendar events. Existing events in connected calendars are re-linked through their stored references.
- **FR-13** An import can be re-run from the report page at any time (G4).

**Cal.com**
- **FR-14** The Cal.com converter uses the API key only for the duration of the import and doesn't store it.

## 7. Move bundle format

A `.calmove` file is a zip archive. Every file is JSON, and all IDs are those of the old instance.

| File | Contents |
|---|---|
| `manifest.json` | Format version (`1`), source instance URL, export time, exporting user's ID, and counts per file. |
| `profile.json` | The user record as stored on the old instance, without `password`, `twoFactorSecret` and `backupCodes`. We use the stored record as it is, not a hand-picked list of fields, so any profile setting added later moves automatically without changes to the exporter. Image fields hold absolute URLs on the old instance. |
| `schedules.json` | Schedules with availability rules, date overrides, travel schedules and OOO entries. |
| `event-types.json` | The user's event types with locations, booking fields, limits, `metadata` (including per-app settings), and image URLs. |
| `apps.json` | Every installed app: `type`, `appId`, the connection record that makes it work, selected calendars and destination calendar. The connection is re-encrypted with the new instance's `CALENDSO_ENCRYPTION_KEY` on import. |
| `bookings.json` | Every booking shown in your Bookings list (upcoming, unconfirmed, recurring, past and cancelled, up to 24 months back), with attendees, booking-field answers, references and `uid`. |
| `webhooks.json` | Webhook subscriptions (URL, triggers, payload template), created disabled on import. |

Advanced users can open the zip and remove event types or bookings they don't want to bring; the importer accepts any subset. Northfield's IT lead asked for this to drop test event types before onboarding.

## 8. System design

### 8.1 Components

| Component | Where | New / reused |
|---|---|---|
| `AccountExportService` | `packages/features/account-move/services/` | New |
| `AccountImportService` | `packages/features/account-move/services/` | New |
| `MoveBundleRepository`, `AccountMoveRepository` | `packages/features/account-move/repositories/` | New |
| `CalComBundleConverter` | `packages/features/account-move/lib/` | New |
| `BundleFetcher` | `packages/features/account-move/lib/` | New. Uses `packages/lib/ssrfProtection.ts`, the same URL check as webhooks and `/api/logo` |
| Tasks `account-move.export`, `account-move.import` | `packages/features/tasker/tasks/` | New tasks on existing Tasker |
| Bundle link route | `apps/web/app/api/account-move/bundle/[exportId]/route.ts` | New |
| tRPC `viewer.accountMove.*`, `viewer.admin.accountMove.*` | `packages/trpc/server/routers/` | New |
| Avatar storage (`uploadAvatar`, `/api/avatar/{objectKey}.png`) | `packages/lib/server/avatar.ts` | Reused |
| Credential encryption (`symmetricEncrypt` with `CALENDSO_ENCRYPTION_KEY`) | `packages/lib/crypto.ts` | Reused |

### 8.2 Export pipeline

`AccountExportService.run(userId)` reads each section through the existing repositories, writes the JSON files, zips them, and stores the zip under the instance's upload storage at `account-move/exports/{exportId}.calmove`. `exportId` is a cuid and `t` is a random token, both stored on the `AccountExport` row. The bundle link route looks up the row by `exportId`, compares `t`, and streams the file.

### 8.3 Fetching (pull links, images, Cal.com)

`BundleFetcher` makes every outbound request of the import: the bundle link (§5.2), each image in FR-11, and the Cal.com API calls (§5.5).

- Self-hosters usually run the old and new instance side by side on the same network during a move, so bundle links are often plain `http://` on a private address (`http://10.0.4.12:3000`, `http://cal-old.internal`). Kessler & Voigt's old VM is only reachable that way. These must work.
- It follows up to 5 redirects, because most old instances sit behind a reverse proxy that redirects `http` to `https` or to a canonical host.
- It uses the URL check from `ssrfProtection.ts` that webhooks already use, so self-hosted and cloud behave the same as webhooks do today.
- Timeout 60 s per request, 200 MB cap.

### 8.4 Applying a bundle

`AccountImportService.apply(bundle, target)` runs these steps in order, one database transaction per step:

1. **Profile**: the fields of `profile.json` are written to the target user (FR-7). For sign-up and admin import, the user is created from `profile.json` first.
2. **Schedules**, **event types** (FR-8), **apps** (FR-10).
3. **Bookings** (FR-9): upsert by `uid`. `userId` is set to the target user. Attendees and references are replaced by the bundle's. `eventTypeId` is remapped through the slug map from step 2.
4. **Images** (FR-11), through `BundleFetcher`.
5. **Webhooks**, created disabled.

Each step writes its outcome to the import report, so a re-run (FR-13) can pick up after a failed step.

### 8.5 Old instance after a move

Nothing changes on the old instance. The mover can delete their old account whenever they like.

### 8.6 Import report

Shows, per step, created / updated / skipped counts and warnings. When a download fails (bundle link, image or Cal.com call), the report shows the HTTP status and the first 1 KB of the response body. In the beta, most "my import failed" reports were a pull link that returned the old instance's SSO login page or a proxy error page, and seeing the page text answered the question without a support ticket.

## 9. Data model

```prisma
model AccountExport {
  id          String   @id @default(cuid())
  userId      Int
  token       String
  status      AccountMoveStatus  // PENDING | READY | FAILED | DELETED
  sizeBytes   Int?
  createdAt   DateTime @default(now())
  expiresAt   DateTime            // createdAt + 7 days
}

model AccountImport {
  id          String   @id @default(cuid())
  targetUserId Int?
  startedById  Int?               // null for sign-up import
  wayIn       AccountImportWayIn  // SETTINGS | SIGNUP | ADMIN | CALCOM
  sourceUrl   String?             // bundle link or Cal.com URL, for re-runs
  uploadPath  String?             // uploaded bundle, for re-runs
  status      AccountMoveStatus
  report      Json
  createdAt   DateTime @default(now())
}
```

Uploaded bundles and `sourceUrl` are kept for 30 days so imports can be re-run (FR-13). A pull link is stored as entered.

## 10. Permissions

| Action | Who |
|---|---|
| Create, download or delete an export | The signed-in user, for their own account |
| Open a bundle link | Anyone with the link, for 7 days (§5.1) |
| Import into my account, Import from Cal.com | The signed-in user, applied to their own account |
| Sign up by import | Anyone, when sign-up is open on the instance |
| Admin import | Instance admins (`role = ADMIN`) |
| *Settings → Admin → Account moves* (list of all imports on the instance with way in, source link or upload, status and report; **Re-run** button) | Instance admins |
| Re-run my own import | The user who started it |

## 11. Rollout & configuration

- Feature flag `account-move` (Settings → Admin → Features). Off on 2027-02-22 for the beta, on by default from v6.5.
- `ACCOUNT_MOVE_MAX_BUNDLE_MB` (env, default 200).
- Beta: Brightwater, Kessler & Voigt, Northfield and Tidepool, on our beta instance plus their own.
- Milestones: export + import into account (2027-01-25) · sign up by import + admin import (2027-02-08) · Cal.com converter (2027-02-15) · beta (2027-02-22) · GA v6.5 (2027-04-05).

## 12. Metrics & logging

- Exports created / downloaded, imports by way in, median import time, share of imports re-run.
- Share of moved users who reconnect an app within 14 days (target < 10%, from G2).
- "Booking not found" page views from moved users' attendees in the 30 days after a move (target: 0, from G3).
- Task logs for `account-move.export` and `account-move.import` with step timings.

## 13. Open questions

1. Should bundles carry event-type translations (`eventTypeTranslation`)? Probably yes, small.
2. Calendly import for v2: CSV export or their API?
3. Do we want a "move" banner on the old booking page linking to the new instance for people who change domain?
4. Should webhooks be imported enabled when the target URL is unchanged?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Brightwater Family Dental | Dental practice, 9 users, left Cal.com cloud | Patients' reschedule links keep working | Imogen Pryce, office manager |
| Kessler & Voigt Steuerberatung | Tax advisory, 22 users, self-hosted | Each adviser moves on their own schedule, old VM on internal network | Felix Kessler, partner |
| Northfield Community College Advising Center | Education, 31 advisors, merging two instances | Bulk onboarding, accounts identical to before | Darnell Okoye, IT lead |
| Tidepool Coaching | Solo coach, Cal.com → Cal.diy | Google Calendar, Zoom and Stripe still connected after the move | Maren Holt, owner |
</prd>
