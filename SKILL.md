---
name: sc2-replay
description: >
  Analyze StarCraft II multiplayer replays with sc2reader and write a detailed
  coaching-style report (build orders, fights, losses, upgrades, lessons).
  Use when the user asks to analyze a replay, last game, last PvT/PvZ/PvP,
  ladder review, or runs /sc2-replay. Also use for SC2 replay analysis setup
  on Windows (Python + sc2reader).
---

# SC2 Replay Analysis

Produce factual coaching-style ladder reviews from `.SC2Replay` files: timings,
phase breakdown, decisive fights, production totals, upgrades, strengths, and
fixes—then save a markdown report for later review.

## When invoked

1. Ensure dependencies (see **Windows setup** below if parse fails).
2. Resolve which replay to analyze (default: **most recent Multiplayer**).
3. Parse with sc2reader (on Windows, prefer Python 3.9+; from WSL call Windows Python).
4. Write analysis to disk and summarize for the user in chat.

## Discover paths (do not assume a fixed username)

Resolve paths from the environment / user home—**never hardcode a personal account**.

### Replay root (Windows)

```text
%USERPROFILE%\Documents\StarCraft II\Accounts\<AccountId>\<Region-Realm-ToonId>\Replays\Multiplayer\
```

Discover accounts and newest Multiplayer games:

```powershell
# Account folders
Get-ChildItem "$env:USERPROFILE\Documents\StarCraft II\Accounts" -Directory -ErrorAction SilentlyContinue

# Newest multiplayer replays (any character)
Get-ChildItem "$env:USERPROFILE\Documents\StarCraft II\Accounts\*\*\Replays\Multiplayer\*.SC2Replay" -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 5 Name, LastWriteTime, DirectoryName
```

Also check OneDrive if empty:

```powershell
Get-ChildItem "$env:USERPROFILE\OneDrive\Documents\StarCraft II\Accounts" -ErrorAction SilentlyContinue
```

### Suggested output locations

| Item | Default (portable) |
|------|---------------------|
| Latest report | `%USERPROFILE%\REPLAY.MD` or workspace `REPLAY.MD` |
| Archive folder | `%USERPROFILE%\sc2-analyses\` |
| Python | `py -3` or `%LOCALAPPDATA%\Programs\Python\Python3X\python.exe` |

### Optional user config

If the user states a preferred Multiplayer path, player name, or output dir, remember it for the session. Prefer:

- Env `SC2_REPLAY_DIR` — Multiplayer folder  
- Env `SC2_LOCAL_PLAYER` — in-game name for “you”  
- Flags on the helper script: `--local-name`, `--replay`

See **README.md** for full path-discovery docs.

## Resolve the replay file

**Default:** newest `*.SC2Replay` by `LastWriteTime` under Multiplayer.

```powershell
Get-ChildItem "$env:USERPROFILE\Documents\StarCraft II\Accounts\*\*\Replays\Multiplayer\*.SC2Replay" -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 5 Name, LastWriteTime, Length, DirectoryName
```

- "Last game" / "last replay" → newest file.
- "Last PvT" / "last PvZ" / "last PvP" → scan newest files until matchup matches.
- Named map or filename → that specific file.
- Prefer **ladder 1v1** unless user asks for customs.

Do **not** run slow recursive `find` over thousands of files on WSL if PowerShell sort is available.

## Parse the replay

Prefer the helper script in this skill:

```text
scripts/analyze_replay.py
```

**Windows Python cannot reliably open WSL-only paths** (`/home/...`). If Grok runs in WSL, call Windows `python.exe` with a **Windows path** to the script and the replay (e.g. skill under `%USERPROFILE%\.grok\skills\sc2-replay\`).

```powershell
& py -3 "$env:USERPROFILE\.grok\skills\sc2-replay\scripts\analyze_replay.py" `
  --replay "C:\path\to\file.SC2Replay" `
  --local-name "YourInGameName" `
  --json-out $env:TEMP\sc2_replay.json `
  --pretty
```

```bash
# WSL → Windows Python (adjust USER and Python version)
"/mnt/c/Users/<USER>/AppData/Local/Programs/Python/Python3X/python.exe" \
  "/mnt/c/Users/<USER>/.grok/skills/sc2-replay/scripts/analyze_replay.py" \
  --replay "C:\\Users\\<USER>\\Documents\\StarCraft II\\Accounts\\...\\Multiplayer\\file.SC2Replay" \
  --local-name "YourInGameName" \
  --json-out "/mnt/c/Users/<USER>/AppData/Local/Temp/sc2_replay.json"
```

If the script is missing, load with sc2reader inline (same data categories).

**Requirements:**

- `sc2reader` importable on that Python.
- `APMTracker` plugin registered.
- `load_level=4` (or full) for unit/upgrade events.
- Game time: `frames / 16` seconds (Faster “real” length is shorter; always report **game time**).

**Identify the local player:**

1. User-stated name / `--local-name` / `SC2_LOCAL_PLAYER`
2. Else if only one human on “our” side is clear from context, use that
3. Else use the first human player and note uncertainty—or ask once

Do **not** hardcode a specific Battle.net name or toon id in published skill logic.

## Analysis content (required sections)

Write a coaching report with:

1. **Meta table** — map, date, matchup, result, length (game + real), APM both, patch/build, ladder?, replay filename + path.
2. **Executive summary** — 3–6 sentences: open, plan, decisive moment, conversion, result.
3. **Openings (side-by-side)** — timed BO for both (bases, gas, first units, key tech).
4. **Game phases** — early / mid / late with fight windows and worker losses.
5. **Decisive fight** — minute marks, what died, why it decided the game.
6. **Production totals** — born/init counts (army + major buildings).
7. **Upgrades timeline** — ignore Reward/Spray cosmetics.
8. **Losses by minute** (or dense combat windows) + worker death totals.
9. **What you did well** — bullet list.
10. **What to tighten** — table: issue / impact / fix (actionable ladder advice).
11. **Scrub checklist** — game times to rewatch.
12. **One-line summary**.

Matchup-aware notes when relevant (examples):

- PvT gasless risk vs 1-base Reaper/Cyclone → Stalker + Battery hold.
- Use patch/build from the replay file (`release_string` / `build`), do not invent patch notes.

Be factual from events; label inference as inference. Prefer game clock `M:SS`.

## Save outputs

Always write:

1. **`REPLAY.MD`** — latest analysis (prefer `%USERPROFILE%\REPLAY.MD` or workspace root `REPLAY.MD`).
2. **Archive:** `sc2-analyses/YYYY-MM-DD_<Map>_<Matchup>_<win|loss>.md` under the user profile or workspace.  
   Example: `2026-07-12_Old-Sun-Temple-LE_PvT_win.md`

Create `sc2-analyses` if missing. Tell the user both paths after writing.

In chat: short summary + pointer to the files (do not dump the entire MD unless asked).

## Windows dependency install (explicit)

If `import sc2reader` fails or Python is missing, guide the user through this.

### 1. Install Python 3.9+ (Windows)

1. Download installer: https://www.python.org/downloads/windows/
2. Run installer. **Check "Add python.exe to PATH".**
3. Choose "Install Now" (or Custom → under `%LOCALAPPDATA%\Programs\Python\Python3X\`).
4. Verify in **PowerShell** or **cmd** (not only WSL):

```powershell
py -3 --version
python --version
where.exe python
where.exe py
```

You want **3.9 or newer**. Very old embeds (3.5/3.6) are too old for modern sc2reader.

### 2. Install sc2reader

```powershell
py -3 -m pip install --upgrade pip
py -3 -m pip install sc2reader
```

If `py` is missing:

```powershell
python -m pip install --upgrade pip
python -m pip install sc2reader
```

Target a specific install if needed:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m pip install sc2reader
```

Verify:

```powershell
py -3 -c "import sc2reader; print('sc2reader OK', sc2reader.__file__)"
```

### 3. Optional: mpyq / pillow

If a wheel fails:

```powershell
py -3 -m pip install mpyq pillow
py -3 -m pip install sc2reader
```

### 4. Using Grok from WSL

Call **Windows** Python with a **Windows** path to the replay:

```bash
/mnt/c/Users/<USER>/AppData/Local/Programs/Python/Python3X/python.exe -c "import sc2reader; print('ok')"
```

Do **not** use an ancient WSL system Python for this skill.

### 5. Replay files location

```text
%USERPROFILE%\Documents\StarCraft II\Accounts\<id>\<region-realm-toon>\Replays\Multiplayer\
```

If empty: in-game replay options, wrong character folder, or OneDrive-redirected Documents. See **README.md**.

### 6. Quick smoke test

```powershell
$rep = Get-ChildItem "$env:USERPROFILE\Documents\StarCraft II\Accounts\*\*\Replays\Multiplayer\*.SC2Replay" -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $rep) { Write-Host "No replays found"; return }
py -3 -c "import sc2reader; r=sc2reader.load_replay(r'$($rep.FullName)', load_level=2); print(r.map_name, list(r.players))"
```

More detail: `references/windows-setup.md` and **README.md**.

## Quality bar

- Cite **times and unit names** from the parse, not vibes alone.
- Distinguish **game time** vs real time.
- Name the **game-ending move** (often mid-game economy break, not last second).
- Keep tone direct coaching; tables over walls of text.
- Never invent patch notes; use `r.release_string` / `r.build` from the file.
- Never commit or echo unrelated personal paths from a previous author’s machine.

## Slash / triggers

- `/sc2-replay`
- "analyze my last replay", "analyze last game", "last PvT", "write REPLAY.MD"
