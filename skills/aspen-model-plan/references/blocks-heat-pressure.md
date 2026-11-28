# 换热、压力与混合分流设计参考

§5 出现 Heater / HeatX / Compr / Pump / Mixer / FSplit / Valve 时读本篇。

## Heater（加热器 / 冷却器）

- 端口：F(IN) → P(OUT)；可接热流股 HS
- 规定：温度 / 压力 / 热负荷 / 汽相分率中**任选 2**
  - 常用：TEMP + PRES（出口状态直接给死）
  - 绝热：DUTY=0 + PRES
  - 相对规定：可用 DELT（温变）、DEGSUP（过热度）、DEGSUB（过冷度）替代 TEMP
- 设计坑：
  - 超过 2 个规定会过规定报错
  - 接了热流股时，热流股的负荷计入能量平衡；要热流股做唯一热源就把 DUTY=0
  - 冷却到露点以下会让 P 口带液——后面接闪蒸/分离时要意识到这点
- 写进 §5：SPEC_OPT 选哪两个 + 数值；压降写明（零压降就写 PRES=出口绝对压 + 备注）

## HeatX（两股换热器）

- 端口：热侧 H(IN/OUT)、冷侧 C(IN/OUT)——**两侧都必须接**
- 先定计算模式 CALC_MODE：
  - DESIGN：给换热规定（如出口温度、热负荷、最小温差），Aspen 算面积/UA——设计阶段默认
  - RATING / SIMULATION：给面积或 UA，算出口
- 关键参数：VALUE + SPECUN（规定值与单位）、MIN_TAPP（最小温差）、PRES_HOT / PRES_COLD
- 设计坑：
  - 两股温度交叉或最小温差违反 = 热力学不可行，改规定（给负荷或最小温差，让 Aspen 算出口温度）
  - 多股换热器（MHeatX）不在本文档范围，需要时走官方文档
- 写进 §5：CALC_MODE、规定值、最小温差、两侧压降

## Compr（压缩机 / 透平）

- 端口：F(IN) → P(OUT)；可接功流股
- 必填：TYPE（ISENTROPIC / POLYTROPIC / POSITIVE-DIS）+ OPT_SPEC（PRES / TEMP / POWER / PRATIO）
  + 对应出口值 + 效率（ISENTROPIC 用 SEFF；POLYTROPIC / POSITIVE-DIS 用 PEFF；可加 MEFF）
- 设计坑：
  - 效率类型必须匹配 TYPE，否则块不完整
  - 只压缩气体；液体用 Pump
  - 压缩比较大时出口温度可能很高——是否需要级间冷却，是流程综合决定，写进拓扑
- 写进 §5：TYPE、OPT_SPEC、PRES（出口绝对压）、SEFF（0.70–0.80）

## Pump（泵）

- 端口：F(IN) → P(OUT)
- 必填：OPT_SPEC（PRES / DELP / PRATIO / POWER）+ 对应值 + EFF（泵效率）
- 设计坑：只泵液体；气体用 Compr；效率不设默认按 1.0（理想泵），设计要给真实值 0.6–0.8
- 写进 §5：OPT_SPEC、PRES（出口绝对压）、EFF

## Valve（阀）

- 未收录于本参考的文档集；设计只需写「由 P1 降至 P2」与相态要求，
  执行侧用 Aspen 自带帮助/explore 确认具体关键字
- 设计坑：降压可能闪蒸（节流后两相）——下游设备要按两相流处理

## Mixer（混合器）

- 端口：多股 F(IN) → P(OUT)
- 规定：出口压力可选；不给时 Aspen 取最低入口压力
- 设计坑：两股压力差很大时，低压股会「倒灌」——设计时先升压再混合，或接受混合后压力
- 写进 §5：PRES（可选）、备注混合是否绝热

## FSplit（分流器）

- 端口：F(IN) → 多股 P(OUT)
- 规定：各出口 FRAC（0–1），或给某股流量；**留一股不设**作为平衡流
- 设计坑：
  - 分率之和必须为 1（留一股自然满足）
  - 吹扫气就是 FSplit + 一股放空；放空比例影响循环累积，写进 §7 风险
- 写进 §5：每股 FRAC 或流量，标明哪股是平衡流

## 通用

- 热流股 HS 连接的块（Heater/HeatX 等）要把热流股负荷计入 §5 备注或 §6 拓扑。
- 公用工程（冷却水/蒸汽等级）在 §5 备注里给等级与温位，不写具体供应商参数。