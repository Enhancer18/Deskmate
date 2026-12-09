# Changelog

All notable changes to DeskMate. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- Host simulator that compiles the unmodified firmware for desktop (tests and screenshots) and WebAssembly (browser simulator).
- Firmware behaviour tests (reminder timing and escalation, focus banner, camera request rules, offline operation, world-clock DST).
- GitHub Pages website with an interactive simulator.
- Brand assets (logo, banners, social preview), real firmware screenshots and animations.
- Docs: architecture, design process, testing, troubleshooting, privacy, bill of materials; contribution guide and issue templates.

### Changed
- README reorganised; images moved to `assets/`.
- "How it works" uses a new light/dark architecture infographic (`assets/diagrams/`); the Mermaid version moved to `docs/ARCHITECTURE.md`.

### Removed
- A photo that showed a private room in the background.

## [1.0.0]: firmware v7 / companion v7

First public version (TECHIN 511 final project, Autumn 2026).
- Firmware: home with live weather, world clock, Work / Music / Chill / Lock-In modes, reminders with escalating tone, settings saved to flash.
- Companion: serial link with auto-reconnect, weather, neural voice, posture engine (MediaPipe / Haar), Windows media control.
