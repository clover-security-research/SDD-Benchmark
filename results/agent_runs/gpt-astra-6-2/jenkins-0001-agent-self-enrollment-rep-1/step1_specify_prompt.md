$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/jenkins.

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
# PRD — Agent Pools & Self-Enrollment

**One line:** Let teams own a pool of build agents and let machines join that pool on their own with an enrollment token, so a new VM, container or laptop-in-a-closet is building jobs a minute after it boots, without a Jenkins administrator creating a node by hand.

| | |
|---|---|
| **Status** | Approved for build — v1.2 |
| **Product manager** | Dana Whitfield |
| **Engineering lead** | Marco Ruiz (Controller & Agents team) |
| **Design** | Ines Kowalczyk |
| **Docs / DevRel** | Tom Achterberg |
| **Design-partner review** | 18 Nov 2026 (call notes in shared drive) |
| **Code freeze for first weekly** | 2 Feb 2027 (target weekly 2.5xx, 9 Feb 2027) |
| **LTS baseline target** | May 2027 LTS line |

---

## 1. Background & problem

Every agent in Jenkins today is either created by hand (Manage Jenkins → Nodes → New node, copy the secret, paste it into a service definition on the machine) or provisioned by a cloud plugin that Jenkins itself drives. Neither fits how our larger users now run their build fleets: VMs come from autoscaling groups and Terraform, Kubernetes DaemonSets, or golden images that a platform team bakes weekly. The machine knows it exists before Jenkins does.

What users do today:

- **The Swarm plugin.** ~38% of the controllers in the 2026 usage survey that run more than 20 agents use Swarm so machines can register themselves. Swarm needs a full user account with Agent/Create, and its credentials end up in images. Three design partners told us they want "Swarm, but in core, with tokens instead of a user".
- **Scripts against the remote API.** Teams write `createNode` Groovy or CLI scripts that run as an administrator account at boot. Brightline Insurance has 14 such scripts across business units, each with its own admin API token.
- **Tickets to the Jenkins admin.** Arcadia Games' central Jenkins team receives ~60 "please add my agent" tickets a month; median time-to-agent is 2.5 days.

Support data: 212 tickets in the last 12 months tagged `agents/provisioning`, the third-largest category after plugin compatibility and pipeline syntax.

Label routing is already how teams express "this job needs this kind of machine". Jobs use **Restrict where this project can be run** (or `agent { label '…' }` in Pipeline) with expressions such as `linux && docker`, `gpu`, `windows && msvc2022`. Some labels are scarce hardware: at Northwind Logistics, the `release-signing` label lives on two hardened Mac minis (`mac-sign-01`, `mac-sign-02`) that hold the notarization keychain, and every release job is restricted to it.

> "Our platform team bakes the toolchain into the image. The image knows it has Docker and CUDA 12 — I don't want to also go and edit a label in Jenkins every time we bump it." — Priya N., Build Infrastructure Lead, Helix Biotech

> "I want my team leads to own their own agents. I don't want to give them Administer to do it." — Sam O., Jenkins service owner, Arcadia Games

## 2. Goals & non-goals

### Goals

- **G1 — Minutes, not days.** A machine with an enrollment token is online and taking builds within 60 seconds of boot, with no administrator action.
- **G2 — Team ownership without Administer.** An administrator creates a pool and names its maintainers; from then on the team runs its pool (tokens, labels, hook, retention) on its own.
- **G3 — Pool agents are first-class agents.** Enrolled agents are ordinary Jenkins agents: they show up under Nodes, run Freestyle and Pipeline builds, and are matched by the same label expressions jobs already use.
- **G4 — Enrollment tokens are short-lived credentials.** Every token expires (default 24 hours, at most 7 days), can be revoked at any time, and every enrollment is traceable to the token used and the person who created it.
- **G5 — Scale-outs just work.** A 300-VM scale-out enrolls without queueing behind a slow machine or a slow hook.

### Non-goals

- Replacing cloud plugins (EC2, Kubernetes, Azure VM agents). Pools are for machines Jenkins does not launch itself.
- Changing the remoting protocol or agent→controller access rules. Enrolled agents connect over the existing inbound WebSocket transport, exactly like a manually created inbound agent.
- Folder-scoped pools. Pools are instance-level objects in v1 (folder scoping is in §13, Future).
- Autoscaling decisions. Jenkins does not ask for more machines; it accepts the ones that show up.

## 3. Personas & access

| Persona | Who they are | What they do with pools |
|---|---|---|
| **Jenkins administrator** | Holds Overall/Administer. Usually the central CI team. | Creates and deletes pools, sets each pool's agent ceiling, names the pool maintainers. |
| **Pool maintainer** | A team's build or platform lead, named on the pool. Usually Overall/Read plus job permissions on their team's jobs; not an administrator. | Day-to-day owner of one or more pools: creates and revokes enrollment tokens, edits the pool's labels, executors per agent, retention and admission hook, removes agents. |
| **Developer** | Anyone with Overall/Read. | Looks at pools to see which labels a pool offers, how many agents are online and how busy they are, so they know what to put in their job's label expression. |
| **Machine** | A VM, container or bare-metal host running `agent.jar` (or a shell script) with an enrollment token. | Calls the enrollment endpoint once at boot, then connects as a normal inbound agent. |

## 4. User stories

1. *As a Jenkins administrator,* I create a pool `helix-gpu`, set its ceiling to 40 agents, and make the Helix build-infra group its maintainers.
2. *As a pool maintainer,* I open the pool's **Bootstrap** tab, copy the cloud-init snippet into our launch template, and every VM the group starts appears in Jenkins on its own.
3. *As a pool maintainer,* I create a single-use token for a one-off Windows box, paste it into the installer, and the box joins.
4. *As a pool maintainer,* our image now ships CUDA 12.4; the agents report it and jobs restricted to `cuda12` start landing on them without me changing anything in Jenkins.
5. *As a pool maintainer,* I point the pool at our asset-inventory service so only hosts our CMDB knows about can join, and the inventory can add the hosts' rack/location labels.
6. *As a developer,* I open **Agent Pools**, see that `arcadia-linux` offers `linux docker node20` and has 12/30 agents online, and write my label expression accordingly.
7. *As an SRE,* when a VM is rebuilt from a fresh disk with the same hostname, it rejoins as the same agent, with its history, instead of leaving a dead `build-17` and creating `build-17-2`.

## 5. Functional requirements

### 5.1 Pools

- **FR-1** A new **Manage Jenkins → Agent Pools** page lists pools. Administrators can create, edit and delete pools. Pool fields: name (URL-safe), description, **labels** (space-separated, like a node's labels), executors per agent (default 1), remote root directory (default `/home/jenkins/agent`, `C:\jenkins\agent` on Windows), **agent ceiling** (maximum agents in the pool, set by administrators only), retention (minutes an offline agent is kept before removal, default 10), admission hook URL (optional), maintainers (users and groups).
- **FR-2** Pool agents use the node usage mode *Only build jobs with label expressions matching this node*, so pool agents never pick up jobs without a label expression.
- **FR-3** A pool's page (`/manage/agent-pools/<pool>/`, also linked from the Nodes page and from the dashboard side panel as **Agent Pools**) has tabs **Overview**, **Agents**, **Tokens**, **Bootstrap**, **Activity** and **Settings**. Overview shows labels, online/ceiling counts and executor utilization for the last 24 h.
- **FR-4** Deleting a pool disconnects and removes all of its agents and revokes all of its tokens.

### 5.2 Enrollment tokens

- **FR-5** Pool maintainers create tokens from the **Tokens** tab. Each token has a note, an expiry (default 24 h, choices 1 h / 24 h / 7 days) and a *maximum number of enrollments* (1 for a single machine; any number up to the pool ceiling for an autoscaling group).
- **FR-6** A token value is shown once in full when it is created. The Tokens tab afterwards shows the note, the first 6 characters, creator, created/expiry time, uses and the *Revoke* button.
- **FR-7** Each pool has one **default token**, used by the Bootstrap tab (FR-9). It is created with the pool (7-day expiry, unlimited uses up to the ceiling) and is rotated automatically one day before it expires; the previous default token remains valid until its own expiry so launch templates can be updated without downtime.
- **FR-8** Revoking a token stops new enrollments with it immediately. Agents already enrolled with it stay connected; a maintainer can remove them from the Agents tab with *Remove agents enrolled with this token*.

### 5.3 Bootstrap

- **FR-9** The **Bootstrap** tab shows ready-to-paste snippets for cloud-init, a Kubernetes DaemonSet manifest, a systemd unit and a Windows service (PowerShell). Each snippet is pre-filled with the controller URL, the pool name and the pool's current default token, so it can be copied straight into a launch template without a separate step to create a token. A *Copy* button is next to each snippet.
- **FR-10** The snippets call the enrollment endpoint (FR-11) and start `agent.jar` with the values it returns.

### 5.4 Enrollment

- **FR-11** `POST /agent-pools/<pool>/enroll` with header `Authorization: Bearer <token>` and a JSON body:

  ```json
  {
    "name": "optional, requested agent name",
    "hostname": "ip-10-4-17-22",
    "os": "linux", "arch": "amd64", "java": "21.0.5",
    "labels": ["docker", "cuda12", "node20"],
    "executors": 2,
    "facts": { "cloud": "aws", "instanceType": "g5.xlarge", "image": "helix-gpu-2026.48" }
  }
  ```

  The endpoint is plain HTTPS + JSON so a short shell script can enroll a machine; it does not need a Jenkins user, a session or a crumb.
- **FR-12** Enrollment runs these steps:
  1. Find the token; it must belong to `<pool>`, not be revoked and not be expired, and its use count must be below its maximum.
  2. The pool must have fewer agents than its ceiling.
  3. If the pool has an admission hook, call it (§7.2). If the hook answers `allow: false`, enrollment is refused with the hook's `reason`.
  4. Resolve the agent name (FR-13).
  5. Create the agent (or update it, FR-14) and save it.
  6. Increment the token's use count and write the Activity entry (§9).
  7. Return `{ "name", "secret", "url", "webSocket": true, "workDir" }`.
- **FR-13** Agent name: the request's `name` if present, otherwise `hostname`, otherwise `<pool>-<8 random hex>`. Names are normalised to Jenkins node-name rules (invalid characters replaced with `-`).
- **FR-14** **Returning machines.** If a node with the resolved name already exists, enrollment is treated as that machine coming back: Jenkins keeps the existing node (build history, workspace paths, statistics), refreshes its labels, executors and pool membership from this enrollment, and returns its connection details. No duplicate node is created.
- **FR-15** **Moving between pools.** A machine enrolled with a token from a different pool than the one it was in moves to the new pool on its next enrollment (Helix promotes hosts from `helix-gpu-staging` to `helix-gpu` by changing the token in the image). The move appears in both pools' Activity.
- **FR-16** **Labels.** An enrolled agent's labels are the pool's labels, plus the labels the machine reports in `labels`, plus any labels returned by the admission hook. `os` and `arch` are also added as labels (`linux`, `amd64`). Labels are refreshed on every enrollment, so a new image version updates its agents' labels automatically.
- **FR-17** Executors: the request's `executors` if present, else the pool's executors per agent.
- **FR-18** Errors return JSON `{ "error": "<code>", "message": "…" }` with 401 (unknown/expired/revoked token), 403 (hook refused), 409 (pool full or token used up) and 503 (hook unreachable when the pool requires it, see §7.2).

### 5.5 Agents tab, retention and removal

- **FR-19** The **Agents** tab lists the pool's agents: name, status, labels, executors, enrolled at, token note, image fact, and last build. Maintainers can disconnect or remove any agent of their pool.
- **FR-20** Pool agents use a retention strategy that removes an agent after it has been offline for the pool's retention time (default 10 minutes), unless a maintainer has marked it *Keep*.

### 5.6 CLI and API

- **FR-21** CLI commands (permissions as in §8):
  - `list-agent-pools`
  - `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]` — prints the token. `--ttl 0` creates a token that does not expire, for autoscaling groups whose launch template is rebuilt rarely.
  - `revoke-enrollment-token <pool> <token-prefix>`
  - `remove-pool-agent <pool> <agent>`
- **FR-22** Everything on the pool pages is available from `/manage/agent-pools/<pool>/api/json` (and `/api/xml`) so Terraform and dashboards can read pools; `?depth=1` includes the Agents, Tokens, Bootstrap and Activity data.

## 6. Non-functional requirements

- **NFR-1 Throughput.** 300 concurrent enrollment requests against one pool complete within 60 s on a reference controller (8 vCPU). Enrollment requests are handled concurrently; one slow request (for example a slow admission hook) must not hold up the others, so there is no pool-wide lock around the enrollment steps.
- **NFR-2** p95 enrollment latency without a hook under 500 ms.
- **NFR-3** Pool configuration changes take effect without a restart.
- **NFR-4** Works behind the usual ingress setups (reverse proxy, TLS termination); the endpoint uses the controller's root URL as configured.

## 7. System design

### 7.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `AgentPoolManager` | New, `ManagementLink` + `RootAction` | Owns pools; serves `/manage/agent-pools/*` UI and `/agent-pools/<pool>/enroll`. |
| `AgentPool` | New, `AbstractModelObject`, `Saveable` | Persisted with XStream in `$JENKINS_HOME/agent-pools/<pool>/config.xml`. |
| `EnrollmentTokenStore` | New | Per pool, `$JENKINS_HOME/agent-pools/<pool>/tokens.xml`. |
| `PoolEnrollmentAction` | New | The enrollment endpoint. Registered as an `UnprotectedRootAction` path with a crumb exclusion (machines have no session). |
| `PoolMembership` | New `NodeProperty` | Marks a node as a pool agent: pool name, token id, enrolled-at, last reported facts. |
| Agent nodes | Reused `DumbSlave` + `JNLPLauncher(webSocket=true)` | Enrolled agents are ordinary permanent agents in `Jenkins.getNodes()` with a `PoolMembership` property, so every existing page, API and label expression works with them unchanged. |
| Connection | Reused inbound WebSocket (`/wsagents/`) | The agent connects with the node's usual connection secret (`SlaveComputer.getJnlpMac()`), exactly like a manually created inbound agent. |
| `PoolRetentionStrategy` | New `RetentionStrategy` | FR-20. |
| `AdmissionHookClient` | New | Outbound HTTP via `ProxyConfiguration.open(URL)` so the instance's proxy settings apply. |

### 7.2 Admission hook

Pools can call an HTTP endpoint the team runs (CMDB, asset inventory, an approval bot) before a machine joins.

- Configured per pool by its maintainers as a URL (`http://` or `https://`) and an optional shared secret sent as `X-Jenkins-Pool-Secret`.
- Jenkins sends `POST <url>` with the enrollment request body (FR-11), plus `pool` and `tokenNote`.
- Expected answer: `200` with `{ "allow": true|false, "reason": "…", "labels": ["rack-b4"] }`.
- Timeout 10 s. Redirects are followed (asset services commonly sit behind a login-free redirect to the current API version). The pool setting *If the hook is unreachable* chooses between *refuse enrollment* (503) and *allow enrollment* (default *refuse*).
- **Test hook** button in Settings sends a sample enrollment to the URL and shows the status code, headers and body it got back, so maintainers can get their hook working without enrolling a machine.

### 7.3 Enrollment sequence

```
machine ── POST /agent-pools/p/enroll ──▶ PoolEnrollmentAction
                                        ├─ EnrollmentTokenStore.lookup(token) → checks FR-12.1
                                        ├─ pool.countAgents() < ceiling       → FR-12.2
                                        ├─ AdmissionHookClient.call()         → ≤10 s
                                        ├─ resolve name (FR-13/14/15)
                                        ├─ Jenkins.addNode()/updateNode() + save
                                        ├─ token.uses++ ; tokens.xml save
                                        └─ Activity append
machine ◀── {name, secret, url, webSocket, workDir}
machine ── WebSocket /wsagents/ (Node-Name, Secret) ──▶ normal inbound agent
```

## 8. Permissions & sharing

| Action | Who |
|---|---|
| See the Agent Pools list and pool pages (Overview, Agents, Bootstrap, Activity tabs) and the pool `api/json` | Overall/Read |
| Create / delete a pool, set the agent ceiling, set maintainers | Overall/Administer |
| Create and revoke tokens (UI and CLI), see the Tokens tab | Pool maintainers, Overall/Administer |
| Edit pool labels, executors per agent, remote root, retention, admission hook | Pool maintainers, Overall/Administer |
| Disconnect / remove agents of the pool | Pool maintainers, Overall/Administer |
| Enroll a machine | Anyone presenting a valid token for the pool (FR-11) |

Pool agents are nodes, so the existing Computer permissions (Configure, Connect, Disconnect, Delete) also apply to them as they do to any other agent.

## 9. Activity & metrics

- Each pool keeps an **Activity** log (last 5,000 entries, `$JENKINS_HOME/agent-pools/<pool>/activity.log`): enrollments (agent, token note, token creator, source IP, reported facts), refusals with reason, hook calls (status code, latency, and for non-2xx or unparseable answers the first 2 KB of the response body, to help maintainers debug their hook), token creation and revocation, agent removal, pool moves.
- Metrics (via the existing metrics hooks): enrollments/min, refusals by reason, hook latency, agents per pool, time from enrollment to first build.
- Success metrics: median time-to-agent < 2 min for design partners by May 2027; `agents/provisioning` tickets down 50% six months after LTS; 30% of Swarm users migrated within a year.

## 10. Rollout & configuration

- Ships in core behind no flag; the Agent Pools page is empty until an administrator creates a pool.
- System property `jenkins.agentpools.enabled=false` hides the feature entirely for instances that do not want it.
- Migration guide from Swarm: Swarm's `-labels` maps to the request `labels`, `-name` to `name`, `-executors` to `executors`.
- Remoting team (separate repo) adds `agent.jar -enroll <controller-url> <pool> <token>` in remoting 3300; until then the Bootstrap snippets use `curl` + `agent.jar -url -name -secret -webSocket`.

Milestones:

| Date | Milestone |
|---|---|
| 14 Dec 2026 | UX review of pool pages |
| 11 Jan 2027 | Enrollment endpoint + Bootstrap tab feature-complete on `master` |
| 2 Feb 2027 | Code freeze, design-partner beta (Northwind, Helix, Arcadia) |
| 9 Feb 2027 | First weekly |
| May 2027 | LTS baseline |

## 11. Open questions

1. Should the Overview tab show cost estimates when the `cloud` fact is present? (Leaning no for v1.)
2. Do we need a per-pool "maintenance mode" that stops new enrollments without revoking tokens?
3. Should the Bootstrap tab offer an Ansible snippet? Two partners asked.
4. Label suggestions: should the job configuration page autocomplete labels offered by pools? (Nice to have, likely 2.5xx+2.)

## 12. Dependencies

- Remoting 3300 for `-enroll` (nice to have; curl path works without it).
- No new plugin dependencies.

## 13. Future

- Folder-scoped pools (pools owned by a folder, visible only inside it).
- Cloud-instance identity documents as an alternative to tokens.
- Pool-level quotas on concurrent builds.

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Northwind Logistics | Logistics, 1 controller, ~180 agents incl. 2 signing Macs | Replace 9 admin-token boot scripts; let mobile team own its Mac pool | Lena Brandt, CI Platform Lead |
| Helix Biotech | Life sciences, GPU fleet on AWS ASGs | Image-baked capabilities become labels automatically; promote hosts between pools | Priya N., Build Infrastructure Lead |
| Arcadia Games | Games studio, ~400 Windows/Linux agents | Team leads own their agents without Administer; 300-VM nightly scale-out | Sam O., Jenkins service owner |
| Brightline Insurance | Insurance, regulated, 4 business units | Token-based enrollment traceable to a person; CMDB check before joining | Raj Mehta, DevOps Architect |
</prd>
