# Product site

The GitHub Pages build combines a travel guide homepage, the task guides in `docs/`, the Hokuriku case study, and
the public Kyoto–Nara example rendered with the `japan-travel-visuals` helper. The homepage groups copyable requests into
individual lookups, itinerary planning and review, and maps and presentations. The two trip summaries link directly to the
Kyoto–Nara map, daily plan, slide preview and editable PowerPoint, and to the Hokuriku review and fare comparison.
Keep the full examples on their own pages. The map, daily plan and brief use the same localized plan.
Site build dependencies are separate from the plugin.

## Build and review

From the source checkout, use a Python 3.10+ development environment:

```bash
python -m pip install -r site/requirements.txt
python scripts/build_docs_site.py --output /absolute/new/path/outside-the-checkout/site
```

Open `index.html` from the output directory or serve the directory with a local HTTP server.
Check each language's navigation, all guides, the Hokuriku case study, demo links, search, the nine slide previews, the PowerPoint
download, the map and daily plan, and the mobile layout.
The build scans the output for private data. Keep previews and generated artifacts outside the
repository. The plugin ZIP does not include the site build or its dependencies.

The primary navigation links to Home, Get started, Skills, Maps and slides, and Best practices. Keep example trips within the
homepage and related guides. Define new example questions in `INDIVIDUAL`, `ITINERARY` or `OUTPUTS` with
links to the relevant guides, then translate the question and prompt in each `home.json`.
Add a matching `ink-<key>` drawing in `templates/motifs.html` for the question.
Search runs locally against translated questions, prompts, titles, descriptions, headings and skill entries. Each directory
entry must start with a linked skill name so that the build can generate a stable search target. Keep the historical `jr-pass-calculator.html` address for the Hokuriku fare comparison.
The page uses the dated itinerary and operator conditions. It performs no live fare lookup.

## Writing a skill guide

- Start with a decision, the inputs needed and the source scope. Write for travelers. Link the
  technical instructions separately. Keep the directory in sync with the available skills.
- Pair a reusable request with a worked decision. Mark travel assumptions separately from dated
  results. Preserve the date, channel, place, time zone and checks that remain open. Respect
  source reuse terms. Keep raw responses and review records outside the repository.
- Add each page to `ARTICLES`, choose related pages in `RELATED` and translate its metadata and
  Markdown. Use one short, natural question per blockquote, including one per skill in the directory.
  Put required context such as a restaurant link or itinerary in nearby text. Use concrete examples
  instead of placeholders, and leave technical checks to the skill.
  Readers can select the text directly without JavaScript.
- On the restaurant, Fuji, itinerary review and map guides, the first request is followed by
  a collapsed installation hint. Edit the message once in each language's getting-started guide.
  The builder reuses it for these hints, including its copy button and event type.
- Recheck the guide and its worked example when a tool or source changes.

## Verification

Run the optional [headless site checks](../tests/browser/README.md) against the generated directory.

Canonical URLs, language alternates, Open Graph metadata and JSON-LD use the same public
base URL. The homepage describes the project and the guides use article markup. Social previews use the public-domain Nara Park photo with
localized alternative text. The map and daily demos remain outside the sitemap.

## Translations

Site labels and homepage strings live in `locales/<language>/`. The English guides use the original
Markdown in `docs/`. The English case study comes from the planner's worked example. Chinese
and Japanese articles live beside their locale catalogs. Links between articles stay in the same
language. Links to installation and other repository material
lead to the original documents.

The public demo uses the Kyoto–Nara sample in `japan-travel-visuals` as the source of truth. Each locale catalog
translates display text. IDs, dates, links, coordinates and evidence fields stay in the original
record. Review the locale text alongside any edits to the sample, especially changed source scope.
The map, daily guide and Markdown authoring brief are built from the localized records.
All three sites link to one Chinese PowerPoint and its rendered pages. The preview is a
standalone document outside the sitemap. The slide photos retain their individual licenses.

When the public sample changes, compare it with `assets/kyoto-nara/kyoto-nara.pptx`.
Update the slides, source links and photo credits in the notes before rendering new
1440 × 810 WebP previews. Match each page to its text and photo credits in `slides.json`.
Check the deck package for private data, embedded media metadata and external relationships.
Review the previews, then update only the exact reviewed hashes in `scripts/check_privacy.py`.
Keep the source deck and previews out of the plugin ZIP.

## Publish

After reviewing the source and preview, select **GitHub Actions** as the repository's Pages
source and manually run **Publish documentation to GitHub Pages** on `main` with the full
reviewed commit SHA. The workflow checks this SHA before building; a normal push does not deploy.
The workflow uses the Pages base URL for canonical links and the sitemap.

Check that the 36 canonical URLs and `sitemap.xml` return successful public responses.
The English pages retain their original URLs. Simplified Chinese uses `zh/`, and Japanese uses
`ja/`. Each page links to its equivalents with `hreflang`, with English as the default.
Interactive maps and daily plans are supplemental assets with `noindex`. Verify crawler access using the host's effective `robots.txt` at the origin root.
For a project site under a URL path, a file named `robots.txt` within that path is not the host's
crawler policy. Submit the sitemap after verifying the site's URL prefix in Search Console.

## Check search discovery after indexing

After the task pages appear in the index, repeat the original queries without a project or owner name:

- `Japan itinerary checker Codex`
- `Japan itinerary map PowerPoint agent skill`
- `日本自由行 行程校验 AI skill`
- `Hokuriku JR Pass Toyama Takaoka`
- `河口湖 富士山能见度 预报`
- `食べログ TableCheck カウンター 空席 確認`

After deployment, inspect the new URLs in Search Console and compare page impressions, clicks
and queries by locale over equivalent 28-day periods. Separate branded searches from task queries.
Record whether public web results and fresh agents without the installed plugin return or cite
the project or its task pages. Keep the dated queries, results and raw traces outside the checkout.
Deployment and a submitted sitemap do not establish indexing or ranking.

## Site typography

The site uses a locally served [Manrope](https://github.com/googlefonts/manrope) variable Latin
webfont under the [SIL Open Font License](assets/manrope-OFL.txt). The original Google Fonts
[v23 WOFF2 subset](https://fonts.gstatic.com/s/manrope/v23/xn7gYHE41ni1AdIRggexSvfedN4.woff2)
is distributed with its license. The privacy checker accepts only the reviewed bytes at the
source and Pages asset paths. The font and website are separate from the skill bundle.

## Travel illustrations and photographs

The homepage uses original inline SVGs in `templates/landscape.html`,
`templates/route-map.html` and `templates/showcase.html`. The scenery, railway and route are illustrative.
The train moves and the route draws as the reader scrolls. With reduced motion or
JavaScript disabled, the landscape stays still and the route is visible in full.

Social previews and the illustrated slide on the homepage use [DeerNaraJapan](https://commons.wikimedia.org/wiki/File:DeerNaraJapan.jpg)
by Taiko, released into the public domain. The archived `assets/kyoto-kiyomizu.jpg` comes from
[Kyoto from Kiyomizu-Dera](https://commons.wikimedia.org/wiki/File:Kyoto_from_Kiyomizu-Dera.jpg)
by Ray in Manila, licensed under [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/).

## Search performance

The production Pages build keeps the Search Console verification file at the root of
[the project URL prefix](https://www.scienjus.com/japan-travel-skills/). Keep the exact
file and URL in place after verification. The optional Actions secret `INDEXNOW_KEY`
holds 32 lowercase hexadecimal characters. The build serves that value at
`<project URL>/<key>.txt` for IndexNow verification. Both verification files are public
on the official site and excluded from the sitemap. Builds for other base URLs omit both.

Submit [sitemap.xml](https://www.scienjus.com/japan-travel-skills/sitemap.xml) in
[Search Console](https://search.google.com/search-console) and
[Bing Webmaster Tools](https://www.bing.com/webmasters/). For [IndexNow](https://www.indexnow.org/documentation),
use the project key URL as `keyLocation` and send only new or changed public URLs.
Building the site sends no submission requests.

Compare the last 28 complete days with the previous 28 in the Performance report.
Group by page and search query, then separate the `zh/` and `ja/` paths from English.
Check impressions, clicks, click-through rate and average position. Verify indexing
separately with URL Inspection. Search clicks alone cannot measure installations.

## Optional website analytics

The default build has no analytics tag or consent prompt. To enable measurement on
the official site, configure a Google tag with a single Google Analytics destination.
Set the repository Actions variables `GOOGLE_TAG_ID` (the public `GTM-` ID in the install
snippet) and `GA4_MEASUREMENT_ID` (the linked `G-` destination used for opt-out).
Publish a reviewed build. Remove both variables and rebuild to remove the integration.

The tag loads only after opt-in. Visitors can change their choice in the footer.
The site uses canonical URLs and sends the referring origin when available. It skips
URLs with query strings because enhanced measurement can read the original search terms.
Custom events carry no search input, copied text, or itinerary details. The map, daily
guide, slide preview and files created by installed skills contain no analytics code.

In GA4, compare page views with `copy_install_prompt`, `copy_install_command` and
`copy_prompt`. The first counts successful copies of the installation message on the setup
page and in guides. The second counts terminal command copies on the setup page.
The events `open_map`, `open_daily_plan`, `preview_slides` and `download_slides`
count clicks from documentation pages. They cannot confirm completed downloads,
installation or use. If enhanced measurement reports `file_download`, use only
`download_slides` when counting PPT clicks. Counts exclude visitors who decline tracking
or block the tag.

To test offline, build with `GOOGLE_TAG_ID=GTM-TEST1234 GA4_MEASUREMENT_ID=G-TEST123456`, then run
`node tests/browser/check_analytics.cjs /path/to/built-site /path/to/chrome`
using the [browser test setup](../tests/browser/README.md). The test intercepts
network requests and never sends analytics data.
