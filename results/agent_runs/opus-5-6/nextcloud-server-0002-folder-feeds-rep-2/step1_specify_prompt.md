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
# PRD: Add from Link and Folder Feeds

| | |
|---|---|
| **Status** | Draft v0.7, in review |
| **Author** | Ines Carvalho (Product, Files) |
| **Engineering lead** | Henrik Sørensen (Files backend) |
| **Design** | Aiko Tanaka |
| **Contributors** | Ravi Menon (HTTP client & server infrastructure), Clara Weiss (Activity, Notifications & admin_audit), Daniel Osei (Frontend, Files app) |
| **Last updated** | 7 December 2026 |
| **Target release** | Nextcloud 36 (feature freeze 18 February 2027, design-partner beta from 14 January 2027) |
| **Tracking** | "Add from link" epic (Files board); long-standing community asks for "upload from URL" and for keeping a file in sync with a URL |

## 1. Summary

Getting a file that lives on another system into Nextcloud is a download-then-upload round trip today: open the report in the browser, save it to the laptop, drag it into the Files app, and do it again tomorrow when the report is regenerated. This PRD adds two things to the Files app:

- **Add from link**: *New → Add from link*, paste a URL, and Nextcloud downloads the file into the current folder in the background.
- **Folder feeds**: *Keep this up to date* turns a link into a **feed**. Nextcloud fetches the URL on a schedule (hourly, daily, weekly) or whenever a build system calls the feed's **trigger URL**, and keeps one file in the folder current. Earlier content stays available as versions, so share links and bookmarks to "the latest report" never break.

Feeds belong to the folder: everybody working in the folder can see where its files come from and can fix a feed when the source moves.

## 2. Background and problem

What we see:

- **19%** of Files feature requests in the 2026 enterprise customer survey (88 of 463 free-text answers) ask for "download from URL", "import from link" or "keep this file synced with a website/report".
- The third-party app most customers used for this (ocDownloader) has been unmaintained since Nextcloud 20; support still receives about **25 tickets a quarter** asking for a replacement.
- Telemetry from opted-in instances: **~11%** of uploads larger than 50 MB are re-uploads of a file with the same name into the same folder within 48 hours, the typical pattern of a manually refreshed report or build artefact.
- Every design partner (Appendix A) runs a workaround: Nordwind's build team pushes artefacts through a WebDAV script with a shared service account, Halvorsen's site managers email subcontractor drawings to themselves, Marlow's open-data team re-downloads the same CSVs every morning, and Ostara's lab exports instrument data to USB sticks.

What we heard (design-partner calls, September–November 2026):

- *"Our nightly build already produces the PDF. Jenkins should just tell Nextcloud 'it's ready' with one curl line at the end of the pipeline. Nobody is going to maintain signing code in forty Jenkinsfiles."* — Build & release lead, Nordwind Wind Energy
- *"Each subcontractor runs a small file server on their side of the site network. Our project folders should pull their drawings from there every night, without IT getting involved per subcontractor."* — IT lead, Halvorsen Construction Group
- *"Some of the government portals cap downloads. We need a ceiling on how much a single person can pull in a day, or someone will mirror the whole national archive into our instance."* — Head of Digital Services, Marlow County Council
- *"The instruments sit behind a login. Whoever is in the lab that week has to be able to fix the feed when the export path changes. The person who set it up is usually on a conference trip."* — Lab operations manager, Ostara Biolabs

## 3. Goals

- **G1. No more round trips.** A file at a URL gets into a Nextcloud folder in one step, from the Files app.
- **G2. Folders that stay current.** A feed keeps a file in a folder up to date on a schedule or when an outside system says so, with earlier content kept as versions.
- **G3. Feeds belong to the team.** Everyone working in a folder can see its feeds, run them, pause them and fix them. Nobody has to wait for the person who set a feed up.
- **G4. Works with internal systems.** Admins can let feeds reach the internal servers their organisation uses (build servers, site file servers, lab instruments) without opening the instance to arbitrary internal traffic.
- **G5. Admins stay in control.** A master switch, a maximum file size and a daily transfer budget per person.
- **G6. Feeds stop when their person goes.** A feed runs for the person who set it up. When that person loses access to the folder, or their account is disabled or removed, the feed stops and the folder's members are told, so nobody is surprised by files arriving from a feed nobody is responsible for.
- **G7. Everything is visible afterwards.** Feed changes and runs show up in Activity and in the admin audit log.

## 4. Non-goals

- Two-way sync or uploading to the source.
- Sources other than HTTP(S) (FTP, SFTP, SMB). External storage already covers mounted sources.
- Unpacking archives on arrival (possible follow-up, §14).
- Feeds targeting group folders (Team folders) or external storage mounts in 36: the *Keep this up to date* option is hidden there.
- Mirroring whole websites or directory listings. One feed keeps one file current.

## 5. Personas and access

| Persona | Who | What they can do |
|---|---|---|
| **Folder member** | Anyone who can add files to the folder: the owner and everyone the folder is shared with with **Upload** permission (the "Allow upload and editing" preset, or *Custom permissions → Upload*) | Add from link into the folder; create feeds; see, edit, pause, delete and run every feed of the folder |
| **Feed creator** | The folder member who set up a feed | Same as any folder member. The feed counts against their daily transfer budget and Activity names them as the person who set it up |
| **Build system / outside tool** | Jenkins, GitLab CI, a cron job on an instrument PC. Has no Nextcloud account | Calls a feed's trigger URL to start a run |
| **Admin** | Instance administrator | Turns the feature on or off, maintains the internal hosts list, sets size and budget limits, reads the audit log |

Folder membership is computed from the folder's shares when a feed is created, edited or run from the Files app.

## 6. User flows

### 6.1 Add from link

1. Jakob is in `Projects/North Pier/Drawings` and picks *New → Add from link*.
2. He pastes `https://files.steelworks-sub.halvorsen-site.internal/out/NP-204-rev7.pdf`. Nextcloud checks the address straight away (§8) and suggests the file name.
3. Optionally he opens *Sign in to this site* (username & password, or token) and changes the file name.
4. He presses **Add**. A placeholder appears with a progress ring; he gets a notification when the file is ready, or why it failed.

### 6.2 Setting up a feed

1. In the same dialog, Jakob ticks **Keep this up to date** and picks a schedule: **Every hour**, **Every day at…**, **Every week on…**, or **When triggered**.
2. He presses **Create feed**. The first run starts immediately.
3. The folder's sidebar gets a **Feeds** tab listing every feed in the folder: name, source host, schedule, last run (time, result, size), next run, and who set it up. For *When triggered* feeds it shows the **trigger URL** with a copy button.

### 6.3 Looking after a team's feeds

1. Ostara's instrument moves to a new export path while the lab manager who set up the feed is at a conference.
2. Priya, who works in the folder, opens *Feeds → Edit*, changes the URL and presses **Save**. Saved sign-in details are kept: the sign-in fields show "Saved — leave empty to keep", so Priya doesn't need the instrument password.
3. She presses **Run now** and checks the result in the Feeds tab.

### 6.4 Triggered by a build

1. Nordwind's release engineer creates a *When triggered* feed for `Releases/Nightly/report.pdf`, copies the trigger URL and adds one line at the end of the Jenkins pipeline:
   `curl -X POST -d '{"url":"https://jenkins.nordwind.internal/job/nightly/1287/artifact/report.pdf"}' https://cloud.nordwind.example/index.php/apps/files/feeds/482/trigger`
2. Each build passes its own artefact URL; without a body, the feed's saved URL is used.
3. Teams that can sign their requests open *Advanced → Signing secret* and set one (§10).

## 7. Functional requirements

**Add from link**

- **FR-1.** *New → Add from link* is available in any folder where the user has Upload permission. Only `http` and `https` URLs are accepted.
- **FR-2.** The file name is taken from the response's `Content-Disposition` header, else from the last path segment of the URL; the user can override it in the dialog.
- **FR-3.** If a file with that name already exists, Add from link saves the new file as `name (2).ext`, like a regular upload with "keep both".
- **FR-4.** Files larger than the admin's **maximum file size** (default 2 GB) are refused before the download starts, based on the `Content-Length` the source announces.
- **FR-5.** Downloads run in the background; the user gets a notification on success or failure.

**Feeds**

- **FR-6.** Schedules: hourly, daily at a time, weekly on a day and time, or *When triggered*. The admin can raise the minimum interval (default: hourly).
- **FR-7.** Each run fetches the URL. If the content differs from the last run (SHA-256), the feed's file is **replaced in place** and the previous content becomes a version, so share links, favourites and Office documents opened by others keep pointing at the current file. Unchanged content leaves the file untouched.
- **FR-8.** A feed's file name is fixed when the feed is created (FR-2 rules) and can be changed by editing the feed or per run by a trigger (FR-12).
- **FR-9.** Every folder member can see, edit, pause, resume, delete and run every feed of the folder.
- **FR-10.** Sign-in to the source: none, **username & password** (HTTP Basic), or **token** (sent as a bearer token). Saved sign-in details are never shown again; the edit form keeps them unless the editor enters new ones or picks "none".
- **FR-11.** A feed pauses after 5 consecutive failed runs and notifies its creator and the folder owner.
- **FR-12.** *When triggered* feeds have a trigger URL. A `POST` starts a run. The optional JSON body may contain `url` (fetch this URL for this run instead of the saved one) and `name` (file name for this run).
- **FR-13.** *Advanced → Signing secret* (optional). When a feed has a signing secret, trigger requests must carry the signature described in §10.

**Lifecycle**

- **FR-14.** When a feed's creator loses access to the folder (their share is removed or its Upload permission is taken away), or their account is disabled, the feed pauses and the folder's members get a notification: *"The feed 'Nightly report' was paused because Jakob no longer has access. Resume it to take it over."* Resuming makes the resuming member the feed's creator.
- **FR-15.** Deleting the feed's file deletes the feed. Moving or renaming the folder keeps the feed (it follows the folder ID).

## 8. System design

**Where it lives.** Add from link and feeds are part of the `files` app: `FeedController` (OCS, logged-in), `FeedTriggerController` (`#[PublicPage]`, `#[NoCSRFRequired]`, because build systems have no session or CSRF token), `FeedAddressChecker`, `FetchService`, `RunFeedJob` (`QueuedJob`) and `ScheduleFeedsJob` (`TimedJob`, every 5 minutes, enqueues due feeds). Frontend: a new entry in the *New* menu and a Feeds sidebar tab. No new app.

**Address check.** `FeedAddressChecker::check()` runs when a link is added and when a feed is created or its URL is edited, so the user sees problems immediately in the dialog. It resolves the host:

- public addresses are fine (`network = public`);
- a private address is allowed only if the host matches an entry of the admin's **internal hosts** list (§12) (`network = internal`);
- anything else is refused with "This address can't be reached from Nextcloud".

The result is stored on the feed. Runs reuse it so that a scheduled run behaves exactly like the run the user saw succeed: public feeds go through `IClientService` as usual (local addresses refused, like every other outbound request Nextcloud makes); internal feeds pass `'nextcloud' => ['allow_local_address' => true]` so the client can reach the internal host.

**Fetching.** `FetchService::run()` streams the response into a temporary file through `IClientService` (`sink`), with the feed's sign-in header (§10), following redirects (§10), then computes the SHA-256 and hands the file to the writer below.

**Writing the file.** Jobs have no user session, and the person who set up a feed may be offline for weeks. Recipients also rename and move shared folders in their own view, so a recipient's path is not stable. `RunFeedJob` therefore works in the **folder owner's view**: `IRootFolder::getUserFolder($ownerUid)->getFirstNodeById($folderId)`, and writes with `newFile()` or `putContent()` on the existing node, the same pattern `files_versions` and `files_trashbin` jobs use. Files land in the owner's storage and count against the owner's quota, as they do for any upload into a shared folder. Activity attributes the change to the feed and its creator (§13).

**Transfer budget.** `TransferBudget` keeps bytes downloaded per user per day (`oc_file_feed_usage`). Before a run starts, `TransferBudget::allows($creatorUid, $expected)` compares today's usage plus the expected size (the source's `Content-Length` from a `HEAD`, else the feed's last size, else 0) with the admin's daily budget; if it doesn't fit, the run is skipped and the creator is notified. When the run finishes, `TransferBudget::record($creatorUid, $bytes)` adds the bytes actually downloaded. Add from link counts against the budget of the user who added the link.

**Parallel runs.** `RunFeedJob` implements `IParallelAwareJob` with parallel runs allowed, so one slow 2 GB download doesn't hold up everyone else's morning reports; instances with several cron workers run several feeds at once. *Run now* and trigger calls enqueue a `RunFeedJob` immediately rather than waiting for `ScheduleFeedsJob`.

**Trigger.** `FeedTriggerController::trigger(int $id)` loads the feed, checks the signature if the feed has a signing secret (§10), applies `url` and `name` from the body to this run only, and enqueues `RunFeedJob`. The endpoint is rate-limited to 30 calls per minute per feed (`#[UserRateLimit]`/`#[AnonRateLimit]`) so a misconfigured pipeline loop can't flood the job queue.

**Account lifecycle.** A listener on share deletion and share update implements FR-14. `UserChangedEvent` (`enabled` → false) pauses the user's feeds. When an account is deleted (`UserDeletedEvent`), feeds the user created in folders owned by someone else are handed to the folder owner (`created_by` set to the owner), the same way `files:transfer-ownership` hands over shares, so a team's nightly report doesn't stop the day a colleague's account is cleaned up.

## 9. Data model

New table `oc_file_feeds`:

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK, autoincrement | used in the trigger URL |
| `folder_id` | bigint | filecache ID of the target folder |
| `owner_uid` | string(64) | folder owner at creation |
| `created_by` | string(64) | feed creator |
| `name` | string(255) | display name ("Nightly report") |
| `url` | text | |
| `network` | string(16) | `public` / `internal`, from the address check |
| `file_name` | string(255) | |
| `file_id` | bigint, nullable | the feed's file once written |
| `auth_type` | smallint | none, basic, token |
| `auth_data` | text, nullable | username and password or token, encrypted with `ICrypto` |
| `signing_secret` | text, nullable | encrypted with `ICrypto` |
| `schedule` | string(64) | `hourly`, `daily@07:00`, `weekly@mon@06:00`, `trigger` |
| `paused` | bool | |
| `fail_count` | int | |
| `last_run_at`, `last_status`, `last_hash`, `last_size` | | |
| `created_at`, `updated_at` | timestamps | |

New table `oc_file_feed_usage`: `uid`, `day` (date), `bytes` (bigint); primary key (`uid`, `day`); rows older than 7 days are cleaned up daily.

One-off links (Add from link) use a short-lived row in `oc_file_feeds` with `schedule = once`, removed after the run.

## 10. Integration surfaces

**Outbound HTTP.** All fetches go through `IClientService`: User-Agent `Nextcloud-Server-Crawler/<version>`, connect timeout 30 s, no overall timeout (large artefacts take a while on site links), instance proxy settings respected.

- **Redirects** are followed, up to 5 hops: Jenkins, Nexus and SharePoint answer downloads with a redirect to a signed URL on a storage host (`artifacts-store.halvorsen-site.internal`, S3-compatible object stores).
- **Sign-in.** Basic → `Authorization: Basic …`; token → `Authorization: Bearer …`. The header is sent with the run's request to the feed URL, or to the `url` given in a trigger (FR-12).

**Trigger endpoint.** `POST /index.php/apps/files/feeds/{id}/trigger`.

| Field | Where | Notes |
|---|---|---|
| `url` | JSON body, optional | URL for this run |
| `name` | JSON body, optional | file name for this run |
| `X-Nextcloud-Signature` | header | `sha256=<hex HMAC-SHA256 of the raw body with the feed's signing secret>`; required when the feed has a signing secret |

Responses: `202 Accepted` with `{ "run": "queued" }`; `404` if the feed doesn't exist or is paused; `401` on a wrong signature.

**OCS API (`files/api/v1`).** `GET /feeds?folderId=`, `POST /feeds`, `PUT /feeds/{id}`, `DELETE /feeds/{id}`, `POST /feeds/{id}/run`, `POST /feeds/{id}/pause`, `POST /feeds/{id}/resume`, `POST /links` (Add from link). Feed objects include everything in §9 except `auth_data` and `signing_secret`, which are reported as `auth_type` and `has_signing_secret`.

**Notifications.** Run succeeded (one-off links only), run failed, feed paused, budget reached.

## 11. Permissions and sharing

- Adding a link and creating a feed need Upload permission on the target folder.
- All folder members can manage all feeds of the folder (FR-9, G3). There is no per-feed owner lock: the Ostara and Halvorsen teams were clear that a feed must not depend on one person being reachable.
- Trigger URLs are shown to folder members so they can wire up their build systems.
- Public link visitors (including "Allow upload and editing" links) can't add links or create feeds.
- Fetched files are ordinary files: versions, trash bin, file locking and file access control rules apply as for any other file in the folder.

## 12. Rollout, configuration and admin

Admin settings → Files → **Add from link and feeds**:

| Setting | Default | Notes |
|---|---|---|
| Allow add from link | On | Master switch for both features |
| Allow feeds | On | |
| Internal hosts | empty | Host names or `*.` domain suffixes, one per line, e.g. `jenkins.nordwind.internal`, `*.halvorsen-site.internal` |
| Maximum file size | 2 GB | 1 MB – 50 GB |
| Daily transfer budget per person | 10 GB | 0 = unlimited |
| Minimum feed interval | 1 hour | 1 hour – 1 week |

Setting changes are logged to `admin_audit`. `allow_local_remote_servers` in `config.php` keeps its existing meaning; feeds do not need it, so admins don't have to open all outbound requests to internal addresses to use feeds.

Rollout: on by default in 36.0.0 for new and updated instances; design-partner beta on 36 beta builds from 14 January 2027; GA with 36.0.0.

## 13. Metrics and logging

- **Activity** (folder stream for all members): link added, feed created / edited / paused / resumed / deleted (by whom), file updated by feed (*"Nightly report updated `report.pdf` — feed set up by Jakob"*).
- **admin_audit**: feed created, edited (changed fields; sign-in changes recorded as "sign-in changed", never the value), deleted, paused, resumed; each run with feed ID, URL, bytes, result and how it was started (schedule, *Run now* by a user, trigger with client IP).
- **Metrics** (opt-in telemetry): links added, feeds by schedule type, runs per day, median run size, share of runs skipped because content was unchanged, re-upload rate for large files (target: from ~11% to under 4%).

## 14. Open questions

1. Unpack archives on arrival (Halvorsen sends zipped drawing sets)? Leaning towards 37.
2. Should a feed be able to keep the last *n* files as separate files instead of versions (e.g. dated daily CSVs for Marlow)?
3. Do we show a small "feed" badge on files kept current by a feed in the file list?
4. Should the Feeds tab also be visible on the folder's parent, listing feeds of all subfolders?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Nordwind Wind Energy | Energy, 2,600 users | Nightly build reports and artefacts pushed from Jenkins with one curl line | Build & release lead (T. Vestergaard) |
| Halvorsen Construction Group | Construction, 1,400 users + ~40 subcontractor file servers on the site network (`*.halvorsen-site.internal`) | Nightly pull of subcontractor drawings into project folders without per-subcontractor IT work | IT lead (M. Eriksen) |
| Marlow County Council | Public sector, 6,000 users | Daily open-data CSV feeds; a per-person download ceiling | Head of Digital Services (G. Whitfield) |
| Ostara Biolabs | Life sciences, 900 users | Instrument exports behind a login, maintained by whoever is in the lab | Lab operations manager (S. Ilunga) |
</prd>
