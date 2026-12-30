"""Curated aliases for pinned ADPL-SA Chernarus CE event groups.
Coordinates, raw labels and point order are unchanged.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

REV = "7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
SOURCE_HASHES = {
    "cfgeventspawns.xml": "c90d4ff987c98094a30fc088d8050258ba3d1a82677d97b86c0b466a0af349b8",
    "cfgeventgroups.xml": "8957770d8b5a45c4b10514800ab955a866639b55729fc11ec50730dc4e99f531",
    "db/events.xml": "4089710dfa15515261167dc769206059b426ab9c7a28b06cb3af505195f869a6",
}
COUNTS = {"StaticTrain": 21, "StaticMilitaryConvoy": 23, "StaticPoliceSituation": 39}
ALIASES = {
 "Cherno":"Черногорск","Kamarovo":"Комарово","Komarovo":"Комарово","Kamy":"Камышово",
 "Myshkino":"Мышкино","Petrovka":"Петровка","Prigorodki":"Пригородки","Skalisty":"Скалистый",
 "Svetlo":"Светлоярск","Zvir":"Звир","Dobroe":"Доброе","Electro":"Электрозаводск","Elektro":"Электрозаводск",
 "Nizhnoye":"Нижнее","Rify":"Рифы","Severo":"Североград","Solnichniy":"Солнечный","Soln":"Солнечный",
 "Vavilovo":"Вавилово","Kamenka":"Каменка","Metalurg":"Металлург","Arsenovo":"Арсеново",
 "Balota":"Балота","Kamensk":"Каменск","Lopatino":"Лопатино","Novo":"Новодмитровск",
 "Rogovo":"Рогово","Sinystok":"Синьсток","StarySobor":"Старый Собор","Tulga":"Тулга","Vybor":"Выбор",
 "Dolina":"Долина","Dubrovka":"Дубровка","Grishino":"Гришино","Kumyrna":"Кумырна",
 "GreenMountain":"Зелёная гора","Tisy":"Тисы","Volchiypik":"Волчий пик",
 "Gvozdno":"Гвоздно","Zeleno":"Зеленогорск","Altar":"Алтарь","Berezino":"Березино","Bor":"Бор",
 "Gorka":"Горка","Kozlovka":"Козловка","Krasno":"Красностав","Mogilevka":"Могилёвка",
 "Pogorevka":"Погоревка","Pulkovo":"Пулково","Staroye":"Старое","Stary":"Старый Собор",
 "StaryYar":"Старый Яр","Svergino":"Свергино","ThreeValleys":"Три долины","Topolniki":"Топольники","VMC":"VMC",
}
BUILDINGS = {"Land_Rail_Station_Small":"Малая железнодорожная станция",
             "Land_House_1B01_Pub":"Паб"}
def event_alias(group):
    token = group.rsplit("_", 1)[-1]
    match = re.fullmatch(r"([A-Za-z]+)([0-9]*)", token)
    if not match or match[1] not in ALIASES:
        raise ValueError(f"Unreviewed event locality: {group}")
    return ALIASES[match[1]] + (f" · {match[2]}" if match[2] else "")
def read_verified(root, name):
    raw = (root/name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_HASHES[name]:
        raise ValueError(f"Unreviewed source bytes: {name}")
    return ET.fromstring(raw)
def enrich_points(points, source_dir):
    spawn = read_verified(source_dir,"cfgeventspawns.xml")
    groups = read_verified(source_dir,"cfgeventgroups.xml")
    events = read_verified(source_dir,"db/events.xml")
    active = {e.get("name") for e in events.findall("event") if e.findtext("active")=="1" and e.findtext("position")=="fixed"}
    group_names = Counter(g.get("name") for g in groups.findall("group") if g.findall("child"))
    mapping = {}
    counts = Counter()
    for event in spawn.findall("event"):
        name = event.get("name")
        if name not in COUNTS or name not in active: continue
        for p in event.findall("pos"):
            group = p.get("group")
            if not group or group_names[group] != 1: continue
            key = (name,round(float(p.get("x")),1),round(float(p.get("z")),1))
            if key in mapping: raise ValueError("Duplicate named event base")
            mapping[key] = (group,event_alias(group))
            counts[name] += 1
    if counts != COUNTS: raise ValueError(f"Unexpected named event count: {counts}")
    matches = Counter()
    for p in points:
        key = (p.get("detail"),p["x"],p["z"])
        if p["category"] == "events" and key in mapping:
            group,alias = mapping[key]
            p["eventGroup"] = group
            p["displayLabel"] = p["label"] + " · " + alias
            matches[key] += 1
        if p["label"] in BUILDINGS:
            p["displayLabel"] = BUILDINGS[p["label"]]
    if set(matches)!=set(mapping) or any(v!=1 for v in matches.values()):
        raise ValueError("Named event bases do not match existing point indices one-to-one")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir",type=Path,required=True)
    parser.add_argument("--maps-dir",type=Path,default=Path(__file__).resolve().parents[1]/"public/maps/data")
    args=parser.parse_args()
    map_path=args.maps_dir/"chernarus.json"; compat_path=args.maps_dir/"chernarus-compatibility.json"
    old=map_path.read_bytes(); data=json.loads(old)
    comp=json.loads(compat_path.read_bytes())
    if data["revision"]!=REV or comp["revision"]!=REV or comp["pointDataSha256"]!=hashlib.sha256(old).hexdigest() or comp["pointCount"]!=len(data["points"]): raise ValueError("Incompatible map and loot index")
    enrich_points(data["points"],args.source_dir)
    new=(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n").encode()
    comp["pointDataSha256"]=hashlib.sha256(new).hexdigest()
    map_path.write_bytes(new)
    compat_path.write_text(json.dumps(comp,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
if __name__=="__main__":
    main()
