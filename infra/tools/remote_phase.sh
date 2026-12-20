#!/bin/bash
# On the host: fetch the driver and the steps from S3, run them headless, upload the screenshots.
set -uo pipefail
B=s3://pdc-a4-evidence-168943560590
PHASE=$1
W=~/shots-work; mkdir -p $W/out; rm -f $W/out/*.png
aws s3 cp --quiet $B/tools/vsdrive.py $W/vsdrive.py
aws s3 cp --quiet $B/steps/$PHASE.json $W/$PHASE.json
cp ~/.vscode-token $W/token
docker run --rm --network host --ipc=host -v $W:/work -w /work \
  mcr.microsoft.com/playwright/python:v1.57.0-noble \
  bash -c "pip install -q playwright==1.57.0 2>/dev/null; python vsdrive.py /work/$PHASE.json /work/out" 2>&1 | grep -v "^$" | tail -60
aws s3 cp --quiet --recursive $W/out $B/shots/
ls $W/out
