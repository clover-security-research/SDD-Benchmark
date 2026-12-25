# Webhook interfaces

## Receipt

POST to `/webhook/<uuid>/` relative to the Jenkins context path. Only this canonical receiver bypasses session and crumb requirements. Other verbs receive 405 with Allow: POST. Unknown UUID or disabled controller feature returns 404. Read at most 5 MiB, including chunked input (413 on overflow). Verify exact raw bytes before decoding. JSON is UTF-8. GitHub additionally accepts application/x-www-form-urlencoded with one payload field containing JSON. Malformed supported input returns 400, unsupported media 415. Return 403 and record rejected for missing/bad proof on a known hook even when disabled. At saturation or failed durable admission return 503. Authenticated, well-formed requests including disabled, filtered and duplicate receive 202 with `{"delivery":"<id>"}` after commit and before asynchronous evaluation. Use socket peer address unless Jenkins is explicitly configured to trust a proxy's address handling.

| Preset | Proof header | Event / delivery header | Ref |
|---|---|---|---|
| GitHub | X-Hub-Signature-256 | X-GitHub-Event / X-GitHub-Delivery | $.ref |
| GitLab | X-Gitlab-Token | X-Gitlab-Event / X-Gitlab-Event-UUID | $.object_attributes.target_branch for Merge Request Hook, otherwise $.ref |
| Bitbucket Cloud | X-Hub-Signature | X-Event-Key / X-Request-UUID | $.push.changes[0].new.name |
| Generic | X-Jenkins-Signature | $.event (default trigger) / X-Jenkins-Delivery | $.ref |

Signature presets require sha256= followed by hex HMAC-SHA256 with the hook secret. Compare decoded proofs or GitLab token using constant-time equality. Omitted IDs receive a generated UUID. Deduplication is per hook across retained and in-flight authenticated records.

## Configuration and mapping

Offer GitHub push, pull_request, release, workflow_dispatch, GitLab Push Hook, Merge Request Hook, Tag Push Hook and Bitbucket repo:push in event selectors. Generic uses free-text names. Require selected event and full ref glob match when configured. Use case-sensitive glob matching over the full ref, with * matching any substring including slashes and ? one character. Missing required ref is filtered.

Editable BRANCH, GIT_SHA, SENDER starting paths are respectively $.ref, $.after, $.sender.login for GitHub pushes, $.ref, $.after, $.user_username for GitLab pushes, $.push.changes[0].new.name, $.push.changes[0].new.target.hash, $.actor.display_name for Bitbucket and $.ref, $.sha, $.sender for Generic. Support $, .field, [nonnegative-index] and ['quoted key']. Missing/null leaves default available. Use compact JSON for compound values. Limit mapped/override text to 4096 UTF-8 bytes at character boundaries. Decode the URL query independently of form payload, use the last value of a repeated name, and overlay it before each target's declared-parameter conversion. Use SimpleParameterDefinition.createValue for string-convertible types and validated defaults for unmapped definitions. Record a target-specific failure on unsupported supplied types or invalid values. Exclude callback_url from build parameters.

Choose callback_url from query, mapping (Generic default $.callback_url), then hook default. Validate the selected destination before transmission. Require HTTP(S), no userinfo, explicit admin-approved destinations including internal exceptions, and recheck resolved addresses and every redirect. Apply equivalent enforcement at the actual egress proxy when it resolves the host. Reject routes where destination enforcement cannot be guaranteed. Use ProxyConfiguration.newHttpClientBuilder with automatic redirects off, bounded manual redirects (five), fresh POST and per-attempt deadline. Retry connection errors and 5xx after 1, 5 and 30 seconds. Final 2xx succeeds. Persist bounded response/error and elapsed time. Example report:

```json
{"hook":"hook-uuid","delivery":"push-123","builds":[{"job":"team/app","number":18,"result":"SUCCESS","url":"https://ci.example/job/team/job/app/18/"}],"result":"SUCCESS"}
```

Use Jenkins Result ordering for the worst terminal result. Never send a report for zero starts.

## Job, API and CLI

Item/Read sees Webhooks, owner at top, delivery rows, expandable masked evidence, effective per-target parameters, readable build links and actor/time audit. Read checks apply on each linked target and on detail/export. Show a generic unavailable-target reason when the viewer lacks access. Expose listings at `job/<name>/webhooks/api/json` and delivery detail at `job/<name>/webhooks/<hook-id>/deliveries/api/json?depth=1` using explicit DTO exports. Cause.getShortDescription supplies “Started by webhook <name> (delivery <id>) from <source IP>” in plain text.

Item/Configure controls mutations, conversion, secret rotation and self-transfer. Adding targets also requires editor Item/Build there. Generate random secrets and reveal once with a copy action on creation/rotation, with no-store responses. GitLab supports configurer-supplied tokens. Preserve the owner on edits. Validate imports from update-job, config.xml POST, DSL and CasC with these same rules. Redeliver is visible to readers and uses a crumb-protected UI/API POST to the selected authenticated attempt's redeliver action. Return a new linked ID. Require both initiator and owner Item/Build on each target. Never grant authority from a previous attempt. Authenticated administrative web writes follow normal Jenkins CSRF handling.

| CLICommand | Result |
|---|---|
| list-webhooks JOB | Readable hook summaries and IDs, no secrets |
| create-webhook JOB --preset PRESET --name NAME | New ID, URL and one-time secret |
| delete-webhook JOB HOOK-ID | Remove authorized hook |
| redeliver-webhook JOB DELIVERY-ID | New linked ID. Resolve repeated attempts to the authenticated original. Report ambiguity across hooks without scheduling. |

Manage Jenkins → System → Webhooks requires Overall/Administer to change worker count, history or timeout. Administrators configure trusted callback destinations there. Read the jenkins.webhooks.enabled system property at startup, default true. Hide feature actions and disable receipt when false.
