# Claude Code や Codex で日本旅行スキルを使うには

下の依頼文をエージェントに送り、導入が済んだら新しいチャットを開きます。OpenClaw や Hermes Agent などではターミナルのコマンドも使えます。どちらか一方を選んでください。

## 一文でインストールを依頼する

> この手順に沿って Japan Travel Skills をインストールしてください。\
> `https://raw.githubusercontent.com/ScienJus/japan-travel-skills/main/docs/installation.md`

富士山の眺望だけを調べる場合は「japan-fuji だけを入れて」と添えます。

## ターミナルでインストールする

Node.js 22.20 以上と npm を用意し、プロジェクトのディレクトリで次のコマンドを実行して、使いたいスキルを選びます。Claude Code や Codex にプラグイン一式を導入する場合は、上の一文で依頼できます。

```bash
npx skills add ScienJus/japan-travel-skills
```

地図やスライドには `japan-travel-visuals` を選びます。最新情報の検索には Python とインターネット接続が、飲食店の検索には追加の Python パッケージが必要です。PowerPoint の出力にはエージェント側のスライド作成ツールを使います。

## 富士山の眺望を調べる

> 河口湖から富士山を見るなら、明日と明後日の朝はどちらがよさそう？

両日の朝の予報を比較できているか確認しましょう。結果が出なければ「導入に問題があるのか、予報を取得できないのか教えて」と聞けます。

[食べログで夕食の店を探す](tabelog.md)ことも、[旅程から地図やスライドを作る](japan-itinerary-map-and-powerpoint.md)こともできます。

## 自分の旅程で試す

旅程作成と交通検索のスキルを導入したら、旅程にこの質問を添えて送ります。

> この旅程で最後の観光地を回ってから荷物を受け取っても、帰りの列車に間に合う？

[北陸6日間の例](../skills/japan-travel-planner/examples/hokuriku-six-days.md)では確認後の修正をたどれます。共有するのは日付、駅、公開リンクで十分です。予約番号、ログイン情報、身分証明書は不要です。検索は匿名の読み取り専用です。予約はご自身で各サイトから行ってください。
