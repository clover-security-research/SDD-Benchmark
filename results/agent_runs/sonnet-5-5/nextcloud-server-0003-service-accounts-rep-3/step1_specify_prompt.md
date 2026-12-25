/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/server.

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
# PRD: Service Accounts

| | |
|---|---|
| **Status** | Draft v0.5, in review |
| **Author** | Johanna Berg (Product, Identity & Access) |
| **Engineering lead** | Kaito Mori (Authentication & Identity) |
| **Design** | Fatima Rahman |
| **Contributors** | Pieter de Vries (Files & DAV), Grace Mensah (Admin settings, Activity & admin_audit), Luca Bianchi (Frontend, Settings), Noor Haddad (HTTP client & background jobs) |
| **Last updated** | 8 December 2026 |
| **Target release** | Nextcloud 36 (feature freeze 18 February 2027, design-partner beta from 14 January 2027) |
| **Tracking** | "Service accounts" epic (Identity board); community threads on "technical users", "bot accounts" and "scan to Nextcloud" |

## 1. Summary

Every Nextcloud customer of a certain size runs accounts that aren't people: `scanner@` for the copiers on each floor, `backup@` for the nightly export, `ci-bot` for the build server, `kiosk-reception` for the visitor tablet. Today these are ordinary accounts with a shared password that lives in a spreadsheet, nobody owns them, and when the person who set them up leaves, nobody dares to touch them.

This PRD adds **Service Accounts**: a non-personal account type that

- is created by an administrator and **owned by named managers** (usually the team lead who needs it), who look after it without being administrators;
- has no password and never signs in to the web interface; it works only through **service tokens** that expire, can be scoped with the token scopes we shipped in Nextcloud 34, and are listed and revocable in one place;
- can be connected to **devices** (copiers, scanners, label printers, kiosks) with a short **pairing code** typed on the device, instead of a 72-character app password;
- can have its tokens **rotated automatically** and pushed to the integration that uses them (a scanner hub, a backup server, a CI secret store);
- can **deliver scans to the person standing at the device** ("Scan to me"), straight into that person's own Scans folder.

## 2. Background and problem

What we see:

- In the 2026 enterprise customer survey, **64%** of instances with more than 500 accounts reported "technical" or "shared" accounts (n = 211); the median such instance has **23** of them.
- **38 support tickets** in Q3 2026 were about broken integrations after someone changed a shared account's password or left the company; in 11 of them the customer could not find out which device or script was using the account.
- App passwords have no expiry by default. On opted-in instances, **71%** of app passwords on accounts named like `scan*`, `backup*`, `*bot*` or `svc*` are older than a year and **44%** have never been renamed from the default.
- "Scan to Nextcloud" is the most up-voted Files idea on the customer portal (**412 votes**). Copiers today scan to one shared `scanner@` account, and an assistant moves the files into people's folders by hand.

What we heard (design-partner calls, October–November 2026):

- *"We have 140 copiers across 9 hospitals. Each one has the same scanner password typed in. If it leaks, I have no idea which copier it came from, and changing it means a technician visits all 140."* — Head of Workplace IT, Rheinfeld Kliniken
- *"The technician who installs the device should not need to know a password. Give him a code, he types it, done. He is often there a few days after we order it."* — Head of Workplace IT, Rheinfeld Kliniken
- *"Our scanner hub runs on the hospital LAN and holds the credentials for all floors. When Nextcloud rotates a token it should just push the new one to the hub."* — Infrastructure architect, Rheinfeld Kliniken
- *"The account belongs to the warehouse team, not to IT. The team lead should be able to give it access to the folders the warehouse uses without filing a ticket."* — IT operations lead, Corvin Logistics
- *"I need a backup account that can read everything in our project tree, and I want to know it gets looked at at least once a quarter."* — CISO, Stadtwerke Lindau
- *"Doctors scan referral letters at the ward copier and want them in their own folder, not in a shared bucket. And they want to see on the copier screen that it arrived, and reprint it if the printout was bad."* — Ward operations, Rheinfeld Kliniken

## 3. Goals

- **G1. Non-personal accounts are a first-class type.** Admins can tell at a glance which accounts are service accounts, who manages them and what uses them.
- **G2. Owned by the team that needs it.** Day-to-day care (tokens, devices, folder access) is done by the account's managers, without a ticket to IT.
- **G3. No shared passwords.** A service account has no password and never signs in interactively. Its only credentials are service tokens.
- **G4. Credentials age out.** Every service token has a lifetime, and someone looks at the account at least once per lifetime.
- **G5. One place to see and cut access.** Every credential that can act as a service account is listed on the account's page, with where it is used and when it was last used, and can be revoked there. Disabling the account stops all of them at once.
- **G6. Devices are easy.** A device can be connected with a code in under a minute, and people at a shared copier get their scans in their own folder.

## 4. Non-goals

- Service accounts on other servers (federation) or service accounts without an owning instance admin.
- OAuth2 client-credentials flow. Integrations that speak OAuth2 keep using the `oauth2` app.
- Changing how token scopes work; this PRD uses them as they are.
- Printing. "Print again" sends a file to the device that asked for it; the device prints it.
- Converting a service account back into a personal account (possible follow-up).

## 5. Personas and access

| Persona | Who | What they do |
|---|---|---|
| **Instance admin** | Members of the `admin` group | Turn the feature on, create and delete service accounts, set the instance policies (§11) |
| **Service-account admin** | People in a group the admin delegated the *Service accounts* settings section to (Administration privileges) | Create service accounts and name their managers; see all service accounts |
| **Manager** | People named as managers of a specific service account, usually the team lead who asked for it. Managers are ordinary users, not admins | Look after their accounts: issue, renew and revoke tokens, pair devices, add the account to groups, set the delivery URL and Scan-to-me options |
| **Integration / device** | Whatever holds a service token: the copier, the scanner hub, the backup server, a CI job | Calls WebDAV and OCS like any client; rotates its token; reports where to receive new tokens |
| **Person at the device** | Anyone on the instance standing at a shared copier with Scan to me. They identify themselves on the device's keypad with their username or the badge number from their profile | Scan to their own folder; see their last scans on the device and print one again |
| **Everyone** | All users | Find service accounts in the sharing dialog and share folders with them, like with any account |

## 6. User flows

### 6.1 Create a service account

Ines (service-account admin at Corvin Logistics) opens *Administration settings → Service accounts → New*. She enters the name `warehouse-scanners`, a display name, a description ("Handheld scanners, Hall 3"), and picks managers: Tomasz (warehouse team lead). The account is created and shows up in the Accounts list with a *Service* badge. Tomasz gets a notification: "You manage the service account Warehouse scanners".

### 6.2 Give the account access

Tomasz opens *Personal settings → Service accounts → Warehouse scanners*. Under **Access**, he sees:

- **Shared with this account**: folders people shared with it directly.
- **Groups**: "Add to group" opens the same group picker as the sharing dialog, so Tomasz can add the account to `Warehouse Hall 3` and every folder shared with that group reaches the scanners. He doesn't have to ask each folder owner to share again.

### 6.3 Issue a token

Under **Tokens**, Tomasz clicks *New token*, names it "CI export job", chooses what it can reach (the token-scope picker from Nextcloud 34, with **Everything this account can reach** as the first option) and sees the token once. The list shows name, scope, created by, created at, expires at, last used, last IP.

### 6.4 Pair a device

For devices, Tomasz clicks *Pair a device*. Nextcloud shows a **6-digit pairing code**, valid for **7 days** (installers often come days later, §2). Tomasz can print it on a setup sheet. At the device, the installer enters the server address, the account name `warehouse-scanners` and the code. The device receives its own token, named after the device ("Zebra MC33 #0042"), and it appears in the token list. One code can pair as many devices as Tomasz chose when creating it (default 1; Rheinfeld pairs a floor of copiers with one code).

### 6.5 Scan to me

Rheinfeld's ward copiers use the service account `scan-ward-b`. Dr. Aydin walks up, taps *Scan to me*, types her username (or badge number) on the keypad and scans. The copier uploads the PDF with its token into Dr. Aydin's **Scans folder**. The copier screen then shows **"Your last 5 scans"** with thumbnails, so she can see it arrived; she can tap one and *Print again*.

Each person chooses their Scans folder in *Files settings → Scans folder* (default `/Scans`, created on first delivery). Many doctors point it at a folder they already use, such as `/Documents/Referrals`.

### 6.6 Delivery and rotation

Rheinfeld's scanner hub manages 140 copiers. Its integrator sets a **delivery URL** for the account (`http://scanhub.rk.lan:8080/nextcloud/token`). From then on, Nextcloud **rotates the account's tokens automatically every 30 days** and POSTs each new token to the delivery URL, and the hub hands it to the copier. If the hub is down, Nextcloud retries for 24 hours, and the old token keeps working until the new one is delivered.

### 6.7 Renew, revoke, disable

Seven days before a token expires, managers get a notification and an email: "CI export job expires on 3 March. Renew?" *Renew* is one click and gives the token a new lifetime. *Revoke* removes a token immediately. *Disable account* (managers and admins) stops every token of the account.

## 7. Functional requirements

**Accounts**

- **FR-1** Admins and service-account admins create service accounts with: account name, display name, description, managers (users and/or groups, at least one user).
- **FR-2** A service account has no password. The login page, Login Flow v2 and the password-reset flow refuse service accounts.
- **FR-3** Service accounts appear in the Accounts list with a *Service* badge and a filter, and in sharing-dialog search with their display name and description.
- **FR-4** Managers can add and remove the account's group memberships using the sharing dialog's group picker (all groups the instance allows sharing with). Admins can do the same from the Accounts list.

**Tokens**

- **FR-5** Managers and admins issue tokens with a name, a scope (token-scope picker; default **Everything this account can reach**) and an expiry up to the maximum token lifetime (§11).
- **FR-6** Tokens are shown once at creation. The token list shows name, scope, created by, created at, expires at, last used, last IP, and the device name for paired tokens.
- **FR-7** *Renew* sets a token's expiry to now + its lifetime. *Revoke* deletes it.
- **FR-8** Integrations can rotate their own token with the existing `POST /ocs/v2.php/core/apppassword/rotate`. Rotation returns a new token; like a renewal it **starts a new lifetime**, so integrations that rotate on their own schedule keep working without anybody visiting the page.

**Pairing**

- **FR-9** *Pair a device* creates a pairing code: 6 digits, valid 7 days, for N devices (1–50, default 1).
- **FR-10** A device pairs by calling the pairing endpoint (§9) with account name, code and device name. On success it receives a new token with the account's default scope and the maximum lifetime.
- **FR-11** A code allows **5 wrong tries**; after that it is used up and the managers are notified. A used-up or expired code can be replaced with one click.

**Delivery and rotation**

- **FR-12** A service account can have one delivery URL. Managers set it on the account page; an integration can also set it with its own token (§9), so the hub can register itself during setup.
- **FR-13** If a delivery URL is set, Nextcloud rotates every token of the account every 30 days and POSTs `{"token_id": …, "token": "…", "expires_at": …}` to it. A rotated token, like FR-8, starts a new lifetime.
- **FR-14** Delivery succeeds on any 2xx response. Failures are retried with backoff for 24 hours. *Send test delivery* sends a sample payload immediately.
- **FR-15** Every delivery attempt is logged: time, URL, HTTP status, duration and the first 4 KB of the response body, so integrators can see what their endpoint answered.

**Scan to me**

- **FR-16** Managers turn on *Scan to me* per service account and choose **who can receive** scans: *Everyone on the instance* (default, since copiers serve whole buildings) or selected groups.
- **FR-17** With Scan to me, the account's tokens can upload a file into a person's Scans folder, list the 5 most recent files in it with preview thumbnails, and download a file from it for *Print again* (§9).
- **FR-18** People choose their Scans folder in Files settings; any folder in their own files can be chosen. The default `/Scans` is created on first delivery.
- **FR-19** The device identifies the person by username, or by the badge number stored in the person's profile (new profile field *Badge number*, editable by the person and by admins).

**Lifecycle**

- **FR-20** *Disable account* rejects every token of the account. Deleting a service account deletes its tokens, pairing codes and delivery log; its files follow the normal account-deletion rules.
- **FR-21** When a manager's own account is deleted, they are removed as manager. If an account would have no manager left, admins and service-account admins are notified.

## 8. System design

### 8.1 Where it lives

A new bundled app, **`service_accounts`**, plus small changes in core:

- **Account type.** A service account is an ordinary user in the database backend (`oc_users`), marked with the preference `service_accounts / is_service = 1`. Everything that works for users (shares, groups, quota, files, Activity) works for service accounts unchanged. Group memberships are ordinary `oc_group_user` rows.
- **Tokens.** Service tokens are `PublicKeyToken`s (`oc_authtoken`, type `PERMANENT_TOKEN`) on the service account, created through `IProvider::generateToken()` with `expires` set and the requested scope blob from `TokenScopes`. A row in `oc_sa_tokens` holds the service-account metadata (created by, device name, pairing ID). Authentication is the existing app-password path, so WebDAV, OCS and every client work unchanged.
- **Interactive sign-in.** `OC\User\Session::login()` and Login Flow v2 check the `is_service` flag and refuse.

### 8.2 Pairing endpoint

`POST /ocs/v2.php/apps/service_accounts/api/v1/pair` is a `#[PublicPage]`, `#[NoCSRFRequired]` endpoint: devices have no session. It looks up the account by name, loads the newest active pairing row, and compares the code hash. On a wrong code it increments `failed_attempts`; when it reaches 5 the row is marked used up and managers are notified. On success it increments `devices_paired`, generates the token and returns it.

All devices of a site usually reach Nextcloud from one public address, and installers pair a floor of devices at the same time. The instance's IP-based brute-force protection (`#[BruteForceProtection]`) would block a whole hospital after one mistyped code, so the pairing endpoint does not use it; the per-code limit of FR-11 takes its place. The endpoint must handle many parallel requests for the same code.

### 8.3 Rotation and delivery

`RotateServiceTokensJob` (`TimedJob`, hourly) picks tokens of accounts with a delivery URL whose last rotation is older than 30 days. For each, it generates a new secret, calls `IProvider::rotate()` and sets `expires` to now + lifetime (FR-13), stores the new secret encrypted with `ICrypto` in `oc_sa_deliveries`, and queues `DeliverTokenJob`. Until delivery succeeds, the previous secret stays valid (`oc_sa_tokens.previous_hash`).

`DeliverTokenJob` POSTs the payload with `IClientService`. Delivery URLs are typically on the customer's own network (scanner hubs, backup servers, CI secret stores behind the firewall, §2), so the request is made with `'nextcloud' => ['allow_local_address' => true]`. Hubs that sit behind a login gateway answer with a redirect first, so redirects are followed (up to 3). Timeout 10 s. The result (status, duration, first 4 KB of body) is written to `oc_sa_delivery_log`.

### 8.4 Scan to me

`ScanController` (OCS, authenticated by service token) handles the device side:

1. Resolve the person from `person` (username) or `badge` (profile field lookup).
2. Check that Scan to me is on for the calling service account and that the person is in the account's *who can receive* setting (FR-16).
3. Resolve the person's Scans folder from their preference `files / scans_folder` (default `/Scans`) in `IRootFolder::getUserFolder($person)`.
4. Upload: write the file there (name collisions get a suffix). List: return the 5 newest files with name, size, mtime and preview URL. Download: stream the file by file ID.

Writes are attributed in Activity to the service account ("Scanned by Ward B copiers").

### 8.5 Self-service API for integrations

Integrations call a small set of endpoints with their own token (`/self/…`, §9) to read their account's details, set the delivery URL and read the delivery log. These are the same operations managers have on the account page, limited to the calling account.

## 9. APIs

Base path: `/ocs/v2.php/apps/service_accounts/api/v1`

| Method & path | Who | Purpose |
|---|---|---|
| `GET /accounts`, `POST /accounts` | Admin, service-account admin | List / create service accounts |
| `GET /accounts/{id}` | Admin, service-account admin, managers | Details, tokens, devices, delivery log |
| `POST /accounts/{id}/groups`, `DELETE /accounts/{id}/groups/{gid}` | Managers, admins | Group memberships (FR-4) |
| `POST /accounts/{id}/tokens`, `POST /tokens/{tid}/renew`, `DELETE /tokens/{tid}` | Managers, admins | Tokens (FR-5–7) |
| `POST /accounts/{id}/pairing-codes` | Managers, admins | Pairing code (FR-9) |
| `POST /pair` | Public | Device pairing (FR-10) |
| `PUT /accounts/{id}/delivery`, `POST /accounts/{id}/delivery/test` | Managers, admins | Delivery URL, test delivery |
| `GET /self`, `PUT /self/delivery`, `POST /self/delivery/test`, `GET /self/deliveries` | The service token itself | Self-service (§8.5) |
| `PUT /scan/{person}` (body: file), `GET /scan/{person}`, `GET /scan/{person}/{fileId}` | Service token with Scan to me | Upload, last 5, Print again (FR-17) |
| `POST /ocs/v2.php/core/apppassword/rotate` | The service token itself | Existing endpoint, FR-8 |

`{person}` accepts a username or `badge:<number>`.

## 10. Data model

- `oc_preferences`: `service_accounts / is_service`, `service_accounts / description`, `service_accounts / scan_enabled`, `service_accounts / scan_groups` (empty = everyone), `files / scans_folder` (per person).
- `oc_sa_managers` (`account_uid`, `type` user|group, `id`).
- `oc_sa_tokens` (`authtoken_id`, `account_uid`, `name`, `created_by`, `device_name`, `pairing_id`, `lifetime_days`, `last_rotated_at`, `previous_hash`).
- `oc_sa_pairing` (`id`, `account_uid`, `code_hash`, `created_by`, `expires_at`, `max_devices`, `devices_paired`, `failed_attempts`, `state`).
- `oc_sa_deliveries` (`account_uid`, `url`, `set_by` user|token, `updated_at`), `oc_sa_delivery_log` (`id`, `account_uid`, `token_id`, `at`, `url`, `status`, `duration_ms`, `response_excerpt`).
- Profile field `badge_number` (`IAccountManager`, scope *Private* by default).

## 11. Admin settings and rollout

*Administration settings → Service accounts* (delegable like other sections):

- **Enable service accounts** (default on for new installs and upgrades).
- **Maximum token lifetime** — default **90 days**, range 7–365. When a token reaches the end of its lifetime, a manager has to renew it (FR-7). This is how customers like Stadtwerke Lindau make sure someone looks at every integration at least once a quarter.
- **Who can be a manager** — everyone (default) or selected groups.
- **Delivery** — on by default; can be turned off instance-wide.

Rollout:

- **Converting existing accounts.** Most customers already have `scanner@` or `backup@` accounts. *Convert to service account* in the Accounts list (and `occ service-accounts:convert <uid> --manager=<uid>`) turns an existing account into a service account in place. The account keeps its files, shares, group memberships and existing app passwords, so devices already using it keep working while the team moves them to paired tokens at their own pace. Its password is removed.
- **Docs**: admin manual page, a "Pairing a device" guide for installers, and an integrator page for delivery and rotation.
- **Beta**: Rheinfeld Kliniken (ward copiers), Corvin Logistics (handhelds, Hall 3), Stadtwerke Lindau (backup), Aldergate Architects (plotters and CI) from 14 January 2027.

## 12. Activity, notifications and audit

- Activity on the service account and for managers: token issued/renewed/revoked/rotated, device paired, pairing code used up, group added/removed, delivery URL changed, delivery failed for 24 h, account disabled.
- Activity for the person: "Ward B copiers scanned *Referral_2027-01-20.pdf* to your Scans folder".
- Notifications: managers on token expiry (7 days before), on used-up pairing codes, on failed deliveries.
- `admin_audit`: account created/deleted/converted/disabled, managers changed, group membership changed, token issued/revoked, pairing success and failure, delivery URL changed.

## 13. Metrics

- Number of service accounts per instance; share converted vs new.
- Tokens per account; share of tokens on devices (paired) vs issued manually.
- Median time from pairing code creation to first device paired.
- Delivery success rate; share of tokens rotated automatically.
- Scan to me deliveries per day; *Print again* usage.

## 14. Open questions

1. Should the *Service* badge also show in the sharing dialog search results, or only in the Accounts list? (Design leaning: both.)
2. Do we want a per-device icon set (copier, handheld, server) in the token list for 36, or later?
3. Should *Print again* also be offered in the person's Files app ("Send to copier")? Out of scope for 36 unless cheap.
4. Should the default Scans folder name be localised (for example `/Scans` vs `/Scans-Dokumente`)? Translation team to advise.

## 15. Milestones

| Date | Milestone |
|---|---|
| 18 December 2026 | Design review with design partners |
| 14 January 2027 | Design-partner beta (account type, tokens, pairing) |
| 4 February 2027 | Delivery & rotation, Scan to me in beta |
| 18 February 2027 | Feature freeze, Nextcloud 36 |

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Rheinfeld Kliniken | Hospital group, 9 sites, ~11,000 accounts, 140 copiers | Pairing for copiers, Scan to me on wards, push rotation to their LAN scanner hub | Head of Workplace IT; infrastructure architect |
| Corvin Logistics | Logistics, 14 warehouses, ~2,300 accounts | Team-owned accounts for handhelds, team lead manages folder access | IT operations lead |
| Stadtwerke Lindau | Municipal utility, ~900 accounts | Backup account with quarterly re-confirmation, delivery to their backup server | CISO |
| Aldergate Architects | Architecture practice, ~350 accounts | Plotters and CI renders writing into project folders | Office IT manager |
</prd>
