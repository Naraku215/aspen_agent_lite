# 分离设备设计参考（精馏 / 闪蒸 / 萃取）

§5 出现分离设备时读本篇。设计面信息：端口、规定、必填、设计坑、关键字。

## 选型判据

| 任务 | 用 | 说明 |
|---|---|---|
| 严格精馏/吸收/汽提 | RadFrac | 平衡级（可切速率法） |
| 初筛塔设计（板数/回流比量级） | DSTWU / ConSep / Distl | 简捷法，结果只作设计参考 |
| 气液两相闪蒸 | Flash2 | 最常用 |
| 汽-液-液三相 | Flash3 | 需 LLE 物性 |
| 液液分相（滗析） | Decanter | 无气相产品 |
| 液液萃取（多级） | Extract | 需 LLE 物性 |

## RadFrac（严格精馏）

- 端口：F(IN，可多股) → 塔顶（VD 汽相 / LD 液相）、塔底 B、侧线 SP、水滗析 WD
- 规定：**恰好 2 个操作规定**：回流比 BASIS_RR / 馏出量 BASIS_D / 塔底量 BASIS_B /
  再沸比 BASIS_BR / 冷凝器负荷 QC / 再沸器负荷 QN / D:F / B:F
- 必填：NSTAGE、CONDENSER（TOTAL / PARTIAL-V / PARTIAL-V-L / NONE）、
  REBOILER（KETTLE / THERMOSIPHON / NONE）、FEED_STAGE（每股进料）、PRES1（塔顶压）
- 设计坑（最常踩）：
  - 超过 2 个规定必报错；改规定时先清旧规定
  - TOTAL 冷凝器顶产品走 **LD**；PARTIAL-V 走 **VD**——拓扑里写清哪个口
  - 进料板从塔顶数（冷凝器为第 1 板）；无再沸器（REBOILER=NONE）时底部进料在第 N+1 板
  - 吸收塔/汽提塔（两端都 NONE）底部气体进料在第 N+1 板，放第 N 板会「输入不完整」
  - 不互溶体系（有机-水）必须三相模式 NO_PHASE=3 或自由水选项，且三相模式要求算法 ALGORITHM=STANDARD
    （默认 SUM-RATES 与 VLL 不兼容）；否则不收敛或「COLUMN DRIES UP」
  - 高压分离器来的液相含溶解轻气（C2H4、CO2 等）：塔前加 Flash2 脱气，否则轻气主导馏出、汽提段干涸
  - 纯度指标不得固定 D:F（锁死纯度、RR 失效）；用 Design Spec（目标纯度 + Vary RR 或 D:F）
  - 侧线：SP 端口 + PROD_STAGE / PROD_FLOW / PROD_PHASE；质量平衡 D + 侧线 + B = 进料
- 写进 §5：NSTAGE、CONDENSER/REBOILER、两规定、FEED_STAGE、PRES1；Design Spec 目标与 Vary 对象

## DSTWU（简捷精馏）

- 端口：F(IN) → D(OUT)、B(OUT)
- 必填：LIGHTKEY、HEAVYKEY、RECOVL、RECOVH、PTOP、PBOT；NSTAGE 或 RR 给一个，另一个算
- 用途：设计阶段估板数与回流比；结果交给 RadFrac 严格校核
- 限制：恰好 1 轻 + 1 重关键组分；估算值

## Distl（Edmister 简捷）

- 端口：F(IN) → D(OUT)、B(OUT)
- 必填：NSTAGE、FEED_LOC、RR、D_F、PTOP、PBOT；恒相对挥发度假设
- 用途：极早期筛选，别当交付模型

## ConSep（概念分离器）

- 端口：F(IN) → D(OUT)、B(OUT)
- 必填：SELCOMP1–3、DISTRECO1–3、MOLE_RR、P_SPEC；可选 IPHASE
- 用途：流程综合阶段估分离可行性；概念级

## Flash2（两相闪蒸）

- 端口：F(IN) → V(OUT)、L(OUT)
- 规定：温度 / 压力 / 热负荷 / 汽相分率中**任选 2**
- 常用：T + P（指定出口状态）；P + DUTY（绝热 DUTY=0）
- 设计坑：
  - 规定落在临界点附近或两相不存在区域 → 不收敛；设计时确认 T/P 在露点-泡点之间
  - 对超临界流规定两相闪蒸必然失败
  - 绝热闪蒸不要同时给温度

## Flash3（三相闪蒸）

- 端口：F(IN) → V、L1、L2
- 同 Flash2 的规定规则；需 LLE 物性
- 只在确实存在两个液相时用（水 + 有机）；单液相体系用 Flash2

## Decanter（液液分相）

- 端口：F(IN) → L1、L2；无气相
- 规定：TEMP / PRES / DUTY
- 需 LLE 物性；要汽液液三相用 Flash3

## Extract（液液萃取）

- 端口：F(IN，可多股轻重液相) → L1（萃取相）、L2（萃余相）
- 必填：NSTAGE；两股进料接不同级
- 需 LLE 物性（NRTL/UNIQUAC 且参数是 LLE 集）

## 写进 §5 的模板

| 模块 | 类型 | 物理规定（两项） | Aspen 关键字与参数 | 备注 |
|---|---|---|---|---|
| T1 | RadFrac | 回流比 + 馏出量 | NSTAGE=30, CONDENSER=TOTAL, REBOILER=KETTLE, BASIS_RR=2.5, BASIS_D=50 kmol/hr, FEED_STAGE=15, PRES1=1 bar | 纯度 Design Spec：塔顶 99.5 mol%，Vary RR |