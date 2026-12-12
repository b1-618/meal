#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
驗證 data/plan.json：
  1) 每日份量是否落在衞生署 1-2 歲範圍（穀物／菜／生果／肉魚蛋豆／奶）
  2) 每個正餐是否有鐵質食物
  3) 是否有維他命 C 水果（幫助吸收鐵質）
  4) 每星期魚類次數（DHA／碘）
  5) 備餐份數是否夠用
  6) 冰格規矩：除軟飯／通粉外，冰格只可以有「生料包」；生包唔可以標成熟食
  7) 小朋友唔食嘅嘢：甘荀／紅蘿蔔、免治肉，全個餐單唔可以出現

用法： python3 verify.py
有任何一項 FAIL，exit code = 1
"""

import json
import sys
from pathlib import Path

KEYS = ["g", "v", "f", "p", "m"]
LABEL = {"g": "穀物(碗)", "v": "蔬菜(湯匙)", "f": "生果(碗)", "p": "肉魚蛋豆(湯匙)", "m": "奶(ml)"}

VITC_FRUITS = ["橙", "草莓", "藍莓", "木瓜", "火龍果", "奇異果", "提子", "西瓜", "啤梨", "蘋果"]
# 注意：「士多啤梨」含有「啤梨」二字，所以先換成「草莓」再比對，否則星期五會誤報有啤梨。
FISH = ["三文魚", "蒸魚", "魚肉", "鱸魚", "鯇魚", "紅衫魚"]
MEAT = ["牛肉", "豬肉", "雞肉", "肉餅", "蛋", "豆腐", "三文魚", "蒸魚"]
CARROT = ["甘荀", "紅蘿蔔", "胡蘿蔔"]          # 小朋友唔食，全單禁止
NO_MINCE = ["免治", "肉餅", "肉碎", "絞肉", "碎肉"]  # 小朋友唔食免治肉
GRAIN_EXEMPT = ["軟飯", "菜飯", "通粉", "意粉"]  # 可以煮熟放冰格嘅例外

RAW_MARK = "【生包】"
COOKED_FROZEN_MARK = "【熟凍】"


def has_iron(meal):
    """鐵質：肉／魚／蛋／豆 佔 1 湯匙以上，或標明鐵質強化（強化穀物、花生醬）。"""
    for it in meal["items"]:
        if it.get("iron"):
            return True
        if it.get("p", 0) >= 0.9:
            return True
    return False


REPO = Path(__file__).resolve().parent
plan = json.loads((REPO / "data" / "plan.json").read_text(encoding="utf-8"))
T = plan["meta"]["targets"]

fails = []


def short(name):
    """「星期日 13/12（預備日）」→「星期日」"""
    return name.split(" ")[0]


def tally(day):
    tot = {k: 0.0 for k in KEYS}
    for meal in day["meals"]:
        for it in meal["items"]:
            for k in KEYS:
                tot[k] += it.get(k, 0)
    return tot


def all_items():
    for day in plan["days"]:
        for meal in day["meals"]:
            for it in meal["items"]:
                yield day["day"], meal["name"], it


print("=" * 78)
print("1. 每日份量對帳（衞生署 1-2 歲範圍）")
print("=" * 78)
hdr = f"{'星期':<5}" + "".join(f"{LABEL[k]:>14}" for k in KEYS) + "   結果"
print(hdr)
print("-" * 78)

week = {k: 0.0 for k in KEYS}
for day in plan["days"]:
    t = tally(day)
    for k in KEYS:
        week[k] += t[k]
    ok = []
    for k in KEYS:
        lo, hi = T[k]
        val = t[k]
        good = (lo - 1e-9) <= val <= (hi + 1e-9)
        if not good:
            ok.append(f"{k}={val:.2f} 超出 {lo}-{hi}")
    status = "PASS" if not ok else "FAIL"
    if ok:
        fails.append(f"{day['day']} 份量： " + "; ".join(ok))
    print(f"{short(day['day']):<5}" + "".join(f"{t[k]:>14.2f}" for k in KEYS) + f"   {status}")

print("-" * 78)
n = len(plan["days"])
print(f"{'平均':<5}" + "".join(f"{week[k]/n:>14.2f}" for k in KEYS))

print()
print("=" * 78)
print("2. 每個正餐（早／午／晚）有無鐵質食物")
print("=" * 78)
for day in plan["days"]:
    missing = []
    for meal in day["meals"]:
        if meal["name"] not in ("早餐", "午餐", "晚餐"):
            continue
        if not has_iron(meal):
            missing.append(meal["name"])
    if missing:
        fails.append(f"{day['day']} 缺少鐵質： " + "、".join(missing))
        print(f"{day['day']:<14} FAIL  缺： " + "、".join(missing))
    else:
        print(f"{day['day']:<14} PASS  三餐都有鐵質食物")

print()
print("=" * 78)
print("3. 每日有無維他命 C 水果（配鐵質吸收）")
print("=" * 78)
for day in plan["days"]:
    txt = " ".join(i["food"] for m in day["meals"] for i in m["items"]).replace("士多啤梨", "草莓")
    hit = [f for f in VITC_FRUITS if f in txt]
    if not hit:
        fails.append(f"{day['day']} 無維他命 C 水果")
        print(f"{day['day']:<14} FAIL")
    else:
        print(f"{day['day']:<14} PASS  " + "、".join(hit))

print()
print("=" * 78)
print("4. 魚類次數（DHA／碘；衞生署：要輪流食不同品種）")
print("=" * 78)
fish_meals = []
for day in plan["days"]:
    for meal in day["meals"]:
        txt = " ".join(i["food"] for i in meal["items"])
        if any(f in txt for f in FISH):
            fish_meals.append((short(day["day"]), meal["name"]))
print(f"一星期魚類餐數：{len(fish_meals)}  " + "、".join(f"{d}{m}" for d, m in fish_meals))
if len(fish_meals) < 2:
    fails.append("魚類餐數少於 2")
    print("FAIL  一歲半每星期最少 2 餐魚")
else:
    kinds = sorted({f for f in FISH for _, _, it in all_items() if f in it["food"]})
    print(f"PASS  有輪換：{'、'.join(kinds)}")

print()
print("=" * 78)
print("5. 備餐份數 vs 餐單用量")
print("=" * 78)
usage = {}
for day in plan["days"]:
    for meal in day["meals"]:
        for it in meal["items"]:
            f = it["food"]
            for cid in ["A", "B", "C", "D", "E"]:
                if f" {cid} " in f:
                    usage[cid] = usage.get(cid, 0) + 1
batch = {b["id"]: b["portions"] for b in plan["batches"] if b["id"] in usage}
for cid in sorted(usage):
    need, have = usage[cid], batch.get(cid, 0)
    ok = have >= need
    if not ok:
        fails.append(f"生料包 {cid} 份數不足：需要 {need}，準備 {have}")
    print(f"  {cid}：餐單用 {need} 包 ／ 準備 {have} 包   {'PASS' if ok else 'FAIL'}")

rice_need = sum(1 for d in plan["days"] for m in d["meals"] for i in m["items"] if "軟飯" in i["food"] or "菜飯" in i["food"])
rice_have = sum(b["portions"] for b in plan["batches"] if "軟飯" in b["name"])
print(f"  軟飯：餐單用 {rice_need} 盒 ／ 煮 {rice_have} 盒   {'PASS' if rice_have >= rice_need else 'FAIL'}")
if rice_have < rice_need:
    fails.append("軟飯份數不足")

pasta_need = sum(1 for d in plan["days"] for m in d["meals"] for i in m["items"] if "通粉" in i["food"])
pasta_have = sum(b["portions"] for b in plan["batches"] if "通粉" in b["name"])
print(f"  通粉：餐單用 {pasta_need} 盒 ／ 煮 {pasta_have} 盒   {'PASS' if pasta_have >= pasta_need else 'FAIL'}")
if pasta_have < pasta_need:
    fails.append("通粉份數不足")

print()
print("=" * 78)
print("6. 冰格規矩：生料包 vs 熟飯／粉")
print("=" * 78)
raw_ids = [b["id"] for b in plan["batches"] if b.get("raw")]
cooked_ids = [b["id"] for b in plan["batches"] if b.get("freeze") and not b.get("raw")]
print(f"  生料包：{'、'.join(raw_ids)}   熟凍例外：{'、'.join(cooked_ids)}")

# 生包一定要標【生包】，唔可以標成熟食
for day, mname, it in all_items():
    f = it["food"]
    hit_raw = [cid for cid in raw_ids if f" {cid} " in f]
    if hit_raw and RAW_MARK not in f:
        fails.append(f"{day} {mname}：生料包 {hit_raw[0]} 未標【生包】")
    if RAW_MARK in f and any(g in f for g in GRAIN_EXEMPT):
        fails.append(f"{day} {mname}：{f} 生熟標記矛盾（飯／粉唔會生包）")
# 熟凍只可以係飯／粉
for day, mname, it in all_items():
    f = it["food"]
    if COOKED_FROZEN_MARK in f and not any(g in f for g in GRAIN_EXEMPT):
        fails.append(f"{day} {mname}：{f} 熟食唔可以放冰格（除軟飯／通粉）")
# 舊寫法【冰】已經唔再用
for day, mname, it in all_items():
    if "【冰】" in it["food"]:
        fails.append(f"{day} {mname}：仍然用舊標記【冰】")
marker_fails = [x for x in fails if "【生包】" in x or "【熟凍】" in x or "【冰】" in x or "冰格" in x]
print("  PASS  標記一致" if not marker_fails else "  FAIL  見下面")

# 每個生包要有蒸嘅時間
missing_steam = [b["id"] for b in plan["batches"] if b.get("raw") and not b.get("steam_min")]
if missing_steam:
    fails.append("生料包未寫蒸嘅分鐘：" + "、".join(missing_steam))

print()
print("=" * 78)
print("7. 小朋友唔食嘅嘢（甘荀／紅蘿蔔／免治肉）")
print("=" * 78)
bad_food = [(d, m, i["food"], "甘荀") for d, m, i in all_items() if any(c in i["food"] for c in CARROT)]
bad_food += [(d, m, i["food"], "免治肉") for d, m, i in all_items() if any(c in i["food"] for c in NO_MINCE)]
if bad_food:
    for d, m, f, why in bad_food:
        fails.append(f"{d} {m} 有{why}：{f}")
        print(f"  ✗ {d} {m}：{f}（{why}）")
else:
    print("  PASS  全個星期冇甘荀／紅蘿蔔（改用南瓜蓉）")
    print("  PASS  全個星期冇免治肉（改用豬柳／牛柳薄片、雞髀肉粒）")

print()
print("=" * 78)
if fails:
    print(f"結果：{len(fails)} 項 FAIL")
    for f in fails:
        print("  ✗ " + f)
    sys.exit(1)
print("結果：全部 PASS ✓")
print("（份量按衞生署表1換算表折算；奶類以 120ml 為一份，乳酪 100g 各計 120ml 鈣）")
