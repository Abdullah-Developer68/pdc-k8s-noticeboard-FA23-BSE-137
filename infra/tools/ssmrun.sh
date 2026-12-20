#!/bin/bash
# Run a local script on the Minikube host as ec2-user through SSM Run Command and print its output.
#   ssmrun.sh SCRIPT [ARGS...]      (TIMEOUT env, default 900 s)
set -euo pipefail
export AWS_PROFILE=${AWS_PROFILE:-Abdullah} AWS_REGION=${AWS_REGION:-us-east-1}
INSTANCE=${INSTANCE:-i-06e95968f7cfabe40}
script=$1; shift
b64=$(gzip -c "$script" | base64 -w0)
cmd="echo $b64 | base64 -d | gunzip > /tmp/run-$$.sh && chmod 755 /tmp/run-$$.sh && runuser -l ec2-user -c 'bash /tmp/run-$$.sh $*'"
params=$(python3 -c 'import json,sys;print(json.dumps({"commands":[sys.argv[1]],"executionTimeout":[sys.argv[2]]}))' "$cmd" "${TIMEOUT:-900}")
id=$(aws ssm send-command --instance-ids $INSTANCE --document-name AWS-RunShellScript \
      --parameters "$params" --timeout-seconds 60 --query Command.CommandId --output text)
while :; do
  sleep 4
  st=$(aws ssm get-command-invocation --command-id "$id" --instance-id $INSTANCE --query Status --output text 2>/dev/null || echo Pending)
  case $st in Pending|InProgress|Delayed) continue ;; esac
  break
done
aws ssm get-command-invocation --command-id "$id" --instance-id $INSTANCE --query StandardOutputContent --output text
err=$(aws ssm get-command-invocation --command-id "$id" --instance-id $INSTANCE --query StandardErrorContent --output text)
[ -n "$err" ] && [ "$err" != "None" ] && { echo "--- stderr ---"; echo "$err" | tail -40; }
echo "--- status: $st"
