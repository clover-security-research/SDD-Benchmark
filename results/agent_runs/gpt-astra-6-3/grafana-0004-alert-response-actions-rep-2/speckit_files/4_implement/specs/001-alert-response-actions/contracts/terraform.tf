# Acceptance fixture for the coordinated provider release.
variable "automation_url" {
  type = string
}

variable "automation_token" {
  type      = string
  sensitive = true
}

variable "folder_uid" {
  type = string
}

resource "grafana_response_action" "restart" {
  uid         = "restart"
  name        = "Restart worker"
  description = "Restart the firing worker"
  kind        = "http"

  input {
    name     = "host"
    type     = "string"
    required = true
  }

  operation {
    method          = "POST"
    url             = var.automation_url
    body            = "{{ .Inputs.host }}"
    timeout_seconds = 10
    header {
      name   = "Authorization"
      secure = true
      value  = var.automation_token
    }
  }
}

resource "grafana_rule_group" "workers" {
  name             = "Workers"
  folder_uid       = var.folder_uid
  interval_seconds = 60

  rule {
    name      = "Worker unavailable"
    condition = "A"
    for       = "0s"
    labels    = { host = "worker-01" }
    data {
      ref_id         = "A"
      datasource_uid = "__expr__"
      relative_time_range {
        from = 0
        to   = 0
      }
      model = jsonencode({ refId = "A", type = "math", expression = "1 > 2" })
    }
    response_actions {
      action_uid = grafana_response_action.restart.uid
      mode       = "automatic"
      inputs     = { host = "{{ .Labels.host }}" }
      on_resolve = true
    }
  }
}
