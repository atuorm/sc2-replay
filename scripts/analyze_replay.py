#!/usr/bin/env python3
"""
SC2 replay → structured JSON for coaching analysis (sc2reader).

Usage:
  python analyze_replay.py --replay "C:\\path\\to\\file.SC2Replay" --json-out out.json
  python analyze_replay.py --replay file.SC2Replay --local-name YourName

Environment:
  SC2_LOCAL_PLAYER  Fallback local player name if --local-name is omitted
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional


def _safe_apm(player) -> Optional[float]:
    try:
        return float(player.avg_apm) if getattr(player, "avg_apm", None) is not None else None
    except Exception:
        return None


def _owner_name(event, players_by_pid) -> str:
    pid = getattr(event, "control_pid", None)
    if pid in players_by_pid:
        return players_by_pid[pid]
    pl = getattr(event, "player", None)
    if pl is not None and getattr(pl, "name", None):
        return pl.name
    return "?"


def _skip_unit(name: str) -> bool:
    if not name:
        return True
    if name.startswith("Beacon") or name.startswith("Reward") or name.startswith("Spray"):
        return True
    if name in {
        "Larva",
        "Egg",
        "AdeptPhaseShift",
        "MULE",
        "Interceptor",
        "Broodling",
        "Changeling",
        "ChangelingZealot",
        "KD8Charge",
        "AutoTurret",
        "Locust",
        "LocustMP",
    }:
        return True
    if any(
        x in name
        for x in (
            "CreepTumor",
            "Mineral",
            "Vespene",
            "ForceField",
            "Destructible",
            "AccelerationZone",
            "Collapsible",
            "XelNaga",
            "Purifier",
            "Unbuildable",
            "LabMineral",
            "RichMineral",
        )
    ):
        return True
    return False


def analyze(path: str, local_name: Optional[str] = None) -> Dict[str, Any]:
    try:
        import sc2reader
        from sc2reader.engine.plugins import APMTracker
    except ImportError as e:
        raise SystemExit(
            "sc2reader is not installed for this Python.\n"
            "Windows PowerShell:\n"
            "  py -3 -m pip install sc2reader\n"
            f"Detail: {e}"
        )

    sc2reader.engine.register_plugin(APMTracker())
    replay = sc2reader.load_replay(path, load_map=False, load_level=4)

    players = []
    players_by_pid = {}
    for p in replay.players:
        players_by_pid[p.pid] = p.name
        players.append(
            {
                "pid": p.pid,
                "name": p.name,
                "race": str(p.play_race),
                "pick_race": str(getattr(p, "pick_race", "")),
                "result": str(p.result),
                "team": p.team_id,
                "apm": _safe_apm(p),
                "toon_id": getattr(p, "toon_id", None),
                "is_human": bool(getattr(p, "is_human", True)),
            }
        )

    # Local player: explicit name → env SC2_LOCAL_PLAYER → first human → first player
    local = None
    name_hint = (local_name or os.environ.get("SC2_LOCAL_PLAYER") or "").strip()
    if name_hint:
        for p in players:
            if p["name"].lower() == name_hint.lower():
                local = p
                break
    if local is None:
        for p in players:
            if p.get("is_human"):
                local = p
                break
    if local is None and players:
        local = players[0]

    game_secs = replay.frames / 16.0 if replay.frames else 0.0

    # Production
    production = {}
    for p in replay.players:
        born = Counter()
        init = Counter()
        for e in replay.events:
            if e.name == "UnitBornEvent" and getattr(e, "control_pid", None) == p.pid:
                ut = e.unit_type_name
                if _skip_unit(ut) or ut.startswith("Beacon"):
                    continue
                born[ut] += 1
            if e.name == "UnitInitEvent" and getattr(e, "control_pid", None) == p.pid:
                ut = e.unit_type_name
                if _skip_unit(ut):
                    continue
                init[ut] += 1
        production[p.name] = {
            "born": dict(born.most_common(50)),
            "init": dict(init.most_common(50)),
        }

    # Upgrades (gameplay only)
    upgrades = []
    for e in replay.events:
        if e.name != "UpgradeCompleteEvent" or not e.player:
            continue
        u = e.upgrade_type_name
        if u.startswith("Reward") or u.startswith("Spray"):
            continue
        upgrades.append(
            {
                "second": e.second,
                "time": f"{e.second // 60}:{e.second % 60:02d}",
                "player": e.player.name,
                "upgrade": u,
            }
        )

    # Tech / building / key unit timeline
    major = {
        "Nexus",
        "CommandCenter",
        "OrbitalCommand",
        "PlanetaryFortress",
        "Hatchery",
        "Lair",
        "Hive",
        "Gateway",
        "WarpGate",
        "CyberneticsCore",
        "RoboticsFacility",
        "RoboticsBay",
        "TwilightCouncil",
        "TemplarArchive",
        "DarkShrine",
        "Stargate",
        "FleetBeacon",
        "Forge",
        "PhotonCannon",
        "ShieldBattery",
        "Assimilator",
        "Pylon",
        "Barracks",
        "Factory",
        "Starport",
        "EngineeringBay",
        "Armory",
        "GhostAcademy",
        "FusionCore",
        "Bunker",
        "MissileTurret",
        "SensorTower",
        "Refinery",
        "SupplyDepot",
        "SpawningPool",
        "RoachWarren",
        "Spire",
        "GreaterSpire",
        "HydraliskDen",
        "InfestationPit",
        "EvolutionChamber",
        "NydusNetwork",
        "UltraliskCavern",
        "SporeCrawler",
        "SpineCrawler",
        "Extractor",
        "Zealot",
        "Stalker",
        "Adept",
        "Sentry",
        "Immortal",
        "Colossus",
        "Disruptor",
        "Observer",
        "WarpPrism",
        "VoidRay",
        "Phoenix",
        "Oracle",
        "Tempest",
        "Carrier",
        "HighTemplar",
        "DarkTemplar",
        "Archon",
        "Mothership",
        "Marine",
        "Marauder",
        "Reaper",
        "Ghost",
        "Hellion",
        "WidowMine",
        "SiegeTank",
        "Thor",
        "Medivac",
        "Viking",
        "VikingFighter",
        "Liberator",
        "Banshee",
        "Raven",
        "Battlecruiser",
        "Cyclone",
        "Zergling",
        "Baneling",
        "Roach",
        "Ravager",
        "Hydralisk",
        "Lurker",
        "Mutalisk",
        "Corruptor",
        "BroodLord",
        "Ultralisk",
        "Infestor",
        "Viper",
        "SwarmHost",
        "Queen",
        "Overlord",
        "Overseer",
    }

    timeline = []
    for e in replay.events:
        if e.name not in ("UnitInitEvent", "UnitBornEvent", "UpgradeCompleteEvent"):
            continue
        ut = getattr(e, "unit_type_name", None) or getattr(e, "upgrade_type_name", None)
        if not ut or _skip_unit(ut):
            continue
        if e.name == "UpgradeCompleteEvent":
            if ut.startswith("Reward") or ut.startswith("Spray"):
                continue
            kind = "UPG"
        elif e.name == "UnitInitEvent":
            kind = "START"
            if ut not in major and ut not in (
                "Zealot",
                "Stalker",
                "Adept",
                "HighTemplar",
                "DarkTemplar",
                "Archon",
                "Sentry",
            ):
                # still keep buildings in major only
                if ut not in major:
                    continue
        else:
            kind = "BORN"
            if ut in ("Probe", "SCV", "Drone", "Marine", "Zergling") and e.second > 180:
                continue
            if ut not in major and ut not in ("Probe", "SCV", "Drone", "Reaper", "Adept", "Stalker"):
                if e.second > 120:
                    continue
        owner = _owner_name(e, players_by_pid)
        if e.name == "UpgradeCompleteEvent" and e.player:
            owner = e.player.name
        timeline.append(
            {
                "second": e.second,
                "time": f"{e.second // 60}:{e.second % 60:02d}",
                "player": owner,
                "kind": kind,
                "unit": ut,
            }
        )

    # Losses
    losses_by_minute: Dict[int, Dict[str, Counter]] = defaultdict(lambda: defaultdict(Counter))
    worker_deaths = []
    total_losses = defaultdict(Counter)
    for e in replay.events:
        if e.name != "UnitDiedEvent" or not e.unit or not e.unit.owner:
            continue
        uname = e.unit.name
        if _skip_unit(uname):
            continue
        owner = e.unit.owner.name
        losses_by_minute[e.second // 60][owner][uname] += 1
        total_losses[owner][uname] += 1
        if uname in ("Probe", "SCV", "Drone"):
            killer = None
            if e.killing_unit and e.killing_unit.owner:
                killer = f"{e.killing_unit.owner.name}:{e.killing_unit.name}"
            worker_deaths.append(
                {
                    "second": e.second,
                    "time": f"{e.second // 60}:{e.second % 60:02d}",
                    "owner": owner,
                    "unit": uname,
                    "killer": killer,
                }
            )

    losses_out = {}
    for m in sorted(losses_by_minute):
        losses_out[str(m)] = {
            pl: dict(c) for pl, c in losses_by_minute[m].items()
        }

    # Abilities (interesting)
    ability_counts = {}
    boring = {"Attack", "Move", "Stop", "Patrol", "HoldPosition", "RightClick"}
    for p in replay.players:
        cnt = Counter()
        for e in replay.events:
            if getattr(e, "player", None) is p and getattr(e, "ability_name", None):
                an = e.ability_name
                if an in boring or (an and an.startswith("Rally")):
                    continue
                cnt[an] += 1
        ability_counts[p.name] = dict(cnt.most_common(40))

    # Leaves / chat
    leaves = []
    for e in replay.events:
        if e.name == "PlayerLeaveEvent":
            leaves.append(
                {
                    "second": e.second,
                    "time": f"{e.second // 60}:{e.second % 60:02d}",
                    "player": str(e.player),
                }
            )

    chat = []
    for e in replay.events:
        if e.name == "ChatEvent":
            chat.append(
                {
                    "second": e.second,
                    "time": f"{e.second // 60}:{e.second % 60:02d}",
                    "player": str(getattr(e, "player", "")),
                    "message": getattr(e, "message", None) or getattr(e, "text", None),
                }
            )

    # Matchup string
    races = []
    for p in sorted(players, key=lambda x: x["team"]):
        r = (p["race"] or "?")[0].upper()
        races.append(r)
    matchup = "v".join(races) if len(races) == 2 else "v".join(races)

    winner_name = None
    if replay.winner:
        try:
            winner_name = ", ".join(pl.name for pl in replay.winner.players)
        except Exception:
            winner_name = str(replay.winner)

    return {
        "meta": {
            "path": path,
            "map": replay.map_name,
            "date": str(replay.date),
            "frames": replay.frames,
            "game_seconds": game_secs,
            "game_length": f"{int(game_secs) // 60}:{int(game_secs) % 60:02d}",
            "real_length": str(replay.length),
            "build": getattr(replay, "build", None),
            "release": getattr(replay, "release_string", None),
            "category": str(getattr(replay, "category", "")),
            "is_ladder": bool(getattr(replay, "is_ladder", False)),
            "type": str(getattr(replay, "type", "")),
            "matchup": matchup,
            "winner": winner_name,
            "local_player": local["name"] if local else None,
            "local_result": local["result"] if local else None,
        },
        "players": players,
        "production": production,
        "upgrades": upgrades,
        "timeline": timeline[:500],
        "losses_by_minute": losses_out,
        "total_losses": {k: dict(v.most_common(40)) for k, v in total_losses.items()},
        "worker_deaths": worker_deaths,
        "worker_death_totals": {
            name: sum(1 for w in worker_deaths if w["owner"] == name)
            for name in {w["owner"] for w in worker_deaths}
        },
        "abilities": ability_counts,
        "leaves": leaves,
        "chat": chat,
        "generated_at": datetime.utcnow().isoformat() + "Z",
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Analyze an SC2 replay to JSON")
    parser.add_argument("--replay", required=True, help="Path to .SC2Replay")
    parser.add_argument("--json-out", help="Write JSON to this path")
    parser.add_argument(
        "--local-name",
        help="Local player in-game name (else env SC2_LOCAL_PLAYER, else first human)",
    )
    parser.add_argument("--pretty", action="store_true", help="Indent JSON")
    args = parser.parse_args(argv)

    data = analyze(args.replay, local_name=args.local_name)
    text = json.dumps(data, indent=2 if args.pretty else None, default=str)

    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"Wrote {args.json_out}", file=sys.stderr)
        # brief stdout summary
        m = data["meta"]
        print(
            f"{m.get('map')} | {m.get('matchup')} | {m.get('local_player')} "
            f"{m.get('local_result')} | {m.get('game_length')} | {m.get('release')}"
        )
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
