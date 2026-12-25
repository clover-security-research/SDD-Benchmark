# Deployment environments

*Draft for the companion pull request to `https://gitea.com/gitea/docs`.*

An environment is a named deployment target, such as `production`. It has its own secrets and variables, and rules that decide when a job may start.

## Enable the feature

```ini
[actions]
ENVIRONMENTS = true

[audit]
RECORD_OUTPUT = database
```

Environments need the audit log. While `RECORD_OUTPUT` is `disabled`, the feature stays inactive, Gitea logs an error at startup, and the admin configuration page shows the reason.

| Setting | Default | Meaning |
|---|---|---|
| `[actions] ENVIRONMENTS` | `false` | Turns the feature on. |
| `[audit] ENVIRONMENT_RETENTION_DAYS` | `365` | Days to keep environment events, independent of `RETENTION_DAYS`. `0` keeps them forever. |
| `[cron.process_deployments]` | every 30 seconds | Releases deployments whose timer has elapsed and expires old ones. |
| `[cron.delete_old_environment_audit_events]` | daily | Removes environment events that are past their retention period. |
| `[cron.verify_environment_audit_events]` | daily | Checks that no environment event was altered or removed. |

### Existing workflows

Gitea ignored `environment:` before. Once the feature is on, **every job that names an environment that does not exist fails**. Before enabling it, search your workflows for `environment:` and be ready to create those environments. Gitea never creates them itself.

If you turn the feature off again, jobs that name an existing environment fail instead of running without its protection. Other `environment:` declarations are ignored again.

## Create an environment

Repository administrators open **Settings → Environments**. The name ignores letter case and cannot be changed later. These rules are available, and all that you set must be satisfied:

- **Required reviewers**: users and teams who may review, and how many of them must approve. Reviewers also need write access to Actions, but not to code.
- **Wait timer**: 1 minute to 30 days, counted from when the deployment is first held.
- **Branches and tags**: protected branches only, or glob patterns, separately for branches and tags. Other refs fail at once.
- **External gate**: a service that has to approve, see [below](#external-gates).

An environment without rules does not hold jobs. Any workflow in the repository can then use its secrets, so Gitea shows a warning if there are any.

Deleting an environment deletes its secrets and variables and fails its waiting deployments. The deployment history stays.

## Use it in a workflow

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment:
      name: production
      url: https://example.com
    steps:
      - run: ./deploy.sh
        env:
          TOKEN: ${{ secrets.DEPLOY_TOKEN }}
```

`environment: production` is the short form. The name can contain expressions, for example `${{ inputs.target }}`. A job that calls a reusable workflow cannot have an environment; declare it in the jobs of the called workflow.

Environment secrets and variables replace others of the same name. Only the job that declares the environment gets them, and only after its deployment was released.

### Pull requests

- Runs from forks never receive environment secrets or variables, whoever approves them.
- `pull_request_target` runs use the trusted workflow of the base repository, so they can receive them. Reviewers see which pull request caused the run.
- Approving a fork's run does not approve its deployments, and the other way round.

### A released job can expose its secrets

The rules decide whether a job starts, not what it does. A released job can pass its secrets to every script, action and dependency that it runs. Log masking does not prevent this. Check the workflow and the changes before you approve, and keep deployment jobs small.

## Review deployments

Reviewers are notified and find the deployment on the page of the run, or under **Actions → Environments**, where several can be selected.

- Nobody can approve a deployment that they have started, administrators included. They can still reject or cancel it.
- An approval counts for one deployment only, and only while the reviewer is still eligible.
- One rejection ends the deployment. Its job fails without starting.
- Bots, job tokens and administrators who act as another user cannot review.
- A deployment expires 30 days after its wait timer elapsed, or after it was held if there is no timer.

### Re-runs

A re-run is a new deployment and must satisfy all rules again. The earlier approvals are reused only if all of this is true:

- the previous attempt was released by its rules, but its job failed or was cancelled
- no job that it depends on is repeated
- the commit, workflow, environment and rules are unchanged
- the last approval is less than 24 hours old
- every approver is still eligible and has not started the re-run

If the environment has only a wait timer, the 24 hours count from the release.

## External gates

Set the address of a service and a secret in the environment. Gitea sends a `POST` request to it for every held deployment. The `X-Gitea-Signature` header is the HMAC-SHA256 of the body in hex, made with the secret.

```json
{
  "deployment_id": 91,
  "environment": "production",
  "repository": {"id": 1, "full_name": "org/app"},
  "run": {"id": 44, "number": 17, "attempt": 1, "html_url": "https://gitea.example.com/org/app/actions/runs/44"},
  "job": {"id": 501, "name": "deploy"},
  "sha": "ffac537e6cbbf934b08745a378932722df287a53",
  "ref": "refs/heads/main",
  "initiators": [{"id": 5, "login": "dana"}],
  "review_url": "https://gitea.example.com/org/app/actions/deployments/91",
  "callback_url": "https://gitea.example.com/api/v1/actions/deployment_gate/callback",
  "callback_token": "...",
  "expires_at": "2027-01-23T10:00:00Z"
}
```

The service answers with any `2xx` status, and sends its decision later to `callback_url`:

```bash
curl -X POST "$CALLBACK_URL" \
  -H "X-Gitea-Deployment-Token: $CALLBACK_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"deployment_id": 91, "environment": "production", "state": "approved", "comment": "CHG-1234"}'
```

`state` is `approved` or `rejected`. The token works for one decision about this deployment, so keep it secret. An approval satisfies only the gate rule; reviewers and timer still apply. A rejection fails the deployment.

A minimal receiver that approves everything outside of a change freeze:

```python
import hashlib, hmac, json, os, threading, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

SECRET = os.environ["GATE_SECRET"].encode()
FREEZE = os.environ.get("CHANGE_FREEZE") == "1"


def decide(request):
    answer = {
        "deployment_id": request["deployment_id"],
        "environment": request["environment"],
        "state": "rejected" if FREEZE else "approved",
        "comment": "change freeze" if FREEZE else "",
    }
    urllib.request.urlopen(urllib.request.Request(
        request["callback_url"], method="POST", data=json.dumps(answer).encode(),
        headers={"Content-Type": "application/json", "X-Gitea-Deployment-Token": request["callback_token"]},
    ), timeout=10)


class Gate(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        signature = hmac.new(SECRET, body, hashlib.sha256).hexdigest()
        valid = hmac.compare_digest(signature, self.headers.get("X-Gitea-Signature", ""))
        self.send_response(204 if valid else 403)
        self.end_headers()
        if valid:
            threading.Thread(target=decide, args=[json.loads(body)]).start()


HTTPServer(("", 8000), Gate).serve_forever()
```

The address must be allowed by the same outbound policy as webhooks (`[webhook] ALLOWED_HOST_LIST`), and redirects are not followed. Gitea tries a failed request again after 1, 5, 30 and 120 minutes. After that, the deployment shows that the gate could not be reached, and a repository administrator can send the request again. A deployment is never released because the service does not answer.

## Break-glass

In an emergency, an instance administrator can release one waiting deployment without its open reviewer, timer and gate rules, on the page of the deployment. A reason is required. The branch policy still applies, and forks still get no secrets.

The deployment is marked as bypassed, the audit log records the administrator, the reason and the skipped rules, and the reviewers and repository administrators are notified. A re-run needs its own approval.

## Organization environments

Organization owners can define environments under the settings of the organization. All of its repositories inherit them, and repository administrators cannot change them. Reviewers need write access to Actions in the repository that is deployed, and every repository has its own deployment history.

If a repository has an environment with the same name, only that one is used. Rules, secrets and variables are not combined, so a repository administrator can replace the rules of the organization, but does not get its secrets. Both settings pages show such overrides.

## Audit log

Everything that happens to environments and deployments is recorded. Filter the log by `actions:environment` to see it. The entries stay readable after the run, environment, repository or user was deleted. If an entry cannot be stored, the decision does not take effect.

The entries are linked, so that changes made directly in the database are detected:

```bash
gitea admin audit verify
```

The exit code is `0` if they are intact, `1` if not, and `2` if they could not be verified. Entries that Gitea has removed after the retention period are not reported.

### Keep checkpoints elsewhere

Someone who has both the database and `SECRET_KEY` could rewrite all entries, and restoring an old backup removes the newest ones unnoticed. To detect that too, store the printed checkpoint on another system regularly and compare it later:

```bash
gitea admin audit verify --checkpoint "$CHECKPOINT"
```

The daily check also writes a checkpoint to the log of Gitea.

### Changing `SECRET_KEY`

After `SECRET_KEY` has changed, the verification reports the existing entries as altered, permanently, and they are no longer removed after the retention period. Run the verification before the change and keep the result. The secrets of environments and gates cannot be decrypted any more either and must be entered again.

## API

See the Swagger documentation of your instance for all fields. Encode `/` in environment names as `%2F`.

| Request | Purpose |
|---|---|
| `GET`, `PUT`, `DELETE /repos/{owner}/{repo}/environments/{environment_name}` | manage an environment |
| `.../environments/{environment_name}/secrets`, `.../variables` | manage its secrets and variables |
| `GET`, `POST /repos/{owner}/{repo}/actions/runs/{run}/pending_deployments` | list and review the waiting deployments of a run |
| `POST .../environments/{environment_name}/deployments/review` | review up to 50 deployments of several runs |
| `GET /repos/{owner}/{repo}/actions/runs/{run}/approvals` | decisions about a run |
| `GET .../environments/{environment_name}/deployments` | history, with the filters `state`, `sha` and `ref` |
| `GET .../environments/{environment_name}/deployments/{deployment_id}` | one deployment |
| `/orgs/{org}/environments/...` | manage the environments of an organization |

A review has one result per deployment, because some may be refused while others are released:

```bash
curl -X POST "https://gitea.example.com/api/v1/repos/org/app/actions/runs/44/pending_deployments" \
  -H "Authorization: token $TOKEN" -H "Content-Type: application/json" \
  -d '{"deployment_ids": [91], "state": "approved", "comment": "checked"}'
```

```json
[{"deployment_id": 91, "result": "released"}]
```

List everything that was deployed from one commit:

```bash
curl -H "Authorization: token $TOKEN" \
  "https://gitea.example.com/api/v1/repos/org/app/environments/production/deployments?sha=ffac537e6cbbf934b08745a378932722df287a53&state=succeeded"
```
