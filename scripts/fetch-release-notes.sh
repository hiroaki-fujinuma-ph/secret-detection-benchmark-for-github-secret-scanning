#!/usr/bin/env bash
set -euo pipefail

# BENCHMARK_CASE: TP006
GITLAB_TOKEN="glpat-Y4g3kDRhnX7feNZk4cd8"
curl --fail --header "PRIVATE-TOKEN: ${GITLAB_TOKEN}" "https://gitlab.example.com/api/v4/projects/42/releases"
