# Living Midnight Artifact — セットアップ手順

オリジナルイラスト（実行できるPNG/APNGポリグロット）× リアルタイムPC生存心電図（Cloudflare Worker）× 16×10 共同モノクロドット絵キャンバス（タイムラプスGIF付き）で構成されたGitHubプロフィールREADMEです。

---

## 1. `profile.json` に自分の情報を入力する

[profile.json](profile.json) を開き、仮置きになっている項目を書き換えてください：

- `github_username`: あなたの GitHub ユーザー名
- `display_name`: 大きく表示する名前
- `handle_label`: `@ユーザー名`
- `tagline`: 一言プロフィール（英語）
- `meta_line`: 年齢・肩書き・タイムゾーンなど（例: `20 y/o · CS Student · JST`）
- `x_handle`: X の ID
- `secret_message`: 画像を Python で実行したときに表示される隠しメッセージ（配列）
- `pulse_worker_url`: Cloudflare Worker をデプロイするまでは空欄 `""` のままでOK（ローカルの `assets/pulse-*.svg` が使われます）
- `works`: 紹介したい2作品（`name`, `summary_line1`, `summary_line2`, `tech`, `repo_url`）

---

## 2. ローカル生成＆ポリグロット画像テスト

```bash
pip install -r requirements.txt
python scripts/build.py
```

### ① プレビュー確認
`preview.html` をブラウザで開くと、右上の **`Theme: Dark / Light`** で昼夜の変化やタイムラプスGIFを確認できます。

### ② 画像を Python として実行してみる（イースターエッグ確認）
```bash
python assets/portrait-dark.png
```
元イラストの24bit TrueColor半ブロックANSIアートと、あなたの隠しメッセージがターミナルに表示されます。

---

## 3. リアルタイムPC心電図（Cloudflare Workers 無料枠）を動かす

1. `worker/` ディレクトリへ移動し、KV Namespace を作成します：
   ```bash
   cd worker
   npx wrangler login
   npx wrangler kv namespace create VITAL_KV
   ```
2. 出力された `id` を [worker/wrangler.toml](worker/wrangler.toml) の `id = "..."` に貼り付けます。
3. 送信用の秘密トークンを設定してデプロイします：
   ```bash
   npx wrangler secret put BEAT_TOKEN
   npx wrangler deploy
   ```
4. デプロイされた URL（例: `https://nocturnal-vital-pulse.xxxx.workers.dev`）を [profile.json](profile.json) の `"pulse_worker_url"` に設定し、もう一度 `python scripts/build.py` を実行します。
5. 自分のPCでエージェントを起動すると、リアルタイム心電図が動き始めます（`--url` を省略すると [profile.json](profile.json) の `pulse_worker_url` を自動読み込みします。`--track-cadence` を付けると、打鍵文字は記録せず1分あたりの打鍵テンポだけを計測します・`pip install pynput psutil` でさらに精度が上がります）：
   ```bash
   python vital_agent/agent.py --token <設定したBEAT_TOKEN> --track-cadence
   ```

---

## 4. GitHub にプロフィールリポジトリとして公開する

1. GitHub で自分のユーザー名と**完全に同じ名前**の Public リポジトリ（`<username>/<username>`）を作成し、このディレクトリの中身を `main` ブランチへ push します。
2. `Settings` → `Actions` → `General` → **Workflow permissions** で **`Read and write permissions`** を選んで保存します。
3. `Actions` タブから **`Update Observatory`** を1回手動実行すると、あなたの実際のコミット履歴と今日の月齢が反映されます。
4. 以降、訪問者が `Shared Canvas` のリンクから Issue を送信すると、数秒でドット絵とタイムラプスGIFが自動更新されます。
