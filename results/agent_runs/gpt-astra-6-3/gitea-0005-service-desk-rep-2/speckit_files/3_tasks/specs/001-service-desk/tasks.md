# Tasks: Gitea Service Desk

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md).

**Format** — Paths start at repository root. [P] marks independent work within the indicated batch. Use the model table's literal record and field descriptions below because it defines no code identifiers. Each grouped citation applies to every field listed. Checks use the specified independent scenarios and quickstart.

## Phase 1: Setup

- [ ] T001 Run make help, verify go.mod and package.json toolchains, read applicable docs guides listed in AGENTS.md and prepare the disposable SMTP, mailbox, repositories and principals in specs/001-service-desk/quickstart.md.
- [ ] T002 Implement contract defaults and validation in modules/setting/service_desk.go and custom/conf/app.example.ini, separating incoming address pattern validation from polling in modules/setting/mailer.go.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Define configuration and bot mappings in models/desk/desk.go following data-model.md — `Desk.Unique repo ID`, `Desk.enabled`, `Desk.form enabled`, `Desk.acknowledgement template`, `Desk.download images`, `Desk.created/updated`, `Desk.Team grants`, `Owner identity.Unique owner ID`, `Owner identity.unique bot user ID`.
- [ ] T004 [P] Add the marker in models/issues/issue.go and define indexed conversation records in models/desk/request.go following data-model.md — `Request.Unique marked issue ID`, `Request.existing repository/index`, `Request.source`, `Request.original reporter name/address`, `Request.waiting flag`, `Request.first public agent reply time`, `Participant.issue ID`, `Participant.normalized address`, `Participant.original address`, `Participant.name`, `Participant.reporter or CC`, `Participant.origin`, `Participant.approval and mailbox proof times`, `Participant.optional user ID`, `Message.Request ID`, `Message.root or unique comment association`, `Message.public/internal`, `Message.sender name/address`, `Message.actor user or bot`, `Message.actor role at send`, `Message.verification state`, `Message.created time`, `File.Existing attachment UUID`, `File.message`, `File.diagnostic flag`, `File.media type`, `File.size`.
- [ ] T005 [P] Register delivery, proof and session records in models/desk/mail.go following data-model.md — `Mail reference.Unique normalized inbound delivery key or outbound Message-ID`, `Mail reference.direction`, `Mail reference.request`, `Mail reference.message`, `Mail reference.recipient`, `Invitation and session.Unique random token digest`, `Invitation and session.normalized address`, `Invitation and session.purpose`, `Invitation and session.optional request/message binding`, `Invitation and session.expires and consumed times`, `Invitation and session.session`.
- [ ] T006 [P] Define indexed links, retry work, events and immutable audits in models/desk/activity.go following data-model.md — `Escalation.Source issue`, `Escalation.unique target issue`, `Escalation.initiating agent`, `Escalation.time`, `Escalation.unique operation ID`, `Escalation.unique target event ID`, `Work and activity.Unique operation key`, `Work and activity.kind`, `Work and activity.object IDs`, `Work and activity.attempt state`, `Work and activity.next attempt`, `Work and activity.desk`, `Work and activity.request`, `Work and activity.time`, `Work and activity.actor`, `Work and activity.setting`, `Work and activity.old/new values`.
- [ ] T007 Register all models and additive tables, uniqueness, indexes and ordinary issue defaults in modelmigration/v1_27/v343.go and modelmigration/migrations.go, checking the next free version first.
- [ ] T008 Append TypeServiceDesk after TypeActions in models/unit/unit.go, exclude defaults and public grants and implement live issue-write or explicit repository team-write checks in models/perm/access/repo_permission.go without mode fallback.
- [ ] T009 Implement admin-only partial settings updates, SMTP prerequisites, grant preservation, atomic audit and shared disabled-write checks in services/desk/settings.go. Provision and reserve the non-login owner bot safely across races, collisions, renames and transfers in services/desk/identity.go.
- [ ] T010 Mark before side effects in services/issue/creation.go and enforce live object and mutation checks for issues, comments, audience, status, assignments and attachments in services/issue/desk.go, routers/web/web.go and routers/api/v1/api.go including raw redirects, private caching and contract errors.
- [ ] T011 [P] Exclude marked content from modules/indexer/issues/indexer.go and merge authorized SQL results with ordinary matches before stable pagination, counts and snippets in models/issues/issue_search.go and models/issues/issue_stats.go.
- [ ] T012 [P] Filter references and cards in models/issues/issue_xref.go and models/issues/issue_project.go and apply the same policy to timeline, feed and export producers via models/issues/issue.go.
- [ ] T013 [P] Prevent unrestricted activity, mention, Actions, mail and hook dispatch in services/notify/desk.go and services/webhook/desk.go, wiring producer checks before fanout and revocation checks on retry.
- [ ] T014 Implement transactional work enqueue and restart recovery via modules/queue in services/desk/work.go with idempotent retries, live authority and disablement checks before effects.

**Checkpoint** — With seeded records compare all quickstart step 5 surfaces before and after revocation. Keep intake off until isolation holds.

## Phase 3: User Story 1 - Open and continue a request by email (P1, MVP)

**Goal and independent check** — Send a photo and CC, confirm separate acknowledgements, reply from two clients by number and reference with changed subjects and replay deliveries. Expect one thread, verified attribution and one dashboard entry for an activated secondary address.

- [ ] T015 [P] [US1] Resolve To, Cc and Delivered-To splits, numbered routes, outbound references, conflicts and fallback delivery digests in services/mailer/incoming/desk.go. Branch after automatic suppression before ordinary decoding in services/mailer/incoming/incoming.go, retaining envelope, reply extraction and unsubscribe handling.
- [ ] T016 [P] [US1] Normalize From and distinct non-alias recipients, match verified account addresses and implement pending bot attribution, proof, participant approval and once-only forwarded CC admission in services/desk/participants.go.
- [ ] T017 [P] [US1] Parse enmime plain or bounded HTML-to-Markdown content, stage uploads under existing limits, handle CID and replace external images in all rendered and quoted input in services/desk/content.go. Clean abandoned private uploads.
- [ ] T018 [US1] Implement atomic delivery claim, routing recheck, issue allocation or request locking, participant and file binding, creation activity and committed work in services/desk/intake.go. Hold unconfirmed replies until proof, then append once, clear waiting and record customer reopening.
- [ ] T019 [P] [US1] Implement address-bound proof and approval links, conditional single-use redemption, session cookie and logout in services/desk/session.go and routers/web/desk/auth.go. Register CSRF-protected confirmation GET and redemption POST in routers/web/web.go and render templates/desk/confirm.tmpl.
- [ ] T020 [P] [US1] Resolve remote images asynchronously in services/desk/images.go with contract connection, redirect, proxy, deadline, count, stream and MIME checks. Persist local replacements, skipped markers and sanitized agent-only diagnostics with neutral participant output.
- [ ] T021 [P] [US1] Add My requests to routers/web/user/home.go and templates/user/dashboard/dashboard.tmpl using currently verified address membership, deduplicated issues and participant links without repository grants.
- [ ] T022 [US1] Build individual proof, invitation and customized acknowledgement mail in services/mailer/desk.go and templates/mail/desk/acknowledgement.tmpl with mandatory sender, routing, instructions and T019 links. Persist stable outbound IDs before dispatch and omit history from verification.
- [ ] T023 [US1] Connect intake and delivery workers in services/desk/work.go and services/mailer/incoming/incoming.go, adding operator-only contract debug fields without message bodies, diagnostics or secrets.

## Phase 4: User Story 2 - Work a confidential queue (P1)

**Goal and independent check** — Seed a public project with a desk-only agent, reporter and watcher. Claim and label, post a note with a file, reply publicly with /close and receive a customer reply. Verify filter changes, one public quote, closure, reopening and no unauthorized access.

- [ ] T024 [P] [US2] Implement authorized queue rows, ordering, state and all four contract filters in models/desk/queue.go and constrained title, assignment, label, milestone, project and state operations in services/desk/triage.go.
- [ ] T025 [P] [US2] Parse the five standalone commands outside quotes and code in services/desk/commands.go. Separate customer prose, save first, execute in order once with fresh agent permissions and private failures. Keep escalation unavailable until T039.
- [ ] T026 [US2] Persist explicit immutable audiences and inherited file visibility in services/desk/conversation.go. Record waiting, first response and close/reopen transitions per model, leaving notes neutral. Bind signed email to actor, verified sender, request and audience in services/mailer/incoming/desk.go, defaulting to internal.
- [ ] T027 [US2] Send individual public replies with only the preceding public contribution and separate state notices in services/mailer/desk.go and templates/mail/desk/reply.tmpl. Suppress empty replies and internal data and restore eligible watcher notifications via services/notify/desk.go.
- [ ] T028 [US2] Register private and public agent navigation, queue and detail actions in routers/web/web.go and routers/web/repo/desk.go. Render Desk tab, filters, metadata, participants, issue tools and audience composer in templates/repo/header.tmpl and templates/repo/desk/view.tmpl with web_src/js/features/desk.ts.
- [ ] T029 [US2] Wire scoped GET requests and GET/POST participants with invitation and existing-member handling in routers/api/v1/repo/desk.go and routers/api/v1/api.go. Guard standard issue and comment operations including audience validation in routers/api/v1/repo/issue.go and routers/api/v1/repo/issue_comment.go.
- [ ] T030 [US2] Add explicit admin opt-in and principal binding for standard and desk_created/desk_reply events in models/webhook/webhook.go, templates/repo/settings/webhook/base_list.tmpl and services/webhook/desk.go. Include migration changes in modelmigration/v1_27/v343.go before release and recheck live access for limited payloads on every attempt.

## Phase 5: User Story 3 - Submit and follow requests on the web (P1)

**Goal and independent check** — With polling off submit through captcha to a private desk, correct an oversized upload without losing text, redeem mail and reply with a file across a two-desk history. Deny expired, reused and unrelated links and internal files.

- [ ] T031 [P] [US3] Implement optional multipart form GET/POST with captcha, field and attachment validation, retained text, shared intake and generic confirmation in routers/web/desk/new.go and templates/desk/new.tmpl.
- [ ] T032 [P] [US3] Build rate-limited indistinguishable link requests, address-scoped paginated history, public detail and protected file reads in routers/web/desk/portal.go and templates/desk/portal.tmpl using T019 sessions.
- [ ] T033 [US3] Add portal text and file replies with request membership rechecks in services/desk/intake.go and routers/web/desk/portal.go. Register contract routes outside repository login gates with CSRF in routers/web/web.go and enable portal-only instructions in services/mailer/desk.go.

## Phase 6: User Story 4 - Hand a bug to engineering (P2)

**Goal and independent check** — Hand off to a private sibling without membership. Check copied fields, live state and attributed notes after engineering comments and closes. Expect no customer notification or closure and no link on failure.

- [ ] T034 [P] [US4] Query current same-owner destinations including future private repositories and expose only identity and availability in models/desk/destinations.go.
- [ ] T035 [P] [US4] Implement live limited target projection and deduplicated internal bot notes naming the engineer in services/desk/mirror.go, consuming target comment and state events through services/notify/desk.go with loop suppression.
- [ ] T036 [US4] Revalidate owner, actor, bot and tracker, create matching labels and atomically create the allowlisted issue and link before notification in services/desk/escalation.go and services/issue/creation.go. Support retries and distinct targets.
- [ ] T037 [P] [US4] Add destination selection, unavailability reasons, summary confirmation and live link display in routers/web/repo/desk.go and templates/repo/desk/view.tmpl.
- [ ] T038 [P] [US4] Register scoped POST escalations in routers/api/v1/api.go and routers/api/v1/repo/desk.go and emit the restricted desk_escalated event after commit in services/webhook/desk.go.
- [ ] T039 [P] [US4] Connect /escalate to the same operation in services/desk/commands.go using accompanying prose or title fallback.

## Phase 7: User Story 5 - Run a desk (P2)

**Goal and independent check** — Configure teams, acknowledgement and channels as admin. Use quickstart step 7 to verify source counts, four-minute median and distinct event counts. Disable and confirm audit, protected reads and rejected writes.

- [ ] T040 [P] [US5] Compute per-desk UTC interval source totals, portable median including empty and even samples and distinct escalation and customer reopen counts in models/desk/report.go.
- [ ] T041 [P] [US5] Register admin-scoped GET and partial PATCH settings with contract validation and audit through T009 in routers/api/v1/api.go and routers/api/v1/repo/desk.go.
- [ ] T042 [US5] Wire admin settings, forwarding address, prerequisite errors, controls, audit and reports in routers/web/web.go, routers/web/repo/setting/desk.go and templates/repo/settings/desk.tmpl.

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] T043 [P] Complete and check all UI and mail translations in options/locale/locale_en-US.json and verify form and composer initialization in web_src/js/features/desk.ts.
- [ ] T044 [P] Write “Setting up Service Desk” in docs/service-desk.md covering SMTP, forwarding, patterns, form-only use, disablement and safe rollback. Prepare companion configuration cheat-sheet changes per docs/development.md.
- [ ] T045 Regenerate Swagger from routers/api/v1/api.go with make generate-swagger, verify specs/001-service-desk/contracts/interfaces.md statuses, scopes, pagination and retry permissions, run make fmt, conditional make tidy and applicable lint targets.
- [ ] T046 Run fresh and populated upgrade checks for modelmigration/v1_27/v343.go on all four engines and regression and acceptance runs in specs/001-service-desk/quickstart.md including controlled images, ordinary mail, access revocation and mixed search performance.
- [ ] T047 Gate rollout on the staging trials in specs/001-service-desk/spec.md SC-001–004 and record the separate post-release SC-005 adoption and migration follow-up in specs/001-service-desk/quickstart.md.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US4. US1 → US3. Foundation → US5 with seeded activity. Join all stories before polish. Phase order gives delivery priority. Serialize shared router, mailer and template edits when branches overlap. Finalize T030 schema before any shared upgrade, using a new migration if T007 has already shipped.

## Parallel examples

| Story | Independent batch |
|---|---|
| US1 | T015–T017, then T019–T021 after T018 |
| US2 | T024 and T025 |
| US3 | T031 and T032 |
| US4 | T034 and T035, then T037–T039 after T036 |
| US5 | T040 and T041 |

## Implementation strategy

Validate T003–T006 together before migration and T011–T013 after T010. Start with a seeded desk for the US1 email MVP including proof redemption. Use confirmation as the landing page until US3 supplies full conversation views. Run each independent check before integrating the next increment. Keep the switch off outside controlled trials until all privacy and upgrade checks pass.
