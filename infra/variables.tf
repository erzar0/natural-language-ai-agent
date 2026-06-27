variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "us-central1"
}

variable "app_name" {
  description = "Application name used for resource naming"
  type        = string
  default     = "ai-agent"
}

# ── Scaling ───────────────────────────────────────────────────────────────────

variable "min_instances" {
  description = "Minimum Cloud Run instances (0 = scale to zero)"
  type        = number
  default     = 0
}

variable "max_instances" {
  description = "Maximum Cloud Run instances"
  type        = number
  default     = 1
}

variable "cpu" {
  description = "CPU limit per instance"
  type        = string
  default     = "1"
}

variable "memory" {
  description = "Memory limit per instance"
  type        = string
  default     = "1Gi"
}

# ── Image ─────────────────────────────────────────────────────────────────────

variable "image_tag" {
  description = "Docker image tag to deploy"
  type        = string
  default     = "latest"
}

# ── Access ────────────────────────────────────────────────────────────────────

variable "public_access" {
  description = "Allow unauthenticated public access to the Cloud Run service"
  type        = bool
  default     = true
}

# ── Secrets ───────────────────────────────────────────────────────────────────

variable "snowflake_account" {
  description = "Snowflake account identifier"
  type        = string
  sensitive   = true
}

variable "snowflake_user" {
  description = "Snowflake username"
  type        = string
  sensitive   = true
}

variable "snowflake_password" {
  description = "Snowflake password"
  type        = string
  sensitive   = true
}

variable "snowflake_warehouse" {
  description = "Snowflake warehouse name"
  type        = string
  sensitive   = true
}

variable "snowflake_database" {
  description = "Snowflake database name"
  type        = string
  sensitive   = true
}

variable "snowflake_schema" {
  description = "Snowflake schema name"
  type        = string
  sensitive   = true
}

variable "gemini_api_key" {
  description = "Google Gemini API key"
  type        = string
  sensitive   = true
}

variable "langsmith_api_key" {
  description = "LangSmith API key (can be empty if tracing is disabled)"
  type        = string
  sensitive   = true
  default     = "unused"
}

variable "langsmith_tracing" {
  description = "Enable LangSmith tracing"
  type        = bool
  default     = false
}
