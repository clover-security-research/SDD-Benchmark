# Job and controller interfaces

Attach a transient Webhooks action to every Job, including jobs with zero hooks. Store its optional list in a JobProperty. Use the item's existing Stapler URL, e.g. `job/apps/job/billing/webhooks/` for full name `apps/billing`. The UI, CLI, remote projections and job configuration adapters share the same authorization and configuration service. Protect browser mutations with POST and the ordinary Jenkins crumb rules.

| Interface | Operation and authorization |
|---|---|
| Webhooks job page, GET webhooks/api/json | Item/Read. Return a hooks array with IDs, names, owners, presets and enabled state. Show only readable routing details. Never export a secret. |
| `GET webhooks/<hook-id>/deliveries/api/json?depth=1` | Item/Read. Return newest attempts first (default 500). Each includes a unique attempt key, provider ID, replay origin, authentication status, receipt time, IP, event, decision/reason, visible builds and callback status. Expanded rows include masked ordered headers, original query/body, mappings and effective target parameters. |
| Create, edit, enable, disable, delete, regenerate | Item/Configure on the source. Also require Item/Build for each newly added target. Enforce the 20-hook maximum atomically. Show a generated secret once on create/rotation with cache disabled. Allow token input for GitLab. Rotate in place, preserving the hook ID. |
| Take ownership | Item/Configure. Set owner to the authenticated actor and audit the transfer. Ordinary edits retain the existing owner. |
| Audit | Item/Read. Show actor, time, operation and changed field names for creates, edits, rotations and transfers. Display masked data through escaped Jelly output. |
| Redeliver | Require source Item/Read and Item/Build, current owner's build permission and replaying user's Item/Build on each target started. Accept authenticated attempts only. Reapply current settings to stored input. Atomically allocate original-rN, link to original, and apply normal capacity checks. |
| Convert to webhook | Item/Configure. Create a Generic hook using the legacy token as signing secret, owned by the converter. Preserve the remote trigger and its token. Display the banner in job configuration and link to Webhooks from remote-trigger help. |
| Manage Jenkins → System → Webhooks | Overall/Administer. Configure positive worker count (4), per-hook history count (500), callback timeout in seconds (10) and approved callback destinations. Restrict private destinations to explicit approval. |

Render a hook form with name, enabled state, preset, events, ref glob, parameter/JSONPath rows, additional job full names and callback. Offer GitHub push, pull_request, release and workflow_dispatch, GitLab Push Hook, Merge Request Hook and Tag Push Hook, and Bitbucket Cloud event keys via multi-selection. Generic accepts free-text names. Seed editable BRANCH, GIT_SHA and SENDER paths appropriate to the preset, plus Generic callback_url. Provide a copyable signed Generic curl example using a secret placeholder. Document Generic integration for Bitbucket Data Center. Build causes render the hook name, delivery ID and source IP in the standard cause description consumed by build pages and Pipeline Graph View.

### Initial mapping rows

These editable defaults target ordinary pushes. For GitLab merge requests initialize BRANCH from the target-branch path in the [delivery contract](delivery.md) when that is the chosen event. The configured mapping rows remain visible and editable on later event changes.

| Preset | BRANCH | GIT_SHA | SENDER |
|---|---|---|---|
| GitHub | `$.ref` | `$.after` | `$.sender.login` |
| GitLab | `$.ref` | `$.after` | `$.user_username` |
| Bitbucket Cloud | `$.push.changes[0].new.name` | `$.push.changes[0].new.target.hash` | `$.actor.display_name` |
| Generic | `$.ref` | `$.after` | `$.sender` |

## CLI

Use CLICommand conventions and standard Jenkins authentication. Pass job full names as one argument. Successful commands exit zero. Errors go to stderr and use standard CLI error mappings.

| Invocation | Result |
|---|---|
| `list-webhooks <job>` | List IDs, names, presets, owners and enabled states visible to a reader. |
| `create-webhook <job> --preset <preset> --name <name>` | Create as the caller, print ID, URL and one-time secret to stdout. |
| `delete-webhook <job> <hook-id>` | Remove from this job and invalidate future intake. |
| `redeliver-webhook <job> <delivery-id>` | Print the new attempt's delivery ID. Resolve the authenticated original within the job. Report ambiguity if multiple hooks match, with readable hook identifiers so the user can choose the exact row in the UI. |

History rows identify attempts independently of the provider ID. Scope redelivery from an expanded row to its hook and attempt. Project redactions before Stapler export at every depth, including duplicate references, callback excerpts and invisible targets. Preserve raw ordering and spelling where masking is unnecessary. Mask auth headers, cookies, sensitive parameter values, credentials in URLs and known secret material across all projections.

## Configuration round trip

Give the JobProperty a stable descriptor symbol, data-bound routing settings and encrypted Jenkins Secret fields. Job config.xml, update-job, configuration POST and Job DSL configuration (also via Configuration-as-Code jobs) use the same validation and identity reconciliation. Export of an existing hook to an authorized configurer carries its UUID and controller-encrypted secret. Redact secret values on Extended Read export. A redacted or unchanged secret preserves the existing value on a same-job update. Keep history, audit, pending work and one-time display data outside exported job XML.

Reconcile by UUID within the same job. Preserve creator, owner, creation time and audit from controller state, validate routing changes under the importing actor and audit them. Reject a duplicate UUID, forged transfer or invalid target addition atomically. A new hook belongs to the authenticated creator. For cloning into another job issue fresh IDs and credentials to keep the original endpoint bound to its source. Verify both plugin-assisted round trips in an installation with the optional plugins present, keeping the core descriptor loadable independently. The controller switch `-Djenkins.webhooks.enabled=false` hides management surfaces and stops intake while retaining stored configuration.

Provisioning runs that execute as SYSTEM may update an existing hook while preserving its recorded human owner. For a newly provisioned hook, require an administrator-supplied, resolvable service-user ID as the delegated owner and record the provisioning actor separately. Reject an ownerless SYSTEM import before saving it. User-initiated imports derive the owner of a new hook from the caller. Verify owner and target authorization again when work is dispatched.

## Operator metrics

Expose a Stapler JSON projection at `manage/webhooks/metrics/api/json` for Overall/Administer. Report counts by outcome over the last completed minute, acknowledgement latency percentiles in milliseconds, current durable pending count, and receipt-to-run-start percentiles in milliseconds. Report completed logical callbacks and successful logical callbacks over the same window so monitoring can compute the success rate without counting transport retries as new callbacks. Include the window end time and sample count beside each distribution. Measure push-to-build-start separately with partner-provided push timestamps.
