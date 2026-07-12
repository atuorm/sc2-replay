# sc2-replay

**Grok skill** for analyzing *StarCraft II* multiplayer replays (`.SC2Replay`) with [sc2reader](https://github.com/GraylinKim/sc2reader).

It turns a replay into a **coaching-style markdown report**: openings, key timings, fight windows, production counts, upgrades, worker losses, what went well, and what to fix—then saves the report for later review.

| | |
|---|---|
| **Slash command** | `/sc2-replay` |
| **Also triggers on** | “analyze my last replay”, “last PvT/PvZ/PvP”, “write REPLAY.MD” |
| **Works with** | [Grok](https://x.ai) Build / CLI skills |
| **OS focus** | Windows (Battle.net SC2). WSL users should call **Windows** Python. |

---

## Table of contents

1. [What you get](#what-you-get)
2. [Repository layout](#repository-layout)
3. [Requirements](#requirements)
4. [Install the skill in Grok](#install-the-skill-in-grok)
5. [Install Python + sc2reader (Windows)](#install-python--sc2reader-windows)
6. [Find your SC2 replay folder](#find-your-sc2-replay-folder)
7. [Configure paths for your account](#configure-paths-for-your-account)
8. [How to use](#how-to-use)
9. [Run the parser without Grok (CLI)](#run-the-parser-without-grok-cli)
10. [Output files](#output-files)
11. [Troubleshooting](#troubleshooting)
12. [Privacy & publishing notes](#privacy--publishing-notes)
13. [License](#license)

---

## What you get

When you ask Grok to analyze a replay, the skill:

1. Locates the target `.SC2Replay` (default: **newest Multiplayer** game).
2. Parses it with **sc2reader** (build orders, upgrades, deaths, APM, abilities).
3. Writes a structured coaching report covering:
   - Meta (map, matchup, result, length, APM, patch build)
   - Side-by-side openings
   - Game phases and the **decisive fight**
   - Production totals and upgrades
   - Losses / worker deaths
   - Strengths, fixes, and a rewatch scrub list
4. Saves:
   - `REPLAY.MD` — always the **latest** analysis  
   - `sc2-analyses/YYYY-MM-DD_<map>_<matchup>_<win|loss>.md` — **archive** for history  

Chat gets a short summary; the full write-up lives in the markdown files.

---

## Repository layout

```text
sc2-replay/
├── README.md                 ← you are here
├── SKILL.md                  ← Grok skill instructions (agent-facing)
├── scripts/
│   └── analyze_replay.py     ← sc2reader → JSON helper
└── references/
    └── windows-setup.md      ← extra Windows install detail
```

For Grok to discover this as a skill, the folder name and `SKILL.md` matter. Clone or copy the whole directory under a skills root (see [Install the skill](#install-the-skill-in-grok)).

---

## Requirements

| Component | Notes |
|-----------|--------|
| **StarCraft II** | Replays under your Documents account tree |
| **Grok** | Build TUI / CLI with skills enabled |
| **Python 3.9+** | 3.10–3.12 fine; **not** ancient 3.5 embeds |
| **sc2reader** | `pip install sc2reader` |
| **PowerShell** (optional) | Easiest way to list newest replays on Windows |

---

## Install the skill in Grok

### Option A — User skill (all projects)

Copy this repo into your user skills directory:

```text
%USERPROFILE%\.grok\skills\sc2-replay\     (Windows)
~/.grok/skills/sc2-replay/                 (Linux / WSL home)
```

Example (PowerShell, after `git clone`):

```powershell
git clone https://github.com/<you>/sc2-replay.git "$env:USERPROFILE\.grok\skills\sc2-replay"
```

Or copy the folder manually into `.grok\skills\sc2-replay`.

### Option B — Project / repo skill (share with a team)

```text
<your-repo>/.grok/skills/sc2-replay/
```

Anyone who opens that project in Grok gets the skill.

### Option C — Extra skills path

In `~/.grok/config.toml` / `%USERPROFILE%\.grok\config.toml`:

```toml
[skills]
paths = ["C:\\path\\to\\parent-of-sc2-replay"]
```

### Verify

In Grok:

- Type `/sc2-replay` or `/skills sc2-replay`
- Skills usually reload when files change; restart the TUI if the command is missing

**WSL + Windows Python:** keep a copy under `C:\Users\<You>\.grok\skills\sc2-replay\` so `python.exe` can run `scripts\analyze_replay.py` (Windows Python often cannot open pure WSL paths like `/home/...`).

---

## Install Python + sc2reader (Windows)

### 1. Install Python 3.9+

1. Download: [python.org/downloads/windows](https://www.python.org/downloads/windows/)
2. Run the installer
3. **Enable** ☑ **Add python.exe to PATH**
4. Install Now

Open a **new** PowerShell window:

```powershell
py -3 --version
# expect 3.9 or higher
where.exe py
where.exe python
```

### 2. Install sc2reader

```powershell
py -3 -m pip install --upgrade pip
py -3 -m pip install sc2reader
```

If `py` is not found:

```powershell
python -m pip install --upgrade pip
python -m pip install sc2reader
```

Verify:

```powershell
py -3 -c "import sc2reader; print('sc2reader OK')"
```

If wheels fail:

```powershell
py -3 -m pip install mpyq pillow
py -3 -m pip install sc2reader
```

### 3. WSL note

If Grok runs inside WSL but SC2 is on Windows:

- Install Python **on Windows**, not only in WSL
- Call Windows Python, e.g.  
  `/mnt/c/Users/<You>/AppData/Local/Programs/Python/Python3X/python.exe`
- Do **not** rely on very old WSL system Python (e.g. 3.5)

More detail: [`references/windows-setup.md`](references/windows-setup.md).

---

## Find your SC2 replay folder

Battle.net StarCraft II stores multiplayer replays under **Documents**, nested by **account** and **character (toon)**.

### Path pattern

```text
%USERPROFILE%\Documents\StarCraft II\Accounts\<AccountId>\<Region-Realm-ToonId>\Replays\Multiplayer\
```

Example shape:

```text
C:\Users\Alex\Documents\StarCraft II\Accounts\
  1234567\
    1-S2-1-987654\          ← NA ladder character (region-realm-toon)
      Replays\
        Multiplayer\        ← ladder / multiplayer .SC2Replay files
        ...
    2-S2-1-111111\          ← another region/character
```

| Segment | Meaning |
|---------|---------|
| `Accounts\<id>` | Battle.net SC2 account folder (numeric) |
| `1-S2-1-…` | **Americas** ladder-style path (`region-realm-toon`) |
| `2-S2-1-…` | **Europe** (common) |
| `3-S2-1-…` | **Korea** (common) |
| `5-S2-1-…` | **China** (common) |
| `Multiplayer\` | Online multiplayer / ladder replays (what this skill uses by default) |

Exact region numbers can vary; treat the folder names as “pick the character you play on.”

### OneDrive / redirected Documents

If **Documents** is backed up by OneDrive, the real path may be:

```text
%USERPROFILE%\OneDrive\Documents\StarCraft II\Accounts\...
```

or:

```text
%USERPROFILE%\OneDrive\StarCraft II\...
```

If the default Documents path is empty, search OneDrive too (commands below).

### File Explorer (manual)

1. Open File Explorer  
2. Paste into the address bar:

   ```text
   %USERPROFILE%\Documents\StarCraft II\Accounts
   ```

3. Open your **numeric account** folder  
4. Open the **character** folder you use for ladder (often one with the most files)  
5. Go to `Replays` → `Multiplayer`  
6. Sort by **Date modified** — newest games are your latest ladder matches  

### PowerShell — list account folders

```powershell
Get-ChildItem "$env:USERPROFILE\Documents\StarCraft II\Accounts" -Directory -ErrorAction SilentlyContinue |
  Select-Object FullName
```

Also try OneDrive:

```powershell
Get-ChildItem "$env:USERPROFILE\OneDrive\Documents\StarCraft II\Accounts" -Directory -ErrorAction SilentlyContinue
Get-ChildItem "$env:USERPROFILE\OneDrive\StarCraft II\Accounts" -Directory -ErrorAction SilentlyContinue
```

### PowerShell — find every Multiplayer folder

```powershell
Get-ChildItem "$env:USERPROFILE\Documents\StarCraft II\Accounts" -Recurse -Directory -Filter Multiplayer -ErrorAction SilentlyContinue |
  Where-Object { $_.FullName -match 'Replays\\Multiplayer$' } |
  Select-Object FullName
```

### PowerShell — newest 10 multiplayer replays (any account)

```powershell
Get-ChildItem "$env:USERPROFILE\Documents\StarCraft II\Accounts\*\*\Replays\Multiplayer\*.SC2Replay" -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 10 Name, LastWriteTime, DirectoryName, Length |
  Format-Table -AutoSize
```

This is the **fastest** way to see which character folder is active (the one with the newest timestamps).

### PowerShell — pick the “main” Multiplayer directory

```powershell
$newest = Get-ChildItem "$env:USERPROFILE\Documents\StarCraft II\Accounts\*\*\Replays\Multiplayer\*.SC2Replay" -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 1

$newest.DirectoryName   # ← set this as your replay folder in SKILL.md
$newest.FullName        # ← path to last game
```

### In-game

1. From the SC2 menu open **Replays** (or History / recent games, depending on UI version)  
2. Confirm games are saving  
3. Options related to **replays** should allow saving multiplayer games (defaults usually save ladder games)

### What this skill looks for

| Request | Behavior |
|---------|----------|
| “Last game” / “last replay” | Newest `*.SC2Replay` in Multiplayer |
| “Last PvT” / “last PvZ” / “last PvP” | Walk newest files until matchup matches |
| Specific map / filename | That file |
| Default | Ladder 1v1 preferred when obvious |

---

## Configure paths for your account

`SKILL.md` may ship with **example paths** (original author’s machine). **Change them** to your own.

### Values to edit in `SKILL.md`

Search for paths like `Documents\StarCraft II\Accounts\...` and set:

| Setting | Your value |
|---------|------------|
| Account / Multiplayer folder | From the PowerShell commands above |
| Local player name | Your in-game name (for “you” vs opponent) |
| `REPLAY.MD` location | e.g. `%USERPROFILE%\REPLAY.MD` or a repo folder |
| `sc2-analyses\` archive | e.g. `%USERPROFILE%\sc2-analyses\` |
| Python executable | e.g. `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` |

### CLI local player flag

```powershell
py -3 .\scripts\analyze_replay.py --replay "D:\path\game.SC2Replay" --local-name "YourName" --json-out $env:TEMP\sc2.json --pretty
```

If you publish this repo, either:

- Replace author-specific defaults with placeholders like `YOUR_USER` / `YOUR_ACCOUNT_ID`, or  
- Document clearly that users must edit `SKILL.md` (recommended).

---

## How to use

### With Grok

1. Finish a ladder game (replay appears under Multiplayer).  
2. In Grok, run:

   ```text
   /sc2-replay
   ```

   or:

   ```text
   Analyze my last replay and save REPLAY.MD
   ```

3. Optional:

   ```text
   Analyze my last PvZ
   Analyze Old Sun Temple LE (10).SC2Replay
   ```

4. Open `REPLAY.MD` and/or the new file under `sc2-analyses\`.

### Typical first-time flow

```text
1. Install Python + sc2reader (above)
2. Confirm Multiplayer folder with PowerShell
3. Install skill under .grok\skills\sc2-replay
4. Edit SKILL.md paths + your player name
5. /sc2-replay
```

---

## Run the parser without Grok (CLI)

Useful for testing or building your own tools.

```powershell
$py = (Get-Command py).Source   # or full path to python.exe
$script = "$env:USERPROFILE\.grok\skills\sc2-replay\scripts\analyze_replay.py"

$rep = Get-ChildItem "$env:USERPROFILE\Documents\StarCraft II\Accounts\*\*\Replays\Multiplayer\*.SC2Replay" |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 1

& py -3 $script --replay $rep.FullName --json-out "$env:TEMP\sc2_replay.json" --pretty --local-name "YourName"
```

Arguments:

| Flag | Description |
|------|-------------|
| `--replay` | Path to `.SC2Replay` (required) |
| `--json-out` | Write structured JSON |
| `--local-name` | Your player name |
| `--pretty` | Indented JSON |

Stdout prints a one-line summary (map, matchup, result, length, patch).

---

## Output files

| File | Purpose |
|------|---------|
| `REPLAY.MD` | Overwritten each run — latest full analysis |
| `sc2-analyses\YYYY-MM-DD_Map_Matchup_win.md` | Kept for history |

Suggested archive naming:

```text
2026-07-12_Old-Sun-Temple-LE_PvT_win.md
2026-07-11_Washout-LE_PvZ_loss.md
```

**Game time vs real time:** reports use **game clock** (`frames / 16`). On Faster speed, wall-clock time is shorter than game time.

---

## Troubleshooting

| Problem | What to try |
|---------|-------------|
| `/sc2-replay` not listed | Skill path wrong; need `SKILL.md` inside `sc2-replay\`; restart Grok |
| `No module named sc2reader` | `py -3 -m pip install sc2reader` on the **same** Python Grok calls |
| SyntaxError / old Python | Install 3.9+; avoid WSL Python 3.5 |
| “Replay not found” / empty Multiplayer | Wrong account/character; check OneDrive Documents; play a game with replays enabled |
| Wrong player analyzed | Set `--local-name` / edit name heuristic in `SKILL.md` |
| Windows Python can’t open script | Put skill under `C:\Users\...\ .grok\skills\sc2-replay\` not only `/home/...` |
| Very slow “find all replays” | Prefer PowerShell `Sort-Object LastWriteTime` over recursive `find` on huge trees |
| OneDrive path | Search under `OneDrive\Documents\StarCraft II` |

### Minimal smoke test

```powershell
$rep = Get-ChildItem "$env:USERPROFILE\Documents\StarCraft II\Accounts\*\*\Replays\Multiplayer\*.SC2Replay" -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending | Select-Object -First 1

if (-not $rep) { Write-Host "No replays found — check Documents / OneDrive paths"; return }

py -3 -c "import sc2reader; r=sc2reader.load_replay(r'$($rep.FullName)', load_level=2); print(r.map_name); print(list(r.players))"
```

---

## Privacy & publishing notes

- **Replays can include your Battle.net name, toon id, and map history.** Don’t commit personal `.SC2Replay` files or filled `REPLAY.MD` archives unless you intend to share them.
- This skill is written with **portable paths** (`%USERPROFILE%`, placeholders). Set your own Multiplayer folder and `--local-name` / `SC2_LOCAL_PLAYER` instead of hardcoding accounts in `SKILL.md`.
- This tool is **unofficial** and not affiliated with Blizzard Entertainment.
- Analysis quality depends on sc2reader support for the current replay protocol/patch.

## Optional local config (not committed)

After install, you may keep a private note or shell profile entries:

```powershell
$env:SC2_LOCAL_PLAYER = "YourInGameName"
$env:SC2_REPLAY_DIR   = "$env:USERPROFILE\Documents\StarCraft II\Accounts\<id>\<toon>\Replays\Multiplayer"
```

Do not commit those values to a public fork.

---

## License

Add your preferred license when you publish (e.g. MIT).  
`sc2reader` is a separate project with its own license—see that package on PyPI/GitHub.

---

## Quick reference card

```text
Replays:  Documents\StarCraft II\Accounts\<id>\<toon>\Replays\Multiplayer\
Install:  py -3 -m pip install sc2reader
Skill:    %USERPROFILE%\.grok\skills\sc2-replay\
Run:      /sc2-replay   or   “analyze my last replay”
Out:      REPLAY.MD  +  sc2-analyses\*.md
```

Find newest replay folder:

```powershell
(Get-ChildItem "$env:USERPROFILE\Documents\StarCraft II\Accounts\*\*\Replays\Multiplayer\*.SC2Replay" |
  Sort-Object LastWriteTime -Descending | Select-Object -First 1).DirectoryName
```
