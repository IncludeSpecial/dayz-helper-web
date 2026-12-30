#!/usr/bin/env python3
"""Build licensed DayZ Central Economy map data and tier overlays.
Requires Python 3, Pillow (WebP), curl. Optional --source-dir caches pinned source files.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from ce_area_flags import AreaFlags, render_tiers
from ce_named_events import enrich_points

REV = "7d5a0298ed1382d36e1d95c86f4b88b981961a5f"
SOURCE = f"https://raw.githubusercontent.com/BohemiaInteractive/DayZ-Central-Economy/{REV}"
REGIONS = {"chernarus": ("chernarusplus", "ChernarusPlus", 15360), "livonia": ("enoch", "Enoch", 12800), "sakhal": ("sakhal", "Sakhal", 15360), "nasdara": ("nasdara", "Nasdara", 16384)}
CATEGORIES = {
    "water": ("Водяные колонки (CE)", "#62cfe7"),
    "fuel": ("Заправочные сооружения (CE)", "#f5a66b"), "water-infra": ("Водная инфраструктура (CE)", "#83bed9"), "landmark": ("Ориентиры: сооружения (CE)", "#e1c39b"),
    "medic": ("Медицина", "#fa6e74"), "police": ("Полиция", "#8ba6e9"), "military": ("Военные", "#d4bd73"), "firefighter": ("Пожарные", "#ed8c5c"),
    "hunting": ("Охотничьи", "#b8d28b"), "industrial": ("Промышленность", "#9d9aab"), "farm": ("Фермы", "#bb9f67"), "town": ("Городские", "#b1c6b5"), "village": ("Деревенские", "#9dc5a5"),
    "coast": ("Прибрежные", "#6dbec8"), "office": ("Офисы", "#b3a5e0"), "school": ("Школы", "#d9bce3"), "prison": ("Тюрьмы", "#a9a9cb"),
    "historical": ("Исторические", "#cdbda7"), "underground": ("Подземные", "#cfb3f0"), "special": ("Особые места", "#f0d7b3"), "wreck": ("Остовы (CE)", "#b2ada6"),
    "vehicles": ("Транспорт: возможный спавн", "#7ee1ba"), "events": ("События: возможный спавн", "#f4b877"), "contamination": ("Заражённые области", "#baed70"), "contamination-event": ("Возможное заражение", "#9fd45c"),
    "fresh": ("Спавн: новый персонаж", "#fbde83"), "hop": ("Спавн: смена сервера", "#e7c8a9"), "travel": ("Спавн: переход между картами", "#ecd1ef"),
    "animal-predator": ("Хищники: территории", "#ff8e9b"), "animal-game": ("Дикие животные: территории", "#dfb57d"), "animal-domestic": ("Домашние животные: территории", "#d6cdb2"), "animal-ambient": ("Мелкие животные: территории", "#c9e6aa"),
}
USAGE = {"Medic":"medic","Police":"police","Military":"military","MilitaryEast":"military","MilitaryWest":"military","Firefighter":"firefighter","Hunting":"hunting","Industrial":"industrial","Farm":"farm","Town":"town","Village":"village","Coast":"coast","Office":"office","School":"school","Prison":"prison","Historical":"historical","Underground":"underground","Lunapark":"special","Special":"special","ContaminatedArea":"special"}
ANIMALS = {
    "Bear": ("Медведь","animal-predator"), "Wolf": ("Волк","animal-predator"), "Dog": ("Собака","animal-predator"),
    "Deer": ("Олень","animal-game"), "RoeDeer": ("Косуля","animal-game"), "Reindeer": ("Северный олень","animal-game"), "WildBoar": ("Кабан","animal-game"), "Mouflon": ("Муфлон","animal-game"),
    "Cow": ("Корова","animal-domestic"), "Goat": ("Коза","animal-domestic"), "Sheep": ("Овца","animal-domestic"), "Pig": ("Свинья","animal-domestic"),
    "AmbientHen": ("Курица","animal-ambient"), "AmbientHare": ("Заяц","animal-ambient"), "AmbientFox": ("Лисица","animal-ambient"), "AmbientLizard": ("Ящерица","animal-ambient"),
}
EVENT_LABELS = {"VehicleCivilianSedan":"Седан", "VehicleSedan02":"Седан 02", "VehicleHatchback02":"Хэтчбек 02", "VehicleOffroadHatchback":"Внедорожный хэтчбек", "VehicleOffroad02":"Внедорожник", "VehicleTruck01":"Грузовик", "VehicleBoat":"Лодка", "VehicleMilitaryBoat":"Военная лодка", "VehicleMotorbike":"Мотоцикл", "StaticHeliCrash":"Крушение вертолёта", "StaticHeliCrashBig":"Крушение большого вертолёта", "StaticMilitaryConvoy":"Военный конвой", "StaticTrain":"Поезд", "StaticPoliceSituation":"Полицейское событие", "StaticContaminatedArea":"Динамическое заражение", "StaticContainerLocked":"Запертый контейнер", "StaticWaterTruck":"Водовоз", "StaticAmbulance":"Скорая помощь", "StaticPoliceCar":"Полицейская машина", "StaticBoatFishing":"Рыбацкая лодка", "StaticBoatMilitary":"Военная лодка", "StaticScientist":"Учёный", "StaticAirplaneCrate":"Ящик самолёта"}

# Readable aliases for explicitly named official CE spawn groups.
# These describe the group vicinity rather than surveyed town coordinates.
SPAWN_ALIASES={
    "WestCherno":"Черногорск · запад", "EastCherno":"Черногорск · восток", "Cherno":"Черногорск",
    "WestElektro":"Электрозаводск · запад", "EastElektro":"Электрозаводск · восток",
    "Kamyshovo":"Камышово", "Solnechny":"Солнечный", "Nizhnee":"Нижнее",
    "SouthBerezino":"Березино · юг", "NorthBerezino":"Березино · север", "Berezino":"Березино",
    "Svetlojarsk":"Светлоярск", "Orlovets":"Орловец", "Balota":"Балота", "Pusta":"Пуста",
    "Olsha":"Ольша", "Dobroye":"Доброе",
    "EastTopolin":"Topolin · Тополин · восток", "WestTopolin":"Topolin · Тополин · запад",
    "Radacz":"Radacz", "EastGliniska":"Gliniska · восток", "WestGliniska":"Gliniska · запад",
    "Brena":"Brena · Брена", "Kolembrody":"Kolembrody",
    "EastGrabin":"Grabin · восток", "WestGrabin":"Grabin · запад", "Grabin":"Grabin",
    "EastStinik":"Stinik · восток", "WestStinik":"Stinik · запад", "Stinik":"Stinik",
    "Sobotka":"Sobotka", "Bielawa":"Bielawa", "Lukow":"Lukow",
}
def spawn_label(mode,name):
    label=CATEGORIES[mode][0]
    detail="Базовая точка генерации"
    if name and name not in {"Zones","AllSpawnpoints"}:
        label += " · " + SPAWN_ALIASES.get(name,name)
        detail += " · группа CE: " + name
    return label,detail


def landmark_kind(name):
    if name.startswith("Land_FuelStation_Build") or name=="Land_Workshop_FuelStation":
        return "fuel","Заправочное сооружение"
    if name=="Land_Water_Station" or name.startswith("Land_WaterTower_"):
        return "water-infra","Водная инфраструктура (не питьевой источник)"
    if name.startswith("Land_Lighthouse"):
        return "landmark","Маяк"
    if name.startswith(("Land_Church","Land_Ruin_Church")):
        return "landmark","Церковь"
    if name.startswith("Land_Chapel"):
        return "landmark","Часовня"
    if name in {"Land_Mosque_Big_Main","Land_Mosque_Big_Side"}:
        return "landmark","Мечеть"
    if name.startswith(("Land_Castle_Bergfrit","Land_Castle_Bastion","Land_Castle_Gate")):
        return "landmark","Замок (сооружение)"
    return None

def build(source_dir, out):
    out.mkdir(parents=True,exist_ok=True)
    for region,(world,ce,size) in REGIONS.items():
        def fetch(file,optional=False):
            p=source_dir/world/file
            url=f"{SOURCE}/dayzOffline.{world}/{file}"
            if not p.exists():
                p.parent.mkdir(parents=True,exist_ok=True)
                result=subprocess.run(["curl","-fLSs","--retry","1","-o",str(p),url])
                if result.returncode:
                    p.unlink(missing_ok=True)
                    if optional: return None
                    raise RuntimeError(url)
            return p
        def xml(file): return ET.parse(fetch(file))
        points=[];seen=set()
        def add(category,x,z,label,detail=None,radius=None):
            x,z=round(float(x),1),round(float(z),1)
            if not (math.isfinite(x) and math.isfinite(z) and 0<=x<=size and 0<=z<=size): return
            key=(category,x,z,label)
            if key in seen:return
            seen.add(key)
            p={"x":x,"z":z,"category":category,"label":label}
            if detail:p["detail"]=detail
            if radius and float(radius)>0:p["radius"]=round(float(radius),1)
            points.append(p)
        prototypes={g.get("name"):g for g in xml("mapgroupproto.xml").findall("group")}
        for g in xml("mapgrouppos.xml").findall("group"):
            name=g.get("name");pos=g.get("pos","").split()
            if len(pos)!=3 or name not in prototypes:continue
            cat={USAGE[u.get("name")] for u in prototypes[name].findall("usage") if u.get("name") in USAGE}
            if name in {"Land_Misc_Well_Pump_Blue","Land_Misc_Well_Pump_Yellow"}: add("water",pos[0],pos[2],"Водяная колонка",name)
            if name.startswith("Land_Wreck_"):add("wreck",pos[0],pos[2],name)
            for c in sorted(cat):add(c,pos[0],pos[2],name)
        active={e.get("name") for e in xml("db/events.xml").findall("event") if e.findtext("active")=="1"}
        for e in xml("cfgeventspawns.xml").findall("event"):
            name=e.get("name","")
            if name not in active or not name.startswith(("Vehicle","Static")):continue
            cat="vehicles" if name.startswith("Vehicle") else "contamination-event" if name=="StaticContaminatedArea" else "events"
            for pos in e.findall("pos"):
                if pos.get("x") and pos.get("z"):add(cat,pos.get("x"),pos.get("z"),EVENT_LABELS.get(name,name),name)
        for mode in xml("cfgplayerspawnpoints.xml").getroot():
            if mode.tag not in {"fresh","hop","travel"}:continue
            # Preserve the official spawn group name for searchable vicinity,
            # never claim an exact settlement centre.
            group_names={id(pos):g.get("name") for g in mode.findall(".//group") for pos in g.findall(".//pos")}
            for pos in mode.findall(".//pos"):
                if not pos.get("x") or not pos.get("z"):continue
                label,detail=spawn_label(mode.tag,group_names.get(id(pos)))
                add(mode.tag,pos.get("x"),pos.get("z"),label,detail)
        effect=fetch("cfgEffectArea.json",optional=True)
        if effect:
            for a in json.loads(effect.read_text()).get("Areas",[]):
                d=a.get("Data",{});pos=d.get("Pos",[])
                if a.get("Type")=="ContaminatedArea_Static" and len(pos)==3:add("contamination",pos[0],pos[2],a.get("AreaName","Заражённая область"),"Статическая зона",d.get("Radius"))
        for t in xml("cfgenvironment.xml").findall(".//territory"):
            name=t.get("name")
            if name not in ANIMALS or t.get("type") not in {"Herd","Ambient"}:continue
            label,category=ANIMALS[name]
            for f in t.findall("file"):
                ref=f.get("usable","")
                if not ref.endswith("_territories"):continue
                for zone in xml("env/"+ref+".xml").findall(".//zone"):
                    if zone.get("x") and zone.get("z"):add(category,zone.get("x"),zone.get("z"),label,zone.get("name"),zone.get("r"))
        # Exact additional landmark class names from the official CE placement
        # export. Append after normal points to preserve sourceIndex order.
        for g in xml("mapgrouppos.xml").findall("group"):
            name=g.get("name","");pos=g.get("pos","").split()
            kind=landmark_kind(name)
            if kind and len(pos)==3:add(kind[0],pos[0],pos[2],kind[1],name)
        limits=xml("cfglimitsdefinition.xml")
        usage_keys=[u.get("name") for u in limits.findall("usageflags/usage")]
        tier_keys=[v.get("name") for v in limits.findall("valueflags/value")]
        image_path=out/f"{region}-tiers.webp"
        with AreaFlags(fetch("areaflags.map"),size,usage_keys,tier_keys) as flags:
            legend=render_tiers(flags,image_path)
        if region=="chernarus":
            fetch("cfgeventgroups.xml")
            enrich_points(points,source_dir/world)
        counts=Counter(p["category"] for p in points)
        categories=[{"id":k,"label":v[0],"color":v[1],"count":counts[k]} for k,v in CATEGORIES.items() if counts[k]]
        data={"revision":REV,"categories":categories,"points":points,"tierOverlay":{"url":f"/maps/data/{region}-tiers.webp","legend":legend}}
        dest=out/(region+".json");dest.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
        print(region,len(points),len(categories),dest.stat().st_size,image_path.stat().st_size)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-dir",type=Path)
    parser.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[1]/"public/maps/data")
    args=parser.parse_args()
    if args.source_dir:build(args.source_dir,args.output)
    else:
        with tempfile.TemporaryDirectory() as d:build(Path(d),args.output)
