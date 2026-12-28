# 本地生成素弦 H7

本包由 Sunday_810 发布。先准备 327532 / bili素素labr 的[弗洛洛-白裙 v2](https://www.caimogu.cc/post/2139256.html)。工具读取你自己的原件，合成可单独穿戴的副本。成品包含第九档裙面支撑、丝绸光照、同色暗绣和补高袜口的丝袜。

**按当前实测，动作和环境变化时仍可能偶发穿模，丝袜主要降低可见色差。** 这是第三方 Mod，使用有账号风险。

## Windows 安装

1. 用 [Timbre](https://tonewright.dev/) 导入原版白裙 v2。在库中打开原版的模型，等两个模型文件都生成，再打开对应文件夹。保留这个原版。压缩包内含 INI 的目录和已经改过的白裙都不能直接作为本工具的输入。
2. 下载 [Release](https://github.com/Otto-hub-cmyk/wuwa-phrolova-skirt-contact/releases/latest) 中的 `Suxian-H7-v1.0.0.zip`，完整解压到库外的普通文件夹。输出磁盘至少留 2 GiB。建议 Windows 10 / 11、64 位 Python 3.13，含 pip 与 Tcl/Tk。
3. 运行 `Install.cmd`。它会在当前目录建立 `.venv`，从你设置的 Python 包源安装 NumPy 和 Pillow。第一次装依赖需要网络。合成过程在本机执行，无需管理员权限。
4. 第一个窗口选**原版导入目录**。第二个窗口选**新副本的上级目录**，例如桌面上的空文件夹。两次选择都要避开游戏安装目录。工具会新建 `Phrolova - Suxian H7`，不会覆盖已有目录。
5. 游戏关闭后，将生成的整个文件夹拖到 Timbre。保留 `.overtone` 隐藏文件夹。只穿戴新副本，停用同角色冲突的服装，随后从 Timbre 启动。第一次打开如需建立模型或编译着色器，请等完成再观察。

### 应当选择哪一级

```text
弗洛洛-白裙v2/                 ← 选择这一层
  overtone.mod.toml
  mer.glb
  per.glb
  mer/Textures/
  per/Textures/
  .overtone/
    base/export.toml
    base/overtone.mod.toml
    original/mer/
    original/per/
```

### 喜欢手动执行时

在解压后的目录打开 PowerShell。把第一行改成自己的原版路径。用独立环境执行脚本即可，无需修改系统 Python。

```powershell
$base = 'E:\MyMods\WhiteV2'
$target = Join-Path $HOME 'Phrolova - Suxian H7'
py -3.13 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install --only-binary=:all: -r requirements.txt
& $python build.py $base --check-only
& $python build.py $base --output $target
& $python tools\check_install.py $target
```

`--check-only` 检查基础资源和补丁，完整构建还会核对三角面映射、输出模型以及材质。导入前可用 `check_install.py` 复核成品。Timbre 写入新标识或更新转换记录后，本地副本的配置可能与初始输出不同。

## 穿戴与回退

**DX12 可以保留，比较支撑时请关光追。** 根据 [Overtone 的限制说明](https://tonewright.dev/shaders.html#what-you-cant-do-yet)，光追开启时会略过几何着色器层。此时即使看到服装和丝袜，也不能据此判断附加位移已经生效。这个限制无法解释所有间歇性穿模。

| 选项 | 用途 |
| --- | --- |
| 0 原生丝绸 | 关闭附加支撑，仍采用素弦的裙骨、丝绸和丝袜 |
| 8 双腿联动 H6 | 使用膝盖与小腿方向来推动前裙 |
| 9 全腿接触 H7 | 默认。加入两侧大腿与膝胫的空间支撑 |
| 前裙余量 | 第九档默认开。仅在满足条件时向外补最多 2 mm |
| 读数卡 | 默认关。需要查看姿势通道时临时开启。能读到测点不等于没有相交 |

回到对照效果，选 0 档。要彻底回到原白裙，退出游戏，在 Timbre 停用素弦、重新穿戴保留的原作。无需更改游戏配置、驱动、体型或其他角色。

## 版本不符怎么办

我们用的是原白裙 v2 的既有导入件。参考输入的服装描述格式为 79，基础导出格式为 30。本次在 Overtone 26.1224.0 做了装配和绘制检查，输出服装描述格式为 98。即便是同一个原始压缩包，不同工具版本重新转换出的 GLB 或部件表也可能不同。

- 检查是否选到了含 `mer.glb` 的目录。如果只有 `.ini`，需要先导入并打开模型。如果已经编辑过，请另外导入一份原件。
- [输入清单](../mod/patches/base.json) 列出了该次原始压缩包和所需资源的 SHA-256。`Get-FileHash -LiteralPath '你的压缩包.zip' -Algorithm SHA256` 可用于本机比对。压缩包重打包也会改变摘要，构建以导入内容为准。
- 若仍报告文件、模型、部件或绘制表不匹配，请保留已有衣柜。不要改哈希强制安装。可以在 [Issues](https://github.com/Otto-hub-cmyk/wuwa-phrolova-skirt-contact/issues) 提交版本号、失败文件名和错误摘要。请隐去个人路径、账号和标识，无需上传游戏文件。
- 如有一层布料看起来少了，先确认只穿了一份，并检查生成目录和 `.overtone` 子目录是否都带上。请勿对成品执行从原始 INI 全量重做。这个生成包使用原生绘制数据和自制着色器。

## 测试范围

已在隔离库从匹配的本地导入件构建，核对两份模型、十份绘制数据、四张材质、十二个着色器源文件和 72 种设置组合。另一次从原版归档取出资源，结合已导入的元数据转换出匹配的 48 项贴图及原始绘制文件，两份 GLB 仍来自既有导入件。发布包尚未在不同玩家的全新导入环境里完成实机兼容性测试。
