# 固体与电化学单元设计参考

§5 出现固体处理或电解槽时读本篇。压缩版：选型、端口、关键规定、设计注意。
固体块普遍需要**固体子物流（PSD/颗粒分布）**，由执行侧在 SETUP 定义；设计侧要交代颗粒信息有无。

## 选型速查

| 任务 | 块 | 端口 | 关键规定 |
|---|---|---|---|
| 破碎/研磨 | Crusher | F → P | TYPE（JAW/GYRATORY/CONE/ROLL/HAMMER/IMPACT）、最大粒径或功率 |
| 按粒径分级 | Classifier | F → COARSE / FINES | 切割粒径/切割速度、SHARPNESS、FLUID_SPLIT |
| 结晶 | Crystallizer | F → P（浆料）/ V | MODE、SALT（盐组分）、饱和计算方法；TEMP 或 DUTY、VOL 或 PROD_RATE |
| 造粒 | Granulator | F（喷液+种子+气）→ P / GAS | METHOD、MODEL、GROWTH_MODEL；BED_MASS、MOISTURE、TEMP、PRES |
| 干燥 | Dryer | WET + GAS → DRY / EXGAS | DRYER_TYPE、FLOW_DIR、MOIST_BASIS；TEMP 或 HEATIN、几何 |
| 逆流洗涤（多级） | CCD | F + W → OF / UF | NSTAGE、PRES、TAMB |
| 气固分离（旋风） | Cyclone | F → GAS / SOL | MODEL/MODE/METHOD/TYPE；EFF 或 SOLID_SPLIT、SHARPNESS、几何 |
| 电除尘 | ESP | F → GAS / SOL | TYPE、MODE、MODEL；EFF、SOLID_SPLIT、极板几何 |
| 布袋除尘 | FabFl | F → GAS / SOL | METHOD、MODE；NCELLS、NBAGS、DIAM、AVG_PDROP、FILT_TIME |
| 错流膜过滤 | CfFilter | F → FILT / CONC | TYPE、MODE、MODEL；SOLID_SPLIT、FLUID_SPLIT、通道几何 |
| 离心分离 | Cfuge | F → SOL / LIQ | TYPE（DECANTER/DISC/PUSHER）；SOLID_SPLIT、FLUID_SPLIT、WETNESS |
| 真空/压力过滤 | Filter | F → SOL / FILT | TYPE、MODE、MODEL；SOLID_SPLIT、FLUID_SPLIT、PDROP、CAKE_THICK |
| 水电解制氢 | Electrolyzer | F → ANODE / CATHODE | CELL_TYPE（PEM/Alkaline/SOEC）、NSTACKS、NCELLS；CURRENT 或 POWER |

## 设计注意

- **分离类统一先问「拿什么规定」**：能给出分率/效率/切割粒径的，用分率型规定；不能给的，
  在 §9 明确记为工程假设（例如旋风除尘按 99% 固相回收）。
- **PSD**：破碎、分级、旋风、布袋、离心对颗粒分布敏感。没有 PSD 数据时：
  - 用分率/效率型规定绕过，并在 §9 记录「未建 PSD」；
  - 不要把「未建 PSD」伪装成精确结果。
- **结晶**：SALT 组分必须已在 §2（电解质体系通常配 ELECNRTL）；MODE 决定是否把结晶热计入。
- **干燥**：要同时给干燥介质（GAS）与湿料（WET）；排气露点关系到尾气处理，写进 §9 限制。
- **CCD**：用于矿冶/湿法冶金洗涤，需要固体子物流与洗涤水（W）。
- **Electrolyzer**（V15+）：
  - 碱性电解需电解质物性方法（ELECNRTL 系）；
  - 规定 CURRENT 或 POWER 二选一，给 NSTACKS × NCELLS；
  - 产物为 ANODE（氧）与 CATHODE（氢），H2 纯度是块输出，不需要另行设计净化——
    但下游要不要脱氧/干燥，取决于指标，写进拓扑。
- 固体流程的「收敛不等于正确」体现在：质量/元素守恒与 PSD 闭合要单独核，执行侧五项自查里没有 PSD 项。

## 写进 §5 的模板

| 模块 | 类型 | 物理规定（两项） | Aspen 关键字与参数 | 备注 |
|---|---|---|---|---|
| CY1 | Cyclone | 固相回收率 + 压降 | EFF=0.99, DES_PDROP=0.01 bar | 未建 PSD（§9） |
| EL1 | Electrolyzer | 电流 + 温度 | CELL_TYPE=PEM, NSTACKS=1, NCELLS=100, CURRENT=10000 A, TEMPERATURE=60 C | H2 纯度取块输出 |