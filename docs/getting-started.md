# Get started with Japan Travel Skills

Ask your agent to install the skills, or choose a terminal command for your workspace. You only need one method.

## Install with one message

> Please install Japan Travel Skills for me using this guide.\
> `https://raw.githubusercontent.com/ScienJus/japan-travel-skills/main/docs/installation.md`

To try just one skill, add “Only install japan-fuji.” Start a new chat after installation.

## Install from the terminal

Use this command in your project with Node.js 22.20+ and npm. Choose the skills you want when prompted. Claude Code and Codex users can use the message above for the full plugin.

```bash
npx skills add ScienJus/japan-travel-skills
```

For maps and slides, choose `japan-travel-visuals`. For live queries, your agent needs Python and internet access. Restaurant searches need additional Python packages and PowerPoint export needs slide tools in your agent.

## Check Mount Fuji visibility

> Which morning looks better for seeing Mount Fuji from Lake Kawaguchi, tomorrow or the day after?

Look for a comparison of both mornings. If there’s no result, ask whether the skill is installed and the forecast is available.

## Try your own itinerary

With the planner and transit skills installed, send this question along with your itinerary.

> Can I visit the last stop on this itinerary and pick up my bags in time for my train home?

Follow the [Hokuriku example](../skills/japan-travel-planner/examples/hokuriku-six-days.md) to see how that changes a day. Share dates, stations and public links. Leave out reservation codes, login details and personal documents. Queries are anonymous and read-only. Complete any booking yourself on the provider's site.
