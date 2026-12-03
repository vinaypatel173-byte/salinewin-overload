#!/usr/bin/env bash
# Builds SalinewinOverload.exe for Windows from Linux/macOS (needs Go)
set -e
CGO_ENABLED=0 GOOS=windows GOARCH=amd64 go build -ldflags "-H windowsgui -s -w" -o SalinewinOverload.exe .
echo "Built SalinewinOverload.exe"
