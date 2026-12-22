# Contract: Configuration formats

**Covers**: FR-011, FR-012, FR-049, FR-050, FR-051.

## Job `config.xml` (round-trips via `config.xml` POST, `get-job`/`update-job`/`create-job`, Job DSL, CasC)

```xml
<properties>
  <jenkins.webhooks.WebhookJobProperty>
    <hooks>
      <jenkins.webhooks.Webhook>
        <id>3f9c0d…40hex</id>
        <name>GitHub payments-api</name>
        <preset>GITHUB</preset>
        <secret>{AQAAABAAAAAw…}</secret>          <!-- hudson.util.Secret, encrypted at rest -->
        <events><string>push</string><string>pull_request</string></events>
        <refPattern>refs/heads/main</refPattern>
        <mappings>
          <jenkins.webhooks.ParameterMapping><parameter>BRANCH</parameter><path>$.ref</path></jenkins.webhooks.ParameterMapping>
        </mappings>
        <alsoStart><string>halden/services/svc-billing</string></alsoStart>
        <callbackUrl/>
        <allowedCallbackDestinations/>
        <requireTimestamp>false</requireTimestamp>
        <enabled>true</enabled>
        <owner>alice</owner>
      </jenkins.webhooks.Webhook>
    </hooks>
  </jenkins.webhooks.WebhookJobProperty>
</properties>
```

- `get-job` / `config.xml` GET by users with `Item.EXTENDED_READ` but not `CONFIGURE` receive `<secret>` redacted (existing `ExtendedReadSecretRedaction`).
- A plaintext `<secret>` in submitted XML is accepted and re-encrypted on save (existing `Secret` behaviour).
- On submit, `<owner>` and `<id>` are normalized per data-model §7; hooks that fail FR-010 are saved `enabled=false` with a history note; hooks beyond the 20th are kept but forced `enabled=false` with history note "exceeds the limit of 20 webhooks per job" (an XML import cannot be vetoed mid-load); they cannot be enabled until the job has ≤ 20 hooks.
- History (`hook-history.xml`) and deliveries are **not** in `config.xml`.

## Job DSL / declarative symbol

`WebhookJobProperty` descriptor `@Symbol("webhooks")`, `Webhook` `@Symbol("webhook")` with `@DataBoundConstructor(name, preset)` and `@DataBoundSetter` for the rest; `secret` accepts a `Secret`/string. Owner set via DSL follows the XML-channel rules (seed jobs running as SYSTEM keep the given owner).

## Configuration as Code (global)

```yaml
unclassified:
  webhooks:
    workerCount: 4
    historySize: 500
    callbackTimeoutSeconds: 10
    callbackAllowedHosts:
      - "deploy.orbis.internal"
      - "*.internal.example.com"
    allowLinkLocalCallbacks: false
```

## System property

| Property | Default | Effect when `false` |
|---|---|---|
| `jenkins.webhooks.enabled` | `true` | Endpoint 404; Webhooks/Deliveries pages, banner, CLI commands, metrics page hidden/refused; stored hooks, histories, inbox kept unchanged. |
