# Pull request drafts: Add from link and folder feeds

**Purpose**: Draft descriptions for the PR split recommended in [plan.md](../plan.md) (task T143). Nothing has
been opened. The contributor reviews, tests, signs off (`git commit -s`) and opens the PRs themselves.
**Feature**: [spec.md](../spec.md) · [tracking-issue-draft.md](./tracking-issue-draft.md)

## Before opening

- **Open the tracking issue first** ([draft](./tracking-issue-draft.md)) and wait for maintainer feedback. The
  feature touches core (HTTP client), the files backend and frontend and adds a public endpoint.
- **Size warning**: the working tree has about 22,000 changed lines including tests and the generated OpenAPI
  files (`apps/files/openapi*.json` and the root `openapi.json` add about 14,000 lines between them). Even with
  the split below, PRs 2 and 3 each have several thousand lines. Consider moving tests for the background jobs and
  listeners into PR 3, and splitting PR 5 per screen (dialog, sidebar tab, admin section).
- Every commit needs the trailer `Assisted-by: ClaudeCode:claude-opus-5-5` and your own `Signed-off-by`.
- `dist/` is not included: build it with Node 24 (`npm ci && npm run build`) on the frontend PR, as usual for
  this repository.
- Regenerate the OpenAPI files (`composer run openapi`, which runs `build/openapi-checker.sh`) in each backend PR
  for the endpoints it contains.

| PR | Contents | Depends on |
|---|---|---|
| 1 | core: per-request local address policy | – |
| 2 | files: links backend, settings, notifications, audit | 1 |
| 3 | files: feeds backend (CRUD, scheduler, runs, budget, lifecycle, activity) | 2 |
| 4 | files: trigger URL | 3 |
| 5 | files: frontend | 2–4 |

---

## PR 1: feat(core): per-request local address policy for outbound requests

```markdown
* Resolves: # <!-- tracking issue -->

## Summary

Adds an opt-in request option `IClient::OPTION_LOCAL_ADDRESS_POLICY` that lets an app allow private-network
addresses for an explicit list of host names while still refusing loopback, link-local and reserved addresses.
The check runs at connection time for every resolved address and pins the connection to them, including on
redirect hops and with `dns_pinning` disabled. Requests that do not set the option behave exactly as before.

This is needed by the upcoming "Add from link" feature in the Files app, where an admin can allow a few internal
hosts without opening all local addresses (`allow_local_remote_servers`).

## TODO

- [ ] Maintainer agreement on the public API addition (`IClient::OPTION_LOCAL_ADDRESS_POLICY`)

## Checklist

- Code is [properly formatted](https://docs.nextcloud.com/server/latest/developer_manual/digging_deeper/continuous_integration.html#linting)
- [Sign-off message](https://github.com/src-d/guide/blob/master/developer-community/fix-DCO.md) is added to all commits
- [x] Tests ([unit](https://docs.nextcloud.com/server/latest/developer_manual/app_development/tutorial.html#unit-tests), [integration](https://docs.nextcloud.com/server/latest/developer_manual/app_development/tutorial.html#integration-tests), api and/or acceptance) are included
- [ ] Screenshots before/after for front-end changes
- [ ] Documentation ([manuals](https://github.com/nextcloud/documentation/) or wiki) has been updated or is not required
- [ ] [Backports requested](https://github.com/nextcloud/backportbot/#usage) where applicable (ex: critical bugfixes)
- [ ] [Labels added](https://github.com/nextcloud/server/labels) where applicable (ex: bug/enhancement, `3. to review`, feature component)
- [ ] [Milestone added](https://github.com/nextcloud/server/milestones) for target branch/version (ex: 32.x for `stable32`)

## AI (if applicable)

- [x] The content of this PR was partly or fully generated using AI

Assisted by ClaudeCode:claude-opus-5-5

<details><summary>Agent notes</summary>

Files: `lib/public/Http/Client/IClient.php`, `lib/private/Http/Client/{Client,ClientService,DnsPinMiddleware}.php`,
`lib/private/Net/{IpAddressClassifier,LocalAddressPolicy}.php` and their tests in `tests/lib/Http/Client` and
`tests/lib/Net`. Design notes: specs/001-add-from-link-feeds/research.md R3.

</details>
```

---

## PR 2: feat(files): add a file from a link

```markdown
* Resolves: # <!-- tracking issue -->

## Summary

Users with upload rights in a folder can add a file by pasting a link. Nextcloud checks the address, suggests a
file name, downloads the file in the background and notifies the user when it is ready or why it failed.

Admins get a section in *Admin settings → Files* to switch the feature off, allow internal hosts, and set a
maximum file size and a daily download budget per user. Downloads are limited while they run (size, budget,
stalled transfers), credentials are stored encrypted and only sent to their own site, and every setting change
is written to the audit log.

## TODO

- [ ] Admin documentation (draft: specs/001-add-from-link-feeds/checklists/admin-docs-draft.md)

## Checklist

- Code is [properly formatted](https://docs.nextcloud.com/server/latest/developer_manual/digging_deeper/continuous_integration.html#linting)
- [Sign-off message](https://github.com/src-d/guide/blob/master/developer-community/fix-DCO.md) is added to all commits
- [x] Tests ([unit](https://docs.nextcloud.com/server/latest/developer_manual/app_development/tutorial.html#unit-tests), [integration](https://docs.nextcloud.com/server/latest/developer_manual/app_development/tutorial.html#integration-tests), api and/or acceptance) are included
- [ ] Screenshots before/after for front-end changes
- [ ] Documentation ([manuals](https://github.com/nextcloud/documentation/) or wiki) has been updated or is not required
- [ ] [Backports requested](https://github.com/nextcloud/backportbot/#usage) where applicable (ex: critical bugfixes)
- [ ] [Labels added](https://github.com/nextcloud/server/labels) where applicable (ex: bug/enhancement, `3. to review`, feature component)
- [ ] [Milestone added](https://github.com/nextcloud/server/milestones) for target branch/version (ex: 32.x for `stable32`)

## AI (if applicable)

- [x] The content of this PR was partly or fully generated using AI

Assisted by ClaudeCode:claude-opus-5-5

<details><summary>Agent notes</summary>

Migration and entities (`Db/Feed*`), `Service/Feed/{AddressValidator,AuthInput,DownloadSink,FeedSettings,
FeedSecrets,FetchResult,LinkService,LinkUrlNormalizer,RemoteFetcher,TransferBudget,UrlRedactor,…}`,
`BackgroundJob/LinkDownload`, `Controller/{LinkApiController,FeedSettingsController}`, notifier subjects,
capability `files.feeds`, `BeforeAppConfigSetListener` validation, Behat link scenarios.
Validation record: specs/001-add-from-link-feeds/checklists/live-validation.md.

</details>
```

---

## PR 3: feat(files): folder feeds

```markdown
* Resolves: # <!-- tracking issue -->

## Summary

A folder member can turn a link into a feed that keeps one file up to date on a schedule (hourly, daily or
weekly) or on demand. New content replaces the file in place, so shares, favourites and comments stay and older
content is kept as versions; unchanged content creates no version. Feeds belong to the folder: every member with
upload rights can see, edit, run, pause and delete them. A feed pauses after repeated failures or when the person
who set it up loses access, and members are notified. Feed changes and runs appear in Activity and in the audit
log.

## TODO

- [ ] ...

## Checklist

- Code is [properly formatted](https://docs.nextcloud.com/server/latest/developer_manual/digging_deeper/continuous_integration.html#linting)
- [Sign-off message](https://github.com/src-d/guide/blob/master/developer-community/fix-DCO.md) is added to all commits
- [x] Tests ([unit](https://docs.nextcloud.com/server/latest/developer_manual/app_development/tutorial.html#unit-tests), [integration](https://docs.nextcloud.com/server/latest/developer_manual/app_development/tutorial.html#integration-tests), api and/or acceptance) are included
- [ ] Screenshots before/after for front-end changes
- [ ] Documentation ([manuals](https://github.com/nextcloud/documentation/) or wiki) has been updated or is not required
- [ ] [Backports requested](https://github.com/nextcloud/backportbot/#usage) where applicable (ex: critical bugfixes)
- [ ] [Labels added](https://github.com/nextcloud/server/labels) where applicable (ex: bug/enhancement, `3. to review`, feature component)
- [ ] [Milestone added](https://github.com/nextcloud/server/milestones) for target branch/version (ex: 32.x for `stable32`)

## AI (if applicable)

- [x] The content of this PR was partly or fully generated using AI

Assisted by ClaudeCode:claude-opus-5-5

<details><summary>Agent notes</summary>

`Controller/FeedApiController`, `Service/Feed/{FeedService,FeedRunner,FeedAccessService,FeedScheduleCalculator,
FeedNotifier,FeedActivityPublisher,FeedAuditLogger,FeedStatistics}`, `BackgroundJob/{FeedScheduler,FeedRun,
FeedHousekeeping,FeedAccessRecheck}`, `Listener/Feed{Node,Share,User}Listener`, `Activity/FeedProvider` and
settings, Behat feed scenarios.

</details>
```

---

## PR 4: feat(files): trigger URL for folder feeds

```markdown
* Resolves: # <!-- tracking issue -->

## Summary

A feed can get a secret trigger URL so that other systems (CI pipelines, scripts) can start a run with a plain
`POST`. The request may name a different source URL and file name for this run. A source on another site
requires an HMAC signature with a secret set on the feed, and saved sign-in details are never sent there.
Unknown or disabled trigger URLs answer 404 with brute-force protection, and each feed is limited to 30 calls per
minute.

## TODO

- [ ] ...

## Checklist

- Code is [properly formatted](https://docs.nextcloud.com/server/latest/developer_manual/digging_deeper/continuous_integration.html#linting)
- [Sign-off message](https://github.com/src-d/guide/blob/master/developer-community/fix-DCO.md) is added to all commits
- [x] Tests ([unit](https://docs.nextcloud.com/server/latest/developer_manual/app_development/tutorial.html#unit-tests), [integration](https://docs.nextcloud.com/server/latest/developer_manual/app_development/tutorial.html#integration-tests), api and/or acceptance) are included
- [ ] Screenshots before/after for front-end changes
- [ ] Documentation ([manuals](https://github.com/nextcloud/documentation/) or wiki) has been updated or is not required
- [ ] [Backports requested](https://github.com/nextcloud/backportbot/#usage) where applicable (ex: critical bugfixes)
- [ ] [Labels added](https://github.com/nextcloud/server/labels) where applicable (ex: bug/enhancement, `3. to review`, feature component)
- [ ] [Milestone added](https://github.com/nextcloud/server/milestones) for target branch/version (ex: 32.x for `stable32`)

## AI (if applicable)

- [x] The content of this PR was partly or fully generated using AI

Assisted by ClaudeCode:claude-opus-5-5

<details><summary>Agent notes</summary>

`Controller/FeedTriggerController`, `Service/Feed/FeedTriggerRateLimiter`, token and signature handling in
`FeedSecrets`, the public `ApiRoute` attribute on the controller, Behat trigger scenarios. Contract:
specs/001-add-from-link-feeds/contracts/trigger-endpoint.md.

</details>
```

---

## PR 5: feat(files): Add from link dialog, Feeds tab and admin settings

```markdown
* Resolves: # <!-- tracking issue -->

## Summary

Adds the user interface for the previous PRs: an *Add from link* entry in the *New* menu with a dialog that checks
the address and suggests a name, a placeholder while the file downloads, a *Feeds* tab in the folder sidebar to
create, edit, run, pause and delete feeds and copy trigger URLs, and the admin section under *Admin settings →
Files*. Entries are hidden when the admin switched the feature off or the user cannot upload to the folder.

## TODO

- [ ] Screenshots

## Checklist

- Code is [properly formatted](https://docs.nextcloud.com/server/latest/developer_manual/digging_deeper/continuous_integration.html#linting)
- [Sign-off message](https://github.com/src-d/guide/blob/master/developer-community/fix-DCO.md) is added to all commits
- [x] Tests ([unit](https://docs.nextcloud.com/server/latest/developer_manual/app_development/tutorial.html#unit-tests), [integration](https://docs.nextcloud.com/server/latest/developer_manual/app_development/tutorial.html#integration-tests), api and/or acceptance) are included
- [ ] Screenshots before/after for front-end changes
- [ ] Documentation ([manuals](https://github.com/nextcloud/documentation/) or wiki) has been updated or is not required
- [ ] [Backports requested](https://github.com/nextcloud/backportbot/#usage) where applicable (ex: critical bugfixes)
- [ ] [Labels added](https://github.com/nextcloud/server/labels) where applicable (ex: bug/enhancement, `3. to review`, feature component)
- [ ] [Milestone added](https://github.com/nextcloud/server/milestones) for target branch/version (ex: 32.x for `stable32`)

## AI (if applicable)

- [x] The content of this PR was partly or fully generated using AI

Assisted by ClaudeCode:claude-opus-5-5

<details><summary>Agent notes</summary>

`apps/files/src/{services/Feeds.ts,store/linkDownloads.ts,newMenu/addFromLink.ts,feeds-sidebar.ts}`,
`components/{AddFromLink,Feeds,Settings/SettingsFeeds.vue}`, `views/SettingsAdmin.vue`, `init.ts`,
`vite.config.ts` entry `feeds-sidebar`, vitest specs. Compiled assets must be rebuilt with Node 24.

</details>
```
