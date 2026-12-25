# Tasks: Service Desk

**Input**: Design documents from `/specs/001-service-desk/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing) and quickstart.md (Automated checks) define unit and integration tests for this feature, so they count as requested. Each test task is the fewest needed to cover its behavior.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US8)
- Every task names its file path(s)

## Decisions Recorded While Generating This List

1. **Migration number is 370, not 361.** plan.md and data-model.md say 361, but `modelmigration/migrations.go` already registers 361 through 369 (latest: 369 "Add runner_name to action_task"). Tasks use 370 and `modelmigration/v29/v370.go`.
2. **Tests are included** because plan.md and quickstart.md require them.
3. **Escalation writes through the desk bot, with no Owners-team grant** (research.md R-009). This resolves the spec Assumption flagged for security review. It is the plan's decision, not a new one.
4. **Threading follows FR-013 as written** (a Message-ID match adds the sender as a participant without the reply secret). This conflicts with SC-008, which the plan flags. **Human decision needed before the thread-route task T046 is merged.** The implementation follows the plan until a human decides otherwise.
5. **FR-034 metrics** are computed by a service function (T080). The spec does not say where they are shown, so no UI is added in 1.27.
6. **Constitution**: `.specify/memory/constitution.md` is still the unfilled template. Gates come from `AGENTS.md` and `docs/`.
7. **No user-facing docs directory** exists in this checkout (`docs/` holds only contributor guides), so no user documentation task is listed. Operator settings go in `custom/conf/app.example.ini` (T002).
8. **T001 is not kept in `go.mod` yet.** `go get` resolves html-to-markdown v2.5.3, but `make tidy` drops a requirement nothing imports, and the golang.org/x bumps `go get` pulled in go with it. The requirement lands with T021, the first import.
9. **T006 creates `modules/setting/incoming_email_test.go`**, which did not exist. The desk address and reply-to checks share `checkIncomingAddress`, so the reply-to error now reads "exactly once".
10. **T012 omits `IgnoreConstrains`.** In this xorm version it skips UNIQUE indexes, so `desk_message.message_id` would lose its uniqueness.
11. **The desk bot is named `desk-<owner ID>`** (T017). Using the ID keeps the bot when the owner is renamed. If a non-bot user already has that name, `GetOrCreateBot` returns an error.
12. **Token length**: R-005 estimates about 48 characters. The version 2 token is 50 characters, or 56 with the `reply-` prefix, still under the 64-character local-part limit.
13. **`NewDeskImagePolicy` uses the `[proxy]` setting** like `NewSecurityPolicy`. The spec does not mention proxies, so this is a choice.
14. **New-request notice and notifier suppression (T028).** The agent notice is an in-app notification from `services/desk/notify.go`. Intake calls `notify_service.NewIssue`, so the mail and feed notifiers skip desk requests, which keeps request content from reaching non-agent watchers (FR-030, FR-032). Known gap: `CreateOrUpdateIssueNotifications` skips users without issue access, so an agent who has only the Service Desk unit gets no notice yet. No email goes to agents. Resolved by decision 23.
15. **Auto-reply recipients (T027).** The auto-reply goes to the sender and each Cc. To addresses become participants (FR-005) but get no auto-reply, which follows the User Story 1 goal and scenario 2.
16. **HTML-only detection (T024).** enmime fills `Text` from the HTML when a message has no text part. The HTML path is used when enmime reports `ErrorPlainTextFromHTML`, so such messages become Markdown with images stored.
17. **Inline images (T022).** `cid:` images are stored as attachments and linked from the body, in addition to remote images (FR-004).
18. **Integration test setup (T020).** The test calls `unittest.LoadFixtures()` instead of `tests.PrepareTestEnv`, which also prepares git and LFS directories this test does not use. This keeps it near the 2 s target.
19. **go.mod bumps (T001, T021).** Besides the new requirement, `make tidy` adds the indirect `JohannesKaufmann/dom` and raises `golang.org/x/net`, `x/crypto`, `x/sys`, `x/text`, `x/mod`, `sergi/go-diff`, `cascadia` and `doublestar`. html-to-markdown requires `x/net` v0.65.0, and the module graph forces the rest (checked with `go mod graph`), so they are kept rather than reverted. `assets/go-licenses.json` gets the two new licence entries from `make tidy`.
20. **Routing entry point (T024, T025).** `incoming.HandleDeskEnvelope` is exported so the integration test can drive intake from a parsed message. The IMAP loop calls it before the automatic-reply check and the token path.
21. **Message-ID deduplication.** A message without a `Message-ID` header is neither recorded nor deduplicated, because there is no key to store. Such mail is rare and is not coded for.
22. **Reply secret is also stored encrypted (T023, T038, T039).** An outbound reply needs the secret to build its reply address, and the hash cannot give it back. `desk_request.reply_secret_encrypted` holds the secret encrypted with `SECRET_KEY` through `modules/secret`. The hash still verifies incoming secrets. This departs from research.md R-005's "stores only a hash". Changing `SECRET_KEY` breaks the reply addresses of existing requests. The column is part of unreleased migration 370, so no extra migration is added.
23. **Agents are notified of desk requests through the desk unit (US1 gap, T028, T038).** `CreateOrUpdateIssueNotifications` notifies a desk request only to users with write access to `TypeServiceDesk`, and no longer applies the issues-unit check. This closes decision 14's gap for agents with only the desk unit. It also stops in-app notices about requests reaching non-agent watchers, which the generic path would otherwise send. Repository and site admins count as agents.
24. **One visibility rule hides desk requests (T031, T033).** Repository lists, search, project boards, the API issue and comment lists, and the request's own issue page hide desk requests from users without desk write access. Dashboards, the notifications page, cross-repository search and the API search hide them from everyone, and agents use the Desk view. `/{owner}/{repo}/issues/{n}` redirects agents to the Desk view and returns 404 to others. Hiding the whole request covers the internal-note filter in T033.
25. **Indexer carries `is_desk_request` (T032).** Bleve moves from version 8 to 9, Elasticsearch from 4 to 5 and Meilisearch from 6 to 7, so existing indexes are rebuilt before `false` matches documents that were indexed without the field.
26. **Desk comments do not reach the generic notifiers (T038, T039).** Internal notes are saved without notifying anyone. A public reply goes through `issue_service.CreateIssueComment`. The mail and feed notifiers skip desk requests for comments and status changes, and the desk sends its own reply mail. Not yet done: the close and reopen email that FR-027 requires. Webhooks and workflow triggers still fire for desk requests, and FR-032 needs a human decision on that.
27. **Quick actions run for agents only (T040).** They run after the agent's comment is saved, for public replies and internal notes. `/close`, `/reopen`, `/label <name>` (existing labels) and `/assign @user` (the assignee must be an agent) are implemented. `/escalate` is T054. Email replies do not run quick actions until T045 and T047 call `ApplyQuickActions`.
28. **Desk view filters (T034).** `waiting` matches `desk_request.status`, and `escalated` matches `desk_escalation`, which stays empty until US4. The list is sorted by last update and paged with `[ui] ISSUE_PAGING_NUM`.
29. **Integration test uses the git environment (T030, T039).** `TestDeskPermissions` calls `tests.PrepareTestEnv` instead of `unittest.LoadFixtures` alone, because `RepoAssignment` treats a repository with no git directory as broken and redirects. This departs from decision 18 for this test only.
30. **Customer replies (T045, T047).** `services/desk.CustomerReply` saves the inbound `desk_message` row, the public comment and the status change in one transaction. A closed request is reopened and `customer_reopen_count` is incremented. A registered sender posts as its account, and its quick actions run when the account is an agent. This closes the email gap in decision 27. Customer replies are not emailed to the other participants in this phase, because FR-012 does not say they should. The portal path (FR-024, T062) does. Human decision needed.
31. **Attachments on email replies are not stored (T045).** T045 names the public comment only. Files on an email reply are dropped without a body note. A follow-up can reuse the intake attachment path.
32. **Customer comments use `issues_model.CreateComment` (T045).** `issue_service.CreateIssueComment` returns `ErrBlockedUser` for a blocked sender. The IMAP loop would then retry that message on every pass. Mentions in customer text are not processed. Reopen uses `issue_service.ReopenIssue`, as the agent quick action does.
33. **Routing order and reply refusal (T043, T044).** Step 3 (reply address), then step 5 (thread), then step 4 (desk address). A thread match is checked before the desk address, so a threaded message never opens a new request. Thread lookup covers `In-Reply-To` and `References`, and is not limited to the desk the message was sent to. The reply address refuses an unknown request and a wrong secret alike with `ErrReplyRefused`, logs at info without the token, and marks the message handled. The thread route follows FR-013 as written, and decision 4 stays open.
34. **T046 is not marked done.** Posting as the account is verified (the agent subtest checks the comment poster). `desk_participant.user_id` is set only when a participant row is inserted, so an existing participant who later writes from an account keeps `user_id` 0. A small follow-up update is needed.
35. **Unit test mocks `NoReplyAddress` (T041).** Unit tests do not load config, and the desk bot's address is built from it. The test sets the value. Production has a default.
36. **Escalation creates the issue through the models layer, not `issue_service.NewIssue` (T049).** The service checks the creation restriction against the poster's permission. The bot has no access to the target (R-009), so a target restricted to writers or members would refuse every escalation. The agent's right is checked in the desk code instead, as `Intake` does.
37. **The mirror runs in the notifier's context, not inside the target's transaction (T051).** The notifiers run after the target's write commits, so there is no transaction to join. Joining one would roll back an engineer's comment if the mirror failed. A mirror failure is logged. This departs from the wording of T051.
38. **Labels are created before the escalation transaction (T049).** On PostgreSQL a failed insert aborts the whole transaction, so a label that cannot be created is logged and skipped outside it, as the spec edge case says.
39. **Refused escalations are visible on the request (T052, T054).** A refused `/escalate` (second escalation, unknown or archived target, or a target without issues) is saved as an internal note, so an email reply shows why nothing happened (quickstart S5). The web form shows a flash message. The note and the mirrored notes are English text, because an email has no viewer locale.
40. **The escalation summary is the comment without its `/escalate` lines (T054).** The web form has its own summary field.
41. **Fixed `/label` with an unknown name (T040 follow-up).** `ErrRepoLabelNotExist` does not satisfy `IsErrLabelNotExist`, so `/label <missing>` failed the whole comment. It now matches `util.ErrNotExist`. The escalation integration test covers it.
42. **A deleted target shows as unavailable (T053).** Deleting a repository deletes its issues, so the request view checks the target issue. A second escalation is still refused when the target is gone, with a message that does not name it.
43. **Agent access in the escalation test (T048).** On a user-owned repository, desk write comes from the `access` table. A collaboration row alone does not grant it. The test inserts an `access` row.
44. **T046 is done.** `CustomerReply` calls `desk_model.SetParticipantUser` for a sender with an account, so an existing participant row gets `user_id`, on both the reply-address and thread routes. Decision 34 is resolved. `ExistingParticipantGetsAccount` in `TestDeskThreading` fails without the call.
45. **Portal sign-in mail goes to every well-formed address (T057).** `SendSignInLink` never looks up requests, so the work and the response are the same for known and unknown addresses. Without `[email]` outgoing mail no link is created, because nothing could deliver it. No rate limit is applied per address; the spec does not ask for one.
46. **Portal link redemption (T058).** `models/desk.RedeemPortalLink` is one conditional update, and the email is read after it succeeds. The function is named `SendSignInLink` and `RedeemSignInLink` in `services/desk/portal.go`, not `CreateSignInLink` and `Redeem`. The mail composer is `mailer.NewDeskPortalLink` (T059).
47. **Portal session (T060).** The email and an expiry of 24 hours are stored in the Gitea session under `modules/session` keys, and the expiry is checked on each request, because the session lifetime is global and slides. Sign-out deletes only these two keys, so an account signed in on the same cookie stays signed in. The session is not regenerated on sign-in.
48. **Portal attachment route (T060, T061).** `GET /desk/portal/requests/{repo_id}/{index}/attachments/{uuid}` is added beyond contracts/http.md. The repository attachment route needs repository read access, which customers do not have. The route serves only files of the request or of its public replies.
49. **Portal replies are emailed to participants (T062, FR-024).** `CustomerMessage.EmailParticipants` sends the reply to the reporter and the participants, except the sender. Email replies still send no mail, so decision 30 stays open. Portal replies quote nothing. Uploads go through `storeReplyFiles`, and a refused file is noted in the reply like intake does.
50. **Reopen runs after the transaction (T045 fix, found by T056).** `CustomerReply` used to reopen the request inside `db.WithTx`. The status notifiers open their own connections, so on SQLite the reopen waited about 20 s and logged an error. The reopen now runs after commit, which matches how agent quick actions run after save. A failed reopen leaves the comment saved and the counter incremented.
51. **Portal routes follow `[service_desk] ENABLED` (contracts/configuration.md).** They return 404 when the feature is off. The repository desk routes do not check the flag. That predates this phase and is left as it is.
52. **Open for a human decision: link scanners.** The contract redeems a link on `GET /desk/portal/sign-in/{token}`. A mail scanner that prefetches the URL uses up a single-use link. A confirmation page with a POST would avoid this.
53. **Open: inline images in the portal.** Remote and `cid:` images in request content link to `/{owner}/{repo}/attachments/{uuid}`, which needs repository read access. Portal visitors can therefore see the text but not those images on private desks. Attachments listed on the request do use the portal route.
54. **Instance flag on the new routes (T066, T069, T077).** The web form, the form's unavailable page and My requests return 404 when `[service_desk] ENABLED` is off. The existing repo desk routes (`/{owner}/{repo}/desk` and its sub-routes, Phases 2 to 6) do not check the flag, so a repository with the desk unit still serves its Desk view with the flag off. Not changed in this phase, which scopes the repo routes out. A `reqServiceDeskEnabled` middleware on that group would close it.
55. **My requests is a header tab (T077, T078).** It is served at `/desk/requests` for signed-in accounts, listed with Issues, Pull requests and Milestones in the header, and rendered by `dashboard.tmpl` through `desk_requests.tmpl`. The path sits under `desk`, which is already a reserved username. Contracts/http.md leaves the path open.
56. **My requests rows link to the portal (T078).** Account holders have no repository access to desk requests (decision 24), so each row opens the portal request page, which asks for a sign-in link when no portal session exists. Human decision: whether account holders should open requests without that step.
57. **Web form details (T066).** Name, email, subject and description are required; attachments are optional. A disabled form returns 404 with the unavailable page. A successful submit redirects back to the form with a flash message. Archived repositories are not refused, as email intake does not refuse them.
58. **Web-form requests use the desk bot (T067).** `Intake` skips the account lookup for `web_form` and uses the desk bot as author, so `reporter_user_id` stays 0 (FR-026). `intakePoster` keeps its address signature because customer replies still post as the account.
59. **Shared code moved for reuse (T066, T077).** `context.SetCaptchaData` moves the captcha template data out of `routers/web/auth`, so the form uses the same settings. `desk_service.UploadedFiles` moves the multipart reader out of `routers/web/desk`, so the form and the portal reply share it. `PortalRequest` is renamed `RequestRow`, and `requestRows` is shared with `AccountRequestsOf`.
60. **Test setup (T065, T076).** `TestDeskWebForm` uses `tests.PrepareTestEnv` and public fixtures (repo 1 and repo 4), because `RepoAssignment` refuses anonymous visitors of private repositories (repo 2 is private). The T076 case is a subtest of `TestDeskIntake` that uses fixture user 4 and an activated secondary address.
61. **Settings routes are behind the instance flag (T071).** `/{owner}/{repo}/settings/desk` uses `reqServiceDeskEnabled` on top of the settings group's repository-admin check. This closes decision 54 for the settings page only. The repo Desk routes are unchanged.
62. **Agent teams are not chosen on the desk settings page (T071, FR-028, FR-029).** Agent teams are the team unit grants, which are edited in organization team settings by organization owners. The desk page only says so. FR-028 lists "choose agent teams" among repository-admin actions. Human decision needed.
63. **Team audit covers create and edit, not delete (T074).** `NewTeamPost` and `EditTeamPost` record `repo:service_desk:agent_teams` for each desk-enabled repository the team reaches when its Service Desk grant changes. Deleting a team that held the grant is not audited. Human decision needed on whether deletion counts as a change.
64. **Grant snapshot in `EditTeamPost` (T074).** `t.LoadUnits` runs after `oldTeamUnitsMap` is taken, so the existing auth-change check keeps its behaviour. That check still sees no units on POST, so saving a unit-based team always counts as an auth change. Not changed here.
65. **Desk audits fire on real changes only (T075).** Enable, disable and a web-form toggle are recorded only when the state changes. While the desk is disabled, saving stores nothing except the enable checkbox. The other fields are stored when the desk is enabled.
66. **Auto-reply cannot be empty while the desk is enabled (T071).** The form is refused with a flash message. Disabling the desk does not check the field.
67. **Agent-team and web-form audit messages show their metadata (T073, T074).** The `repo:service_desk:agent_teams` and `repo:service_desk:web_form` templates in `models/audit/action.go` now name the team, its access and the new web-form state.

68. **Repo desk routes follow `[service_desk] ENABLED` (fixup A, FR-036).** The `/{owner}/{repo}/desk` group uses `reqServiceDeskEnabled`, as the settings and form routes already did. `TestDeskPermissions` and `TestDeskEscalation` now mock the flag on, and `TestDeskWebForm` checks that the owner gets 404 on the desk list while the flag is off.
69. **FR-035 log (T080).** `services/desk.Intake` logs at debug level after the transaction commits: repository name, request number, sender address, stored attachment count (inline images and image-unavailable notes included, refused files excluded) and image count. `localizeImages` now also returns the number of `<img>` elements it handled, so a text-only body reports 0.
70. **Metrics (T079, R-013).** `services/desk.ComputeMetrics(ctx, repoID, from, to)` counts the requests created in `[from, to)` and the escalations of those requests. The median first response uses only requests that have one. No UI is added (decision 5).
71. **Locale scope (T082).** `repo.service_desk` and `repo.service_desk.desc` are added. Left in English: the content intake writes into the issue (`(no subject)`, the refused-attachment note, the image-unavailable file name), following decision 39; the inline `style` in mail templates, which existing mail templates also use; and the `owner/repo` placeholder, which is a format example.
72. **Copyright check (T083).** All 43 new `.go` files already carry the 2026 header. No change was needed.
73. **Swagger skipped (T084).** No file under `modules/structs` changed, and the `routers/api` changes add no swagger annotations or response types, so `make generate-swagger` was not run.
74. **Whitespace (fixup B).** Both template diffs are feature changes: the navbar link, and the dashboard branch that shows My requests. Neither is formatting noise, so both are kept. `make fmt` changed no other file.
75. **Not in this pass.** T081 (e2e flow) is not in the Polish list handled here and stays open, along with T085 to T087.
76. **S1 (T086), pass.** `TestDeskIntake` covers the new request, the attachment, the cc participant, the auto-reply to both, and no request for an out-of-office mail. Run with `make 'test-integration#TestDesk'`.
77. **S2 (T086), partly covered, not verified.** `TestDeskPermissions` covers agent visibility, the 404s for a non-agent reader and the hidden internal note in the API. No named test covers the filters (unassigned, mine, waiting), the assignment or the `Reply-To` header.
78. **S3 (T086), pass.** `TestDeskThreading` covers the reply address append, the wrong-secret refusal, the participant added by thread, the single append on redelivery and the next public reply to a participant.
79. **S4 (T086), pass with one gap.** `TestDeskEscalation` covers the mirrored issue, the bot as author, the prefixed engineer notes, the close note and the refused second escalation. The refusal is asserted for a note, not for an email `/escalate` line.
80. **S5 (T086), partly covered.** `TestDeskPortal` covers the sign-in, the request list without internal notes, the reply with an upload and the used-link refusal. `TestPortalSignInLink` covers the expired link. Not covered: the identical response for unknown addresses and the mail delivery time.
81. **S6 (T086), pass.** `TestDeskWebForm` covers the disabled-form page, the failed captcha creating nothing, and a web-form request with its auto-reply.
82. **S7 (T086), partly covered.** `TestDeskSettings` counts one audit event per change. Not covered: remote images off, so no fetch and the original link kept.
83. **S8 (T086), partly covered.** `TestDeskIntake/ActivatedSecondaryAddressIsAccount` covers the account as reporter and the request under My requests. Not covered: a reply from the secondary address posted as the account.
84. **S9 (T086), partly covered.** `TestDeskIntake/HTMLOnlyWithRemoteImage` covers the `image-unavailable` placeholder for a loopback URL. Not covered: the 20-image and 5 MB limits, the 404 status and the 2 KB excerpt. Nothing was run by hand.
85. **T086 result.** Not marked. S2, S5, S7, S8 and S9 are not fully covered by a named test, and none was run by hand against a mail server.
86. **S2 closed.** `TestDeskPermissions` now checks the `unassigned`, `mine` and `waiting` filters, the `/assign` note, that internal and assignment notes send no mail, and that each public-reply email has a `Reply-To` under the reply address. `TestDeskEscalation` checks the `escalated` filter. Run with `make test-integration#TestDeskPermissions` and `make test-integration#TestDeskEscalation`.
87. **S4 email refusal closed.** `TestDeskThreading/QuickActionsOnlyForAgents` sends a second email `/escalate` after the first escalation and asserts that no second escalation row exists. The refusal note is asserted in `TestDeskEscalation`.
88. **S5 closed.** `TestDeskPortal` asserts that the sign-in page for a known and an unknown address is identical, after removing per-request nonces, render timings and the web manifest link. Both mails go through `mailer.SendAsync`, which pushes to the mail queue. Delivery within a minute to a real mailbox was not measured; the quickstart allows the integration helpers in its place.
89. **S7 closed.** `TestDeskIntake/RemoteImagesOff` shows that a repository with `DownloadRemoteImages` off makes no fetch and keeps the original link. Forcing the toggle on made this subtest fail, then the change was reverted. `TestDeskSettings` asserts that the enable event names the admin as its actor, as the scenario requires.
90. **S8 closed.** `TestDeskIntake/ActivatedSecondaryAddressIsAccount` sends a reply from the activated address to its reply address and asserts that the comment is posted by the account.
91. **S9 closed, with a test seam.** FR-009 refuses loopback targets, so a local server cannot serve the test images. `services/desk` now exports `NewRemoteImageTransport`, which tests replace, following `mailer.SendAsync`. `TestDeskIntake/RemoteImageLimits` checks that 20 of 25 links are fetched, that the 21st keeps its URL, that an over-5 MB image and a 404 each produce `image-unavailable.txt`, and that the 404 file holds the status and exactly 2 KB of body. The loopback refusal stays covered by `TestDeskIntake/HTMLOnlyWithRemoteImage`, which uses the real policy. A body of exactly 5 MB is not tested.
92. **T086 marked.** S1 to S9 each have a passing named integration test (`make test-integration#TestDesk` passes on the final tree). The outcomes are in decisions 76 to 91. Decision 85 is superseded.
93. **T085 not marked.** Lint passes: `make fmt`, `make lint-go`, `make lint-js`, `make lint-css` and `make lint-templates` all exit 0. The remaining commands do not pass here, for these reasons. (a) `make test-integration` runs the full suite with 4 failing tests, all environmental: git-lfs is not installed (`TestAPIGetRawFileOrLFS`, the LFS subtests of `TestGitGeneral` HTTP and SSH, and `TestGitLFSSSH`), and `gpg-agent` is not installed (`TestGPGGit`, "error running '/usr/bin/gpg-agent'"). (b) `make test-backend` passes for all 367 packages in the Makefile list except `services/gitproxy`, and `TestRun` there times out after 300s on the base commit 23836eb610 too, so it is pre-existing and was not touched. (c) The e2e run with `GITEA_TEST_E2E_FLAGS='desk'` and the default 96 workers fails with 171 failed and 51 passed. The failures are timeouts across unrelated specs (issue-project, login, repo, org), so they come from load on one shared Gitea server, not from the feature. With `--workers=8` the same filter gives 218 passed and 4 failed (firefox and webkit specs in pr-review, issue-comment and pr-diff-filter); those 3 specs then pass with 4 workers, 18 of 18. The narrow `tests/e2e/desk.test.ts` passes in all three browsers. The `[service_desk]` line in `tools/test-e2e.sh` is needed by that spec and broke none of the others. To close T085, install git-lfs and gpg-agent and run e2e with a worker cap.

## Path Conventions

Paths are repository-relative, as in plan.md's Source Code layout. Migration numbering follows Decision 1.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency and operator-facing configuration sample

- [X] T001 Add `github.com/JohannesKaufmann/html-to-markdown/v2` to `go.mod` and `go.sum` with `go get`, then run `make tidy` (research.md R-004; license and upstream commit are checked at PR time)
- [X] T002 [P] Add a `[service_desk]` section (`ENABLED = false`, `PORTAL_LINK_LIFETIME = 168h`, `REMOTE_IMAGE_LIMIT = 20`, `REMOTE_IMAGE_MAX_SIZE = 5242880`) and `DESK_ADDRESS` under `[email.incoming]` to `custom/conf/app.example.ini` (contracts/configuration.md)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared unit, settings, data model, migration, token format and desk bot. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Add `TypeServiceDesk` (value 11) to the enum in `models/unit/unit.go`, append it to `AllRepoUnitTypes` and add its `Units` entry. Do not add it to `DefaultRepoUnits` (research.md R-001)
- [X] T004 Add the `ServiceDeskConfig` struct to `models/repo/repo_unit.go`, following `IssuesConfig`, with fields `AutoReplyTemplate` (built-in default text), `WebFormEnabled` (default false) and `DownloadRemoteImages` (default true). Canonical defaults are in data-model.md `ServiceDeskConfig.AutoReplyTemplate`, `ServiceDeskConfig.WebFormEnabled` and `ServiceDeskConfig.DownloadRemoteImages`
- [X] T005 [P] Create `modules/setting/service_desk.go` to load the `[service_desk]` section with defaults from contracts/configuration.md (`PORTAL_LINK_LIFETIME` 168 hours, `REMOTE_IMAGE_LIMIT` 20, `REMOTE_IMAGE_MAX_SIZE` as `5 * 1024 * 1024`). The feature stays off unless `ENABLED` is true (FR-036)
- [X] T006 [P] Add `DeskAddress` loaded from `[email.incoming] DESK_ADDRESS` to `modules/setting/incoming_email.go`. Add a startup check modeled on `checkReplyToAddress` that requires exactly one `%{desk}` in the local part (contracts/configuration.md). Extend `modules/setting/incoming_email_test.go` with the failing cases
- [X] T007 [P] Create `models/desk/request.go` with the `desk_request` struct and its indexes `(repo_id, status)` and `(repo_id, reporter_user_id)`. Constraints are canonical in data-model.md `desk_request.issue_id` (UNIQUE, NOT NULL), `desk_request.repo_id` (INDEX, NOT NULL), `desk_request.source` (NOT NULL; `email` or `web_form`), `desk_request.reporter_email` (INDEX, NOT NULL, lower-cased), `desk_request.reporter_user_id` (INDEX; 0 when no account), `desk_request.reply_secret_hash` (NOT NULL), `desk_request.status` (INDEX, NOT NULL; `awaiting_agent` or `awaiting_customer`), `desk_request.customer_reopen_count` (NOT NULL, default 0)
- [X] T008 [P] Create `models/desk/participant.go` with the `desk_participant` struct and an insert-if-absent helper. Constraints are canonical in data-model.md `desk_participant.issue_id` (UNIQUE with `email`), `desk_participant.email` (NOT NULL, lower-cased), `desk_participant.role` (NOT NULL; `reporter` or `cc`), `desk_participant.added_by` (NOT NULL; `intake`, `thread` or `agent`), `desk_participant.user_id` (INDEX)
- [X] T009 [P] Create `models/desk/message.go` with the `desk_message` struct. Constraints are canonical in data-model.md `desk_message.message_id` (UNIQUE, NOT NULL), `desk_message.issue_id` (INDEX, NOT NULL) and `desk_message.direction` (NOT NULL; `in` or `out`)
- [X] T010 [P] Create `models/desk/escalation.go` with the `desk_escalation` struct. Constraints are canonical in data-model.md `desk_escalation.issue_id` (UNIQUE, NOT NULL; one escalation per request, research.md R-011), `desk_escalation.target_repo_id` (INDEX, NOT NULL), `desk_escalation.target_issue_id` (INDEX, NOT NULL) and `desk_escalation.escalated_by` (NOT NULL)
- [X] T011 [P] Create `models/desk/portal.go` with the `desk_portal_link` struct. Constraints are canonical in data-model.md `desk_portal_link.secret_hash` (UNIQUE, NOT NULL), `desk_portal_link.email` (INDEX, NOT NULL, lower-cased), `desk_portal_link.expires_unix` (INDEX, NOT NULL) and `desk_portal_link.used_unix` (NOT NULL, default 0)
- [X] T012 Create `modelmigration/v29/v370.go` that calls `x.SyncWithOptions` for the five desk tables only, with indexes in struct tags (data-model.md Migration). Register `newMigration(370, "Add service desk tables", ...)` in `modelmigration/migrations.go`. Update `modelmigration/migrations_test.go` if it asserts the migration count
- [X] T013 [P] Append an internal-note comment type (`CommentTypeDeskInternalNote`) to the enum in `models/issues/comment.go` (data-model.md Other changes)
- [X] T014 [P] Add the four audit actions `repo:service_desk:enable`, `repo:service_desk:disable`, `repo:service_desk:agent_teams` and `repo:service_desk:web_form` to `models/audit/action.go` (FR-033)
- [X] T015 [P] Add `NewDeskImagePolicy()` to `modules/egress/policies.go` using `policy.NewPolicy` with `policy.WithLocalNeedsIPAllow()` and no allow list, so private, loopback and link-local addresses are refused (research.md R-008). Add a test next to the egress policies that denies `127.0.0.1` and `10.0.0.1`
- [X] T016 Add token version 2 to `services/mailer/token/token.go`: version byte `2`, repository ID, issue index and a 16-byte random secret, packed with `util.PackData` and encoded as base32 without padding. Decoding checks the version byte first, and version 1 stays unchanged. Add unit tests to `services/mailer/token/token_test.go` (research.md R-005)
- [X] T017 Create `services/desk/bot.go` with a get-or-create function for the owner's desk bot: `user.UserTypeBot`, `ProhibitLogin = true`, no team membership (data-model.md Desk bot; research.md R-009)
- [X] T018 Add `desk` to the reserved owner names in `models/user/user.go` (list near line 649), so `/desk/portal` cannot collide with `/{owner}/{repo}` (research.md R-012)

**Checkpoint**: Foundation ready. Migration, models, unit, settings, token v2 and desk bot exist. User story work can begin.

---

## Phase 3: User Story 1 - Customer opens a request by email (Priority: P1) 🎯 MVP

**Goal**: An unknown customer's email to a desk address creates one request with subject, text and attachments. Cc recipients become participants. Each sender and Cc receives the auto-reply. Automatic replies create nothing. HTML-only mail becomes Markdown with its images stored.

**Independent Test**: Send an email from an address with no account to the desk address, with a subject, text and one attachment. Verify one request exists with that subject, text and attachment, and that the sender received the confirmation.

### Tests for User Story 1

- [X] T019 [P] [US1] Unit test for desk routing in `services/mailer/incoming/desk_test.go`: desk address match, automatic replies and desk-own senders ignored, and a Message-ID already in `desk_message` skipped
- [X] T020 [US1] Integration test in `tests/integration/desk_intake_test.go`: an email from an unknown sender creates exactly one request with subject, body and attachment, and Cc becomes a `cc` participant. The auto-reply goes to sender and Cc, and an out-of-office message creates nothing

### Implementation for User Story 1

- [X] T021 [P] [US1] Create `services/desk/markdown.go` to convert HTML-only bodies to Markdown with `github.com/JohannesKaufmann/html-to-markdown/v2` (FR-004, research.md R-004)
- [X] T022 [P] [US1] Create `services/desk/images.go` for remote image download: at most 4 in parallel, 10-second timeout, `REMOTE_IMAGE_LIMIT` images and `REMOTE_IMAGE_MAX_SIZE` per image, `egress.NewDeskImagePolicy()` client. A failed or non-image download becomes an `image-unavailable` attachment with URL, HTTP status and first 2 KB, and the body links to it. When `ServiceDeskConfig.DownloadRemoteImages` is false, nothing is fetched and original links stay (FR-007 to FR-010; spec edge cases)
- [X] T023 [US1] Create `services/desk/intake.go` with `Intake`: upload attachments through `services/attachment` (oversized ones dropped with a body note), generate the 16-byte reply secret and store its SHA-256 in `desk_request.reply_secret_hash`, and in one `db.WithTx` insert the issue, `desk_request`, reporter, `cc` participants (To and Cc minus the desk address and sender) and the inbound `desk_message` row. The `desk_message.message_id` unique index makes re-delivery a no-op. Account lookup by `user_model.GetUserByEmail` sets `reporter_user_id` and author; otherwise the desk bot is the author (FR-002 to FR-005, FR-003). Depends on T021 and T022
- [X] T024 [US1] Create `services/mailer/incoming/desk.go` to map a parsed message to intake. It resolves the repository from the desk address repository ID and drops the message silently if the repository or its desk is gone (spec edge case). Depends on T023
- [X] T025 [US1] Update `services/mailer/incoming/incoming.go` to route desk messages before the existing path. Skip automatic replies (`isAutomaticReply`) and messages from the desk's own address or `[mailer] FROM`, marking them handled. Leave the version 1 token path unchanged (contracts/inbound-mail.md steps 1, 2, 4 and 6). Depends on T024
- [X] T026 [US1] Create `services/mailer/mail_desk.go` and `templates/mail/desk/auto_reply.tmpl` for outbound desk mail: random Message-ID `<desk.<22 base32 chars>@AppDomain>` stored as `desk_message` with direction `out`, `Reply-To` set to the request reply address (token version 2 with the secret), `From` as the repository display name with `[mailer] FROM`, and subject `[<repo>#<index>] <title>`. The auto-reply body comes from `ServiceDeskConfig.AutoReplyTemplate`, includes the request number and the portal link, and is sent once per recipient (contracts/inbound-mail.md; FR-011, FR-002)
- [X] T027 [US1] Hook the auto-reply into `services/desk/intake.go` (T023) so the sender and each Cc receive it after the transaction commits. Depends on T026
- [X] T028 [P] [US1] Register a new-request notification for agents in `services/desk/notify.go`, through `notify_service.RegisterNotifier` as in `services/audit/notifier.go` (FR-019). Notifications go to agents only

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently. Send an email from an unknown address and see one request and an auto-reply.

---

## Phase 4: User Story 2 - Agent works the queue and replies (Priority: P1)

**Goal**: Agents see the Desk view with reporter, last activity, assignee, labels and filters. They can post internal notes, public replies (emailed to reporter and participants) and quick actions. Non-agents see neither the queue nor internal notes.

**Independent Test**: As an agent, open the queue, assign a request, post an internal note and then a public reply. Verify that the note appears only to agents and the reply is emailed to all external participants.

### Tests for User Story 2

- [X] T029 [P] [US2] Unit test in `services/desk/quickactions_test.go`: command-only lines are parsed (`/close`, `/reopen`, `/label <name>`, `/assign @user`), inline commands are ignored, and lines from non-agents are not applied (FR-018, research.md R-010)
- [X] T030 [US2] Integration test in `tests/integration/desk_permissions_test.go`: a repository reader who is not an agent gets 404 on the Desk view and request view, does not see desk requests in the repository issue list or API issue list, and does not see internal notes in the comment API. An agent sees all three (FR-030, FR-031)

### Implementation for User Story 2

- [X] T031 [P] [US2] Update `models/issues/issue_search.go` to add an option that excludes desk requests (subquery on `desk_request.issue_id`) unless the viewer is an agent. Use it in the repository issue list, user dashboard and API issue list (FR-030, research.md R-002)
- [X] T032 [P] [US2] Apply the same desk exclusion to search results in `modules/indexer/issues` (research.md R-002 open risk)
- [X] T033 [US2] Filter internal-note comments for non-agents in comment loading used by `routers/api/v1/repo/issue_comment.go` and the web issue view (FR-017, FR-031; contracts/http.md API visibility)
- [X] T034 [US2] Create `routers/web/repo/desk.go` with the Desk view `GET /{owner}/{repo}/desk`: paginated open requests with reporter, last activity, assignee and labels, and filters `unassigned`, `mine`, `waiting` and `escalated`. Non-agents get 404 (FR-016, FR-030; contracts/http.md)
- [X] T035 [P] [US2] Create `templates/repo/desk/list.tmpl` for the Desk view, using `tw-*` utilities and `flex-*` helpers per AGENTS.md
- [X] T036 [US2] Add the request view `GET /{owner}/{repo}/desk/{index}` to `routers/web/repo/desk.go`, showing public and internal comments and participants. Non-agents get 404 (FR-017)
- [X] T037 [P] [US2] Create `templates/repo/desk/view.tmpl` for the request view, with reporter, participants, comments and the reply and note form
- [X] T038 [US2] Create `services/desk/reply.go` with agent public-reply and internal-note saves, and `POST /{owner}/{repo}/desk/{index}/comments` in `routers/web/repo/desk.go`. A public reply sets `desk_request.status` to `awaiting_customer` and sets `first_response_unix` on the first reply (data-model.md state transitions; FR-034)
- [X] T039 [US2] Extend `services/mailer/mail_desk.go` so a public reply goes to the reporter and every participant, one message each, quoting the previous message below the new text (FR-027). Internal notes are never sent (FR-031). Depends on T026 and T038
- [X] T040 [US2] Add quick-action handling to `services/desk/quickactions.go` for `/close`, `/reopen`, `/label <name>` and `/assign @user`, applied after the agent's comment is saved and ignored for non-agents (FR-018, research.md R-010). `/escalate` is added in T057. Depends on T029

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently. An agent can take a request from queue to sent public reply.

---

## Phase 5: User Story 3 - Customer replies and the thread stays together (Priority: P1)

**Goal**: A customer's reply to a desk email is appended to the same request. A forwarded colleague's reply is appended and added as a participant. Replies with a wrong secret are rejected. Re-delivery does not duplicate a comment. Registered addresses post as their account.

**Independent Test**: Reply to a request email from the original address, then reply from a colleague's address that was never on the request. Verify both replies are appended to the same request with no new request, and that the colleague now receives public replies.

### Tests for User Story 3

- [X] T041 [P] [US3] Unit test in `services/desk/reply_test.go`: the reply-address secret check (match accepted, mismatch and unknown request refused), and the reopen rule (a reply on a closed request reopens it and increments `customer_reopen_count`)
- [X] T042 [US3] Integration test in `tests/integration/desk_threading_test.go`: a reply to the reply address is appended without a new request; a colleague reply via `References` is appended and becomes a participant, and gets the next public reply; a wrong-secret message is rejected with no comment and no participant; a re-delivered message is appended once

### Implementation for User Story 3

- [X] T043 [US3] Add the reply-address route to `services/mailer/incoming/desk.go`: decode the version 2 token, load the request by repository ID and index, compare the SHA-256 of the secret with `desk_request.reply_secret_hash` in constant time, and reject a mismatch with an info log that does not include the token (contracts/inbound-mail.md step 3; FR-011, SC-008)
- [X] T044 [US3] Add the thread route to `services/mailer/incoming/desk.go`: match `In-Reply-To` and `References` against `desk_message` rows with direction `out`, append to that request, and add the sender as a `desk_participant` with `added_by` `thread` if new. Lower-case the address and never store the desk address (FR-013, FR-014; data-model.md `desk_participant.email`). Follows FR-013 as written. See Decision 4
- [X] T045 [US3] Add the customer-reply path to `services/desk/reply.go`: append a public comment, reopen a closed request and set status to `awaiting_agent` with `customer_reopen_count` incremented, and insert the inbound `desk_message` row in the same transaction (FR-012, R-007, R-013)
- [X] T046 [US3] In `services/mailer/incoming/desk.go`, post a reply from an activated address of a Gitea account (`GetUserByEmail`) as that account and set `desk_participant.user_id` (FR-015). Depends on T043 and T044
- [X] T047 [US3] Make the reply route in `services/mailer/incoming/desk.go` call `services/desk/reply.go` (T045) for both the reply-address and thread routes, so every reply uses one code path. Depends on T043, T044, T045

**Checkpoint**: At this point, User Stories 1, 2 AND 3 should all work. Replies by customers and colleagues stay in one thread.

---

## Phase 6: User Story 4 - Escalate a bug to an engineering repository (Priority: P2)

**Goal**: An agent escalates a request to a repository of the same owner without access to it. The issue is created as the desk bot. The request shows the escalated issue. Engineer comments and close or reopen events appear on the request as internal notes.

**Independent Test**: As an agent with no access to a target repository in the same owner, escalate a request to it. Verify the issue is created there, the request shows its state, and that a comment and then the close of the issue appear on the request as internal notes.

### Tests for User Story 4

- [X] T048 [US4] Integration test in `tests/integration/desk_escalation_test.go`: an agent without access to the target escalates; the issue has the request title, summary, labels (created if missing) and link back; an engineer comment becomes an internal note prefixed with the display name and is not sent to participants; the close is recorded; a second escalation is refused; a deleted target shows as unavailable without error

### Implementation for User Story 4

- [X] T049 [US4] Create `services/desk/escalation.go` with `Escalate`: check the target has the same owner and an enabled issues unit, create the issue as the desk bot through the existing issue service, create missing labels in the target (on failure, log and skip), and insert `desk_escalation`. A second escalation is refused with a message naming the existing target (research.md R-009, R-011)
- [X] T050 [US4] Add the link back and the agent's summary to the issue body in `services/desk/escalation.go` (FR-020). Depends on T049
- [X] T051 [US4] Create `services/desk/mirror.go`: a notifier that copies new comments and state changes on linked target issues to the request as internal notes, prefixed with the commenter's display name (FR-021, research.md R-009). Register it the same way as `services/audit/notifier.go`. The mirror must run in the target's transaction context
- [X] T052 [US4] Add `POST /{owner}/{repo}/desk/{index}/escalate` with fields `target` and `summary` to `routers/web/repo/desk.go`. Only agents on the desk repository may escalate; the agent does not need access to the target (FR-020; contracts/http.md)
- [X] T053 [US4] Show the escalated issue's reference, title and state on the request in `templates/repo/desk/view.tmpl`, and show "unavailable" when the target is deleted (FR-021; spec edge case)
- [X] T054 [US4] Add the `/escalate <owner>/<repo>` quick action to `services/desk/quickactions.go` and call `services/desk/escalation.go` from it, from the web and from email replies (FR-018). Depends on T049 and T040

**Checkpoint**: At this point, User Story 4 works. Escalation and mirroring work for agents without target access.

---

## Phase 7: User Story 5 - Customer follows requests in the portal (Priority: P2)

**Goal**: A customer enters an email address, receives a single-use sign-in link that lasts 7 days, and sees every request where that address is reporter or participant, across desks. They see public replies and attachments only, and can reply and upload.

**Independent Test**: Request a sign-in link for an address that is a reporter on two requests in two different desks. Open the link and verify both requests are listed, with public replies only, and that a reply posted in the portal reaches the agents and participants.

### Tests for User Story 5

- [X] T055 [P] [US5] Unit test in `services/desk/portal_test.go`: the redemption rule. A link redeems once, an expired link is refused, and the response for an unknown address matches the response for a known one (FR-022, research.md R-012)
- [X] T056 [US5] Integration test in `tests/integration/desk_portal_test.go`: a sign-in link is issued; a session lists requests across desks with public comments only; a portal reply is posted and reaches participants; a second use of the link is refused

### Implementation for User Story 5

- [X] T057 [US5] Create `services/desk/portal.go` with `CreateSignInLink`: a random 32-byte token, SHA-256 stored in `desk_portal_link.secret_hash`, lower-cased `desk_portal_link.email`, `expires_unix` = created + `PORTAL_LINK_LIFETIME`. Send the link asynchronously through the mailer queue (research.md R-012; FR-022)
- [X] T058 [US5] Add `Redeem` to `services/desk/portal.go` as one conditional update `used_unix = 0 AND expires_unix > now`, so a second use or an expired link affects zero rows and is refused (FR-022; data-model.md portal link state). Depends on T057
- [X] T059 [P] [US5] Add `templates/mail/desk/portal_link.tmpl` and its send function in `services/mailer/mail_desk.go`
- [X] T060 [US5] Create `routers/web/desk/portal.go`: `GET` and `POST /desk/portal` (identical response for known and unknown addresses), `GET /desk/portal/sign-in/{token}`, `GET /desk/portal/requests`, `GET /desk/portal/requests/{repo_id}/{index}`, `POST .../comments` with uploads, and `POST /desk/portal/sign-out`. Sessions use `modules/session` with a 24-hour expiry (FR-022, FR-023, FR-024; contracts/http.md)
- [X] T061 [US5] Implement the portal list in `routers/web/desk/portal.go`: requests where the signed-in address matches `desk_request.reporter_email` or a `desk_participant.email` across all desks, with public comments and attachments only. Never show internal notes, participant lists or the secret (FR-023)
- [X] T062 [US5] Make the portal comment `POST` call the customer-reply path in `services/desk/reply.go` (T045), so uploads and replies reach participants as in FR-012 (FR-024). Depends on T045 and T060
- [X] T063 [P] [US5] Create portal templates in `templates/desk/portal/`: the email form, the "check your email" page, the request list, the request view, and the refusal page with a link to request a new link
- [X] T064 [US5] Register the portal routes in `routers/web/web.go` (depends on T060)

**Checkpoint**: At this point, User Story 5 works. Customers follow and reply to requests in the portal without an account.

---

## Phase 8: User Story 6 - Visitor opens a request through the web form (Priority: P2)

**Goal**: A visitor fills in the desk's web form. With a valid captcha, the request is created the same way an email from that address would create it, with no account attribution.

**Independent Test**: Submit the form for a desk with it enabled. Verify a request is created with the entered details and attachments, and the same request appears in the queue as one created by email.

### Tests for User Story 6

- [X] T065 [US6] Integration test in `tests/integration/desk_webform_test.go`: an enabled form with a valid captcha creates a request with `source` `web_form` and no `reporter_user_id`, even if the address belongs to an account; the disabled form shows "not available"; a failed captcha creates nothing

### Implementation for User Story 6

- [X] T066 [US6] Create `routers/web/repo/desk_form.go` with `GET` and `POST /{owner}/{repo}/desk/new`. Show the "not available" page when the form is disabled. Run `services/context.VerifyCaptcha` before intake (FR-026; contracts/http.md)
- [X] T067 [US6] Extend `services/desk/intake.go` to accept `source` `web_form`, disable account attribution so the desk bot is the author and `reporter_user_id` stays 0 (FR-026, FR-003). Depends on T023
- [X] T068 [P] [US6] Create `templates/repo/desk/new.tmpl` and `templates/repo/desk/unavailable.tmpl`
- [X] T069 [US6] Register the form route in `routers/web/web.go` (depends on T066)

**Checkpoint**: At this point, User Story 6 works. Web form requests and email requests take one path.

---

## Phase 9: User Story 7 - Desk admin configures the desk (Priority: P2)

**Goal**: A repository admin enables the desk, chooses agent teams, edits the auto-reply, toggles the web form and remote images. Changes to enablement, agent teams and the web form are audited.

**Independent Test**: As a repository admin, enable the desk, add an agent team, and change the auto-reply. Verify the settings apply to new requests and that the audit log records the changes.

### Tests for User Story 7

- [X] T070 [US7] Integration test in `tests/integration/desk_settings_test.go`: an admin enables the desk, and a team with write access to the desk unit becomes agents without code access. Enabling, agent-team and web-form changes are audited. A non-admin is refused (FR-028, FR-029, FR-033)

### Implementation for User Story 7

- [X] T071 [US7] Create `routers/web/repo/setting/desk.go`: admin-only handlers for enabling or disabling the desk unit, editing `AutoReplyTemplate`, toggling `WebFormEnabled` and `DownloadRemoteImages` (FR-028)
- [X] T072 [P] [US7] Create `templates/repo/settings/desk.tmpl` and link it from `templates/repo/settings/options.tmpl`
- [X] T073 [P] [US7] Create `services/audit/desk.go` with helpers for the four `repo:service_desk:*` actions through `RecordScoped` (FR-033)
- [X] T074 [US7] Record an audit event in `routers/web/org/teams.go` when a team's unit grant on `TypeServiceDesk` changes (FR-033; contracts/http.md Audit table)
- [X] T075 [US7] Call the audit helpers from `routers/web/repo/setting/desk.go` (T071) on enable, disable and web-form change. Depends on T071 and T073

**Checkpoint**: At this point, User Story 7 works. Admins configure the desk and every change is audited.

---

## Phase 10: User Story 8 - Registered customer sees their requests in their account (Priority: P3)

**Goal**: A customer with a matching account sees the requests they raised or were copied on under **My requests** on the dashboard.

**Independent Test**: Create a Gitea account with a secondary email address that is activated. Send a request from that address. Verify the request appears under My requests for that account and that a later reply by email is posted as the account.

### Tests for User Story 8

- [X] T076 [US8] Extend `tests/integration/desk_intake_test.go` with a case: a request from an activated secondary address appears under **My requests** for that account and records it as reporter (FR-025, FR-003)

### Implementation for User Story 8

- [X] T077 [US8] Add a **My requests** tab to `routers/web/user/home.go`: requests where `desk_request.reporter_user_id` or a `desk_participant.user_id` matches the signed-in user, across desks (FR-025)
- [X] T078 [P] [US8] Create `templates/user/dashboard/desk_requests.tmpl` and include it from `templates/user/dashboard/dashboard.tmpl` (depends on T077)

---

## Phase N: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, logging, UI strings, e2e check, lint and full validation

- [X] T079 [P] Create `services/desk/metrics.go` to compute per desk the requests by `source`, escalations, customer reopens from `desk_request.customer_reopen_count`, and median first-response time from `first_response_unix - created_unix` (FR-034, research.md R-013). Add `services/desk/metrics_test.go`
- [X] T080 [P] Add the FR-035 debug log to `services/desk/intake.go`: desk, request number, sender address, attachment count and image count
- [X] T081 [P] Add one e2e flow for the Desk view in `tests/e2e/desk.test.ts`, using semantic locators and finishing under 4 seconds (quickstart.md; AGENTS.md)
- [X] T082 Add all new UI strings to `options/locale/locale_en-US.json` only (AGENTS.md)
- [X] T083 Add the copyright header with the year 2026 to every new `.go` file
- [X] T084 Run `make generate-swagger` only if an API response type changed. contracts/http.md says none should, so confirm and skip if none changed
- [ ] T085 Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-css`, `make lint-templates` on changed files (Makefile targets), then `make test-backend`, `make test-integration` and `GITEA_TEST_E2E_FLAGS='desk' make test-e2e`
- [x] T086 Run the scenarios S1 to S9 in specs/001-service-desk/quickstart.md and record each outcome, including any failure
- [X] T087 Record a decision for each security review item and for the FR-013 versus SC-008 tension in specs/001-service-desk/research.md ("Security review items"). These are human decisions. Leave the items open and list them in the PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phase 3+)**: All depend on Foundational
  - US1 (intake) is the MVP and is needed by US2, US3, US6, US7 and US8
  - US2 and US3 need US1's request rows
  - US4 needs US2's agent workspace and the quick actions
  - US5 needs US3's customer-reply path
  - US6 needs US1's intake
  - US7 needs US1's images setting and US2's agent view
  - US8 needs US1's account attribution
- **Polish (Phase N)**: Depends on the stories that are being shipped

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependencies
- **US2 (P1)**: Starts after US1 (needs request rows)
- **US3 (P1)**: Starts after US1 (needs intake and reply address). Its thread route is the item in Decision 4
- **US4 (P2)**: Starts after US2 (agent view, quick actions)
- **US5 (P2)**: Starts after US3 (customer-reply path)
- **US6 (P2)**: Starts after US1 (intake)
- **US7 (P2)**: Starts after US1 (remote image setting) and US2 (agent view)
- **US8 (P3)**: Starts after US1 (account attribution)

### Within Each User Story

- Tests first, and they must fail before implementation
- Models before services; services before routes; routes before templates where they depend on the route
- Story complete before the next priority, except where the dependencies above allow parallel work

### Parallel Opportunities

- Phase 1: T001 and T002 are independent
- Phase 2: T005 to T011, T013 to T015 touch different files and can run in parallel. T003, T004, T012, T016, T017 and T018 are sequential within their files
- US1: T019 and T021 to T022 can run in parallel. T028 can run alongside T023
- US2: T029, T031, T032, T035 and T037 can run in parallel
- US5: T055, T059 and T063 can run in parallel
- Polish: T079, T080, T081 can run in parallel

---

## Parallel Example: User Story 1

```text
# Start tests and independent helpers together:
Task: "T019 Unit test for desk routing in services/mailer/incoming/desk_test.go"
Task: "T021 Create services/desk/markdown.go for HTML to Markdown"
Task: "T022 Create services/desk/images.go for remote image download"

# Then, after those land:
Task: "T023 Create services/desk/intake.go with Intake"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: send an email from an unknown address; one request and one auto-reply exist
5. Demo if ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: intake works (MVP)
3. US2 + US3: agents work the queue and customers reply by email (core P1 workflow)
4. US4: escalation
5. US5, US6, US7: portal, web form and admin configuration (P2)
6. US8: My requests (P3)
7. Polish: metrics, e2e, lint and quickstart validation

---

## Notes

- [P] tasks touch different files with no dependency on incomplete tasks
- [Story] labels map each task to its user story for traceability
- Each user story is independently completable and testable at its checkpoint
- Verify tests fail before implementing them
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently
- Open security items (Decision 4, research.md "Security review items") are for humans. Implementation proceeds per the plan until they are decided
