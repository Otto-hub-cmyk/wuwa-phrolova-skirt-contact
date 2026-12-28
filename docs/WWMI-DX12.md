# 《鸣潮》DX12 模组能否实时模拟裙摆

核对日期为 2026 年 12 月 28 日（UTC）（UTC）。本文查阅公开发布页、开发文档、源码与测试样例，未运行第三方程序，也未改动游戏。表中版本对应各自的核对依据，具体组合仍需验证。

**可以让《鸣潮》用 DX12 加载自制模型。尚未找到装好就能给任意长裙添加腿部碰撞、保留惯性并跨帧解算的公开成品。** 若要自己做，优先验证 myparsleycat 的实验分支。它已经提供计算着色器、历史数据池和帧号管理的公开样例，有机会先用模组配置和着色器验证，无须一开始就重写加载器。

## 为什么能加载模型还不够

冲刺时，两种动作可能经过相同的膝盖位置，裙摆却因上一刻的速度而向不同方向运动。要表现这种差别，程序需要读到当前腿骨或蒙皮后的位置，保存每个角色各自的布面位置和速度，在绘制前推进模拟，再让各个绘制阶段复用同一结果。阴影、分身和生成帧都可能让简单的“每画一次就算一次”失效。

## 公开方案对照

| 方案 | 《鸣潮》DX12 | 姿势输入与几何输出 | 每个角色的历史与执行顺序 |
|---|---|---|---|
| [XXMI Launcher 2.5.0](https://github.com/SpectrumQT/XXMI-Launcher/blob/v2.5.0/src/xxmi_launcher/core/packages/model_importers/wwmi_package.py#L39) · [WWMI 1.2.2](https://github.com/SpectrumQT/WWMI-Package/tree/v1.2.2) · [主线库 1.4.6](https://github.com/SpectrumQT/XXMI-Libs-Package/releases/tag/v1.4.6) | 主线仍用 DX11，见[维护者答复](https://github.com/SpectrumQT/XXMI-Launcher/issues/268) | 有[骨骼合并和计算调度](https://github.com/SpectrumQT/WWMI-Package/blob/v1.2.2/WWMI/Core/WWMI/WuWa-Model-Importer.ini#L175-L203)，能替换模型 | [同一模型的多个实例存在骨架限制](https://github.com/SpectrumQT/WWMI-Package/blob/v1.2.2/README.md#L41-L44)，不满足本项目的 DX12 要求 |
| [myparsleycat 运行库 4.3.0](https://github.com/myparsleycat/XXMI-Libs-Package-Forked/releases/tag/v4.3.0) · [WWMI DX12 包 1.2.2.1](https://github.com/myparsleycat/WWMI-Package-DX12/releases/tag/v1.2.2.1) | 有[鸣潮 D3D12 兼容测试](https://github.com/myparsleycat/XXMI-Libs-Package-Forked/blob/v4.3.0/docs/unified-shader.md#L19-L29)，属实验路径 | 有[合并骨架](https://github.com/myparsleycat/WWMI-Package-DX12/blob/v1.2.2.1/WWMI/Core/WWMI/Shaders/SkeletonMerger.hlsl)、形态键和[可写计算缓冲区样例](https://github.com/myparsleycat/XXMI-Libs-Package-Forked/blob/v4.3.0/tools/harness/dx12/case/compute-reuse.hlsl) | 有按对象保存历史和按帧去重的机制。角色标识稳定性、计算输出能否赶上同帧首次绘制仍需验证 |
| [lekarsenten/wwmi-dx12 2026.12.2](https://github.com/lekarsenten/wwmi-dx12/releases/tag/v2026.12.2) | 独立 ReShade 插件。支持[模型和插帧，开启光追会停用](https://github.com/lekarsenten/wwmi-dx12/blob/v2026.12.2/README.md#L22-L58) | 源码有[计算调度](https://github.com/lekarsenten/wwmi-dx12/blob/v2026.12.2/reshade_addon/migoto/dx12_pipeline.cpp#L2500-L2574)及合并骨架 | [形态键队列在实例首绘时执行](https://github.com/lekarsenten/wwmi-dx12/blob/v2026.12.2/reshade_addon/shapekeys/sk_replay.cpp#L1-L35)。[无法区分副本时可能共享骨架](https://github.com/lekarsenten/wwmi-dx12/blob/v2026.12.2/reshade_addon/draw/draw_skel_copies.cpp#L95-L111)。未证实通用布料历史能按实例隔离 |
| [Bud-Open/wwmi-dx12-rt 1.0.11](https://github.com/Bud-Open/wwmi-dx12-rt/releases/tag/v1.0.11) | [支持部分光追场景](https://github.com/Bud-Open/wwmi-dx12-rt/blob/v1.0.11/README.zh-CN.md) | [内部蒙皮着色器](https://github.com/Bud-Open/wwmi-dx12-rt/blob/v1.0.11/source/shaders/rt_pack/SkinPositions.hlsl)会按实例写位置 | 有内部姿势管理。[上一帧布面跟踪](https://github.com/Bud-Open/wwmi-dx12-rt/blob/v1.0.11/source/main/reshade_addon/rt/rt_previous_cloth_trace.inc#L1-L8)用于诊断，未见供外部模组逐帧推进布料的接口 |
| [MidFR-CAI 0.2.2](https://github.com/MidFR-CAI/WWMI-DX12/blob/v0.2.2/README.md#L63-L78) | 支持 | 能合并骨架、替换网格，尚不支持自定义着色器段 | 作者列明同角色多副本独立骨架尚未支持 |
| [Overtone 26.1224.0](https://github.com/tonewright/overtone-releases) | 支持 | [几何着色器](https://tonewright.dev/shaders.html#build-on-each-triangle-with-a-geometry-shader)能改变绘制的三角形，[计算通道](https://tonewright.dev/description.html#passes-passname-texturename-and-buffername)能写纹理和缓冲区 | 支持[按角色每帧一次](https://tonewright.dev/shaders.html#compute-a-texture-before-a-piece-draws)，未见作者保证每个实例的跨帧布面历史 |

## 最值得先验证的两处

**myparsleycat 分支。** [对象历史示例](https://github.com/myparsleycat/XXMI-Libs-Package-Forked/blob/v4.3.0/docs/ini-language-extensions/examples/per-object-state.md)用帧号跳过重复绘制，但示例假定每个实例有独立、稳定的缓冲区。[双缓冲示例](https://github.com/myparsleycat/XXMI-Libs-Package-Forked/blob/v4.3.0/docs/ini-language-extensions/examples/pool-based-tracker.md)保存前后两帧形态键结果。[帧边界代码](https://github.com/myparsleycat/XXMI-Libs-Package-Forked/blob/v4.3.0/DirectX11/dx12/FrameDriver.cpp#L274-L296)区分游戏帧和显示提交，变量和池按帧管理，其他计算命令仍需核验时序。特别要注意，[计算蒙皮代码](https://github.com/myparsleycat/XXMI-Libs-Package-Forked/blob/v4.3.0/DirectX11/dx12/DrawPath.cpp#L4500-L4516)描述的是 Unity 路径，不能据此断定《鸣潮》在同一寄存器提供完整蒙皮后网格。

**当前 H7。** 项目用 `[render.SilkSignal]` 生成姿态信号，再在几何着色器中局部修正裙面。公开文档明确[计算着色器不能读取这类由部件绘制的图像](https://tonewright.dev/shaders.html#what-you-cant-do-yet)，光追开启时几何着色器层也会被忽略。下一步要验证计算通道能否从另一种受支持的输入获得同一姿势。[单个声明缓冲区上限为 64 KiB](https://tonewright.dev/description.html#passes-passname-texturename-and-buffername)，整裙状态还需评估可写纹理或低分辨率控制网格。

[WWMI Tools 1.9.5](https://github.com/SpectrumQT/WWMI-Tools/releases/tag/v1.9.5) 负责制作和导出网格。Timbre 可以给较长的外来裙摆分配摆骨，但[不支持手动添加任意骨骼或更改角色原裙物理](https://tonewright.dev/edit-in-blender.html#what-you-cant-do-yet)。不能由此推断 Blender 中建立的碰撞体会随模型一起生效。

我们已向 [Overtone 提交功能建议 #673](https://github.com/tonewright/overtone-releases/issues/673)，先争取把同帧姿势交给每模型一次的计算，再讨论历史状态。当前公开的[白裙版本](INSTALL.md)在 Timbre 与 Overtone 上运行，不能直接装进 WWMI。

## 最小验证

1. 在隔离样例中只做一圈裙布、一个膝部胶囊和两个同模型实例。用不同轨迹经过相同姿势，确认惯性不同、实例互不影响。
2. 记录真实游戏帧号、姿势版本和结果版本。让同一角色分别经过多次绘制、开关插帧、切换远近镜头，确认一个真实帧只推进一次，各次绘制读取同一结果。
3. 验证急停后回落、离屏重现及切换角色时的重置。姿势缺失、状态冲突或输出延迟时退回原裙。通过后再扩大到整裙。

[Legato 0.3.0](https://github.com/tonewright/legato/tree/v0.3.0) 能做带胶囊和环形约束的骨链模拟，[Tactile](https://github.com/tonewright/tactile) 提供独立织物实验。两者适合检验算法，仍需宿主提供姿势、时序与输出。另核对了 [便携启动器](https://github.com/trananhmanh89/wwmi-dx12-portable)、[Bone Grab](https://github.com/levox00/WWMI-BoneGrab) 和 [DX11 插帧组合](https://github.com/aiertana/wwmi-dlss5-kit)，均未找到满足上述条件的现成布料方案。结论限于公开资料，不覆盖未公开插件或私有构建。
