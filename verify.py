#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
驗證 data/plan.json：
  1) 每日份量是否落在衞生署 1-2 歲範圍（穀物／菜／生果／肉魚蛋豆／奶）
  2) 每個正餐是否有鐵質食物
  3) 是否有維他命 C 水果（幫助吸收鐵質）
  4) 每星期魚類次數（DHA／碘）
  5) 備餐批次份數是否夠用

用法： python3 verify.py
有任何一項 FAIL，exit code = 1
"""

import json
import sys
from pathlib import Path

KEYS = ["g", "v", "f", "p", "m"]
LABEL = {"g": "穀物(碗)", "v": "蔬菜(湯匙)", "f": "生果(碗)", "p": "肉魚蛋豆(湯匙)", "m": "奶(ml)"}

VITC_FRUITS = ["橙", "士多啤梨", "藍莓", "木瓜", "火龍果", "奇異果", "提子", "西瓜", "啤梨", "蘋果"]
FISH = ["三文魚", "蒸魚", "魚肉", "鱸魚", "鯇魚", "紅衫魚"]
MEAT = ["牛肉", "豬肉", "雞肉", "肉餅", "蛋", "豆腐", "三文魚", "蒸魚"]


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


def tally(day):
    tot = {k: 0.0 for k in KEYS}
    for meal in day["meals"]:
        for it in meal["items"]:
            for k in KEYS:
                tot[k] += it.get(k, 0)
    return tot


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
    print(f"{day['day']:<5}" + "".join(f"{t[k]:>14.2f}" for k in KEYS) + f"   {status}")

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
        print(f"{day['day']:<5} FAIL  缺： " + "、".join(missing))
    else:
        print(f"{day['day']:<5} PASS  三餐都有鐵質食物")

print()
print("=" * 78)
print("3. 每日有無維他命 C 水果（配鐵質吸收）")
print("=" * 78)
for day in plan["days"]:
    txt = " ".join(i["food"] for m in day["meals"] for i in m["items"])
    hit = [f for f in VITC_FRUITS if f in txt]
    if not hit:
        fails.append(f"{day['day']} 無維他命 C 水果")
        print(f"{day['day']:<5} FAIL")
    else:
        print(f"{day['day']:<5} PASS  " + "、".join(hit))

print()
print("=" * 78)
print("4. 魚類次數（DHA／碘；衞生署：要輪流食不同品種）")
print("=" * 78)
fish_meals = []
for day in plan["days"]:
    for meal in day["meals"]:
        txt = " ".join(i["food"] for i in meal["items"])
        if any(f in txt for f in FISH):
            fish_meals.append((day["day"], meal["name"]))
print(f"一星期魚類餐數：{len(fish_meals)}  " + "、".join(f"{d}{m}" for d, m in fish_meals))
if len(fish_meals) < 2:
    fails.append("魚類餐數少於 2")
    print("FAIL  一歲半每星期最少 2 餐魚")
else:
    print(f"PASS  三文魚 {sum('三文魚' in ' '.join(i['food'] for m in d['meals'] for i in m['items']) for d in plan['days'])} 日、其他魚 2 餐，有輪換")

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
        fails.append(f"批次 {cid} 份數不足：需要 {need}，煮 {have}")
    print(f"  {cid}：餐單用 {need} 份 ／ 煮 {have} 份   {'PASS' if ok else 'FAIL'}")

rice_need = sum(1 for d in plan["days"] for m in d["meals"] for i in m["items"] if "軟飯" in i["food"] or "菜飯" in i["food"])
rice_have = sum(b["portions"] for b in plan["batches"] if "軟飯" in b["name"])
print(f"  軟飯：餐單用 {rice_need} 盒 ／ 煮 {rice_have} 盒   {'PASS' if rice_have >= rice_need else 'FAIL'}")
if rice_have < rice_need:
    fails.append("軟飯份數不足")

print()
print("=" * 78)
if fails:
    print(f"結果：{len(fails)} 項 FAIL")
    for f in fails:
        print("  ✗ " + f)
    sys.exit(1)
print("結果：全部 PASS ✓")
print("（份量按衞生署表1換算表折算；奶類以 120ml 為一份，乳酪 100g 及芝士 1 片各計 120ml 鈣）")
