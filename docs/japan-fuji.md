# How to read a Mount Fuji visibility forecast

At Lake Kawaguchi, check the view **from the north** for the morning or afternoon you’ll be there. On a mountain hike, look up the summit by name. The `japan-fuji` skill can compare dates or peaks for you.

## Choose the viewpoint

| Where you will be | What to ask for | What you get |
| --- | --- | --- |
| Lake Kawaguchi or another northern foothill stop | North, date and AM or PM | [AMECS 富士見予報](https://www.fuji-san.info/), a directional index from 1 to 10 |
| Southern foothills | South and the same period | A separate AMECS row. Check that both sides use the same initialization before comparing. |
| A named summit such as 高尾山 | Summit name and date | [Weathernews 富士山眺望指数](https://weathernews.jp/mountain/fuji_viewable/), a daily symbol for that summit |
| A particular hotel or camera right now | Camera location and frame time | Open the [Yamanashi](https://www.yamanashi-kankou.jp/heritage/fujisanwatcher/jp/live/) or [Shizuoka](https://www.pref.shizuoka.jp/fujisanview/1044916.html) directory yourself. The skill does not inspect images. |

For a sea of clouds at FUJIYAMA Twin Terrace, ask for `japan-scenic-forecast`. Clouds below the terrace and a clear view of Fuji are separate questions.

## Compare two mornings

[Set up the skill](getting-started.md), then replace the dates in this request. Use local dates in Japan.

> Will I have a better chance of seeing Mount Fuji from Lake Kawaguchi tomorrow morning or the following morning?

Look for **北からの眺め** and **午前** in the answer. The seven days start the day after the source initialization date. If one date is missing, you can assess only the other one. Higher numbers are more favorable. An 8 does not mean an 80% chance.

## Compare two summits

> Which summit offers a better chance of seeing Fuji tomorrow, 高尾山 or 三ツ峠山?

The two-day window switches at 18:00 Japan time from today and tomorrow to tomorrow and the following day. ◎ means good prospects, ○ a chance, △ a slight chance and × difficult. Never convert these to AMECS scores. The grade covers visibility only.

## When a result looks wrong

Check the viewpoint first. A hotel name cannot make a regional forecast more precise. Next check the dates and whether the skill flagged old data or a failed read. Keep the day flexible if you cannot compare the requested periods. See the [Lake Kawaguchi example](mount-fuji-visibility.md) for a decision with a fixed departure.

The [command reference](../skills/japan-fuji/SKILL.md) includes the supported queries. This skill uses standard Python 3.9+ and HTTPS.
