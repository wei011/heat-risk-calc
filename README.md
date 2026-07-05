# heat-risk-calc · 热射病风险计算器（湿球温度版）

> 2026-07-05 实测：48.2°C 的吐鲁番只是"I 级注意"，36.6°C 的杭州却是"III 级高危"。
> 决定热射病的不是气温，是**湿球温度**。

## 原理

人靠出汗散热。湿度越高，汗越蒸发不掉——35°C + 80% 湿度的"桑拿天"，人体就是一台停了风扇的发动机。湿球温度（气温+湿度的组合指标）35°C 是人类生存理论极限（Sherwood & Huber, PNAS 2010）；31°C 以上健康年轻人也无法长时间户外活动。

本工具：输入城市名 → open-meteo 实时预报（逐小时气温+湿度，7 天）→ Stull(2011) 公式算湿球温度 → 五级风险分级 + 行动建议。

| 湿球温度 | 等级 | 含义 |
|---|---|---|
| ≥31° | IV 级·极度危险 | 一切户外活动都危险 |
| ≥28° | III 级·高危 | 户外劳动/运动有热射病风险 |
| ≥25° | II 级·警戒 | 长时间户外需强制补水休息 |
| ≥22° | I 级·注意 | 户外工作者/老人/慢病注意 |
| <22° | 0 级·常规 | 常规防暑 |

## 快速开始

```bash
python3 heatrisk.py 武汉                    # 单城市 7 天风险
python3 heatrisk.py 吐鲁番 武汉 长沙 杭州    # 多城市危险度排行
python3 heatrisk.py 三亚 --json             # 机器可读（给 agent 用）
```

零第三方依赖（纯标准库）、零 API Key。数据源：open-meteo 地理编码 + 预报接口（免费、免注册）。中文名找不到时传拼音（如 `Dunhuang`）。

## 2026-07-05 实测（19 城，见 results_2026-07-05.txt）

气温榜前三（吐鲁番 48.2°／哈密 45.5°／敦煌 42.0°）在危险榜排**倒数**；
危险榜前三是长沙（38.0°，湿球 29.5°）、杭州、南昌——全是"看起来没那么热"的城市。

## 装进你自己的 AI / Agent（Claude Code skill）

```bash
git clone https://github.com/wei011/heat-risk-calc
mkdir -p ~/.claude/skills/heat-risk
cp heat-risk-calc/skill/SKILL.md heat-risk-calc/heatrisk.py ~/.claude/skills/heat-risk/
```

装完直接问你的 Claude："明天带爸妈去重庆玩，中午能逛街吗？"——它会拉实时预报按湿球温度给建议。其他 agent：注册 `heatrisk.py <城市> --json` 为工具即可。

## 免责

风险提示工具，不是医疗建议。出现热射病症状（高热无汗、意识模糊、抽搐）立即拨打 120。

MIT License
