#!/usr/bin/env python3
"""Build a curated non-weapon DayZ reference from pinned public DPL scripts.
No game files or automatic discovery; only explicitly reviewed source files.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

REVISION = "806f1085c4f350b96ea2adfb314d16738f634659"
ROOT = "https://github.com/BohemiaInteractive/DayZ-Script-Diff"
BASE = "scripts/4_world/classes/recipes/recipes"
LICENSE_URL = "https://www.bohemia.net/community/licenses/dayz-public-license-dpl"
# class names are selected safe examples; a generic class is never a guarantee of
# availability (the game may also require attributes, attachments, or state).
# The reviewed signature pins every input: changing source requires new review.
MANAGER = "pluginrecipesmanagerbase"
ROWS = [
 ("craftcourierbag","Сумка из мешковины","equipment",[(["BurlapSack"],"Мешок из мешковины"),(["Rope"],"Верёвка")],[("CourierBag","Сумка из мешковины")],[]),
 ("craftimprovisedbag","Самодельный рюкзак","equipment",[(["WoodenStick"],"3 короткие палки"),(["CourierBag"],"Сумка из мешковины")],[("ImprovisedBag","Самодельный рюкзак")],["Сумка должна быть пустой."]),
 ("craftdrysackbag","Рюкзак из гермомешка","equipment",[(["WaterproofBag_ColorBase"],"Гермомешок"),(["Rope"],"Верёвка")],[("DrysackBag_","Рюкзак из гермомешка (цветовой вариант)")],["Гермомешок должен быть пустым; класс результата дополняется цветом."]),
 ("craftleathercourierbag","Меховая сумка","equipment",[(["WildboarPelt"],"Шкура кабана"),(["Rope"],"Верёвка")],[("FurCourierBag","Меховая сумка")],[]),
 ("craftleatherbelt","Кожаный пояс","equipment",[(["LizardPelt"],"Шкура ящерицы"),(["LeatherSewingKit"],"Набор для шитья кожи")],[("LeatherBelt_Lizard","Кожаный пояс")],["Наличие предметов зависит от региона и настроек сервера."]),
 ("craftleatherhippack","Поясная кожаная сумка","equipment",[(["LizardPelt"],"Шкура ящерицы"),(["LeatherSewingKit"],"Набор для шитья кожи")],[("LeatherHippack_Lizard","Поясная кожаная сумка")],["Наличие предметов зависит от региона и настроек сервера."]),
 ("craftleathersack","Кожаный мешок","equipment",[(["TannedLeather"],"Выделанная кожа"),(["LeatherSewingKit"],"Набор для шитья кожи")],[("LeatherSack_Brown","Кожаный мешок")],["Скрипт уменьшает количество кожи и ресурс набора; точное требование зависит от предмета."]),
 ("craftwaterskin","Кожаный бурдюк","food",[(["TannedLeather"],"Выделанная кожа"),(["LeatherSewingKit"],"Набор для шитья кожи")],[("Waterskin_Natural","Бурдюк для воды")],["Создание ёмкости не означает, что она заполнена безопасной водой."]),
 ("craftarmbandrag","Белая нарукавная повязка","equipment",[(["Rag"],"Тряпка"),(["SewingKit"],"Швейный набор")],[("Armband_White","Белая повязка")],[]),
 ("craftwoodencrate","Деревянный ящик","tools",[(["WoodenPlank"],"8 досок"),(["Nail"],"16 гвоздей")],[("WoodenCrate","Деревянный ящик")],[]),
 ("craftfishingrod","Самодельная удочка","food",[(["Rope"],"Верёвка"),(["LongWoodenStick"],"Длинная палка")],[("ImprovisedFishingRod","Самодельная удочка")],["Палка должна быть без вложений; показан один безопасный вариант ингредиента."]),
 ("craftcookingstand","Подставка для готовки","food",[(["WoodenStick"],"2 короткие палки"),(["LongWoodenStick"],"Длинная палка")],[("CookingStand","Подставка для готовки")],["Длинная палка должна быть без вложений."]),
 ("craftwoodenplank","Изготовление досок","tools",[(["WoodenLog"],"Бревно"),(["Hacksaw","HandSaw"],"Ножовка или ручная пила")],[("WoodenPlank","4 доски")],[]),
 ("cutoutpepperseeds","Семена перца","food",[(["GreenBellPepper"],"Перец"),(["KitchenKnife"],"Кухонный нож")],[("PepperSeeds","Семена перца")],["Овощ не должен быть заморожен. Количество семян случайно и зависит от остатка и стадии обработки; может быть нулевым."]),
 ("cutoutpumpkinseeds","Подготовка тыквы","food",[(["Pumpkin"],"Тыква"),(["KitchenKnife"],"Кухонный нож")],[("PumpkinSeeds","Семена тыквы"),("SlicedPumpkin","2 игровых ломтика (количество зависит от состояния и остатка тыквы)")],["Тыква не должна быть заморожена. Количество семян случайно и зависит от стадии обработки; может быть нулевым."]),
 ("cutouttomatoseeds","Семена томата","food",[(["Tomato"],"Помидор"),(["KitchenKnife"],"Кухонный нож")],[("TomatoSeeds","Семена томата")],["Овощ не должен быть заморожен. Количество семян случайно и зависит от остатка и стадии обработки; может быть нулевым."]),
 ("cutoutzucchiniseeds","Семена кабачка","food",[(["Zucchini"],"Кабачок"),(["KitchenKnife"],"Кухонный нож")],[("ZucchiniSeeds","Семена кабачка")],["Овощ не должен быть заморожен. Количество семян случайно и зависит от остатка и стадии обработки; может быть нулевым."]),
 ("peelpotato","Очистка картофеля","food",[(["PotatoSeed"],"Картофель для посадки"),(["KitchenKnife"],"Кухонный нож")],[("Potato","Очищенный картофель")],[]),
 ("opencan","Открытие консервов","food",[(["BakedBeansCan","PeachesCan","TacticalBaconCan","SpaghettiCan","SardinesCan"],"Одна закрытая банка из списка"),(["CanOpener"],"Консервный нож")],[],["Изменяется тип/состояние банки; новый класс выбирается отдельной игровой функцией. Банка не должна быть заморожена."]),
 ("craftrag","Получение тряпок","medical",[(["KitchenKnife"],"Кухонный нож"),(["Inventory_Base"],"Предмет одежды, разрешённый конфигурацией для разрезания")],[("Rag","Тряпки")],["Точное количество зависит от config ragQuantity предмета. Не вся одежда разрешена. Это игровой предмет, не инструкция по реальной медицинской помощи."]),
 ("repairwithsewingkit","Ремонт одежды швейным набором","repair",[(["SewingKit"],"Швейный набор"),(["Inventory_Base"],"Совместимый предмет одежды")],[],["Результат — изменяется существующий предмет. PluginRepairing проверяет совместимость и возможность ремонта крафтом; полный список предметов в этом рецепте не задан."]),
 ("repairwithleathersewingkit","Ремонт кожаной экипировки","repair",[(["LeatherSewingKit"],"Набор для шитья кожи"),(["Inventory_Base"],"Совместимая кожаная экипировка")],[],["Результат — изменяется существующий предмет. Проверка совместимости и расход ресурса выполняется игровым PluginRepairing."]),
 ("repairwithtirekit","Ремонт шины","repair",[(["TireRepairKit"],"Набор ремонта шин"),(["Inventory_Base"],"Совместимая игровая шина")],[],["Результат — изменяется существующий предмет. Допустимость и расход определяются игровым PluginRepairing."]),
]
EXTRA = ["cutoutseeds", MANAGER]
HASHES = {'craftcourierbag': '322d6ea33c577cd9e781b9cb64ffd45d78766d5346fd998d7367903c8b5bac42', 'craftimprovisedbag': 'a45b085039c7a4c0c583add0019efd2645e972a1abb91b15a98b52bd6f2c201e', 'craftdrysackbag': '4068398987e593d62f0c9f6a872f1dc3fcbe1d291f3b7c213093e3735ecb1dd9', 'craftleathercourierbag': 'a91a112d260732a8a13268426a864b310e8036731b1dcade6d10e2bf76893523', 'craftleatherbelt': 'd70681b7ed6f27c99a8e85108276e99e4b2542c4b5762185235094c3546ed1c6', 'craftleatherhippack': 'cec19fe3003e30f55d19a31d9d9af847cf0cbae394ddc7a8e07d85303679ce2c', 'craftleathersack': '9674c9f155b52adebc7f513c53088b89ba269ca71d916c7d7ee20e2d1730a49e', 'craftwaterskin': 'e2d8efa371a373f4a370d0a25ccb28c86d21266d538b1ca7067ef28a78d34861', 'craftarmbandrag': '3e7b71fc0e2b6041dce5ed02a3a432dbdf4bc01b3c6fb50ac7de2b0e0ba39c6d', 'craftwoodencrate': '0868d3813f73440ce65bd376dc903bbb674782c3f24a183a2fb45ef2e2fd1d27', 'craftfishingrod': '51cdd11dd8e893109a9f28cb2e629085162a6a1088baddffb64b40f4af88385d', 'craftcookingstand': '33e65b74849f764d892f76f21e15f184e11141aa201d5051a5d151298f84781b', 'craftwoodenplank': '64f4f2f2bdab95516deac8d0e5bc14b33e376df411b3fdb320865cb162fe03ac', 'cutoutpepperseeds': 'aad2b8067aa892bc49a5775e6cc1e89a058d2118c4d9be3fb1adaf132dc61dd1', 'cutoutpumpkinseeds': '9d88a247edbae52266fd1326a789064cec1978ec1ca1bc4db7329d0513b98967', 'cutouttomatoseeds': 'afed182b9311f30b7b24b9f907ea5978cbc45dc6a392f52229ddada1aa04d3e1', 'cutoutzucchiniseeds': 'f965803a8cd966e1ae676278bc40687539475b25eeec8ba6c66b140ff2923bc9', 'peelpotato': 'e1ed5147e5c91886257436923c573085ebda38cd4b8c2a254b3efa554b120b28', 'opencan': '8e168b37adbdf3aa0f13bc958f15777eeba4bb25f5a59fc64a95862889c7b07d', 'craftrag': '5fba237fac6100e2cd6800d0a7c993e984afd5cdc5102a704530ddad81ab14b0', 'repairwithsewingkit': 'a7dbddba471097b0547775d5413e66df08438d97b59f9d72b840954f590facda', 'repairwithleathersewingkit': '4ee3958f0542144e666b54db0c7eb786683d5e6bcc084072267820a0d9450a06', 'repairwithtirekit': '9e9bcdeea7dd65ad6905865e505f24508be5cec69765bc92c9bb9242ace3ca42', 'cutoutseeds': '9b3f07d46d955877e97e602c50dbc8232091a7bd4b7b8f57a4e47c6cfaeab401', 'pluginrecipesmanagerbase': 'c401fabe75fdcb67040938309af53669998207cc707d9663c907070fffc7df8a'}

def strip_comments(text):
    return re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S)

def parse_recipe(text):
    code = strip_comments(text)
    name = re.search(r"\bclass\s+(\w+)", code)
    if not name:
        raise ValueError("Missing recipe class")
    ingredients = {0: set(), 1: set()}
    for index, cls in re.findall(r'\bInsertIngredient(?:Ex)?\s*\(\s*([01])\s*,\s*"([^"]+)"', code):
        ingredients[int(index)].add(cls)
    results = re.findall(r'\bAddResult\s*\(\s*"([^"]+)"', code)
    return name.group(1), ingredients, results

def build(source_dir):
    sources = {}
    for filename, digest in HASHES.items():
        data = (source_dir / (filename + ".c")).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Unreviewed source revision: {filename}")
        sources[filename] = data.decode("utf-8-sig")
    registry = set(re.findall(r"\bRegisterRecipe\s*\(\s*new\s+(\w+)\s*\)", strip_comments(sources[MANAGER])))
    recipes = []
    for rid,title,category,ingredient_rows,result_rows,notes in ROWS:
        classname, ingredients, results = parse_recipe(sources[rid])
        if classname not in registry:
            raise ValueError(f"Recipe not registered: {classname}")
        if len(ingredient_rows) != 2 or any(not set(cs).issubset(ingredients[i]) for i,(cs,_) in enumerate(ingredient_rows)):
            raise ValueError(f"Ingredient mismatch: {rid}")
        if set(c for c,_ in result_rows) != set(results):
            raise ValueError(f"Result mismatch: {rid}")
        path = f"{BASE}/{rid}.c"
        recipes.append(dict(id=rid,title=title,category=category,
            ingredients=[dict(classes=cs,label=lbl) for cs,lbl in ingredient_rows],
            results=[dict(className=cs,label=lbl) for cs,lbl in result_rows],
            notes=notes,sourcePath=path,sourceUrl=f"{ROOT}/blob/{REVISION}/{path}"))
    return dict(schema="dayz-craft-recipes-v1",gameBuild="1.30.164484",scriptRevision="128487",sourceRevision=REVISION,
                sourceDate="2026-12-15T11:30:32Z",sourceUrl=f"{ROOT}/tree/{REVISION}",
                license="DPL",licenseUrl=LICENSE_URL,
                attribution="© BOHEMIA INTERACTIVE a.s. — DayZ Public License (DPL), non-commercial DayZ-only use. Curated adaptation; unaffiliated.",
                registrationUrl=f"{ROOT}/blob/{REVISION}/{BASE}/{MANAGER}.c",
                recipes=recipes)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True, help="directory with explicitly selected pinned DPL .c files")
    parser.add_argument("--output", type=Path, default=Path("data/craft-recipes.json"))
    args = parser.parse_args()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(build(args.source_dir), ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

if __name__ == "__main__":
    main()
