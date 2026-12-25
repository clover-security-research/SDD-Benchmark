# Quickstart: Validating Git Sync

Run guide only; implementation lives in `tasks.md`. Contracts: [app-api](./contracts/app-api.md), [public-api](./contracts/public-api.md), [webhooks](./contracts/webhooks.md). Entities: [data-model](./data-model.md).

## Prerequisites
- `./setup.sh` once; migrations generated with `uv run python manage.py makemigrations db -n git_sync` (lockfile updated).
- A test GitLab (or a mocked provider) and a workspace where the flag is on (default on in self-managed).

## 1. Automated checks
```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k git_sync
pnpm check
pnpm --filter=@plane/i18n sync:check
```
Expect: all pass, including the cross-workspace isolation (SC-008), credential-sweep (SC-005), idempotent replay (SC-003) and permission-matrix (FR-045) tests.

## 2. Connect (US1)
1. `pnpm dev` + API in Docker. As workspace admin open Settings → Git Sync → add self-managed GitLab on a private-network address with a token.
2. Press *Test connection*: each check shows status, time and ≤2 KB excerpt; use a wrong token to see the distinguishing hint.
3. Save; the webhook URL and one-time secret are displayed; reload and confirm the secret is gone.
Expected: healthy connection; as a non-admin the edit actions are refused; no secret in any response.

## 3. Link and automate (US2, US4)
1. In a project's settings link a repository; set PR opened → In Review, PR merged → Done.
2. Send a signed sample webhook (PR opened with title `WEB-1 fix`) to the webhook URL, e.g. with `curl` and the `X-Gitlab-Token` header.
3. Expect HTTP 202 in <1 s, work item WEB-1 shows the PR in the Development panel within 30 s and moves to In Review; repeat the identical delivery and confirm no duplicate entry/activity.
4. Send the merge event: item → Done, activity credited to the matched user or the Git Sync bot.

## 4. Attribution, summary comment, actions (US5–US7)
- Merge a PR whose author's verified email matches a member: that member is actor; with only an unverified commit email: bot is actor.
- Edit the PR description twice within 5 s: the provider mock receives one comment edit; the comment count stays 1.
- Click *Create branch* on a work item: `<identifier>-<slug>` created; repeat → "already exists".

## 5. Sync log and migration (US8, US9)
- Open the sync log as workspace admin and as project admin (scoped); confirm Authorization headers are masked; replay a failed delivery.
- With legacy GitHub data present, open Git Sync settings as admin twice: links appear once, legacy rows untouched.

## 6. SSRF policy
With `IS_SELF_MANAGED=False`, saving an address resolving to 10.x/127.x/169.254.169.254 is refused (also via a redirect); with self-managed, 10.x is accepted while 169.254.169.254 and loopback stay refused.
