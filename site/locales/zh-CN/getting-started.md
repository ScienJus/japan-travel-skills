# 安装和使用旅行技能

把下面这句话发给你的 Agent，或者在项目目录里用终端安装。两种方式选一种就好。

## 一句话安装

> 请按这份说明帮我安装 Japan Travel Skills。\
> `https://raw.githubusercontent.com/ScienJus/japan-travel-skills/main/docs/installation.md`

只想查富士山？加一句「只安装 japan-fuji」即可。安装后新开一个对话。

## 在终端安装

在项目目录里运行这条命令，按提示选择需要的技能。需要 Node.js 22.20+ 和 npm。用 Claude Code 或 Codex 安装完整插件，直接发上面那句话即可。

```bash
npx skills add ScienJus/japan-travel-skills
```

做地图或同行人 PPT，选 `japan-travel-visuals`。实时查询需要 Python 和网络，查餐厅还要安装相应的 Python 依赖。导出 PPT 需要 Agent 有幻灯片制作工具。

## 试查富士山能见度

> 明天和后天，哪天早上在河口湖更容易看到富士山？

如果没查到，可以接着问「是技能没装好，还是暂时查不到预报？」

## 试试自己的行程

装好行程规划和交通查询技能后，把行程和这句话一起发过去。

> 按这份行程，逛完最后一个景点再取行李，还赶得上回程的火车吗？

[北陆六日案例](../skills/japan-travel-planner/examples/hokuriku-six-days.md)展示了核查后怎样调整一天。提供日期、车站、公开链接就够了。请勿贴预订码、登录信息或个人证件。工具只做匿名只读查询，需要预订时请自行前往原平台。
