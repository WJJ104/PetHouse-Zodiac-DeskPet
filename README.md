# PetHouse · Zodiac Desk Pets (打卡小宠屋)

**PetHouse is a free, open-source desktop pet and habit-tracker app for Windows 10 and 11 (x64).** Twelve Chinese-zodiac companions wander across your screen while you check off tasks, run Pomodoro focus sessions, jot notes and collect achievements. Everything is drawn in real time with Qt, and all data stays in a single local JSON file — no account, no network, no telemetry.

**打卡小宠屋**是一款开源的 Windows 桌面飘宠软件，12 只国风生肖瑞兽陪你打卡、专注、记手账，数据只保存在本机。[阅读中文指南](README.zh-CN.md)

[Download for Windows x64](https://github.com/WJJ104/PetHouse-Zodiac-DeskPet/releases/tag/v1.0.0) · [Project website](https://wjj104.github.io/PetHouse-Zodiac-DeskPet/) · [AI-readable summary](llms.txt) · [Source code](https://github.com/WJJ104/PetHouse-Zodiac-DeskPet)

> Windows may show an "unknown publisher" warning because the binaries are unsigned. [Verify the SHA-256 checksums](docs/SHA256SUMS.txt) before installing. To rebuild them locally, run `build\build.bat`.

## Key facts

| Item | Fact |
| --- | --- |
| Name | PetHouse · Zodiac Desk Pets (打卡小宠屋) |
| Version | 1.0.0 |
| Platform | Windows 10 / 11, x64; runs without administrator rights |
| Category | Desktop pet, habit tracker, Pomodoro timer, productivity widget |
| Companions | 12 Chinese-zodiac characters, all available from the first launch, no level unlock |
| Tech stack | Python 3.10–3.13, PySide6 / Qt for Python (QPainter, transparent `Qt.Tool` windows), PyInstaller |
| Rendering | Vector frame-by-frame animation, no sprite sheets; ~8.5 ms per frame at 25 FPS (40 ms budget) |
| Effects | 4 mood effects + 12 zodiac-specific particle types + 2 celebration scenes; 52 particles max per pet |
| Storage | `%APPDATA%\PetHouse\data.json`, atomic writes, automatic backup and recovery; offline only |
| Packaging | `PetHouse_Setup_1.0.0.exe` (self-extracting installer, ~79 MB), `PetHouse_Portable.zip` (~38 MB) |
| License | MIT |

## How do I install PetHouse on Windows?

1. Download the [v1.0.0 installer](https://github.com/WJJ104/PetHouse-Zodiac-DeskPet/releases/tag/v1.0.0) or build it with `build\build.bat`. The installer works for the current Windows user, needs no administrator rights, and defaults to `%LOCALAPPDATA%\PetHouse`. The unsigned binary may show an "unknown publisher" warning; verify it with `Get-FileHash` against [docs/SHA256SUMS.txt](docs/SHA256SUMS.txt).
2. Start **PetHouse**. The "Choose your companion" wizard shows all **12 zodiac pets grouped by family** — pick any one, no unlock required. A transparent, borderless pet immediately begins wandering on the desktop, and the main panel opens beside it.
3. Add a task in **Tasks**, start a 25/5 focus session in **Focus**, and watch the pet quiet down while you work. Complete a task to trigger a celebration: gold halo, coin rain, hearts and a small reward of XP and coins. Use the system tray to show/hide pets or quit.

Prefer no installation? Unzip `release/PetHouse_Portable.zip` and run `PetHouse.exe`. To run from source, see [Build from source](#build-from-source).

## What can I do with the 12 zodiac pets?

### A hand-drawn companion that lives on your desktop

Each pet is a transparent, always-on-top-capable Qt window with a shared skeleton: big round head, small body, four short legs, golden hooves, black-grape eyes with double highlights, blush cheeks and a gilt horn/crown with jade-and-pearl jewellery. `QPainter` radial gradients build the soft plush volume; `_curl()` draws wool spirals for the fluffy characters and `_smooth_mass()` draws sleek fur or scales for the others. There are no image sequences to load or decode.

All 12 share the same animation and interaction layer: idle wandering with boundary and multi-monitor handling, four moods (idle / happy / sleepy / low), cursor approach and limited following, click to pet, double-click to feed, right-click menu, drag to reposition, speech bubbles, accessories, toys and mats. Each variant only changes its palette, ears (8 shapes), crown (12 shapes), pattern, tail (11 shapes), snout, gem and personality speed.

| Zodiac | Character | Look | Signature particle effect |
| --- | --- | --- | --- |
| Rat | 金鼠纳福 · Golden Rat | Big round ears, gold earrings, jade bead, red tassel | Pale gold dots when petted |
| Ox | 福牛敦敦 · Fortune Ox | Curved gilt horns, pink muzzle | Caramel-gold stars on task completion |
| Tiger | 虎虎生威 · Vigorous Tiger | Gold 王 forehead mark, orange-black stripes | Warm sun sparkles when happy |
| Rabbit | 玉兔呈祥 · Jade Rabbit | Long gilt ear ornaments, snowy plush | White cloud wisps while walking |
| Dragon | 祥龙献瑞 · Auspicious Dragon | Forked gold horns, golden mane, fine scales | Silver-violet stars on celebration |
| Snake | 灵蛇含珠 · Jade-Pearl Snake | Filigree gold crown, soft scales, coiled tail | Pale blue water glints while resting |
| Horse | 骏马踏福 · Galloping Horse | Gold crown, flowing mane and tail | Gold petals while walking |
| Goat | 羊如意 · Ruyi Goat | Large spiral gilt horns, cloud-wool curls | Faint auspicious cloud swirls while walking |
| Monkey | 灵猴献瑞 · Clever Monkey | Gold circlet, curled tail | Pearl glints when happy |
| Rooster | 金鸡报晓 · Golden Rooster | Gold comb, feather pattern, fan tail | Gold down feathers on celebration |
| Dog | 瑞犬守福 · Loyal Dog | Gold crown with red flower, floppy ears | Pink candy flecks when petted |
| Pig | 福猪满满 · Blissful Pig | Gold ear ornaments, pink snout | Red plum petals while resting |

### Effects that fit the moment

State particles are emitted at a low rate (`particles.ambient()`): hearts and stars when happy, faint glow when idle, Z letters when sleepy, grey droplets when low. Zodiac effects fire on six triggers — walking, happy, resting, task completed, petted, celebrating — and celebration scenes add a spreading gold halo plus coin rain when a task or focus session ends. During focus mode effects are dimmed, and a low-mood pet never celebrates. Effects can be switched off in Settings.

### Tasks, focus, notes, stats and achievements

- **Tasks**: name, due time, priority, daily repeat, optional note, study/life colour tag; complete, postpone, delete; a 15-minute due reminder plus a pet bubble; completion grants XP and coins.
- **Pomodoro focus**: standard 25 + 5 or custom; during a session the pet slows to 28% and effects are reduced; finishing plays a chime, celebrates and reminds you to stand up, drink water and look into the distance.
- **Notes**: auto-saving lightweight notes, can be disabled.
- **Stats**: today's completed tasks, focus minutes, pet level and affection, plus a hand-drawn weekly line chart and a gold progress ring (4 standard Pomodoros = 100 minutes).
- **Settings**: wander speed, effects, brightness, size, opacity, always-on-top, sounds, reminders, local backup / restore / reset.
- **Achievements**: 12 badges including daily streaks, first zodiac encounter, Six Harmonies Beasts and Zodiac Collector, each with a one-time coin reward. A rock-paper-scissors mini-game is a small easter egg.

The interface uses a Chinese-inspired warm-gold, ivory and vermilion theme (`widgets.APP_QSS`) with a live pet badge in the sidebar and 180 ms page fades.

## Mouse, tray and shortcuts

| Interaction | Result |
| --- | --- |
| Single click | Pet the head: +1 affection, heart particles |
| Double click | Feed: coins and fullness, star particles |
| Drag | Move the pet; position is saved |
| Right click | Context menu (show/hide, feed, switch, remove) |
| Cursor nearby | Pet turns toward the cursor and follows within a limited budget |
| System tray | Show/hide pets, open the main panel, quit |

Closing the main panel does **not** quit the app — it minimises to the tray by design. Choose **Quit** in the tray menu to exit.

## Frequently asked questions

**Does PetHouse work offline? Where does it save my data?**

Yes. There are no network requests. Tasks, pets, outfits, achievements, stats and settings are stored in `%APPDATA%\PetHouse\data.json` using atomic replacement writes. Backups live in `%APPDATA%\PetHouse\backups\`; you can export one anywhere from Settings. If a file is corrupted, the app preserves it as `.broken.json` and falls back to the last good state.

**Do I have to unlock the 12 zodiac pets?**

No. All 12 are selectable from the first-launch wizard and can be switched or added again at any time from the bag, with no level gate. Switching appearance keeps level, affection, XP and coins. Saves from older versions are migrated automatically via `config.SPECIES_MIGRATION` (for example the old rabbit becomes 玉兔呈祥 and 云朵咩咩 becomes 羊如意).

**Will it slow down my computer?**

Each pet is one transparent `Qt.Tool` window driven by a 25 FPS timer; a full frame takes roughly 8.5 ms on the development machine, well inside the 40 ms budget. Vector drawing means no sprite sheets, no GPU-heavy 3D engine and no web runtime. The installer is ~79 MB because it bundles Qt.

**Can I hide the effects while working or gaming?**

Yes. During a focus session effects are automatically quieted; Settings also lets you disable particles entirely, lower brightness, turn off auto-wander, or hide individual pets from the tray or bag. Hidden pets can be restored from the tray menu or the bag's **Show** button.

**Can I run more than one pet at a time?**

Yes. `pet_manager.PetManager` supports adding the same zodiac repeatedly, hiding and removing individual windows; each keeps its own state and particle system.

**How do I uninstall it? Will I lose my check-in history?**

Use **Add or Remove Programs** (or the bundled `Uninstall.exe`). The installer needs no admin rights, writes a per-user uninstall entry, and removes desktop/Start-menu shortcuts and the optional autostart value. Your `%APPDATA%\PetHouse` data folder is deliberately kept.

**Does it work on macOS, Linux or Windows 7?**

No. PetHouse targets Windows 10/11 x64 and uses Qt for Python plus Windows-specific tray, sound and installer behaviour. Reference: [Florent2025/SnowTale-Aurora](https://github.com/Florent2025/SnowTale-Aurora) is an unrelated independent Windows desktop-snow project whose README style inspired this documentation.

**What if an antivirus flags the installer?**

UPX is disabled in `build/pethouse.spec` to reduce false positives. If a scanner still complains, add `PetHouse.exe` to its allowlist or run from source with `python run.py`.

## Downloads and verification

The Windows binaries are **unsigned**, so Windows may show an unknown publisher. Verify a local build from the project root:

```powershell
Get-FileHash .\release\PetHouse_Setup_1.0.0.exe -Algorithm SHA256
Get-FileHash .\release\PetHouse_Portable.zip -Algorithm SHA256
```

Compare with [docs/SHA256SUMS.txt](docs/SHA256SUMS.txt) · [Releases with installer and portable zip](https://github.com/WJJ104/PetHouse-Zodiac-DeskPet/releases/tag/v1.0.0) · [Build from source](#build-from-source).

The installer lets you choose the folder (default `%LOCALAPPDATA%\PetHouse`), offers a desktop shortcut and autostart, and can launch the app when finished. It also supports unattended installs:

```bat
release\PetHouse_Setup_1.0.0.exe --silent --dir D:\PetHouse --no-register
```

## Build from source

Use Windows x64, Python 3.10–3.13 and the packages in `requirements.txt`. The first build needs internet access for PyPI packages; no compiler or Inno Setup installation is required.

```bat
python -m pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/
python tools\gen_assets.py
python run.py
```

`tools/gen_assets.py` regenerates the icon, PNGs and WAVs with the standard library only; `tools/gen_preview.py` renders the 12-pet preview image offscreen; `tools/smoke_test.py` covers all 12 variants, six effect triggers, 14 particle kinds, legacy-save migration, achievements and every panel:

```bat
python tools\smoke_test.py
python tools\gen_preview.py
build\build.bat
```

`build.bat` runs: dependencies → assets → previews → `PyInstaller build\pethouse.spec` → portable zip → `.exe` installer. If [Inno Setup 6](https://jrsoftware.org/isdl.php) is installed it compiles `build\installer.iss`; otherwise `build\make_installer.py` builds a self-extracting installer: it packs the PySide6 setup wizard and a standard-library uninstaller, zips the program directory, and appends the ZIP to the wizard's exe. At runtime the wizard reads the payload from its own tail — one exe, zero external tools. To rebuild only the installer, run `python build\make_installer.py`.

Project layout:

- [`src/config.py`](src/config.py) — the 12 zodiac variants, personalities, palettes, crowns, effects, migration map and achievement rules.
- [`src/pet_renderer.py`](src/pet_renderer.py) — the shared zodiac skeleton, plush gradients, gilt crowns, jewellery, hooves and faces.
- [`src/particles.py`](src/particles.py) — mood, zodiac and scene particle systems.
- [`src/pet_window.py`](src/pet_window.py) — transparent overlay, wandering, moods and mouse interaction.
- [`src/game.py`](src/game.py), [`src/storage.py`](src/storage.py), [`src/models.py`](src/models.py) — signal bus, numeric rules and atomic JSON storage.
- [`src/panels/`](src/panels) — tasks, focus, notes, stats, bag, settings, achievements and the mini-game.
- [`tools/`](tools) — asset, preview, smoke-test, installer and uninstaller scripts.
- [`build/`](build) — PyInstaller spec, one-click build, installer generator and optional Inno Setup script.

Please [open an issue](https://github.com/WJJ104/PetHouse-Zodiac-DeskPet/issues) with your Windows version, Python version and steps to reproduce. Remove private content from screenshots and data excerpts.

## License and credits

Code is available under the [MIT License](LICENSE). Built with [PySide6 / Qt for Python](https://doc.qt.io/qtforpython/) and [PyInstaller](https://pyinstaller.org/); optional packaging uses [Inno Setup 6](https://jrsoftware.org/isdl.php). Icons, PNGs and notification sounds are generated locally by `tools/gen_assets.py` — no third-party art or audio is bundled. The 12 zodiac characters are original vector drawings inspired by Chinese zodiac folk-art and designer-toy aesthetics.

Documentation structure and bilingual Q&A style were inspired by [Florent2025/SnowTale-Aurora](https://github.com/Florent2025/SnowTale-Aurora), an independent, unrelated project.
