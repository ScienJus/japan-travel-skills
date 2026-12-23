# Turn your Japan itinerary into a map and PowerPoint

Send your itinerary to Claude Code or Codex. Ask for an interactive map to explore each day, a mobile guide for the trip or an illustrated PowerPoint to share with friends. The Kyoto and Nara example shows the same three days in all three formats.

## Make an interactive map

[Install Japan Travel Skills](installation.md) or ask for just [`japan-travel-visuals`](../skills/japan-travel-visuals/SKILL.md). List stops by date and include exact branch names where needed. If you have coordinates, latitude and longitude are enough.

> Put my trip on an interactive map with sights, restaurants and hotels I can filter by day.

Choose a date to see the stops and connections together. Your agent can look up public locations by name and address. Check how many stops were plotted. Unresolved locations stay in the list, and a trip without any coordinates yields a list only. Check walking routes separately.

## Make a PowerPoint for your companions

> Make an illustrated PowerPoint for my friends showing where we’ll go, eat and stay each day.

Tell your agent who is coming and what they still need to decide. A day trip to Nara might show the return to Kyoto, a possible lunch and a stop to skip if everyone gets tired.

PPTX export needs a slide tool in your agent. Without one, you can still get a slide-by-slide outline. The nine-slide Kyoto–Nara example is in Chinese. The downloadable PowerPoint includes editable text, photos and source links.

## Follow a daily plan on your phone

> Turn the same trip into a daily guide for my phone with each stop and the next connection.

Open the offline HTML on your phone. If you request both the guide and the map, keep them in the same folder so their links work.

## Keep changes in sync

> Move the garden visit to the morning and update the map, daily guide and slides together.

Ask for an [itinerary review](check-japan-itinerary.md) if you also want to verify feasibility. Remove booking codes and contact details before sharing. A local map file can be opened without publishing the trip.

## Generate the Kyoto–Nara example locally

Run from the repository root with Python 3.9 or later. The three files use the same public example
records and need no network access to generate. Use an output directory outside the checkout.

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

Open `daily.html` to follow one date in travel order. On the transfer day, the city links open that date on the map. Open `guide.html` for the whole trip. Switch between the Kyoto stay and the Nara day trip, then use the place
filters or download the shared JSON. This curated demo has sample dates and candidate choices;
it is not a verified future itinerary. The Markdown brief contains editable plan records and
page patterns for a presentation tool. The commands use the repository's Chinese sample. The
product site also offers English and Japanese versions of the same example.

## Sharing the files

Use images with suitable reuse rights and keep their credits on the slides.

The local guide automatically loads GSI basemap tiles for the visible area at supported zoom levels.
You can hide the basemap; if loading fails, places remain visible. Mapped points do not establish routes or walking times. The HTML embeds
the full plan, so review all records before sharing. See the [data contract](../skills/japan-travel-visuals/references/plan-data.md)
and [delivery workflow](../skills/japan-travel-visuals/references/deliverables.md) for details.
