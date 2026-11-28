# 反应器设计参考

§5 出现反应器时读本篇。给的是设计面信息：选型判据、端口、规定、必填、设计坑、关键字。
不写 COM 路径与脚本调用；那些是执行侧自己的事。

## 选型判据

| 你手上的信息 | 用 | 不适用 |
|---|---|---|
| 化学计量 + 转化率（试验/文献/动力学模型算得） | RStoic | 想让模型告诉你转化率 |
| 已知少数反应达到平衡 | REquil | 反应网络不清楚 |
| 只要组分表，求平衡上限 | RGibbs | 动力学控制/淬冷冻结（结果偏乐观） |
| 产物收率分布（裂解、气化、热解） | RYield | 收率应随工况变（RYield 收率是固定输入） |
| 动力学方程与参数，要算体积/停留时间 | RCSTR / RPlug | 没有可信动力学参数 |
| 流化床（气固） | Fluidbed | 无颗粒/床层信息 |

## RStoic（化学计量反应器）

- 端口：F(IN) → P(OUT)
- 规定：温度/压力/热负荷/汽相分率中任选 2（绝热 = 热负荷 0 + 压力）
- 必填：反应表（反应物 COEF 负值、产物 COEF1 正值）、关键反应物 KEY_CID、转化率 CONV；
  也可用 EXTENT（摩尔反应量）代替转化率
- 设计坑：
  - 循环回路内 CONVERSION 按**反应器总进料**（新鲜 + 循环）计转化率，反应量随循环量放大，
    可能吃掉超过投料的反应物；此时改用 EXTENT 固定反应量（需写进 §5 备注与 §9）
  - 转化率来源必须写进 §9（试验/文献/手算/假设）
  - RStoic 用自己的内部化学计量表，不引用外部反应集（外部反应集是 RCSTR/RPlug 的事）

## REquil（平衡反应器）

- 端口：F(IN) → V(OUT)、L(OUT)
- 规定：温度/压力/热负荷/汽相分率任选 2
- 必填：化学计量 COEF/COEF1；可选 DELT（趋近平衡温度）
- 设计坑：低温催化工艺（甲醇合成、重整、变换、FT、加氢）用全平衡会生成大量 CH₄；
  只写目标反应，别把副反应都交给平衡

## RGibbs（吉布斯自由能最小化）

- 端口：F(IN) → P(OUT)
- 规定：温度/压力/热负荷
- 设计坑：
  - 必须**限定可能产物物种**，否则会出现 unrealistic 物种且模型照常收敛
  - 结果是热力学上限，不是预测；淬冷/急冷体系不能拿 RGibbs 当反应器
  - 比 RStoic/REquil 贵，只作上限校核或高温快速平衡
- 推荐：温度 >1500 K 的燃烧/气化可用；与独立平衡计算（Cantera/CEA）对账

## RYield（收率反应器）

- 端口：F(IN) → P(OUT)
- 规定：温度/压力/热负荷/汽相分率
- 必填：摩尔收率表 MOLE_YIELD（单位质量总进料的摩尔收率，Aspen 按质量归一）
- 设计坑：元素守恒要自己核；收率不随温度压力变；热解/气化类要给出完整产物清单（含惰性）

## RCSTR（连续搅拌釜，动力学）

- 端口：F(IN)、VI(IN，气相入口) → P(OUT)
- 规定：热规定 SPEC_OPT（TEMP / DUTY / VFRAC）+ 尺寸规定 SPEC_TYPE（TOT-VOL 或 RES-TIME）
- 必填：VOL 或 RES_TIME；PHASE（V / L / V-L）与 NPHASE 一致；外部反应集 RXN_ID
- 设计坑：动力学参数必须给来源；两相反应要显式 PHASE=V-L；空釜（无反应集）会当混合器

## RPlug（管式活塞流，动力学）

- 端口：F(IN)、C(IN 冷却介质) → P(OUT)、C(OUT)
- 必填：TYPE（ADIABATIC / CONSTANT-T / T-SPEC / COOLANT，**不设块不完整**）、
  LENGTH + DIAM（几何必填）、外部反应集 RXN_ID
- 催化剂（如设 CAT_PRESENT=YES）：BED_VOIDAGE、CAT_RHO（颗粒密度，不是 RHO_CAT）、
  DIA_PART、SPHERICITY
- 设计坑：没有几何与动力学不要选 RPlug；温度模式用 T-SPEC；压降 PDROP 作为输入

## Fluidbed（流化床）

- 端口：GAS(IN)、SOL(IN) → GASOUT(OUT)、SOLOUT(OUT)
- 必填：BED_MASS 或 BED_PDROP；HEIGHT + DIAM；最小流化空隙率、颗粒 Geldart 分类
- 设计坑：需要固体子物流与颗粒性质；动力学/反应配置同 RCSTR/RPlug 的外部反应集

## 写进 §5 的模板

| 模块 | 类型 | 物理规定（两项） | Aspen 关键字与参数 | 备注 |
|---|---|---|---|---|
| REACTOR | RStoic | 压力 + 绝热 | PRES=1 bar, DUTY=0；COEF/COEF1 计量；KEY_CID=PROPENE, CONV=0.9 | 转化率来源见 §9 |

- 反应器表里把化学计量写清（谁减几、谁加几、子物流），不要只写「按反应 1」。
- 反应热由 Aspen 按生成焓自动算；绝热就 DUTY=0，不要另给出口温度。