#!/usr/bin/env python3
"""
热射病风险计算器 (heat-risk)
=============================

输入一个城市名,拉真实气象预报,算出未来 7 天的热射病风险等级。

核心观点:决定热射病的不是气温,是**湿球温度**(Wet-Bulb Temperature)。
人靠出汗散热,湿度越高汗越蒸发不掉。41°C 的干热(吐鲁番)出汗还有用;
35°C + 80% 湿度的桑拿天(武汉),汗蒸发不掉,人体就是一台停了风扇的发动机。

数据与方法(零 API Key,全部真实接口):
  - 地理编码: open-meteo geocoding API(支持中文城市名)
  - 气象预报: open-meteo forecast API(逐小时气温+相对湿度,7 天)
  - 湿球温度: Stull (2011) 经验公式,J. Appl. Meteor. Climatol., 50, 2267-2269
  - 风险分级参考: 湿球温度 35°C 是人类生存理论极限(Sherwood & Huber, PNAS 2010);
    31°C 以上健康年轻人也无法长时间户外活动;28°C 以上户外劳动高危

风险等级(按当日最高湿球温度 Tw):
  Tw >= 31   IV 级 · 极度危险  一切户外活动都危险,包括静止不动
  Tw >= 28   III 级 · 高危     户外劳动/运动有热射病风险,老人儿童室内也需降温
  Tw >= 25   II 级 · 警戒      长时间户外活动需强制补水休息
  Tw >= 22   I 级 · 注意       高危人群(户外工作者/老人/慢病)注意
  Tw <  22   0 级 · 常规       常规防暑即可

用法:
  python3 heatrisk.py 吐鲁番
  python3 heatrisk.py 武汉 --json          # 机器可读输出(给 agent 用)
  python3 heatrisk.py 吐鲁番 武汉 重庆      # 多城市对比

零第三方依赖(纯标准库);国内网络可直连 open-meteo。
"""
import argparse
import json
import math
import sys
import time
import urllib.parse
import urllib.request

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search?name={}&count=1&language=zh&format=json"

# 地理编码库对部分中文城市名没有建索引(如"敦煌"),兜底一份主要城市拼音表。
# agent 调用时也可以直接传拼音(如 Dunhuang),绕开这个问题。
PINYIN_FALLBACK = {
    "敦煌": "Dunhuang", "哈密": "Hami", "酒泉": "Jiuquan", "张掖": "Zhangye",
    "喀什": "Kashgar", "和田": "Hotan", "库尔勒": "Korla", "阿克苏": "Aksu",
    "格尔木": "Golmud", "石嘴山": "Shizuishan", "中卫": "Zhongwei",
    "攀枝花": "Panzhihua", "西双版纳": "Jinghong", "景洪": "Jinghong",
    "三亚": "Sanya", "儋州": "Danzhou", "吐鲁番": "Turpan",
}
FC_URL = ("https://api.open-meteo.com/v1/forecast?latitude={}&longitude={}"
          "&hourly=temperature_2m,relative_humidity_2m&forecast_days=7&timezone=auto")

LEVELS = [
    (31, "IV 级 · 极度危险", "一切户外活动都危险;这是接近人类生理极限的湿热"),
    (28, "III 级 · 高危",   "户外劳动/运动有热射病风险;老人儿童室内也需主动降温"),
    (25, "II 级 · 警戒",    "长时间户外活动需强制补水与遮阳休息"),
    (22, "I 级 · 注意",     "户外工作者/老人/慢病人群需注意"),
    (-99, "0 级 · 常规",    "常规防暑即可"),
]


def fetch_json(url, retries=3):
    req = urllib.request.Request(url, headers={"User-Agent": "heat-risk/1.0"})
    for i in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            if i == retries - 1:
                raise
            time.sleep(2 * (i + 1))


def wet_bulb_stull(t, rh):
    """Stull(2011) 经验公式:由气温 t(°C) 和相对湿度 rh(%) 估算湿球温度(°C)。"""
    return (t * math.atan(0.151977 * math.sqrt(rh + 8.313659))
            + math.atan(t + rh) - math.atan(rh - 1.676331)
            + 0.00391838 * rh ** 1.5 * math.atan(0.023101 * rh)
            - 4.686035)


def grade(tw):
    for th, name, advice in LEVELS:
        if tw >= th:
            return name, advice
    return LEVELS[-1][1], LEVELS[-1][2]


def analyze_city(name):
    g = fetch_json(GEO_URL.format(urllib.parse.quote(name)))
    if not g.get("results") and name in PINYIN_FALLBACK:
        g = fetch_json(GEO_URL.format(urllib.parse.quote(PINYIN_FALLBACK[name])))
    if not g.get("results"):
        raise SystemExit(f"找不到城市:{name}(可尝试传拼音,如 Dunhuang)")
    loc = g["results"][0]
    fc = fetch_json(FC_URL.format(loc["latitude"], loc["longitude"]))
    hh = fc["hourly"]
    days = {}
    for ts, t, rh in zip(hh["time"], hh["temperature_2m"], hh["relative_humidity_2m"]):
        if t is None or rh is None:
            continue
        d = ts[:10]
        tw = wet_bulb_stull(t, rh)
        rec = days.setdefault(d, {"tmax": -99, "tw_max": -99, "rh_at_twmax": None})
        rec["tmax"] = max(rec["tmax"], t)
        if tw > rec["tw_max"]:
            rec["tw_max"] = tw
            rec["rh_at_twmax"] = rh
    out = []
    for d, rec in sorted(days.items()):
        name_, advice = grade(rec["tw_max"])
        out.append(dict(date=d, tmax=round(rec["tmax"], 1),
                        tw_max=round(rec["tw_max"], 1),
                        rh=rec["rh_at_twmax"], level=name_, advice=advice))
    return dict(city=loc["name"], admin=loc.get("admin1", ""),
                lat=loc["latitude"], lon=loc["longitude"], days=out)


def main():
    ap = argparse.ArgumentParser(description="热射病风险计算器(湿球温度版)")
    ap.add_argument("cities", nargs="+", help="城市名(中文即可,支持多个对比)")
    ap.add_argument("--json", action="store_true", help="机器可读输出(给 agent 用)")
    a = ap.parse_args()

    results = []
    for i, c in enumerate(a.cities):
        if i:
            time.sleep(0.6)   # 多城市对比时节流,避免触发限流
        results.append(analyze_city(c))
    if a.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return

    for r in results:
        print(f"\n== {r['city']}({r['admin']}) 未来 7 天热射病风险 ==")
        print(f"{'日期':<12}{'最高气温':>7}{'最高湿球':>7}{'湿度':>5}  风险等级")
        for d in r["days"]:
            print(f"{d['date']:<12}{d['tmax']:>6.1f}°{d['tw_max']:>6.1f}°"
                  f"{d['rh']:>4.0f}%  {d['level']}")
        worst = max(r["days"], key=lambda x: x["tw_max"])
        print(f"最危险的一天:{worst['date']}(湿球 {worst['tw_max']}°C)——{worst['advice']}")

    if len(results) > 1:
        print("\n== 城市对比(按整周最高湿球温度) ==")
        rank = sorted(results,
                      key=lambda r: max(d["tw_max"] for d in r["days"]), reverse=True)
        for r in rank:
            tw = max(d["tw_max"] for d in r["days"])
            tm = max(d["tmax"] for d in r["days"])
            print(f"  {r['city']:<6} 最高气温 {tm:>5.1f}°C | 最高湿球 {tw:>5.1f}°C | "
                  f"{grade(tw)[0]}")
        print("  ↑ 危险程度按湿球温度排,不按气温排——这就是本工具存在的意义")


if __name__ == "__main__":
    main()
