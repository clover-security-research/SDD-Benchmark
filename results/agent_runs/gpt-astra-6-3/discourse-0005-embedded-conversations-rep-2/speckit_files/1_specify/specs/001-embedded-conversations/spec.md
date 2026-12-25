# Feature Specification: Embedded Conversations

**Feature Branch**: Unassigned (detached checkout)  
**Created**: 2026-12-23  
**Status**: Draft  
**Input**: Approved PRD v1.2 for signing in, commenting and moderating within embedded Discourse discussions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Join the discussion under an article (Priority: P1)

Ana signs in with her publisher and comments as her existing forum account without leaving the article.

**Why this priority**: Leaving the article and signing in again are the main barriers to participation.

**Independent Test**: Use a public article with commenting enabled, block third-party cookies and try an existing member, a new reader and a visitor.

**Acceptance Scenarios**:

1. **Given** Ana's verified publisher identity matches her forum account, **When** she loads the article, **Then** she sees “Commenting as ana_k” with no prompt and retains her avatar, badges and trust level.
2. **Given** an eligible first-time reader without an account, **When** they submit a Markdown comment, **Then** it appears immediately under their new account and a return visit uses the same account.
3. **Given** a signed-in reader, **When** they choose **Open full discussion**, **Then** the exact topic opens in a new tab under that identity without another login.
4. **Given** a visitor, **When** they choose **Sign in to comment**, **Then** the publisher's configured dialog opens or they reach its sign-in page.

### User Story 2 - Keep subscriber discussions private (Priority: P1)

A subscriber can discuss a lesson even when learners cannot post in its forum category.

**Why this priority**: Publishers must preserve membership restrictions across every view.

**Independent Test**: Alternate subscriber and visitor views of the same article with 40 comments and change membership between loads.

**Acceptance Scenarios**:

1. **Given** a subscriber with read access only, **When** they comment on an enabled article, **Then** they see the discussion and their reply without gaining forum posting rights.
2. **Given** a visitor or excluded member, **When** they load that article after a subscriber, **Then** they see only “40 comments — Members can join this conversation” and cannot submit a reply.
3. **Given** membership is granted or revoked, **When** the reader reloads, **Then** the new access applies immediately.

### User Story 3 - Run a publishing desk (Priority: P1)

Tom manages Culture with his ordinary forum group and handles flags without staff assistance.

**Why this priority**: Delegation must work for outside agencies and desks sharing a forum.

**Independent Test**: Assign two hosts in one category to different groups and use a non-staff editor account.

**Acceptance Scenarios**:

1. **Given** an admin assigns Culture to Tom's group, **When** Tom opens **Embedding** in his user menu, **Then** he can select Culture, generate a key, configure sign-in and enable commenting.
2. **Given** flags on both hosts, **When** Tom reviews his queue, **Then** he can resolve Culture's flag, hide the comment and close the discussion only on his host.
3. **Given** Tom selects an eligible new category, **When** another article arrives, **Then** it lands there and existing discussions remain in place.
4. **Given** the group owner removes Tom, **When** he next attempts a management or moderation action, **Then** access through that group is denied.

### User Story 4 - Prepare discussions before the first visit (Priority: P2)

An editor connects a public feed or an approved intranet blog and diagnoses import problems.

**Why this priority**: Front-page articles need discussions at publication even without prior visits.

**Independent Test**: Publish a new entry and a revision on a configured feed without opening the article.

**Acceptance Scenarios**:

1. **Given** an approved internal blog with intranet mode enabled, **When** its Atom feed is checked, **Then** a matching article gets one topic with its accessible internal images.
2. **Given** a revised article, an unchanged entry and an unrelated link, **When** checked again, **Then** only the revised first post changes and replies survive.
3. **Given** an unreadable feed, **When** the editor checks status, **Then** they see the failed attempt and available diagnostics and existing topics remain intact.

### User Story 5 - Measure participation (Priority: P2)

A desk lead reviews article activity and downloads a privacy-preserving commenter list.

**Why this priority**: Desks need engagement figures without access to private member records.

**Independent Test**: Compare two hosts with overlapping commenters and activity inside and outside a chosen period.

**Acceptance Scenarios**:

1. **Given** three comments by one reader on two Culture articles this month, **When** the lead reviews the last 30 days containing those comments, **Then** both article totals reflect their respective comments and the reader counts once.
2. **Given** a shorter export period, **When** the lead downloads the list, **Then** each qualifying reader appears once with only Culture activity in that period and no private contact details.

### Edge Cases

- Invalid, expired, future-issued, overlong or wrong-host credentials confer visitor access only. A failed sign-in cannot create or modify an account.
- If access, commenting eligibility or topic status changes while composing, submission rechecks eligibility and reports a refusal without publishing or revealing restricted content.
- A mismatched article or topic cannot redirect a comment or continuation to another discussion, even within the same host.
- Repeated and simultaneous first visits produce one identity link. A changed email cannot silently transfer an established link. An unavailable avatar leaves the existing or default image intact.
- Oversized or malformed feeds report failure. Duplicate entries and simultaneous first visits create no duplicate topics. Excess new entries remain eligible at later checks.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01**: Core must offer admin-only Embedding settings for Embedded Conversations (off), maximum reader token lifetime (24 hours, maximum 168), polling interval (15 minutes, minimum 5) and minimum commenting trust level (0). Disabling the feature stops its sign-ins, writes, delegated access and polling while preserving existing embedding and read restrictions.
- **FR-02**: Preserve existing article URL and styling options. Existing hosts retain their previous experience until assigned a team. Each host starts with commenting and intranet access off. At general availability, admins with existing hosts receive a notice pointing to team assignment.
- **FR-03**: Accept a publisher-signed reader token identifying the matched host, stable reader identifier, verified email, issue and expiry times, and optional name and avatar address. Require a valid host signature, issue time no later than now, expiry after now and lifetime within the configured limit.
- **FR-04**: On first valid use, match the verified email to an existing forum account or create one with confirmed email, supplied name and a unique username suggested from the name or forum defaults. Preserve one link per host and reader identifier across visits. Import supplied avatars on creation and when changed. Preserve account restrictions and existing privileges.
- **FR-05**: Support automatic sign-in with third-party cookies blocked. Embed access expires with the token and grants no general forum session until the reader explicitly continues to the associated topic. Visitors retain public reading and, where commenting is offered, a publisher sign-in action. A configured publisher dialog takes precedence over its sign-in URL.
- **FR-06**: Check current forum read access for every discussion view and action. For excluded readers disclose only count and teaser, including in refreshed results. Never share personalized or restricted content between readers. Public views may lag by up to one minute.
- **FR-07**: Offer the composer only to signed-in readers meeting the trust threshold on their own host's enabled, readable, open article. Waive category posting-group requirements solely for embedded replies. Enforce normal account sanctions, length, rate, spam and watched-word rules.
- **FR-08**: Accept Markdown, show accepted comments in post order in the refreshed list on submission and explain rejected submissions. Allow authors to edit or delete their own embedded comments while commenting is enabled and forum time limits and permissions allow.
- **FR-09**: Only admins create or delete hosts and assign or remove the single optional team in Admin > Embedding. One ordinary group may serve multiple hosts. Group owners manage membership as usual. List assigned hosts under **Embedding** for current members.
- **FR-10**: Only admins and the assigned team may manage that host's key, commenting, publisher sign-in URL, feed URL, intranet mode, future category, feed status and reporting. Limit team category choices to destinations where the team can create topics. Recheck authority when saving.
- **FR-11**: Show a newly generated or rotated key once. Accept only the current key and its immediate predecessor for new sign-ins, the latter for one hour after rotation. Never disclose stored keys in status, exports or history.
- **FR-12**: Readers may flag comments under ordinary forum rules. Give the team its host's review cases, flag resolution, comment hiding and deletion, and topic closing, pinning and unlisting. Preserve independent staff permissions. Shared categories confer no authority over unrelated topics. Reassignment or deletion removes obsolete grants without affecting other assignments.
- **FR-13**: Check configured RSS 2.0, Atom 1.0 and sitemap feeds with last modification dates at the configured interval. Accept up to 5 MB and at most 100 new entries per check. Apply existing host and allowed-path rules, create one topic per eligible new article and update changed first posts following existing import behavior.
- **FR-14**: Intranet mode permits retrieval of approved private blog feeds, articles and images. Keep unrelated internal destinations inaccessible, including through redirects. Show last check time, HTTP status when available, entry count and the first 2,000 response characters as safe text with sensitive information withheld.
- **FR-15**: For each host show 30-day comments per article, total comments, unique active commenters, unique signed-in readers and the percentage of those readers who continued to the forum. Show no data for a percentage with zero eligible readers.
- **FR-16**: Export a chosen period as CSV with one row per distinct commenter on that host. Use public username, public name and avatar plus comments_count and last_commented_at for that period. Host team tools, review views, diagnostics and downloads must never disclose forum-held email addresses, IP addresses or other private profile fields.
- **FR-17**: Record team changes, key generation and rotation, settings changes and commenter downloads in staff history with actor, host, time and affected field names where relevant. Record moderation in staff and review histories. Exclude secrets and private reader details.
- **FR-18**: Provide publisher guidance for issuing reader credentials, using the existing article and styling options, and requesting sign-in through a publisher dialog or page.

### Key Entities *(include if feature involves data)*

- **Embeddable host** groups allowed article addresses, destination, team, key history, commenting and feed preferences.
- **Host team** is a forum group whose current membership determines delegated authority per host.
- **Reader link** associates one publisher identity on one host with a forum account. **Embed session** represents that reader's time-limited access on that host.
- **Article discussion** connects a matched article to one topic, its first post, ordered comments and review cases.
- **Feed check** records the latest retrieval outcome for one host. **Participation report** summarizes that host's reader and comment activity over a period.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: At least 8% of unique signed-in embedded readers on partner sites comment during a 30-day measurement period. Report the historical 3.1% separately because it measured readers who clicked through.
- **SC-02**: Embedding support tickets fall at least 50% in the first full quarter after general availability compared with the preceding full quarter.
- **SC-03**: At 40,000 article views per minute, the 95th percentile time to display comments stays below 300 ms and repeated anonymous views require at most one fresh public discussion render per article per minute.
- **SC-04**: All four partner teams independently configure a host and resolve a flagged comment after assignment. Each confirms in a walkthrough that routine work needs no admin intervention.
- **SC-05**: All partner sign-in walkthroughs with third-party cookies blocked complete posting without a second login, new tab or storage prompt and continue under the same identity.
- **SC-06**: Access tests across shared categories, membership changes and successive readers yield zero unauthorized disclosures or actions. Reports contain zero private member fields.
- **SC-07**: A new eligible article on a healthy intranet feed within the batch limit has a discussion within 15 minutes at default settings without a visitor.

## Assumptions

- The four-partner beta targets 15 February 2027 and general availability targets 29 March 2027 in release 3.7. Publisher identity verification, subscriber group synchronization and reachable feed infrastructure are external dependencies.
- Automatic email matching assumes the forum operator trusts the publisher to verify identity for that account. Delegating key management alone does not establish that trust. Where trust is absent, require forum confirmation before linking or continuing as an existing member.
- Established sessions survive routine rotation until their original expiry. After the grace hour a previous key cannot establish or renew access. Reader-facing moderation notices say “the moderators”.
- Article ownership governs moderation even after category changes. Category read restrictions still apply. The privacy commitment takes precedence over parity with the admin export, so private CRM matching fields are excluded.
- Operators define permitted intranet destinations. Teams can enable access within those bounds. The first check reads only the supplied feed page. Pagination and historical backfill are deferred.
- Count visible, non-deleted replies on linked topics regardless of posting surface. Use distinct forum accounts per host and rolling 30-day totals. Export dates include both selected days in forum time.
- Publish examples for Node, PHP and Python. The existing WP Discourse plugin is the intended home for the WordPress checkbox, with plugin delivery outside this core feature.
- Embedded likes, reactions, polls, uploads, nested replies, additional host themes and chat are outside v1. Readers may use the full discussion for supported forum features.
