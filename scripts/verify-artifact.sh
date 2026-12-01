#!/usr/bin/env bash
set -euo pipefail

# BENCHMARK_CASE: TN011
EXPECTED_SHA256="0cd6a8751e317727546addd1d711b0b9c2bf6fc445335f035804d149eb4946d0"
echo "${EXPECTED_SHA256}  ${1}" | sha256sum -c -
