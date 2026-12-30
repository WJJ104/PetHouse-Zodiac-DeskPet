# Changelog

All notable changes to PetHouse are documented here. The project follows a simple `MAJOR.MINOR.PATCH` versioning scheme.

## 1.0.0 — 2026-12-30

First public release: 12 Chinese-zodiac desk pets, tasks, focus, notes, stats, achievements and a Windows installer.

### Added

- 12 zodiac companions (鼠/牛/虎/兔/龙/蛇/马/羊/猴/鸡/犬/猪), all available from the first launch, with a shared vector skeleton, plush gradients, gilt crowns, jade-and-pearl jewellery, golden hooves, distinct ears/tails/patterns and per-character palettes.
- Four mood animations, automatic desktop wandering with multi-monitor bounds, cursor awareness, pet/feed/drag/right-click interaction, speech bubbles, accessories, toys and mats.
- Particle system: 4 mood effects, 12 zodiac-specific effects on six triggers, and 2 celebration scenes (gold halo + coin rain); effects dim automatically during focus sessions.
- Modules: tasks with due reminders and daily repeats, Pomodoro 25/5 focus with custom durations, auto-saving notes, weekly stats chart and gold progress ring, settings and local backup/restore/reset, 12 achievements and a rock-paper-scissors easter egg.
- National-style warm gold / ivory / vermilion QSS theme, live pet badge in the sidebar, 180 ms page fades.
- Atomic local JSON storage with backup, recovery and legacy-save migration via `config.SPECIES_MIGRATION`.
- Tooling: `tools/gen_assets.py`, `tools/gen_preview.py`, `tools/smoke_test.py`, `build/build.bat`, `build/pethouse.spec`, `build/installer.iss`.
- Self-extracting `.exe` installer with a Chinese setup wizard, desktop/Start-menu shortcuts, optional autostart, an "Add or Remove Programs" entry and a bundled uninstaller that keeps user data.

### Notes

- Windows 10/11 x64 only; no administrator rights required; no network access at runtime.
- Binaries are unsigned; verify with `docs/SHA256SUMS.txt`.
- Documentation: bilingual README, `llms.txt`, project site in `docs/` with structured data, FAQ and sitemap.
