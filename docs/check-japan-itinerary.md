# Check your Japan itinerary with an AI agent

Can you still enter Kenrokuen at 16:45 if it closes at 17:00? In our November example, last admission was **16:30**. Share your itinerary with Claude Code or Codex to catch cutoffs like this and check connections before moving any bookings.

## Give the planner your fixed dates

[Install Japan Travel Skills](installation.md) and paste your itinerary with the question below. Include the time you need for walking, picking up luggage and changing trains if you know it.

> Keeping my booked hotels and trains, can you flag missed admission times and tight connections in this itinerary?

Exact dates, station names, reserved services and intended exhibitions or meal courses help
distinguish sources with similar names or different hours. Booking references and account details
are unnecessary. The planner can retain a booking you report without accessing an account.

## What changed on the six-day Hokuriku trip

For this [sample itinerary](../skills/japan-travel-planner/examples/hokuriku-six-days.md), we checked sources on 7 November 2026. The dates and travel constraints are illustrative. Recheck them for your trip.

| Draft | What the review found | Revised plan |
| --- | --- | --- |
| 30 Nov, Kenrokuen at 17:00 | Last ordinary admission was 16:30 | Go at 09:00 the same day |
| 2 Dec, Toyama Glass Art Museum | The planned exhibition was closed that Wednesday | See it on 1 Dec and keep the same hotel nights |
| 1 Dec, drop bags before the museum | Hotel storage was unconfirmed | Leave time to check in if you can’t store the bags |

## Could a feasible day work better?

Suppose a Himeji day runs from the castle to the station for lunch and back to Koko-en.
The garden is just west of the castle's main gate. With a flexible lunch, going straight to the
garden removes the station detour and leaves more time to sit. If the traveler needs to lie down
at a station hotel, keep the break and shorten the garden visit instead.
[Garden operator's access map](https://www.himeji-machishin.jp/ryokka/kokoen/en/traffic/index.html)

Kassuiken inside the garden is a lunch candidate. On November 24, 2026, its operator listed meal service
from 11:00 to 15:00, a suspension of seat reservations and possible early closure on busy days. A plan that
depends on a seated break should keep another option. [Restaurant conditions](https://www.himeji-machishin.jp/ryokka/kokoen/kassuiken/)

The [planning workflow](../skills/japan-travel-planner/references/planning-loop.md) explains how
to verify a timed chain and make the smallest workable repair. The
[transit skill](../skills/japan-transit/SKILL.md) distinguishes timetable results from live
operation reports. The [city guide](../skills/japan-city-guide/SKILL.md) directs facility checks
to official tourism and operator sources where available. A review covers the facts it checked;
it does not certify the whole trip or make reservations.

To share the revised plan, see [create an interactive itinerary map and PowerPoint](japan-itinerary-map-and-powerpoint.md).
