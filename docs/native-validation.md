# Vensim PLE 原生运行验收

验收日期：2026-07-20。

## 环境与对象

- 软件：Vensim PLE 10.5.1 for macOS
- 应用路径：`/Applications/VensimPLE.app`
- 规格：`examples/market_adoption.json`
- 生成模型：`examples/market_adoption.mdl`
- 生成预览：`examples/market_adoption.svg`

本次验收使用仓库自己的命令重新生成、审计、渲染并打开模型：

```bash
uv run python -m vensim_mcp.cli generate examples/market_adoption.json \
  --output examples/market_adoption.mdl
uv run python -m vensim_mcp.cli validate examples/market_adoption.mdl
uv run python -m vensim_mcp.cli render examples/market_adoption.mdl \
  --output examples/market_adoption.svg
uv run python -m vensim_mcp.cli open examples/market_adoption.mdl
```

## 1. 模型在 Vensim 中实际打开

截图显示 Vensim PLE 标题栏中的 `market_adoption.mdl`、库存—流率骨架、信息箭头和全部变量。节点之间没有可见重叠；无障碍连接保持直线，需要绕开节点或物理骨架的连接使用弧线。

![Generated model opened in Vensim PLE](images/vensim-native-model.png)

## 2. Model Check

在原生菜单执行 `Model > Check Model`，Vensim 返回 `Model is OK.`。

![Vensim Model Check passed](images/vensim-model-check.png)

## 3. Units Check

在原生菜单执行 `Model > Units Check`，Vensim 返回 `Units are OK`。

![Vensim Units Check passed](images/vensim-units-check.png)

## 4. SyntheSim

执行 `Simulation > Start SyntheSim` 后，五个常量均显示滑杆，库存、流率和辅助变量显示蓝色仿真曲线。这证明模型不只是可解析文本，而是已进入 Vensim 的交互式仿真状态。

![SyntheSim running](images/vensim-synthesim.png)

## 自动布局审计结果

对本次最终模型执行静态审计得到：

| 指标 | 结果 |
|---|---:|
| 方程 | 15 |
| Sketch 对象 | 16 |
| 信息连接 | 13 |
| 物理管道 | 4 |
| 节点/标签重叠 | 0 |
| 路线穿过无关节点 | 0 |
| 信息连接之间的交叉 | 7 |
| 涉及物理管道的交叉 | 4 |

交叉数没有被包装成零：这个单 View 同时表达获取、流失、口碑和剩余市场反馈，部分拓扑交叉仍存在。路由器的取舍是先保证不穿节点和标签，再减少交叉，最后控制弧度；如果模型规模继续扩大，建议按子系统拆分 View。

## 能力边界

- PLE 验证了原生打开、Model Check、Units Check 和交互式 SyntheSim。
- PLE 不提供 DSS 的 `.cmd` 无头批处理能力；仓库不会把“能打开”表述成“可无头运行”。
- `.3vmfx` 等会话结果文件属于运行时产物，已由 `.gitignore` 排除；仓库保留可复现的 JSON、`.mdl`、SVG 与验收截图。
