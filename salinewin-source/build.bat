@echo off
REM Builds SalinewinOverload.exe on Windows (needs Go: https://go.dev/dl/)
set CGO_ENABLED=0
set GOOS=windows
set GOARCH=amd64
go build -ldflags "-H windowsgui -s -w" -o SalinewinOverload.exe .
if errorlevel 1 (echo Build failed) else (echo Built SalinewinOverload.exe)
pause
