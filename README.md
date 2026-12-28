# 素弦 H7｜鸣潮 · 弗洛洛 Mod 长裙穿模修复研究

**实机仍会偶发穿模。** 跑同一种动作，有时裙面能盖住腿，有时仍有一小块穿出。换成与白裙同色、光照响应接近的高腰丝袜之后，大多数残留很难察觉。视觉改善包含两部分，裙面真的让开了一些，剩下的色差也变小了。

[下载本地生成包](https://github.com/Otto-hub-cmyk/wuwa-phrolova-skirt-contact/releases/latest)　·　[安装与回退](docs/INSTALL.md)　·　[星期日展厅 · 交互演示](https://otto-hub-cmyk.github.io/skirt-contact.html)　·　[English](docs/EN.md)

![合成动作下，白裙前片在三个抬腿角度的侧向投影。虚线为未附加支撑，实线为第九档。](docs/stride.svg)

*上图来自[可执行的合成示例](examples/stride.py)。它展示算法如何推动前裙，不能代替实机对照。*

## 为什么要把急停分成两种

我先试了连续冲刺再停。长裙落下时，向前的大腿终于能留在布后。换成轻点一次冲刺、立刻松开方向键，同一条裙子还会偶尔露出一小块。再换地形，结果又有变化。

这促使我们把测试拆成平跑、下坡冲刺、踩台阶、长跑急停、点按即停。平跑和多数下坡的观感有改善，动作突变时仍可能失效。地形和场景可能影响表现，目前没有把坡度、姿势、视角、光照分别控制住，无法把波动归因于某一项。

## 怎样才有希望适应陌生姿势

H7 读取当帧双腿位置，给前裙一段平滑、有限的位移。下一步要让算法记得上一帧布在哪里、速度多快，检查腿和布在两帧之间扫过的路径。碰上时让周围的布点一起让开，再用拉伸、弯曲和接缝约束保持裙型。这样才有机会处理临时踩石头、陡坡急停等未预先采集的动作。

完整求解只在独立试验中跑过。WWMI 有 GPU 骨骼合并和顶点写回的公开先例，能否在鸣潮里为每个角色保持跨帧布料状态仍待验证。我们已经向 Overtone 提交了[按角色接入计算通道的建议](https://github.com/tonewright/overtone-releases/issues/673)。

[六种接入方案与独立 WWMI DX12 分支](docs/WWMI-DX12.md)　·　[完整物理方向、失败试验和通过条件](docs/NEXT.md)

## 我想穿这件衣服

**请在 DX12 下关闭光线追踪，再比较裙面支撑。** [Overtone 说明](https://tonewright.dev/shaders.html#what-you-cant-do-yet)指出，光追开启时会略过几何着色器层。H7 依赖这一层推布，看到同色丝袜并不能确认支撑已生效。

1. 准备 327532 / bili素素labr 的[弗洛洛-白裙 v2 原作](https://www.caimogu.cc/post/2139256.html)。先用 [Timbre](https://tonewright.dev/) 导入，保留一份没有编辑过的目录。
2. 解压本项目的 [Release](https://github.com/Otto-hub-cmyk/wuwa-phrolova-skirt-contact/releases/latest)，在 Windows 上运行 `Install.cmd`。需要 64 位 Python，验证环境用 3.13。先选原版导入目录，再选存放新副本的上级目录。脚本保留原件，不更改人物体型或游戏文件。
3. 退出游戏后，将新生成的 `Phrolova - Suxian H7` 文件夹拖入 Timbre。只穿戴新副本。默认用第九档，前裙余量开启，读数卡关闭。测试过的导入布局来自 Overtone `26.1224.0`。遇到不匹配请看[兼容性说明](docs/INSTALL.md)。

公开包包含我们新增的配置、96 根裙骨的绑定与权重差分、着色器、丝绸白裙和同色高腰丝袜的四张材质差分。**需要自己提供匹配的原作。** 仓库与 Release 均不分发原角色、原白裙整包或个人游戏档案。

## 我想研究算法

| 想复现的环节 | 从这里读起 |
| --- | --- |
| 前裙怎样跟腿，又不把后裙拖过来 | [方法与绑骨](docs/METHOD.md) · [衣服配置](mod/overtone.mod.toml) · [16 × 6 裙骨参数](tools/rig.py) |
| 逐帧读取姿势，按腿段计算布点位移 | [GPU 几何着色器](mod/Shaders/SupportGS.hlsl) · [14 段响应系数](mod/Shaders/Contact7.hlsli) · [NumPy 对照](src/contact.py) |
| 为什么直接把布点推出胶囊会翻面 | [解析求交](src/capsules.py) · [独立检验](examples/validate_intervals.py) · [约束拟合示例](examples/fit.py) |
| 丝绸光泽、同色暗绣和高腰袜口 | [材质记录](docs/MATERIALS.md) · [袜口修改工具](tools/stocking_top.py) · [展厅灯位对照](https://otto-hub-cmyk.github.io/index.html#silk-notes) |
| 哪些回放有效，哪些变差 | [实机记录与离线对照](docs/EVIDENCE.md) · [汇总数据](docs/results.json) |
| 尝试过的完整物理模拟，以及希望开放的接口 | [NeDO、持续状态和下一步](docs/NEXT.md) |

只想研究原理，可以在 Python 3.11 以上的独立虚拟环境里运行。下列命令不需要游戏、原版模型或录屏。

```sh
python -m pip install -r requirements.txt
python examples/stride.py
python tools/rig.py
python -m unittest discover -s tests -v
```

**我们测到了什么？** 在一段用于选参数的 60 Hz 重建回放里，第八档到第九档，相交腿面累计计数降了 29.32%。换一段较早的回放，只降了 2.15%。两段都出现过局部变差。这个百分比衡量的是几何相交计数，不能解释为画面露肤减少多少，更不能推广到所有地形。

## 署名与授权

Sunday_810 与 GPT 协作完成素弦的服装再设计、绑骨调整、实时避让与测试。感谢原白裙作者 [327532 / bili素素labr](https://www.caimogu.cc/post/2139256.html) 和 [Tonewright](https://tonewright.dev/)。这是玩家独立研究，与游戏官方无隶属关系。使用第三方 Mod 有账号风险，请自行决定。

本项目自作代码采用 [MIT](LICENSE)，原创文稿、图示和美术增量采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，具体范围见 [NOTICE](NOTICE.md)。欢迎带着改进方案和可复现的反例来讨论。

**English summary** · Wuthering Waves (WuWa) Phrolova long-skirt clipping mitigation for Timbre / Overtone. Includes HLSL pose-driven contact, rig and material deltas, matching high-waist hosiery, numerical tests and limitations. Intermittent clipping remains. [English guide](docs/EN.md).
