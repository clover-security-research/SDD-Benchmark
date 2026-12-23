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
# History Import — bring Slack, Mattermost and Microsoft Teams history into your existing Zulip organization

**Status:** Approved for build · **Target:** Zulip Cloud 2027-03-16, Zulip Server 13.0
**PM:** Priya Natarajan · **Eng lead:** Tomás Reyes · **Design:** Lena Kowalczyk · **Support liaison:** Adeola Okafor
**Last updated:** 2026-12-04

> One line: an organization that is already using Zulip can import the history of the Slack, Mattermost or Microsoft Teams workspace it is leaving — channels, direct messages, people and files — into the organization it already has, without starting over.

---

## 1. Background & problem

Today, every Zulip data import creates a **new** organization. The self-serve Slack import on Zulip Cloud (`/new/` → *Import chat history?*) and the `manage.py import` path for self-hosted servers both end in `do_import_realm`, which builds a realm from scratch. Our own help center tells customers who already have an organization to "email support@zulip.com to get it deleted, so that you can start the import process."

That is not how migrations happen in practice. Teams almost never move in one weekend: they pilot Zulip with one department, run both tools in parallel for weeks, and only then decide to switch. By the time they want their history, they have weeks of real Zulip conversations, channels they've configured, groups, custom emoji and integrations, and deleting the organization to import is a non-starter.

What we've heard:

- **212 support tickets** in H1 2026 asked to import into an existing organization (Cloud and self-hosted combined); 61% of them came after a pilot of more than 30 days.
- Of the Cloud Standard trials that converted in 2026, **38%** ran Slack in parallel for over a month. Sales reports that "we'd lose our Slack history" is the most common reason a pilot stalls at the department level.
- Our design partners (Appendix A) all have the same story: a pilot organization that has become the real one, and a legacy workspace that legal or the business wants preserved before it is shut down.

> "We have 14 months of Mattermost history and 9 weeks of Zulip. Nobody is going to accept losing either." — Dana Whitfield, IT Director, Northwind Robotics

> "The Slack contract ends 31 March. Before that we need every client channel in Zulip, in the same place people already talk about those clients." — Marcus Hale, Knowledge Management, Halden & Rowe LLP

## 2. Goals & non-goals

### Goals

- **G1 — Import into the organization you already have.** No new organization, no downtime, no support ticket. Works on Zulip Cloud and self-hosted servers.
- **G2 — History reads as if it had always been in Zulip.** Imported messages appear in the right channels and direct-message conversations, from the right people, at the time they were originally sent, so search, topics and recent conversations work naturally across old and new history.
- **G3 — People keep what they had.** Everyone keeps access to the conversations they were part of, and people who looked after the old workspace can look after the same things in Zulip.
- **G4 — Respect offboarding.** People who have been deactivated in Zulip stay deactivated after an import.
- **G5 — Owners stay in control.** Organization owners see what an import will do before it happens, and approve imports they didn't start themselves.

### Non-goals

- Ongoing sync between Zulip and the source tool (one-time import only).
- Importing Slack apps, workflows, Huddles recordings or Mattermost plugins' data.
- Rocket.Chat (still supported for new organizations via the existing importer; merge support later).
- Rolling back a completed import (v2; moderators can use existing message deletion tools in the meantime).
- Changing the existing new-organization import flow.

## 3. Success metrics

- 70% of import-into-existing support tickets deflected within 60 days of launch.
- Median time from "start import" to "import complete" under 4 hours for a 1M-message workspace.
- At least 20 Cloud organizations complete a History Import in the first 30 days.
- Fewer than 5% of runs fail after approval.

## 4. Personas & access

| Persona | Who they are | What they do in History Import |
|---------|--------------|--------------------------------|
| **Organization owner** | Typically the person who bought Zulip or the IT lead. | Can start imports. Approves imports started by others. |
| **Import manager** | Anyone in the organization's **Who can import history** group (`can_import_history_group`). Defaults to *Administrators*; owners can change it to any group, e.g. a "Migration team" group made of IT staff and department leads. | Starts imports, uploads or links the archive, reviews the preview, schedules the run, follows progress. |
| **Organization member** | Everyone else. | Finds their old conversations in Zulip after the run. |

Most migrations are run day to day by administrators or a small migration team, not by the owner: in every design-partner organization the person doing the work was an administrator or an IT staffer who isn't an owner. That's why the permission is a group setting rather than tied to a role, and why owner approval (§5.3) exists.

## 5. User flows & functional requirements

### 5.1 Starting an import

A new **Organization settings → Import history** page lists past and in-progress imports and has a **Start import** button.

- **FR-1** The import manager picks a source: **Slack**, **Mattermost** or **Microsoft Teams**, and provides the source-specific credentials the existing converters already use (Slack bot token `xoxb-…`; Microsoft Graph credentials for Teams; none for Mattermost bulk exports).
- **FR-2** The archive is provided either as an **upload** (up to the server's `MAX_WEB_DATA_IMPORT_SIZE_MB`) or as an **archive link**: an `https` link to the export file on the customer's storage (an S3 or GCS pre-signed URL, a Google Drive, Dropbox or Box direct-download link, or a file server). Archive links are the expected path for anything larger than a few GB: Halden & Rowe's Slack export is 118 GB and Northwind's Mattermost export is 64 GB.
- **FR-3** For archive links, Zulip does not copy the archive into its own storage during setup. The preview (§5.2) reads the archive's table of contents and the small metadata files it needs using HTTP range requests, and the run streams the archive from the link again when it starts. This keeps setup to minutes and avoids holding two copies of a 100 GB file for days while an import waits for approval or its scheduled time.
- **FR-4** Pre-signed links usually expire (S3 defaults to 7 days at most). On an import that hasn't started running yet, the import manager can **Update link** to paste a fresh link for the same archive; the import keeps its preview, approval and schedule.

### 5.2 Preview

- **FR-5** After setup, Zulip builds a preview in the background (usually under two minutes) and notifies the import manager.
- **FR-6** The preview shows:
  - **Channels:** how many will be created, and the list of source channels that will be merged into an existing Zulip channel of the same name (shown as "`#design` → existing channel `#design`").
  - **People:** how many people in the export match an existing Zulip account, and how many new accounts will be created.
  - **Volume:** estimated message count (from the per-day message files' sizes), number of files to download, and the date range.
- **FR-7** The import manager can exclude individual channels from the import before submitting. Excluded channels are skipped entirely.

### 5.3 Approval and scheduling

- **FR-8** When the import manager is not an organization owner, submitting the import sends every owner a direct message from Notification Bot with the preview summary and an **Approve / Decline** link. Imports started by an owner don't need separate approval.
- **FR-9** The import manager chooses **Start as soon as approved** or a **scheduled start time** (most partners want the run outside business hours, and Halden & Rowe want it on the weekend of 2027-03-27).
- **FR-10** Once approved, an import runs at its scheduled time without further action. The import manager can change the scheduled time or update the archive link (FR-4) until the run starts; owners can cancel an approved import until it starts.

### 5.4 People

- **FR-11** Each person in the export is matched to an existing account in the organization by email address (case-insensitive, against the account's real email address). The person mapping in §8.2 applies to everyone in the export, whether History Import creates a new account or matches an existing one, so the organization ends up reflecting the source workspace.
- **FR-12** People with no matching account get a new account, created without a password: they sign in with the organization's existing authentication methods (SSO, or **Forgot password**). New accounts don't receive invitation emails during the run; the import manager can send a "Welcome to your history" announcement after completion.
- **FR-13** Roles carry over using the role table in §8.2. For a matched account, the account's role becomes the **higher** of its current Zulip role and the mapped source role, so nobody loses a role they already have in Zulip and people who administered the source workspace can keep administering in Zulip.
- **FR-14** Matched accounts keep their Zulip name, avatar, time zone and settings.

### 5.5 Channels, messages and direct messages

- **FR-15** Every source channel that isn't excluded is imported into a Zulip channel.
- **FR-16** Source channels are matched to existing Zulip channels **by name, ignoring case**. 41 of Northwind's 60 Mattermost channels already exist in their Zulip pilot under the same name, and partners were unanimous that a merged channel beats `#design` and `#design-imported` side by side. A merged channel keeps its existing Zulip settings (privacy, history visibility, permissions, folder, description). Unmatched channels are created with the source channel's name, description and privacy.
- **FR-17** Members of a source channel are subscribed to the Zulip channel it is imported into, so everyone keeps access to the conversations they were part of (G3). Members who have left the source channel are not subscribed.
- **FR-18** Slack threads and Mattermost reply chains become topics using the existing converters' rules (`convert_slack_threads`); messages outside a thread go to the topic `imported from <source>` in their channel.
- **FR-19** Source direct messages and group direct messages are imported into the corresponding Zulip direct-message conversation between the same people. If those people already have a Zulip DM conversation, the imported messages join it, so each pair or group has one history.
- **FR-20** Each imported message is sent by the account the source author maps to (§5.4) and keeps its original timestamp as its sent time. Messages are ordered by sent time, so imported history slots in before (or between) existing Zulip messages in the same channel and topic.
- **FR-21** Imported messages don't send notifications (no emails, push notifications or unread badges), don't appear in anyone's *Mentions*, and don't create edit-history entries.
- **FR-22** Reactions, custom emoji used in imported messages, and pinned/starred state carry over where the converters already support them.

**Design note (from partner review, 2026-11-19).** Early mockups put an "Imported" label on every imported message. All four partners asked us to remove it: Halden & Rowe's lawyers cite threads in matter files and "a badge on 300,000 messages is noise," and Kestrel's clinicians found it made old threads look second-class. The completion summary and the channel's `imported from <source>` topic give enough context. Imported messages are displayed exactly like any other message (G2).

### 5.6 Files

- **FR-23** Files attached to source messages are downloaded during the run and stored as Zulip uploads owned by the message's sender, and the imported message links to the Zulip copy, so links keep working after the source workspace is shut down.
- **FR-24** For Slack imports, file requests carry the bot token as a bearer token, as Slack requires for `url_private` links. Teams file requests carry the Graph credentials from FR-1.
- **FR-25** Files are downloaded from wherever the export references them. The current Slack converter downloads only from `files.slack.com` and leaves other file links as plain links; History Import downloads those too, because Enterprise Grid workspaces using Slack EKM, Mattermost deployments with their own file store, and Teams/SharePoint all reference files on the customer's own domains, and those links stop working when the source is shut down.
- **FR-26** A file that can't be downloaded after retries doesn't fail the run; its message keeps the original link and the completion summary lists it.

### 5.7 Progress and completion

- **FR-27** The import page shows progress by phase (downloading archive, converting, downloading files, writing) with counts.
- **FR-28** On completion, the import manager and all owners get a Notification Bot DM with the summary: channels created and merged, accounts created and matched, messages and files imported, files that couldn't be downloaded.

## 6. User experience notes

- The Import history page follows the layout of **Organization settings → Export organization**: a table of imports with status, started by, approved by, scheduled time.
- Preview, approval and completion states use the existing banner components. The approval link opens the import's page with the preview summary and two buttons.
- On mobile, owners can approve from the Notification Bot DM link (opens in the browser).

## 7. System design

### 7.1 Components

| Component | New / reused | Notes |
|-----------|--------------|-------|
| `zerver/views/history_import.py` | New | REST endpoints (§9.1). |
| `HistoryImport` model | New | §8.1. |
| Preview job | New | Runs on the `deferred_work` queue. Reads the archive's table of contents (ZIP central directory) and the metadata entries (`users.json`, `channels.json`, `groups.json`, `dms.json`, `mpims.json` for Slack; the `version`, `team`, `channel` and `user` lines of a Mattermost bulk export; the Teams metadata files) through range requests for links, or from the stored upload. For Slack, the user list comes from `users.list` with the bot token, as in the existing converter. |
| Run job | New | Runs on `deferred_work_high_latency`, like today's self-serve Slack import. Streams the archive (from the link, or the stored upload), runs the existing converter (`zerver/data_import/slack.py`, `mattermost.py`, `microsoft_teams.py`) into a temporary directory, then hands the converted data to the merge step. |
| Merge step `zerver/lib/import_merge.py` | New | Writes converted data into the **existing** realm, instead of `do_import_realm` building a new one: matches people (§5.4) and channels (§5.5), creates accounts, channels, subscriptions and messages, and remaps IDs. |
| Converters | Reused, small changes | Slack converter gains the "download from any host" behaviour (FR-25) behind a flag used only by History Import. |

### 7.2 How the merge step applies changes

The run executes in the background, often hours after the import manager submitted it and with nobody logged in. The merge step therefore applies its changes the same way the existing organization import does: account creation, role changes (`do_change_user_role`) and subscriptions (`bulk_add_subscriptions`) are called as system actions with `acting_user=None`, and messages are written with `bulk_insert_ums`-style batch inserts rather than through `check_message`, which would trigger notifications and re-render 1M messages through the send path. Batches of 5,000 messages are committed per transaction so a failure can resume from the last batch.

### 7.3 File downloads

Files are downloaded by the run job with a dedicated `history_import` HTTP session (per-file timeout 120 s, three retries with backoff, as `_data_import_session` does today). Source file stores commonly sit on the customer's own network — Northwind's Mattermost file store is `files.northwind.internal`, Kestrel's SharePoint is on a private address behind their VPN gateway — and the outgoing proxy used for link previews and outgoing webhooks (`OutgoingSession` → Smokescreen) refuses those hosts; 4 of 6 pilot runs in October failed at the file step for this reason. The `history_import` session therefore connects to file hosts directly. The same session fetches archive links.

### 7.4 Scale

- Halden & Rowe: 118 GB Slack export, 2,300 people, 3.1M messages, 410k files. Run estimate ~11 h on Cloud workers.
- File downloads run 8 in parallel per import; at most 2 imports run at once per server.

## 8. Data model

### 8.1 `HistoryImport`

| Field | Type | Notes |
|-------|------|-------|
| `id` | int | |
| `realm` | FK Realm | |
| `created_by` | FK UserProfile | The import manager. |
| `source` | enum | `slack`, `mattermost`, `teams` |
| `archive_kind` | enum | `upload`, `link` |
| `archive_path` | str, null | Upload storage path. |
| `archive_url` | str, null | Archive link; replaced by **Update link** (FR-4). |
| `source_credentials` | encrypted JSON | Slack token / Graph credentials. Deleted after the run. |
| `excluded_channels` | JSON | Source channel IDs. |
| `preview` | JSON | Counts and the merged-channel list shown in §5.2. |
| `status` | enum | `setup`, `previewing`, `awaiting_approval`, `approved`, `running`, `completed`, `failed`, `cancelled`, `declined` |
| `approved_by`, `approved_at` | FK, datetime | |
| `scheduled_start` | datetime, null | |
| `completed_at` | datetime, null | |
| `summary` | JSON | Completion summary (FR-28). |

Imported messages and attachments are ordinary `Message` / `Attachment` rows; no new per-message fields (see design note in §5.5).

### 8.2 Person mapping

| Source attribute | Zulip result |
|------------------|--------------|
| Email | Match key (FR-11). |
| Display / full name | Full name (new accounts only; FR-14). |
| Avatar | Avatar (new accounts only). |
| Time zone | Time zone (new accounts only). |
| Account status | Active in the source → active account. Deactivated or deleted in the source → deactivated account. |
| Role | Per the role table below (FR-13). |

**Role table**

| Source role | Zulip role |
|-------------|-----------|
| Slack Primary Owner, Workspace Owner, Org Owner (Grid) | Organization owner |
| Slack Workspace Admin, Org Admin (Grid) | Administrator |
| Slack Member | Member |
| Slack multi-channel / single-channel guest | Guest |
| Mattermost `system_admin` | Administrator |
| Mattermost `team_admin` | Moderator |
| Mattermost `system_user` | Member |
| Mattermost `system_guest` | Guest |
| Teams owner | Administrator |
| Teams member | Member |
| Teams guest | Guest |

## 9. API & external surfaces

### 9.1 Endpoints (web app and API)

| Endpoint | Who | Purpose |
|----------|-----|---------|
| `POST /json/history_imports` | Import managers, owners | Create an import: `source`, `archive_upload` or `archive_url`, `source_credentials`, `scheduled_start`. |
| `GET /json/history_imports` / `GET /json/history_imports/{id}` | Import managers, owners | List / status, preview, summary. |
| `PATCH /json/history_imports/{id}` | Import managers, owners | `excluded_channels` (before submit), `scheduled_start`, `archive_url` (FR-4). |
| `POST /json/history_imports/{id}/submit` | Import managers, owners | Submit for approval (or queue, for owners). |
| `POST /json/history_imports/{id}/approve` · `/decline` | Owners | FR-8. |
| `POST /json/history_imports/{id}/cancel` | Owners; import manager before approval | |

### 9.2 Outbound requests

- **Archive links** — fetched by the preview job (range requests) and the run job (full stream) with the `history_import` session (§7.3).
- **File downloads** — every file URL referenced by the export (FR-23–25), `history_import` session.
- **Source APIs** — Slack Web API (`users.list`, `team.info`, `emoji.list`) and Microsoft Graph, as the existing converters do.

## 10. Permissions summary

| Action | Owner | Import manager (not owner) | Other members |
|--------|-------|----------------------------|---------------|
| See the Import history page | ✓ | ✓ | — |
| Start an import / upload or link archive | ✓ | ✓ | — |
| Exclude channels, schedule, update link | ✓ | ✓ (own imports, until the run starts) | — |
| Approve / decline | ✓ | — | — |
| Cancel | ✓ (until the run starts) | ✓ (own imports, before approval) | — |
| Change **Who can import history** | ✓ | — | — |

## 11. Rollout & configuration

- **Server setting** `HISTORY_IMPORT_ENABLED` (default `True` on Zulip Cloud; `False` on self-hosted until 13.1, opt-in via `/etc/zulip/settings.py`). Uploads remain capped by `MAX_WEB_DATA_IMPORT_SIZE_MB`; archive links aren't subject to that cap.
- **Organization setting** `can_import_history_group` (group-based permission, default *Administrators*, editable by owners), surfaced in **Organization settings → Organization permissions**.
- Phased rollout: design partners 2027-02-01 (Cloud, feature flag per realm), Cloud GA 2027-03-16, Server 13.0.
- Help center: new article **Import history into an existing organization**; update the four `import-from-*` articles to link it instead of "email support to delete your organization."

## 12. Metrics & logging

- `RealmAuditLog` entries for history import created, submitted, approved/declined (with the approver), started, completed/failed/cancelled, with the import ID and summary counts in `extra_data`.
- Run logs (`zulip.history_import` logger): phase timings, converter warnings, per-file download failures (URL and HTTP status).
- Analytics: imports started/completed per week, run duration, messages imported, failure reasons.

## 13. Open questions

1. Should we offer a "dry run" that performs the conversion without writing, to catch converter errors before the scheduled weekend run? (Tomás: likely v1.1.)
2. Custom emoji with the same name as an existing realm emoji: keep Zulip's, or import as `name_slack`? Current plan: keep Zulip's.
3. Should the completion DM go to the whole organization as an announcement automatically? Partners are split.
4. Rocket.Chat merge support — demand is low (9 of 212 tickets).

## Appendix A — Design partners

| Company | Segment | Source | Primary ask | Contact |
|---------|---------|--------|-------------|---------|
| Northwind Robotics | Manufacturing, 1,400 users, self-hosted Zulip | Mattermost (self-hosted, 64 GB) | Merge 60 channels into a 9-week-old pilot org; files on internal file store | Dana Whitfield, IT Director |
| Halden & Rowe LLP | Law firm, 2,300 users, Zulip Cloud Plus | Slack Enterprise Grid with EKM (118 GB) | Every client channel and DM in Zulip before the Slack contract ends 2027-03-31; weekend cut-over | Marcus Hale, Knowledge Management |
| Kestrel Health | Clinic network, 900 users, self-hosted Zulip | Microsoft Teams | Keep clinicians' DM history; SharePoint files on private network | Rui Matsuda, Clinical Systems |
| Openfield University — School of Computing | Education, 3,000 users, Zulip Cloud Standard (sponsored) | Slack (free plan, 3 workspaces) | Merge three course workspaces into one organization each semester | Prof. Elise Durand |

## Appendix B — Pilot findings (October 2026)

- 6 internal pilot runs against copies of partner exports. Median run 3h40m for ~900k messages.
- 4 of 6 failed at the file step (internal file hosts; see §7.3). 2 hit expired pre-signed links during a scheduled weekend run, which led to FR-4.
- 58% of channels in partner exports matched an existing Zulip channel by name.
</prd>
