# 交付报告（report.md）

> 每个数字都要能回到模型文件或导出的结果文件；"未验证"的事单独列，不要混进结论。

## 1. 一句话结论
这个模型能不能用于 ____（报价/选型/方案对比），依据是什么。

## 2. 模型与运行状态
- 模型文件：`model/work.bkp`（哈希/日期）
- 物性方法：____；Aspen 版本：____
- 运行：完成 / 未完成；原始状态码：____
- 检查结果：`model/audit.json`（`check_model.py`：无 error / 有 WARN：____）

## 3. 物料衡算
| 流股 | 质量流量 (kg/hr) | 温度 (C) | 压力 (bar) | 组成（关键组分 wt%） |
|---|---:|---:|---:|---:|

闭合核对：进 ____ kg/hr，出 ____ kg/hr，相对残差 ____；
元素守恒：____；能量残差：____。

## 4. 设备负荷
| 设备 | 类型 | 负荷 (kW) | 说明 |
|---|---|---:|---|
正号 = 向工艺物料供热；负号 = 从工艺物料取热。

## 5. 关键设计判断
- 进料级/回流比/塔径依据（可行点 vs 最优）；
- 循环/排放的设定；
- 与相似案例的对比（如有）。

## 6. 假设清单
- ____（数值/来源/影响）

## 7. 未验证 / 不能声称
- 例：未做独立 VLE 验证；未做塔板水力学；未做经济优化；某物性参数取自 ____。

## 8. 复现说明
新会话打开 `model/work.bkp`，跑 `python .qoder/skills/aspen-plus-simulation/scripts/check_model.py model/work.bkp --json > model/audit.json` 与 `python .qoder/skills/aspen-plus-simulation/tests/test_offline.py`（需 Aspen 时跑 `tests/selftest_com.py`），
应得到本报告的关键数字（容差 ____）。