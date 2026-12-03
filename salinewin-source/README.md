# Salinewin Overload (exe launcher)

A tiny Go program that embeds `index.html`, serves it on a local port, and opens
it in an app-style Edge/Chrome/Brave window (falls back to the default browser).
It exits when the window closes (the page sends a heartbeat to `/ping`).

## Files
- `main.go` - the launcher
- `index.html` - your game page (edit this, then rebuild)
- `rsrc_windows_amd64.syso` - compiled icon resource (Go links it automatically)
- `icon.ico` - the icon on its own
- `mkicon.py` - regenerates `icon.ico` and the `.syso` (needs Python + Pillow)
- `build.bat` / `build.sh` - build scripts

## Build
Install Go, then run `build.bat` (Windows) or `./build.sh` (Linux/macOS).

## Soundtrack
Put `salinewin-overload.mp3` next to the exe. It is served at runtime.

## Change the icon
Edit the drawing in `mkicon.py`, then:
`python mkicon.py <project-folder>` where `<project-folder>` contains the `app` folder
containing `main.go` (as laid out in this zip, run it from the zip root with `python mkicon.py .`).
