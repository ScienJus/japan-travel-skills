# JR West マイ・ダイヤ stations and timetable routes

Prefer `--source jr-west` for a covered departure when the traveler or itinerary identifies
JR as the intended operator, or the question concerns a specific JR service or fare.
For example, a request to take JR from 大阪 to 京都 can use the JR京都線. Add
`--no-shinkansen` only when the traveler wants to exclude Shinkansen. Keep open-ended
route discovery and operator comparisons on Yahoo when permitted. The source for this guide is
[JR West's マイ・ダイヤ](https://www.jr-odekake.net/railroad/mydia/) on JRおでかけネット.
Its [ご利用案内](https://mydia.jr-odekake.net/mydia/info/about.html) describes coverage,
transfer assumptions, fare exceptions and conditions of use.

## Choosing a query

MyDia covers JR West, JR Central, JR Shikoku and JR Kyushu, parts of JR East and selected
connecting railways. For example, 北陸新幹線 coverage runs from 東京 to 敦賀, but 東北新幹線 coverage
ends at 那須塩原. A result can include non-JR operators such as IRいしかわ鉄道. Check each
leg before claiming an all-JR journey or pass coverage.

### Station candidates

For a request like “东京到金泽的新干线”, use 東京 and 金沢 directly in `route` when those are
clearly the intended stations. Keep any station qualifiers. The CLI sends the input as
written and does not translate names or convert Chinese characters to Japanese spelling.
MyDia does not document support for simplified or traditional Chinese variants, Chinese
pinyin or translated English names.

If the Japanese spelling is uncertain, use `stations` with both endpoints (up to 30 characters
each). Omit the date and time. The [MyDia input guide](https://mydia.jr-odekake.net/mydia/info/about.html)
lists four ways to enter a station name and accepts partial names.

| Input for Kanazawa Station | Example |
| --- | --- |
| Japanese kanji | 金沢 |
| Hiragana | かなざわ |
| Katakana | カナザワ |
| Romaji (Japanese pronunciation in Latin letters) | Kanazawa |

For example, look up Tokyo in romaji and Kanazawa in hiragana.

```bash
python3 "<skill-dir>/scripts/transit.py" stations --source jr-west --from Tokyo --to かなざわ
```

`status=ok` means MyDia returned a recognized response. Check `stations.from` and `stations.to`
separately. Each includes the original `query` and a `match` status.

| `match` | Interpretation |
| --- | --- |
| `exact` | One normalized name matches. Use the original spelling in `exact_name`. |
| `selection_required` | Inspect `candidates` in source order. Never infer the intended station from rank or a single near match. |
| `no_match` | MyDia returned an empty list or explicitly reported this endpoint missing. `candidates` is `[]`. Check spelling and coverage. |
| `unknown` | MyDia reported a problem at the other endpoint and omitted this list. `candidates` is `null`. |

Each candidate includes its native `name`. Only an exact match has a non-null `exact_name`.
For the example above, `Tokyo` can return just `東京`, while `かなざわ` can return `金沢`,
`西金沢` and `東金沢`. Both inputs require selection because the spellings differ.
Confirm the stations using the trip context or ask if they remain ambiguous.
If the intended names are 東京 and 金沢, use them in the dated query below.

An unresolved `route` station stops the search after one request. Reuse both ends in
`error.stations`. Suggestions are not exhaustive and establish neither connectivity nor
absence of service. Apply the [Yahoo follow-up rules](../SKILL.md#when-to-check-yahoo-after-jr-west)
to the evidence for each station.

### Dated departure

Use the requested JST date and time. The form offers dates up to 43 days ahead, with no past
dates. If the date is missing (`date_unavailable`), leave it unverified. Timetable
updates, special trains and service changes can affect future results. Recheck before travel.

```bash
python3 "<skill-dir>/scripts/transit.py" route --source jr-west --from 東京 --to 金沢 --date YYYY-MM-DD --time 09:00 --transfer-pace slow
```

Replace `YYYY-MM-DD` with the travel date. This CLI supports only `--mode departure`,
`--transport rail` and `--ticket normal` for JR West. It accepts the following options.

| Option | Effect |
| --- | --- |
| `--transfer-pace standard\|slow\|slower` | 標準 (default adult walking pace), ゆっくり or もっとゆっくり. Applies across the search without fixing a minimum number of minutes at each station. |
| `--exclude-nozomi-mizuho` | Exclude のぞみ and みずほ while keeping other Shinkansen eligible. Requires Shinkansen enabled. Check pass and supplement rules separately. |
| `--no-shinkansen`, `--no-limited-express` | Disable 新幹線 or 特急・急行 respectively. |
| `--seat reserved\|non-reserved\|green\|gran-class` | Prefer 普通車指定席 (default), 普通車自由席, グリーン席 or グランクラス. Only JR West accepts `gran-class`. |
| `--detail` | Expand verified fare groups from the same response. No extra requests or intermediate stop times. |
| `--limit 1\|2\|3` | Return up to that many options (default 3) in source order. The source may rank a direct train ahead of an earlier departure. |

Arrival, first and last searches, station codes and kinds, and `--sort` are Yahoo-only CLI
features. If the requested mode or geographic area is outside MyDia coverage, start with
Yahoo when permitted. Never pass Yahoo codes to MyDia or change the requested journey.

## Reading the result

Report the search date, departure threshold, stations and material settings with the entry link.
It opens a new search and cannot replay the submitted conditions. Keep each option's scheduled
departure and arrival, service names, transfer stations and scheduled waits together. Allow for
luggage and mobility needs. Check `legs[].service_ja` for the requested JR line or train.
If the operator is unclear, leave it unverified. The route output does not verify platforms,
delays, seat inventory or booking conditions. Use [line reports](operations.md) separately
within their narrower scope.

The CLI validates all alternatives before applying `--limit`. An uncovered date, ambiguous
station, unresolved midnight crossing or unrecognized result leaves the journey unverified
(`state=unknown`, exit 2). Never infer that no train runs from a missing result.

### Assessing a gap

- Inspect `stations.from` and `stations.to`, or `error.stations` on a route error. A
  `station_not_found` error can carry a valid `no_match` for one confirmed native name even
  when the journey has `state=unknown`. A fragment, romanization or Chinese spelling alone
  cannot establish a coverage gap. Resolve both station identities before using Yahoo.
- When MyDia explicitly reports `[0804]`, the CLI returns `status=unavailable`,
  `unavailable_reason=no_matching_routes`, `routes=[]` and exit 0. The notice in
  `source.notice_ja` applies only to the submitted `query`. For example, excluding
  Shinkansen between 東広島 and 新尾道 can leave no matching train. A separate Yahoo lookup
  must retain that exclusion and any JR requirement. Never infer that the stations lack service.
- An empty or unrecognized page, missing result table or mismatched query returns
  `source_schema_changed`. A clock beyond the day or a backwards sequence returns
  `date_boundary_unverified`. Do not assume the next day. A zero-minute transfer returns
  `transfer_unverified`. These errors, `date_unavailable`, older `timetable_unavailable`
  results and transport failures leave the search unverified. Stop without switching providers.
- For a successful search, inspect all returned alternatives against the actual requirement.
  For example, if the traveler needs a direct JR train and every option involves a transfer,
  a separate Yahoo search with `--sort transfers` may help. Verify the transfer count and JR
  operator yourself. A display limit that hid alternatives is insufficient evidence.
- If only a detail is missing, match the date, stations, train, times and relevant fare class
  before adding Yahoo information. Keep any conflicting evidence separate. Yahoo cannot fill
  gaps in child fares, Gran Class prices or real-time seat inventory. A confirmed 全車指定席
  already answers whether that service offers 自由席.

### Boarding and seats

- `starts_here=true` indicates the train originates at the boarding station (当駅始発).
  It says nothing about the first service of the day. A missing marker gives `null`.
- `seat_label_ja` is the priced class on that leg. `seat_options_ja` lists distinct classes
  shown by MyDia. `matches_seat_preference` reports whether the priced class matches the request.
- `has_non_reserved` indicates whether the train offers 自由席. `reserved_only` is true only
  for explicit 全車指定席 or 全席指定席, false when 自由席 is offered and otherwise `null`. A `null` flag
  means the evidence is insufficient. None of these fields establishes that seats are left.

### Comparing fares

Keep the published whole-route 合計金額 in `fare.total_jpy` and the optional child fare in
`fare.child_total_jpy`. If MyDia omits 合計金額, both totals are `null` and the comparison
is empty. The schedule can still be useful. Never halve the adult total to infer the child price. These estimates
assume ordinary undiscounted tickets and transfers within the gates. Exiting the station,
using an IC card or traveling on a pass may change the cost.

`fare.seat_comparison` compares the same trains on the same date by `preference`. Each entry
gives `total_jpy`, `child_total_jpy`, `leg_seats_ja` in travel order, `matches_all_legs` and
`basis` (`published` or `calculated`). Report mixed classes explicitly. For example, a
`non-reserved` preference may price a reserved-only express followed by a 自由席 Shinkansen.
The requested preference uses the published total even when the seats differ from the request.
Other totals are calculated from the base fare plus each applicable supplement once. A comparison
requires an explicit price and a seat mapping in every applicable group. Treat a missing comparison
as unknown.

With `--detail`, `fare.base_fares` and `fare.supplement_groups` show verified charge groups.
Each group's `adult_jpy` and `child_jpy` cover the listed `leg_numbers` (numbered from 1)
for the published quote. Count a joint charge only once. If ticket coverage is ambiguous or
the amounts fail to reconcile, both group fields are `null` and the CLI omits calculated quotes.

## Requests and rights

Both commands use anonymous UTF-8 form POSTs to `mydia.jr-odekake.net/cgi-bin/mydia.cgi`.
`stations` makes one request (`MODE=2`) for station candidates. `route` starts with the same
lookup and makes at most one further request for the matched stations and date.
Stop on denial, redirect, network failure or changed form.
Do not retry or follow booking links. Never retain or publish temporary form identifiers.

JR West credits 交通新聞社's JR時刻表 and restricts unauthorized reproduction, republication
and conversion of timetable data into other media. Keep lookups scoped to the traveler's request.
Do not archive pages, build a timetable database or redistribute source data.
