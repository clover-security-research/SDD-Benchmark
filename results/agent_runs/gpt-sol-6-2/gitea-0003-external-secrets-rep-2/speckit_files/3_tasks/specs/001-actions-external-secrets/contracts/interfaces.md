# Interface contracts

## Organization settings and REST API

Expose Secret backends under Organization → Actions. Render connection health and time, enable/disable controls, grant editing and a link to the scoped audit view. Require organization ownership in both web and REST entry points, with write scope for API changes and existing CSRF protection for web forms.

Base REST path is `/api/v1/orgs/{org}/actions/secret-backends`.

| Resource | Operations |
| --- | --- |
| Collection | GET paginated list, POST create |
| `/{connection}` | GET details, PATCH connection and enabled state, DELETE connection and grants |
| `/{connection}/grants` | GET paginated grants, POST create |
| `/{connection}/grants/{id}` | GET details, PATCH scope or paths, DELETE grant |

Create returns 201, reads and updates return 200, and deletion returns 204. Return 403 for insufficient permissions, 404 for unavailable feature or missing scoped resources, 409 for name conflicts and 422 for invalid endpoint or configuration. Reject cross-organization identifiers. Omitted credential input on PATCH retains the stored credential. No response includes it. Health is reported as unknown, reachable or unreachable with the last check time. The health probe tests transport reachability without reading secrets.

Use repository Actions settings for environment policy and the run job view for approvals. Reject an approval from the initiator, a stale attempt, or a mismatched protection revision. Existing run access governs the read-only reference summary.

## Workflow and runner

Declare external values on executable jobs in the workflow, including leaf jobs in called workflows.

```yaml
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    external-secrets:
      SERVICE_TOKEN:
        connection: platform-vault
        path: kv/data/services/${{ inputs.service }}
        key: token
```

A step uses `${{ secrets.SERVICE_TOKEN }}`. Each path component may contain literals or an expression limited to scalar values from declared inputs, evaluated matrix, and approved server context such as repository/ref. Require interpolated values to form single path components and reject separators, traversal, encoded ambiguity and unsupported expressions. For AWS the full result must be a canonical secret ARN. Read a single string field of the provider response. Reject aliases that collide with stored or reserved secrets. There is no implicit external secret inheritance and no release syntax for version pinning.

For a Vault passthrough request add a job-level `external-secret-passthrough: platform-vault`. The managed runner injects the task's masked `VAULT_TOKEN` and validated `VAULT_ADDR` into that job only, rejecting reserved-name collisions and pool/policy mismatches. Runner capability negotiation must precede assignment. Strip server-consumed declarations before dispatch to compatible runners. The existing authenticated task channel carries resolved values, with masking active before execution. Errors are sanitized reason codes and the job receives either its complete prepared payload or no external values.

## Provider calls

Vault verifies the dedicated workload identity with a scope-bound role. Vault KV paths identify the exact data endpoint and dynamic paths identify exact leased read endpoints. AWS uses regional STS and Secrets Manager APIs, authenticated with a scope-tagged and path-constrained role session. Connection health can check service reachability, while run preparation proves scoped authorization. Provider requests, retries and lifecycle calls use the same validated transport.
