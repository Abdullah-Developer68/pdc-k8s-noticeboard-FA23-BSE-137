#!/bin/bash
# Local: run one screenshot phase on the host and download its screenshots.
set -euo pipefail
export AWS_PROFILE=Abdullah AWS_REGION=us-east-1
B=s3://pdc-a4-evidence-168943560590
D=$(cd "$(dirname "$0")" && pwd)
PHASE=$1
aws s3 cp --quiet "$D/vsdrive.py" $B/tools/vsdrive.py
aws s3 cp --quiet "$D/steps/$PHASE.json" $B/steps/$PHASE.json
TIMEOUT=${TIMEOUT:-1800} "$D/ssmrun.sh" "$D/remote_phase.sh" "$PHASE"
mkdir -p "$D/../../screenshots"
aws s3 sync --quiet $B/shots/ "$D/../../screenshots/"
