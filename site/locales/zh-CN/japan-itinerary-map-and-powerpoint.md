# 用 AI 把日本行程做成互动地图和旅行 PPT

把行程发给 Claude Code 或 Codex。出发前用 PPT 和朋友商量去哪儿，路上用手机看逐日计划，想看景点和酒店的位置就打开地图。下面是同一趟京都、奈良三日游的三种成品。

## 把每天的路线放到地图上

[一句话安装](getting-started.md)后，按日期列出想去的地方就行。如果只想制作地图和 PPT，也可以只装 [`japan-travel-visuals`](../skills/japan-travel-visuals/SKILL.md)。同名分店最好写清地址。手头已有经纬度的话，直接发给 Agent 就行。

> 把这份行程做成互动地图，能按天查看景点、餐厅和酒店。

切换日期时，地图会同时显示当天的地点和交通。Agent 会按城市、店名和地址核对位置，并告诉你有多少地点标在了地图上。缺少可靠坐标的地点会留在清单里。所有地点都无法定位时，只能生成清单。想知道实际走多久，需要另外查步行路线。

## 给同行的朋友做一份 PPT

> 帮我做一份给同行朋友看的旅行 PPT，配图介绍每天去哪儿、吃什么、住哪里。

还可以告诉 Agent，大家最关心什么。比如从京都去奈良玩一天，朋友可能想知道晚上回哪儿住、午饭有哪些备选、走累了可以跳过哪一站。

导出 PPTX 需要 Agent 有幻灯片制作工具。缺少工具时可以先拿到逐页提纲。上方可以预览京都与奈良的 9 页示例，下载后可在 PowerPoint 里修改文字和照片。

## 手机上的逐日计划

> 把同一份行程做成手机上看的逐日计划，写清每站结束后怎么去下一站。

逐日计划可以离线打开。和地图一起生成时，把两个 HTML 文件放在同一目录，就能从当天的计划跳到地图。

## 行程改了，几份文件一起更新

> 把参观庭园改到上午，同步更新地图、逐日计划和 PPT。

如果还要核实能不能赶上车，可以顺便请 Agent [检查行程](check-japan-itinerary.md)。分享前移除预订号和联系方式。地图文件可以直接打开，无需公开发布。

## 在本地生成京都与奈良样例

在仓库根目录使用 Python 3.9 或更新版本。下面的三条命令读取同一份公开样例，生成过程可离线完成。输出目录放在仓库之外。

```bash
demo_dir="$(mktemp -d)"
python3 skills/japan-travel-visuals/scripts/render_plan.py --peer daily.html \
  --input skills/japan-travel-visuals/examples/kyoto-nara-demo.json \
  --output "$demo_dir/guide.html"
python3 skills/japan-travel-visuals/scripts/render_plan.py --format daily --peer guide.html \
  --input skills/japan-travel-visuals/examples/kyoto-nara-demo.json \
  --output "$demo_dir/daily.html"
python3 skills/japan-travel-visuals/scripts/render_plan.py --format brief \
  --input skills/japan-travel-visuals/examples/kyoto-nara-demo.json \
  --output "$demo_dir/presentation.md"
printf 'Example files: %s\n' "$demo_dir"
```

打开 `daily.html` 可按顺序查看当天的交通与活动，跨城日可直接跳到任一城市当天的地图。
本地打开 `guide.html`，切换京都停留和奈良一日游，也可以筛选地点或下载行程 JSON。
公开样例使用演示日期和候选安排，实际出行请另查日期条件。
Markdown 提纲提供可编辑的行程记录和页面布局建议，可交给幻灯片工具生成 PPTX。
命令使用仓库中的原始中文样例，本站的英文和日文版本由同一份记录翻译生成。

## 分享前的检查

给同行者分享 PPT 前，确认图片允许转载，并保留署名。

打开指南后，会在支持的缩放范围内自动加载国土地理院底图。可以关闭底图；加载失败时仍保留地点标记和清单。地图上的点用于参考位置，步行路线和时间须另外核查。
HTML 中嵌入了完整行程，分享前请检查所有记录。详见[数据规范（英文）](../skills/japan-travel-visuals/references/plan-data.md)和[交付流程（英文）](../skills/japan-travel-visuals/references/deliverables.md)。
