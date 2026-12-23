$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/plane.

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
# PRD: Releases & Public Changelog

**Status:** Approved for build · **Target release:** Cloud beta 2027-03-08, GA 2027-04-19, self-managed 1.15
**Author:** Tobias Lindqvist (PM, Projects) · **Eng lead:** Amara Okafor (Releases pod)
**Design:** Keiko Arai · **Stakeholders:** Projects pod, Space (public pages), Web platform, Notifications, Infra
**Jira epic:** PRJ-2214 (26 child stories) · **Doc rev:** 6 (2026-12-03) · **Design-partner review:** 2027-01-12

---

## 1. Summary

Product teams plan their work in Plane and then leave Plane to tell anyone about it. Release notes are written in Google Docs or Notion by copying work-item titles by hand, the public changelog lives on a separate tool (Headway, Beamer, a Markdown file in the marketing site repo), and the "what's new" pop-up in the customer's own app is a third tool again. Modules and cycles are routinely bent into "releases" because there is nothing else.

**Releases & Public Changelog** gives teams a first-class release object and a customer-facing changelog built from the work they already track:

- **Releases**: a workspace-level object (`Web 3.8.0`, `Mobile 2027.04`) that collects work items from any number of projects, with a version, target date and status.
- **Release notes**: every work item gets a short *Release note* field; a release's notes are drafted from its items, grouped into sections, and polished in a release editor.
- **Review & publishing**: releases are submitted, approved and published, now or on a schedule.
- **Public changelog**: a hosted changelog page and RSS feed on Space, an embeddable in-app "What's new" widget, and email updates to subscribers.
- **Audiences**: entries can be targeted to groups of the customer's own users (e.g. "Enterprise plan", "Beta program") and appear only to those readers in the widget.

It is a multi-subsystem build: a release model and API in `apps/api`, the release editor in `apps/web`, changelog pages in `apps/space`, a publish worker in Celery (snapshot rendering, image copy, fan-out), the widget script and its API, subscriber email, and workspace settings.

## 2. Background & problem

- **"Releases / release notes" is the #2 item on the 2026 feedback board** (1,210 votes, behind time tracking) and shows up in **312 support tickets** over the last two quarters, mostly "how do I turn a module into release notes?".
- **37% of Business-plan workspaces** with more than 10 members have a module or label whose name matches a version pattern (`v1.2`, `3.8.0`, `2027.04`), per the November product-analytics pull. Teams are already modelling releases; they are doing it badly.
- In a survey of 204 workspace admins, **58%** pay for a separate changelog or in-app announcement tool, and **71%** of those said they would drop it if Plane "did the public part".
- Design partners (Appendix A) asked for:
  - *Brightwater Analytics (B2B SaaS, Cloud Business):* "Our releases cut across five projects. Our release manager isn't on all of them and shouldn't have to be. She pulls the list from a spreadsheet and needs to paste it in. Also: hotfix notes go out at 2am from whoever is on call; they can't wait for a VP to wake up and approve a typo-fix note."
  - *Tidewell Health (healthtech, self-managed):* "Launches are embargoed. Press and partners get the news at 09:00 sharp and not a minute earlier. Scheduling is the whole point for us."
  - *Ostara Logistics (logistics software, self-managed):* "All our screenshots live on our Confluence and our internal wiki. If I have to download and re-upload every image, nobody will write release notes."
  - *Corvid Systems (dev tools, Cloud Enterprise):* "The widget has to be in our app and it has to be fast: it loads on every page. And our Enterprise customers get features the others don't, so they need to see notes the others don't."

## 3. Goals & non-goals

**Goals**

1. A release can be assembled from work items across any number of projects in under five minutes, including by pasting a list.
2. A first draft of the notes exists the moment items are added; nobody retypes a work-item title.
3. Releases go out with the review the workspace requires, and the release activity feed shows who submitted, approved and published every release.
4. **Embargo:** nothing about a release is visible outside the workspace before its publish time. Scheduled releases go live on the minute.
5. Readers see only what is meant for them: audience-targeted entries reach only readers in those audiences.
6. Customer-facing surfaces are fast: changelog page TTFB p95 < 200 ms, widget entries p95 < 150 ms, measured at the CDN edge.
7. A team can replace Headway/Beamer for its public changelog and in-app announcements with no other tool.

**Non-goals (this release)**

- Custom domains for the changelog (`changelog.example.com`). Planned for 1.16; Space host only for now.
- Translated notes. One language per changelog.
- AI-written notes or summaries. Drafts are built deterministically from the items.
- Syncing GitHub/GitLab releases or tags.
- Deployment tracking (which environment a release is on).
- Per-project changelogs. One changelog per workspace; sections and audiences cover the rest.

## 4. Personas & access

| Persona | Who they are in Plane | What they do |
|---|---|---|
| **Workspace admin** | Workspace role Admin (20) | Turns the changelog on, sets branding, approvers, audiences, the widget, and image settings |
| **Release owner** | Any workspace Member (15) or Admin who creates a release | Assembles the release, invites editors, submits it, publishes it |
| **Release editor** | A workspace Member or Admin invited by the owner | Adds/removes items, writes notes, reorders sections |
| **Approver** | Workspace admins, plus Members listed as approvers in Changelog settings | Approves or sends back releases submitted for review |
| **Contributor** | Any project Member working on an item | Writes the item's Release note from the work item itself |
| **Reader** | Anyone on the internet | Reads the changelog page, RSS, email, or the widget in the customer's app |
| **Identified reader** | A user of the customer's own product, identified by the customer's app through the widget | Sees audience-targeted entries for their audiences; reacts and sends feedback |

Release owners and editors are usually product managers, release managers or product marketers. In every design-partner workspace, the person running a release is **not a member of every project that contributes to it** (Brightwater: 1 release manager, 5 projects, member of 2). The release editor is built for that person. Guests have no access to Releases.

## 5. User stories / flows

**Flow A: Assemble a release (Brightwater)**
1. Sam (release manager, Member) opens *Releases* in the workspace sidebar → *New release*. Name `Web`, version `3.8.0`, target date 2027-03-22. Sam becomes the owner.
2. Sam adds items with the search picker and then pastes 46 identifiers copied from the release spreadsheet (`WEB-1412`, `API-388`, `BILL-97` …). Plane resolves them and shows the 46 rows; unknown identifiers are listed for correction.
3. Sam invites Priya (product marketing) as an editor.

**Flow B: Write the notes**
1. Each item row shows the item's Release note. Items without one show a draft taken from the work item (§6.2).
2. Engineers fill in Release notes from the work item itself while they work; Priya rewrites the rest directly in the release editor.
3. Priya pastes two screenshots from Figma links and one from the internal wiki.

**Flow C: Review and publish (Tidewell)**
1. Priya submits the release. Approver Lena reviews the rendered notes and approves.
2. Priya schedules publishing for 2027-03-22 09:00 Europe/Oslo.
3. At 09:00 the release appears on the changelog page, the RSS feed and the widget, and subscribers get the email.

**Flow D: Hotfix at 2am (Brightwater)**
1. On-call engineer Dev (Member) creates release `Web 3.8.1`, adds the two fixed items, writes two lines and clicks *Publish*. No approval step for patch releases (§6.3).

**Flow E: Preview on the real page**
1. Before submitting, Priya opens the public changelog while signed in to Plane. Drafts, in-review and scheduled releases she can see appear in place with a "Preview" ribbon, exactly as readers will see them. Same in the widget on Corvid's staging app.

**Flow F: Targeted note in the widget (Corvid)**
1. Corvid's app identifies each logged-in user to the widget (§6.5). A section of `Platform 12.0` is targeted to audience `enterprise`.
2. Enterprise users see the section in the widget; others don't. Readers react with an emoji or send feedback from the entry.

## 6. Functional requirements

### 6.1 Releases

- **FR-1** A release has: name, version (free text, max 40 chars), target date, status (`draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`), owner, editors, publish time, and a list of items. When the version matches `MAJOR.MINOR.PATCH` (optionally with a `v` prefix), Plane parses it for the version badge and for sorting.
- **FR-2** Any workspace Member or Admin can create a release; the creator becomes its owner. The owner can invite any workspace Member or Admin as an editor and can transfer ownership.
- **FR-3** Items are added in two ways:
  - the **search picker**, which searches work items in the projects the user is a member of;
  - **paste**: up to 500 work-item identifiers (`WEB-1412`) or work-item links at once, e.g. a column pasted from a spreadsheet. Pasted identifiers are resolved within the workspace by project identifier and sequence number; links by their work-item id.
- **FR-4** An item can belong to several releases (a fix shipped in `3.8.1` and back-ported in `3.7.4`). Items can be removed from a release at any time before it is published.
- **FR-5** Releases list: filters by status, project, owner, target date; sorted by parsed version, then target date.
- **FR-6** Name and version can be edited at any time, including after publishing, so a typo can be fixed without re-announcing. Published pages and the feed update in place; no new email is sent.
- **FR-7** Archiving a published release removes it from the changelog page, feed and widget; the URL then returns 404.

### 6.2 Release notes

- **FR-8** New work-item field **Release note** (rich text, max 2,000 characters), shown in the work-item detail and peek view under the description. Anyone who can edit the work item can edit it.
- **FR-9** In the release editor, each item row shows the item's identifier, title, state, assignees, labels and Release note. When the Release note is empty, the row shows a draft made from the title and the first paragraph of the description, marked *Draft from work item*.
- **FR-10** Release owners and editors can write or edit the Release note of any item in the release directly from the release editor, whether or not they are members of the item's project (Brightwater requirement). Changes are written to the work item's Release note field and appear in its activity.
- **FR-11** Notes are grouped into sections by label using the workspace's section map (Settings → Changelog → Sections; default: `feature` → *New*, `improvement` → *Improved*, `bug` → *Fixed*). Unmapped items go to *Other*. Editors can drag items between sections and add a free-text intro.
- **FR-12** Notes support images: upload, paste an image, or paste an image link. Links from GitHub, Figma exports, Google Drive, Confluence and internal wikis are all common in the partner workspaces and must work.

### 6.3 Review & publishing

- **FR-13** Workspace setting **Require approval before publishing** (default: on). Approvers are the workspace admins plus Members listed in Settings → Changelog → Approvers.
- **FR-14** Owners and editors submit a release for review (`draft` → `in_review`). Approvers approve (`approved`) or send it back with a comment (`draft`). An approver cannot approve a release they own.
- **FR-15** **Patch releases** (a release whose version parses with a non-zero PATCH number, e.g. `3.8.1`) skip review: the owner or an editor can publish or schedule them directly from `draft`. Major and minor releases follow FR-14 when approval is required.
- **FR-16** Editors keep polishing notes while a release is `approved` or `scheduled`; the approval stays in place. Approvers approve *the release*, not each comma (Tidewell and Brightwater both asked for this after their Beamer workflow forced re-approval on every edit). Every edit is in the release activity feed.
- **FR-17** Publish **now** or **schedule** (date, time, time zone). A Celery beat task runs every minute and publishes releases whose publish time has passed. Unscheduling returns the release to `approved` (or `draft` for patch releases).
- **FR-18** Publishing creates the **published snapshot** (§7.3) and fans out to the changelog page, feed, widget, subscriber email and the workspace webhook event `release.published`.

### 6.4 Public changelog (Space)

- **FR-19** Workspace admins turn the changelog on in Settings → Changelog and set title, logo, accent color and an optional "Back to product" link. URL: `https://<space-host>/{workspace_slug}/changelog`; release pages: `/{workspace_slug}/changelog/{version-slug}`.
- **FR-20** The page lists published releases newest first with their sections, images and reactions count. Audience-targeted sections and items are not shown on the page; they appear only in the widget to identified readers in those audiences.
- **FR-21** **RSS 2.0 / Atom feed** at `/{workspace_slug}/changelog/feed.xml` with the last 50 releases, full HTML notes per item. The feed also lists scheduled releases, with their scheduled publish time as `pubDate`, so feed readers and partner newsrooms pick them up the moment they go live.
- **FR-22** **Preview**: a reader who is signed in to Plane as a member of the workspace sees, on the changelog page, release pages and widget, the draft, in-review, approved and scheduled releases they can open in Plane, rendered in place with a "Preview" ribbon. Space already reads the Plane session on public pages (comments and votes on published boards), so no new sign-in is needed.
- **FR-23** **Email updates**: readers subscribe with their email on the changelog page (double opt-in, confirmation link valid 48 hours). On publish, subscribers get one email per release with the notes minus audience-targeted content. Every email has a one-click unsubscribe link.

### 6.5 In-app widget

- **FR-24** Settings → Changelog → Widget shows the embed snippet:
  ```html
  <script src="https://<space-host>/changelog-widget.js"
          data-workspace="acme" data-key="pcw_3f9c1e7a0b5d4c2e8a6f1d0b9e7c5a3f"></script>
  ```
  `data-key` is the changelog's **widget key** (`pcw_` + 32 hex chars), generated when the changelog is turned on. Workspace admins can regenerate it; the old key stops working immediately.
- **FR-25** The widget shows a "What's new" badge, unread count and a panel of the latest 20 entries. It calls `GET /api/public/changelog/{workspace_slug}/widget/entries/` with the widget key in `X-Plane-Widget-Key`.
- **FR-26** **Identify**: the customer's app can call `PlaneChangelog.identify(token)` with a JWT minted by the customer's backend, signed HS256 with the changelog's widget key, with claims `sub` (the customer's user id), `email`, `name`, `audiences` (list of audience keys) and `exp` (max 24 h). The widget sends it as `X-Plane-Identify` on entry requests. One key per changelog keeps setup to a single copy-paste; the docs page shows a three-line Node and Python example.
- **FR-27** Identified readers see entries targeted to any audience in their `audiences` claim, have a per-reader unread count, and can react with an emoji (one reaction per reader per entry) and send **feedback** on an entry.
- **FR-28** Feedback creates an Intake item in the workspace's **feedback project** (Settings → Changelog → Feedback) titled `Feedback on <release> — <entry>`, with the reader's name and email as the requester and the release linked. Anonymous readers can react but not send feedback.

### 6.6 Audiences

- **FR-29** Workspace admins define audiences (key, display name), e.g. `enterprise`, `beta`, `customer-globex`.
- **FR-30** Owners and editors can target a whole release, a section or a single item to one or more audiences. Untargeted content is public.

## 7. System design

### 7.1 Components

| Component | Where | New / reused |
|---|---|---|
| Release models, app API (`/api/workspaces/{slug}/releases/…`) | `apps/api/plane/app/views/release/` | New |
| Public API (`/api/v1/workspaces/{slug}/releases/…`) for CI pipelines that create releases and add items | `apps/api/plane/api/views/release.py` | New, same serializers |
| Release editor, Releases list, Release note field | `apps/web` | New |
| Changelog page, release page, feed | `apps/space` + `apps/api/plane/space/views/changelog.py` | New, Space patterns reused |
| Widget script + widget API (`/api/public/changelog/…`) | `apps/space/public/changelog-widget.js`, `apps/api/plane/space/views/changelog_widget.py` | New |
| Publish worker | `apps/api/plane/bgtasks/release_publish_task.py` | New Celery task, beat entry every 60 s |
| Subscriber email | `plane.utils.email` + new templates | Reused |
| Webhook event `release.published` | existing webhook fan-out | Reused |

The app API endpoints use the existing `allow_permission` decorator at workspace level (`ROLE.ADMIN`, `ROLE.MEMBER`) plus release-level checks (owner, editor, approver) from §9. The public API uses the existing `X-API-Key` authentication and the same release-level checks for the token's user.

### 7.2 Changelog reads and caching

- All changelog read endpoints (page data, release page, feed, widget entries) are anonymous-capable Space endpoints.
- To meet Goal 6, these reads go through `plane.utils.cache.cache_response` with a 5-minute TTL keyed on the request path (`user=False`, as for other public reads), and return `Cache-Control: public, max-age=300` so the CDN in front of Space can serve them.
- Publishing, unpublishing, archiving and editing a published release clear the changelog's cache keys (`invalidate_cache_directly(..., multiple=True)` on the changelog path prefix) and purge the CDN path.
- The widget entry endpoint resolves the workspace from the widget key, reads the identified reader from `X-Plane-Identify` when present, and the preview state from the Plane session when present (FR-22, FR-27).

### 7.3 Publish pipeline

When a release is published (now or by the beat task), the publish worker:

1. Renders the release's sections and items into the **published snapshot** (sanitized HTML per entry + audience tags), stored on the release. The page, feed, widget and email read only the snapshot, never the live work items, so later edits to work items don't leak into published notes. Editing a published release re-renders the snapshot.
2. **Copies external images.** Customer-facing pages must not hotlink third-party or internal URLs (readers' browsers would call out to Figma, Google or a wiki, and internal links don't load for readers at all). For every image in the snapshot whose source is not already a Plane asset, the worker downloads it and stores it as a `FileAsset` with `entity_type = RELEASE_NOTE_IMAGE`, served from the changelog's public asset path, and rewrites the `src`:
   - follows up to 5 redirects (GitHub user-content, Figma exports and Google Drive links all redirect to signed storage URLs);
   - accepts the response whatever its declared `Content-Type` (several of these hosts send `application/octet-stream`) and stores it with the type the source reported;
   - max 10 MB per image, 30 s timeout;
   - images from the workspace's **internal image hosts** (§10) are copied the same way.
   If a copy fails, the image keeps its original URL and the **publish log** in the release shows the image URL, the HTTP status and the first 200 bytes of the response so the editor can see what went wrong.
3. Fans out: invalidates the changelog cache, queues subscriber emails (batched, 500 per task), fires `release.published`, and writes the release activity entry.

Publishing is idempotent per release snapshot version; the beat task takes a row lock on the release before publishing.

## 8. Data model

New tables (`apps/api/plane/db/models/release.py`), all `WorkspaceBaseModel` unless noted:

- **Release**: `name`, `version`, `version_slug`, `version_major/minor/patch` (nullable ints, parsed), `status`, `owner` (FK User), `target_date`, `publish_at`, `published_at`, `approved_by`, `approved_at`, `snapshot` (JSON: entries, html, audience tags), `snapshot_version`, `audiences` (M2M ChangelogAudience).
- **ReleaseEditor**: `release`, `member` (FK User). Unique (release, member).
- **ReleaseItem**: `release`, `issue` (FK Issue), `section`, `sort_order`, `added_by`, `audiences` (M2M). Unique (release, issue).
- **ReleaseSection**: `release`, `name`, `intro`, `sort_order`, `audiences` (M2M).
- **ChangelogSettings** (one per workspace): `is_enabled`, `title`, `logo`, `accent_color`, `back_link`, `widget_key`, `require_approval` (default true), `approvers` (M2M User), `section_map` (JSON), `feedback_project` (FK Project), `internal_image_hosts` (JSON list).
- **ChangelogAudience**: `key`, `name`.
- **ChangelogSubscriber**: `email`, `confirm_token`, `confirmed_at`, `unsubscribed_at`.
- **ChangelogReaction**: `release`, `entry_id`, `reader_sub`, `emoji`.
- **Issue.release_note**: new nullable text column (HTML) on `issues`, with `release_note_stripped` for search.
- **FileAsset.EntityTypeContext.RELEASE_NOTE_IMAGE**: new enum value.

## 9. Permissions & sharing

| Action | Who |
|---|---|
| View Releases in the app | Workspace Members and Admins (not Guests) |
| Create a release | Workspace Members and Admins |
| Edit a release: name, version, items, sections, notes, audiences | The owner, its editors, workspace admins |
| Edit an item's Release note from the work item | Anyone who can edit the work item |
| Submit for review | Owner, editors |
| Approve / send back | Approvers (§6.3), not on releases they own |
| Publish / schedule / unschedule | Owner, editors, once approved (or for patch releases, from draft) |
| Archive | Owner, workspace admins |
| Changelog settings, widget key, audiences, approvers, internal image hosts | Workspace admins |
| Read the changelog, feed, widget | Anyone |
| Preview unpublished releases on Space | Signed-in workspace Members and Admins |

## 10. Rollout, configuration & admin

- **Feature flag** `releases` (Cloud: beta workspaces from 2027-03-08, everyone at GA). Self-managed 1.15 ships it on; instance admins can turn Releases off in God mode → Features.
- **Workspace settings (Settings → Changelog, workspace admins):** enable changelog, branding, section map, approvers, require approval, feedback project, audiences, widget (snippet + regenerate key), **internal image hosts**.
- **Internal image hosts**: a list of hostnames or CIDR ranges (e.g. `wiki.ostara.internal`, `10.20.0.0/16`) whose images the publish worker copies even though they are on a private network. Ostara and Tidewell keep their screenshots on intranet wikis; without this, their notes would ship with broken images.
- **Instance env:** `RELEASE_IMAGE_MAX_BYTES` (default 10 MB), `RELEASE_PUBLISH_BEAT_SECONDS` (default 60).
- **Migration:** one migration for the new tables, the `release_note` column and the FileAsset enum value (no backfill).
- **Milestones:** API + models 2027-01-29 · release editor 2027-02-12 · Space page/feed 2027-02-19 · widget + identify 2027-02-26 · beta 2027-03-08 · GA 2027-04-19.

## 11. Metrics & logging

- **Adoption:** workspaces with ≥1 published release; releases per active workspace per month; share of releases assembled by paste.
- **Quality:** share of items with a hand-written Release note at publish; time from `draft` to `published`.
- **Reach:** changelog page views, feed fetches, widget opens, email open rate, reactions, feedback items created.
- **Performance:** changelog TTFB and widget p95 at the edge, cache hit ratio (target ≥ 95% for widget entries).
- **Release activity feed:** create, item add/remove (with identifiers), note edits, submit, approve/send back, schedule, publish, version/name changes, archive, with actor and time. The publish log keeps per-image copy results.

## 12. Open questions

1. Should the section map be per release type (web vs mobile) or stay workspace-wide? (Leaning workspace-wide for GA.)
2. Do we show reaction counts publicly on the changelog page or only in Plane? (Design partners split 2–2.)
3. Should archiving a release also remove it from subscribers' email archive links? (Probably no: the email is already sent.)
4. Widget theming: do we ship a dark theme at GA or follow the host page's `prefers-color-scheme`?
5. Is 50 releases in the feed enough for teams that ship daily? (Corvid ships ~20 patch releases a month.)

## Appendix A — Design partners

| Company | Segment / deployment | Primary ask | Contact |
|---|---|---|---|
| Brightwater Analytics | B2B SaaS, Cloud Business, 140 members | Cross-project releases assembled by paste; release managers who aren't on every project; hotfix notes without waiting for approval | Sam Okonkwo, Release Manager |
| Tidewell Health | Healthtech, self-managed (1.13), 310 members | Embargoed launches scheduled to the minute; approval before anything customer-facing goes out | Lena Hartmann, Head of Product Ops |
| Ostara Logistics | Logistics software, self-managed (1.12), 90 members | Screenshots from Confluence and the internal wiki just work in notes | Jonas Berg, Product Marketing |
| Corvid Systems | Developer tools, Cloud Enterprise, 420 members | Fast in-app widget on every page; Enterprise-only entries for Enterprise customers | Mei Chen, Growth PM |

## Appendix B — Reused infrastructure

- Space public pages and the session-aware Space views (`plane/space/views/base.py`).
- `plane.utils.cache.cache_response` / `invalidate_cache_directly`.
- `FileAsset` storage and public asset serving.
- Intake (`Intake`, `IntakeIssue`) for widget feedback.
- Webhook fan-out (`bgtasks/webhook_task.py`) for `release.published`.
- `plane.utils.email` and the notification email templates.
- Celery beat for scheduled publishing.
</prd>
