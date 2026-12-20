#!/bin/bash
export PATH=$HOME/bin:$PATH
kubectl get events -n noticeboard --sort-by=.lastTimestamp -o custom-columns=TIME:.lastTimestamp,OBJ:.involvedObject.name,REASON:.reason,MSG:.message | grep -iE "zlms6|oom|kill|unhealthy|BackOff" | head -30
minikube ssh -- "sudo dmesg 2>/dev/null | grep -i 'killed process' | tail -5" 2>/dev/null
