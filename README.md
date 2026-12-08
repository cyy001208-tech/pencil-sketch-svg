# 铅笔线条生成器

把一条 SVG 路径画成一束可逐道编辑的彩铅线。默认用七道蓝灰色笔迹模拟四城跑步线路标注稿里的手绘质感。远看线路连贯，放大后能看到笔迹之间细窄的留白、转角处轻微的内收和折返端头的圆弧。

[打开中文版](https://cyy001208-tech.github.io/pencil-sketch-svg/?lang=zh) · [English version](https://cyy001208-tech.github.io/pencil-sketch-svg/?lang=en)。导入一份 SVG 或粘贴路径，选中要处理的线，就能调节笔触并下载可编辑的 SVG。打开页面即可查看示例。第一次改动笔触或导入自己的图稿时，浏览器会加载绘图引擎，随后在本机计算。

![同一条示例线路的原线与铅笔效果](examples/comparison.png)

[示例原线 SVG](examples/route.svg) · [铅笔成稿 SVG](examples/route-pencil.svg)

## 在本机使用

需要 Python 3.9 或更高版本。从仓库目录运行以下命令创建虚拟环境、安装依赖并打开生成器。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/serve_generator.py
```

浏览器会打开本机页面。导入 SVG 或粘贴路径的 `d` 数据，选中要描绘的线，切换「原线稿／铅笔稿」对照，再点「下载 SVG」。图稿和计算均留在本机。关闭服务可在终端按 Ctrl+C。macOS 完成首次安装后，也可以双击「打开铅笔生成器.command」。

## 调整笔触

| 设置 | 默认值 | 画面变化 |
| --- | --- | --- |
| 主色 | `#4A8198` | 整束笔迹随主色变换深浅，也可为单条路径另设颜色 |
| 线宽 | 原线宽 | 控制整束的宽度 |
| 笔触数量 | 7 道 | 可在 1–21 道间调节，浅色底线另计 |
| 汇聚度 | 50% | 数值越高，笔丝越贴近中心线 |
| 急弯内收 | 25% | 弯越急，笔丝越轻微地朝内侧收拢 |
| 短线收锋 | 0% | 从圆端逐步过渡到尖细的收笔 |
| 随机种子 | 17 | 固定种子，便于比较同一路径的参数变化 |

## 批量导出

在上面的虚拟环境里运行以下命令，将示例保存到新的输出文件。将 `route` 换成源文件中目标路径或组的 ID，重复传入 `--id` 可一次处理多个对象。

```sh
python scripts/pencil_strokes.py examples/route.svg my-pencil.svg --id route \
  --color '#4A8198' --strands 7 --convergence 0.5 --bend-pull 0.25 --sharpness 0 --seed 17
```

输入应为无填充、实色描边的静态 SVG 路径。命令行读取 SVG 外观属性和内联样式。其他图形和文字随原图保留。每次导出请使用新的文件名。

## 作为 Codex Skill 使用

将此仓库克隆到个人 Skills 目录，再从该目录按上文安装依赖。

```sh
git clone https://github.com/cyy001208-tech/pencil-sketch-svg.git "${CODEX_HOME:-$HOME/.codex}/skills/pencil-sketch-svg"
```

在 Codex 中输入「用 `$pencil-sketch-svg` 把这条线路画成七道蓝灰色彩铅线」。[SKILL.md](SKILL.md) 还说明了怎样从参考图提取中心线，以及怎样放置可编辑的编号、图钉和文字标注。
