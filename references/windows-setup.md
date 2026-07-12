# Windows setup — SC2 replay analysis (sc2reader)

Follow these steps on **Windows** (PowerShell or cmd).  
If you use Grok from **WSL**, still install Python/sc2reader on **Windows**, then call the Windows `python.exe` from WSL.

---

## 1. Install Python 3.9 or newer

1. Open: https://www.python.org/downloads/windows/
2. Download the latest **Python 3.12/3.11/3.10/3.9** Windows installer (64-bit).
3. Run the installer.
4. **Enable** ☑ **Add python.exe to PATH** (bottom of first screen).
5. Click **Install Now**.

### Verify

Open a **new** PowerShell window:

```powershell
py -3 --version
python --version
where.exe py
where.exe python
```

Expected: version **3.9+**.  
If needed, use the full path:

```text
%LOCALAPPDATA%\Programs\Python\Python3X\python.exe
```

(Replace `Python3X` with your installed folder, e.g. `Python312`.)

---

## 2. Install sc2reader

```powershell
py -3 -m pip install --upgrade pip
py -3 -m pip install sc2reader
```

Without the `py` launcher:

```powershell
python -m pip install --upgrade pip
python -m pip install sc2reader
```

Pin to a specific install:

```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m pip install --upgrade pip sc2reader
```

### Verify import

```powershell
py -3 -c "import sc2reader; print('sc2reader OK')"
```

If that fails with missing wheels:

```powershell
py -3 -m pip install mpyq pillow
py -3 -m pip install sc2reader
```

---

## 3. Find your replays

Typical path:

```text
%USERPROFILE%\Documents\StarCraft II\Accounts\<accountId>\<region-realm-toon>\Replays\Multiplayer\
```

List newest 5 (any account/character):

```powershell
Get-ChildItem "$env:USERPROFILE\Documents\StarCraft II\Accounts\*\*\Replays\Multiplayer\*.SC2Replay" -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 5 FullName, LastWriteTime
```

Also try OneDrive if the Documents path is empty:

```powershell
Get-ChildItem "$env:USERPROFILE\OneDrive\Documents\StarCraft II\Accounts\*\*\Replays\Multiplayer\*.SC2Replay" -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 5 FullName, LastWriteTime
```

Print the Multiplayer folder that holds your latest game:

```powershell
$newest = Get-ChildItem "$env:USERPROFILE\Documents\StarCraft II\Accounts\*\*\Replays\Multiplayer\*.SC2Replay" -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 1
$newest.DirectoryName
```

See the main **README.md** for Explorer steps and region/toon folder meanings.

---

## 4. Run the skill helper script

Skill location examples:

```text
%USERPROFILE%\.grok\skills\sc2-replay\scripts\analyze_replay.py
```

### PowerShell

```powershell
$script = "$env:USERPROFILE\.grok\skills\sc2-replay\scripts\analyze_replay.py"

$rep = Get-ChildItem "$env:USERPROFILE\Documents\StarCraft II\Accounts\*\*\Replays\Multiplayer\*.SC2Replay" -ErrorAction SilentlyContinue |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 1

py -3 $script --replay $rep.FullName --local-name "YourInGameName" --json-out "$env:TEMP\sc2_replay.json" --pretty
```

### WSL → Windows Python

```bash
# Adjust <USER> and Python3X
PY="/mnt/c/Users/<USER>/AppData/Local/Programs/Python/Python3X/python.exe"
SCRIPT="/mnt/c/Users/<USER>/.grok/skills/sc2-replay/scripts/analyze_replay.py"
REP='C:\Users\<USER>\Documents\StarCraft II\Accounts\<id>\<toon>\Replays\Multiplayer\YourReplay.SC2Replay'

"$PY" "$SCRIPT" --replay "$REP" --local-name "YourInGameName" --json-out "/mnt/c/Users/<USER>/AppData/Local/Temp/sc2_replay.json" --pretty
```

Optional environment variable:

```powershell
$env:SC2_LOCAL_PLAYER = "YourInGameName"
```

---

## 5. Common errors

| Error | Fix |
|--------|-----|
| `No module named sc2reader` | `py -3 -m pip install sc2reader` on **that** Python binary |
| `SyntaxError` / f-string on 3.5 | Use Python 3.9+; do not use ancient WSL python |
| Replay path not found | Use Windows path `C:\Users\...`; check OneDrive Documents |
| Empty Multiplayer folder | Play a game with replays enabled; check correct account/region folder |
| `PermissionError` writing `REPLAY.MD` | Write to `%USERPROFILE%\REPLAY.MD` or another user-writable path |
| Wrong “you” in analysis | Pass `--local-name` or set `SC2_LOCAL_PLAYER` |

---

## 6. Offline checklist

- [ ] Python 3.9+ installed with PATH (or known full path)
- [ ] `py -3 -c "import sc2reader"` succeeds
- [ ] Can list newest `.SC2Replay` under Multiplayer
- [ ] `analyze_replay.py --replay ... --json-out ...` prints map/matchup/result
- [ ] Grok skill `sc2-replay` available (`/sc2-replay` or `/skills sc2-replay`)
