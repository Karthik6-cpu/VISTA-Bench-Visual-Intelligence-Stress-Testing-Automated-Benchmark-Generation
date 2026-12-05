#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
if pytest /tests/test_outputs.py -v; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi
