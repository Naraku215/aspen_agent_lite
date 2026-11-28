# GUI 任务书模板（COM 不可用或必须人工看界面）

优先用 `scripts/aspen_com.py`。只有这几种情况才需要 GUI：

- `inp` 通道不可用，手写 .inp 只能人工导入并另存；
- 交付前要人眼看流程图、检查 GUI 状态栏的“所需输入不完整”；
- COM 整体失效，需要人工确认 Aspen 本身正常。

先问用户能否自己点（通常一两分钟）；用户不方便时，把下面的模板交给具备桌面操作能力的 agent。

## 调用前检查

- 只开一个 Aspen 实例；确认没有脚本占着许可证。多个任务同时要用时，先 `python scripts/aspen_lock.py acquire <任务名> <pid>`，结束后 release。
- 工作目录用纯 ASCII 路径；输入输出都用绝对路径。
- 如果 agent 运行在沙箱里，确认它能读工作目录、能操作桌面；需要提权时先征得用户同意，不要自行提权。
- 明确告诉它：**只做操作和记录，不补造缺失的工程输入。**

## 模板 A：把 .inp 转成 .bkp

```markdown
# 任务：在 Aspen Plus <版本> 中打开 .inp 并另存为 .bkp

只做操作和记录，不改工程内容。

## 文件
- 输入：<绝对路径>\<名>.inp
- 输出：同一文件夹下的 <名>.bkp

## 步骤
1. 找到/启动 Aspen Plus。窗口里若有别的模型：本轮文件则提示保存选“否”；其他模型则停下来说明，不要丢弃。
2. File > Open 打开 .inp（文件类型选 Input Files 或 All Files）。
3. 进入 Properties，点 Retrieve Parameters。
4. 回 Simulation 运行一次。弹出“输入不完整”时，记录缺项，不要编数补上。
5. File > Save As，类型选 Aspen Plus Backup Files (*.bkp)，文件名 <名>.bkp。
6. 关闭 Aspen，释放许可证。

## 回复
- 运行状态（正常 / 带警告 / 有错误 / 输入不完整）；
- Error 原文和所在 block（Warning 不用抄，脚本会读 .his）；
- 生成文件的完整路径；
- 遇到的弹窗原文或异常。
```

## 模板 B：COM 不可用时，完整跑一轮

```markdown
# 任务：在 Aspen Plus <版本> 中打开并运行 .inp

COM 不可用，需要操作桌面完成。只做操作和记录，不改工程内容。

## 文件
- 输入：<绝对路径>\<名>.inp
- 产出放在：<绝对路径>\

## 步骤
1. 找到/启动 Aspen Plus，只开一个实例。窗口里是其他模型时，不保存也不丢弃，停下来说明。
2. File > Open 打开 .inp。
3. 进入 Properties，Retrieve Parameters；查看 Methods > Parameters > Binary Interaction，确认 <需要的参数表> 有数值。
4. 运行（Run/F5）。弹出“输入不完整”时记录缺项，不要编数。
5. 打开 Control Panel，逐条抄下 Error 和 Warning 原文（含 block 名）。
6. 保存：Save As 为 <名>.bkp；Export 为 <名>.rep；有 Summary 时一并导出 .sum。
7. <保持窗口 / 关闭释放许可证>。

## 回复
- 运行状态；
- Error/Warning 原文清单；
- 参数表是否齐全；
- 生成文件的完整路径；
- 异常（弹窗原文、截图位置）。
```

第二轮起在末尾加一段，避免重复抄已知警告：

```markdown
补充：这是第 <N> 轮（本轮改动：<...>）。上一轮警告类型已知，只列新出现的 Error 和与上一轮不同的 Warning。
```

## 拿到回复后

1. 核对它列的文件确实存在，修改时间是本次运行。
2. 读回 .rep 的 PROBLEM STATUS，和它报的运行状态对一遍。
3. 报“没有异常”但文件缺失，或日志在枚举窗口前就失败，视为没跑成，不能当作已运行。
4. 需要继续用 COM 时，确认 Aspen 已关闭、许可证已释放。