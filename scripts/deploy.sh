#!/usr/bin/env bash
# Build, push, and deploy the Streamlit app to Cloud Run.
# Usage: ./scripts/deploy.sh [IMAGE_TAG]
#
# Prerequisites:
#   gcloud auth login && gcloud auth configure-docker <REGION>-docker.pkg.dev
#   terraform apply (first time, or after infra changes)

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IMAGE_TAG="${1:-latest}"

# Read project/region/app_name from tfvars if present
TFVARS="${REPO_ROOT}/infra/terraform.tfvars"
get_var() { grep -E "^${1}\s*=" "$TFVARS" 2>/dev/null | sed 's/.*=\s*"\?\([^"]*\)"\?.*/\1/' | tr -d ' ' || true; }

PROJECT_ID="$(get_var project_id)"
REGION="$(get_var region)"
APP_NAME="$(get_var app_name)"

: "${PROJECT_ID:?Set project_id in infra/terraform.tfvars}"
: "${REGION:=us-central1}"
: "${APP_NAME:=ai-agent}"

IMAGE_URL="${REGION}-docker.pkg.dev/${PROJECT_ID}/${APP_NAME}/${APP_NAME}:${IMAGE_TAG}"

echo "==> Building image: ${IMAGE_URL}"
docker build -t "${IMAGE_URL}" "${REPO_ROOT}"

echo "==> Pushing image"
docker push "${IMAGE_URL}"

echo "==> Updating Cloud Run to tag: ${IMAGE_TAG}"
cd "${REPO_ROOT}/infra"
terraform apply -auto-approve -var="image_tag=${IMAGE_TAG}"

echo ""
echo "Done. Service URL:"
terraform output -raw service_url
echo ""
