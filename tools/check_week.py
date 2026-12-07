#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
驗證 data/this-week.json（臨時版：星期二、三）：
  1) 每日份量是否落在衞生署 1-2 歲範圍
  2) 每個正餐（早／午／晚）有無鐵質食物
  3) 每日有無維他命 C 水果

用法： python3 tools/check_week.py [data/this-week.json]
有任何一項 FAIL，exit code = 1
"""

import json
import sys
from pathlib import Path

KEYS = ["g", "v", "f", "p", "m"]
LABEL = {"g": "穀物(碗)", "v": "蔬菜(湯匙)", "f": "生果(碗)", "p": "肉魚蛋豆(湯匙)", "m": "奶(ml)"}

VITC_FRUITS = ["橙", "士多啤梨", "藍莓", "木瓜", "火龍果", "奇異果", "提子", "西瓜", "啤梨", "蘋果"]

REPO = Path(__file__).resolve().parent.parent
path = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "data" / "this-week.json"
data = json.loads(path.read_text(encoding="utf-8"))
T = data["meta"]["targets"]

fails = []


def tally(day):
    tot = {k: 0.0 for k in KEYS}
    for meal in day["meals"]:
        for it in meal["items"]:
            for k in KEYS:
                tot[k] += it.get(k, 0)
    return tot


def has_iron(meal):
    for it in meal["items"]:
        if it.get("iron") or it.get("p", 0) >= 0.9:
            return True
    return False


print("=" * 80)
print(f"檔案：{path.name}   {data['meta'].get('week_of', '')}")
print("=" * 80)
print("1. 每日份量對帳（衞生署 1-2 歲範圍）")
print("-" * 80)
print(f"{'星期':<5}" + "".join(f"{LABEL[k]:>14}" for k in KEYS) + "   結果")
for day in data["days"]:
    t = tally(day)
    bad = []
    for k in KEYS:
        lo, hi = T[k]
        if not (lo - 1e-9 <= t[k] <= hi + 1e-9):
            bad.append(f"{k}={t[k]:.2f} 超出 {lo}-{hi}")
    if bad:
        fails.append(f"{day['day']} 份量： " + "; ".join(bad))
    print(f"{day['day']:<5}" + "".join(f"{t[k]:>14.2f}" for k in KEYS) + f"   {'PASS' if not bad else 'FAIL'}")

print()
print("2. 每個正餐有無鐵質食物")
print("-" * 80)
warns = []
for day in data["days"]:
    for meal in day["meals"]:
        if meal["name"] not in ("早餐", "午餐", "晚餐"):
            continue
        if has_iron(meal):
            print(f"{day['day']:<5} {meal['name']}  PASS")
        elif meal.get("iron_waiver"):
            warns.append(f"{day['day']}{meal['name']}：{meal['iron_waiver']}")
            print(f"{day['day']:<5} {meal['name']}  WAIVED（已聲明：{meal['iron_waiver']}）")
        else:
            fails.append(f"{day['day']} {meal['name']} 缺少鐵質")
            print(f"{day['day']:<5} {meal['name']}  FAIL  無鐵質")

print()
print("3. 每日有無維他命 C 水果")
print("-" * 80)
for day in data["days"]:
    txt = " ".join(i["food"] for m in day["meals"] for i in m["items"])
    hit = [f for f in VITC_FRUITS if f in txt]
    if not hit:
        fails.append(f"{day['day']} 無維他命 C 水果")
    print(f"{day['day']:<5} {'PASS  ' + '、'.join(hit) if hit else 'FAIL'}")

print()
print("=" * 80)
if warns:
    print("聲明豁免（唔算 FAIL，但一日要由其他餐補返）：")
    for w in warns:
        print("  ! " + w)
    print()
if fails:
    print(f"結果：{len(fails)} 項 FAIL")
    for f in fails:
        print("  ✗ " + f)
    sys.exit(1)
print("結果：全部 PASS ✓")
print("（份量按衞生署表1換算表折算；1 湯匙肉 ≈ 20g、半隻全蛋 = 1 湯匙）")
