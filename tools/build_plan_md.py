#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
由 data/plan.json 產生 plan.md，確保餐單文字同驗證數據永遠一致。
用法： python3 tools/build_plan_md.py
"""

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
plan = json.loads((REPO / "data" / "plan.json").read_text(encoding="utf-8"))
T = plan["meta"]["targets"]
KEYS = ["g", "v", "f", "p", "m"]
NAME = {"g": "穀物", "v": "蔬菜", "f": "生果", "p": "肉魚蛋豆", "m": "奶"}

out = []
w = out.append

w("# 一星期餐單")
w("")
w("> 18 個月男孩 ｜ 一日 5 餐（早、上午茶、午、下午茶、晚）＋ 睡前奶")
w("> 份量全部按衞生署《7 日飲食全攻略》表 1 換算表折算。")
w("")
w("## 標記點解")
w("")
w(f"> 呢一版係 {plan['meta'].get('week', '')}。")
w("")
w("| 標記 | 意思 |")
w("|---|---|")
w("| 【生包】 | 冰格拿出嚟嘅**未煮熟料包**（A-E），前一晚放雪櫃解凍，當日蒸 7-9 分鐘 |")
w("| 【熟凍】 | 已經煮熟放冰格嘅**軟飯／通粉**（唯一例外），翻熱即食 |")
w("| 【鮮】 | 當日煮，5-15 分鐘（烚菜、蒸蛋、煮粥） |")
w("")
w("## 七日餐單")
w("")
w("> 肉同魚一律係**生料包**：預備日分好一包一餐生料入冰格，食前一晚落雪櫃解凍，當日蒸熟。")
w("> 咁樣肉唔會翻熱兩次，蒸出嚟嫩，唔會「老」。")
w("")

for day in plan["days"]:
    w(f"### {day['day']}")
    w("")
    w("| 餐 | 內容 |")
    w("|---|---|")
    for meal in day["meals"]:
        items = " ＋ ".join(i["food"] for i in meal["items"])
        w(f"| {meal['name']} | {items} |")
    w("")

w("## 每日總計（自動核對）")
w("")
w("| 星期 | 穀物 | 蔬菜 | 生果 | 肉魚蛋豆 | 奶 | 結果 |")
w("|---|---|---|---|---|---|---|")
w("| 衞生署 1-2 歲建議 | 1-2 碗 | 4-8 湯匙 | ¼-½ 碗 | 2-4 湯匙 | 360-480ml | — |")
for day in plan["days"]:
    tot = {k: 0.0 for k in KEYS}
    for meal in day["meals"]:
        for it in meal["items"]:
            for k in KEYS:
                tot[k] += it.get(k, 0)
    ok = all(T[k][0] - 1e-9 <= tot[k] <= T[k][1] + 1e-9 for k in KEYS)
    w(f"| {day['day']} | {tot['g']:.1f} 碗 | {tot['v']:.0f} 湯匙 | {tot['f']:.2f} 碗 | "
      f"{tot['p']:.1f} 湯匙 | {tot['m']:.0f} ml | {'✓' if ok else '✗'} |")
w("")
w("數字由 `verify.py` 計算，跑 `python3 verify.py` 可以自己核一次。")
w("")
w("## 為甚麼份量咁定")
w("")
w("- **穀物 1.5 碗左右**：衞生署建議 1-2 碗，一日三餐正餐各半碗飯（= 1 碗）＋ 茶點／包（= 半碗）。")
w("- **肉魚蛋豆 3-4 湯匙**：每餐 1-1.5 湯匙，唔會一次過塞太多。")
w("- **蔬菜 5-6 湯匙**：午晚各 2 湯匙，另外 1-2 湯匙混在餸裏。")
w("- **生果 ½ 碗**：上午茶 + 下午茶各 ¼ 碗，分兩次食。")
w("- **奶 360-480ml**：一日 3 次 × 120ml，一歲半要用杯，唔用奶瓶。")
w("- 小朋友食量日日唔同。**先俾少份，食完再添**，唔好一開始就盛一大碗。")
(REPO / "plan.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"plan.md 已產生，{len(out)} 行")
