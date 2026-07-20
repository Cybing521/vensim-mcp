# 公开方案与技术边界调研

调研日期：2026-07-20。

## 结论

没有一个现成公开仓库同时覆盖以下四点：macOS Vensim PLE 本机调用、真实 `.mdl` Sketch 生成、可读的自动布局、原生 Vensim 检查闭环。可复用的项目各有明确侧重，因此本仓库采取组合式设计，并把许可证能力边界写进工具输出。

## GitHub 项目对比

| 项目 | 可复用价值 | 不覆盖的部分 |
|---|---|---|
| [SDXorg/PySD](https://github.com/SDXorg/pysd) | 在 Python 中读取和运行大量 Vensim 模型 | 不调用原生 Vensim；不负责 Sketch 美化 |
| [climateinteractive/SDEverywhere](https://github.com/climateinteractive/SDEverywhere) | 将 Vensim 方程转为 C/JavaScript/WebAssembly，并做 CI/比较测试 | 官方 README 明确不转换 Sketch 信息 |
| [pbreach/venpy](https://github.com/pbreach/venpy) | Python 封装 Vensim DLL | DLL 仅 Windows；项目维护较旧 |
| [tseyanglim/VST](https://github.com/tseyanglim/VST) | 生成并执行 Vensim `.cmd` 工作流 | 依赖 Vensim/Vengine 与 DSS 能力；不做 Sketch 布局 |
| [1837620622/vensim-system-dynamics-skill](https://github.com/1837620622/vensim-system-dynamics-skill) | 解析 Sketch、Graphviz 辅助布局、基础弧线化 | 自述未读取 Graphviz 边路由，不能保证避障；不驱动本机 PLE |

## Vensim 官方边界

- [File Formats](https://www.vensim.com/documentation/refad.html)：`.mdl` 方程和 Sketch 为文本；`.vmf/.vdf/.vgf/.vcf` 等格式为专有格式。
- [Sketch Format](https://www.vensim.com/documentation/ref_sketch_format.html)：说明 View、变量、阀门、源汇云与箭头记录结构。
- [Command Files](https://vensim.com/documentation/25670.html)：DSS 可通过命令文件作为批处理器运行，并给出 macOS 可执行文件调用方式。
- [File Types](https://www.vensim.com/documentation/file_types.html)：`.cmd` 和 Venapp 明确标为 DSS 能力。
- [Vensim DLL](https://vensim.com/documentation/dss_dll.html)：DLL 不提供 Macintosh 版本，且不能用来构建或修改模型。
- [Vensim Conventions](https://vensim.com/documentation/20390.html)：库存使用方框、流率使用阀门、其他变量保持简洁，避免无效装饰。

## 本项目的实现选择

1. 不碰专有二进制格式，只生成可移植的文本 `.mdl`。
2. 不重新实现一个不完整的仿真器；把方程执行交给 Vensim，跨平台仿真可另接 PySD/SDEverywhere。
3. PLE 路径只负责检测、打开和交互式原生校验；DSS 才生成 `.cmd` 批处理脚本。
4. SVG 预览直接读取生成后的 Sketch 对象和箭头，保证预览与模型结构可追溯。
5. 自动布局保留确定性库存—流率骨架；常量先均匀分层，信息箭头从直线及多组正负曲率中选择，评分顺序优先避免穿节点，其次减少已选路径交叉，最后抑制过度绕行。
6. 静态审计单独报告节点重叠、路线穿节点、信息连接互相交叉，以及涉及物理管道的交叉；复杂反馈网络仍建议按子系统拆 View，而不是用极端曲率强行制造“零交叉”。
7. 原生验收证据保存在 [`native-validation.md`](native-validation.md)，包含 Vensim PLE 10.5.1 的实际模型界面、Model Check、Units Check 和 SyntheSim 截图。
