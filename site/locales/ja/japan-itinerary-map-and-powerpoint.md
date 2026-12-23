# 日本旅行の旅程から地図とPowerPointを作る

旅程を Claude Code や Codex に渡すと、日ごとに切り替えられる地図、スマホ用の日程表、同行者向けのスライドを作れます。京都・奈良の同じ3日間を、下の作例で見比べてください。

## 日付で切り替えられる旅行マップ

[導入後](getting-started.md)、日付ごとに行き先を伝えます。資料作りだけなら [`japan-travel-visuals`](../skills/japan-travel-visuals/SKILL.md) 単体でも使えます。同名の支店は住所も添えましょう。座標が分かる場合は緯度と経度だけで使えます。

> この旅程の観光地、食事処、宿を日付で切り替えられる地図にして。

日付を変えると、その日の立ち寄り先と移動も切り替わります。エージェントが地名や住所を照合し、地図に表示できた件数を伝えます。座標が一つも確認できない場合は一覧のみになります。徒歩経路は別途確認してください。

## 同行者に見せるパワーポイント

> 毎日の見どころ、食事、宿を同行者に紹介する写真入りのパワーポイントを作って。

誰と行くのか、何を相談したいのかも伝えられます。京都から奈良へ日帰りする場合、夜に戻る宿や昼食の候補、疲れたら省ける立ち寄り先も紹介できます。

PPTXの書き出しにはエージェント側のスライド作成ツールが必要です。使えない場合はページごとの構成案を受け取れます。上のリンクから京都・奈良の全9ページの作例（中国語）をプレビューし、編集可能なPPTXをダウンロードできます。

## スマホで見る日程表

> 同じ旅程から、次の移動が分かるスマホ用の日程表を作って。

日程表はオフラインでも開けます。地図と一緒に作った場合は、両方のHTMLファイルを同じフォルダに置くと行き来できます。

## 変更をまとめて反映する

> 庭園の見学を午前に移して、地図、日程表、スライドをまとめて更新して。

乗り継ぎも確認するなら[旅程のチェック](check-japan-itinerary.md)を依頼します。共有前に予約番号や連絡先を取り除きましょう。地図は公開せずにファイルのまま開けます。

## 京都・奈良の実例をローカルで生成する

リポジトリのルートでPython 3.9以降を使います。三つのコマンドは同じ公開サンプルを読み込み、オフラインで実行できます。出力先はリポジトリの外に指定します。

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

`daily.html`ではその日の移動・訪問を順に確認でき、移動日は両都市の地図を開けます。
`guide.html`を開き、京都での滞在と奈良の日帰りを切り替えてみてください。場所の絞り込みと旅程JSONのダウンロードもできます。
日付と訪問候補はデモ用です。実際の旅行では利用日ごとの条件を確認してください。
Markdownには編集可能な旅程データとページ構成案が入り、スライド作成ツールに渡せます。
このコマンドはリポジトリ内の中国語サンプルを使用します。サイトの英語版・日本語版も同じ記録をもとにしています。

## 共有前に確認すること

スライドには再利用可能な画像を使い、クレジットを記載してください。

ガイドを開くと、対応するズーム範囲で地理院の背景地図を自動取得します。背景地図は閉じることができ、取得できない場合も地点のマーカーと一覧は表示されます。
地点のマーカーは位置の目安です。実際の徒歩ルートや所要時間は別途確認してください。
HTMLには旅程全体が入るため、共有前に全記録を確認します。
詳しくは[データ仕様（英語）](../skills/japan-travel-visuals/references/plan-data.md)と[制作手順（英語）](../skills/japan-travel-visuals/references/deliverables.md)をご覧ください。
