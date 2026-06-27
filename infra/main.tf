terraform {
  required_version = ">= 1.9"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }

  # Uncomment and configure after creating the GCS bucket for remote state:
  # backend "gcs" {
  #   bucket = "your-project-id-tfstate"
  #   prefix = "ai-agent"
  # }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# ── APIs ─────────────────────────────────────────────────────────────────────

resource "google_project_service" "apis" {
  for_each = toset([
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com",
    "iam.googleapis.com",
  ])

  service            = each.value
  disable_on_destroy = false
}

# ── Artifact Registry ─────────────────────────────────────────────────────────

resource "google_artifact_registry_repository" "app" {
  repository_id = var.app_name
  location      = var.region
  format        = "DOCKER"
  description   = "Docker images for ${var.app_name}"

  depends_on = [google_project_service.apis]
}

locals {
  image_url = "${var.region}-docker.pkg.dev/${var.project_id}/${var.app_name}/${var.app_name}"
}

# ── Service Account ───────────────────────────────────────────────────────────

resource "google_service_account" "cloud_run" {
  account_id   = "${var.app_name}-run"
  display_name = "${var.app_name} Cloud Run SA"
}

resource "google_project_iam_member" "secret_accessor" {
  project = var.project_id
  role    = "roles/secretmanager.secretAccessor"
  member  = "serviceAccount:${google_service_account.cloud_run.email}"
}

# ── Secrets ───────────────────────────────────────────────────────────────────

locals {
  secrets = {
    snowflake_account   = var.snowflake_account
    snowflake_user      = var.snowflake_user
    snowflake_password  = var.snowflake_password
    snowflake_warehouse = var.snowflake_warehouse
    snowflake_database  = var.snowflake_database
    snowflake_schema    = var.snowflake_schema
    gemini_api_key      = var.gemini_api_key
    langsmith_api_key   = var.langsmith_api_key
  }
}

resource "google_secret_manager_secret" "secrets" {
  for_each  = local.secrets
  secret_id = "${var.app_name}-${replace(each.key, "_", "-")}"

  replication {
    auto {}
  }

  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret_version" "secrets" {
  for_each    = local.secrets
  secret      = google_secret_manager_secret.secrets[each.key].id
  secret_data = each.value
}

# ── Cloud Run ─────────────────────────────────────────────────────────────────

resource "google_cloud_run_v2_service" "app" {
  name     = var.app_name
  location = var.region

  deletion_protection = false

  template {
    service_account = google_service_account.cloud_run.email

    scaling {
      min_instance_count = var.min_instances
      max_instance_count = var.max_instances
    }

    containers {
      image = "${local.image_url}:${var.image_tag}"

      ports {
        container_port = 8080
      }

      resources {
        limits = {
          cpu    = var.cpu
          memory = var.memory
        }
        cpu_idle = true
      }

      # Static env vars
      env {
        name  = "PYTHONPYCACHEPREFIX"
        value = ".pycache"
      }
      env {
        name  = "LANGSMITH_TRACING"
        value = tostring(var.langsmith_tracing)
      }
      env {
        name  = "LANGSMITH_ENDPOINT"
        value = "https://api.smith.langchain.com"
      }
      env {
        name  = "LANGSMITH_PROJECT"
        value = var.app_name
      }

      # Secrets injected as env vars
      dynamic "env" {
        for_each = {
          SNOWFLAKE_ACCOUNT   = "snowflake_account"
          SNOWFLAKE_USER      = "snowflake_user"
          SNOWFLAKE_PASSWORD  = "snowflake_password"
          SNOWFLAKE_WAREHOUSE = "snowflake_warehouse"
          SNOWFLAKE_DATABASE  = "snowflake_database"
          SNOWFLAKE_SCHEMA    = "snowflake_schema"
          GEMINI_API_KEY      = "gemini_api_key"
          LANGSMITH_API_KEY   = "langsmith_api_key"
        }
        content {
          name = env.key
          value_source {
            secret_key_ref {
              secret  = google_secret_manager_secret.secrets[env.value].secret_id
              version = "latest"
            }
          }
        }
      }
    }
  }

  depends_on = [
    google_project_service.apis,
    google_secret_manager_secret_version.secrets,
    google_artifact_registry_repository.app,
  ]
}

# ── IAM: public access (unauthenticated) ──────────────────────────────────────

resource "google_cloud_run_v2_service_iam_member" "public" {
  count    = var.public_access ? 1 : 0
  project  = google_cloud_run_v2_service.app.project
  location = google_cloud_run_v2_service.app.location
  name     = google_cloud_run_v2_service.app.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}
