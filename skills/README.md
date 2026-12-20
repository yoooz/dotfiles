# Agent Skills

自作の agent skill を dotfiles で管理・配布するためのディレクトリ。

skill は出自によって管理方法を分ける：

| 出自 | 本体の場所 | dotfilesでの扱い |
|---|---|---|
| 自作カスタム | `skills/<name>/`（このディレクトリ） | symlink 経由で有効化 |
| 外部 (`npx skills add`) | `~/.claude/skills/<name>/`（CLI管理） | インストールコマンドを下に記録 |
| 公式 (`~/.agents/skills/`) | Anthropic管理 | 有効化リストを下に記録 |

## 自作カスタムskill

`skills/<skill-name>/SKILL.md` を作って `./install.sh` を実行すれば、各エージェントのスキルディレクトリに symlink が貼られる。

| スキル | Codex | Claude Code | Antigravity CLI |
|---|---|---|---|
| `craft-review` / `jot` / `my-review` / `review-renovate` | ✓ | ✓ | — |
| `ask-claude` | ✓ | — | ✓ |
| `ask-codex` | — | ✓ | ✓ |
| `ask-agy` | ✓ | ✓ | — |

Codex 用は `~/.agents/skills/` と `${CODEX_HOME:-~/.codex}/skills/`、Claude Code 用は
`~/.claude/skills/` に配置する。Codex の CLI とデスクトップ環境の両方に対応するため、
Codex 用の2か所は同じ実体へリンクする。
Antigravity 用の相談スキルは `~/.gemini/config/skills/` に配置する。
`install.sh` から呼ばれる `ai/antigravity/install.sh` が、既存の2つのスキルへリンクする。

`install.sh` は `skills/*/` をループするので、共通 skill 追加ごとにスクリプトを書き換える必要はない。

skill名は外部skillや公式skillと衝突させないこと（自作のsymlinkで上書きされる）。

### GitHub からインストール

dotfiles の symlink を使わない環境では、GitHub に反映済みの skill を `gh skill install` で導入できる。

```bash
gh skill install yoooz/dotfiles craft-review --agent claude-code --scope user
# Codex から Claude に相談する skill
gh skill install yoooz/dotfiles ask-claude --agent codex --scope user
# Claude から Codex に相談する skill
gh skill install yoooz/dotfiles ask-codex --agent claude-code --scope user
# Codex から Antigravity に相談する skill（Claude Code は --agent claude-code）
gh skill install yoooz/dotfiles ask-agy --agent codex --scope user
```

構成の検証: repository root で `gh skill publish --dry-run` を実行する。

### Renovate の依存更新 PR をレビューする

[`review-renovate`](review-renovate/SKILL.md) は、更新元のソース差分・利用側の影響・CI を確認し、
調査結果を事前確認なしで PR にコメントする。大量のコード調査は一段軽いモデルのサブエージェントへ委任する。
マージ判断・操作はユーザーが行う。通常の PR コメント確認ルールへの例外は `ai/AGENTS.md` にも記載する。

呼び出し例: `$review-renovate https://github.com/owner/repo/pull/123`

### Codex から Claude に相談する

`ask-claude` を導入すると、Codex に「Claude にこの設計を相談して」または
`$ask-claude この変更をレビューして` と依頼できる。
明示的な依頼がなくても、重要な設計判断や複雑な実装上の意思決定では Codex が能動的に相談する。
Claude は案の前提・反例・代替案を批判的に検討し、Codex が根拠を確認して作業を進める。
自明な修正や整形では自動相談しない。

前提はローカルの Claude Code CLI とログイン済みの認証。呼び出しスクリプトは
Claude Code 2.1.270 で利用できるオプションを使う。モデルは Claude 側の設定を引き継ぐ。
相談は毎回独立し、会話履歴は保存しない。具体的な動作と呼び出し方法は
[`ask-claude/SKILL.md`](ask-claude/SKILL.md) を参照。

Codex は `~/.agents/skills` の symlink を読み込む。追加後にスキルが表示されなければ
Codex を再起動する。配置の仕様は [OpenAI のスキルドキュメント](https://learn.chatgpt.com/docs/build-skills)、
呼び出しオプションは [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference) を参照。

### Claude から Codex に相談する

`ask-codex` を導入すると、Claude Code に「Codex にこの設計を相談して」または
`/ask-codex この変更をレビューして` と依頼できる。
明示的な依頼がなくても、重要な設計判断や複雑な実装上の意思決定では Claude が能動的に相談する。
Codex は案の前提・反例・代替案を批判的に検討し、Claude が根拠を確認して作業を進める。
自明な修正や整形では自動相談しない。

前提はローカルの Codex CLI とログイン済みの認証。呼び出しスクリプトは
codex-cli 0.153.4 で利用できるオプションを使う。モデルと reasoning effort は
`~/.codex/config.toml` を引き継ぐ。相談は毎回独立し、セッションは保存しない。
具体的な動作と呼び出し方法は [`ask-codex/SKILL.md`](ask-codex/SKILL.md) を参照。

### Codex・Claude Code から Antigravity に相談する

`ask-agy` を導入すると、「agy にこの設計を相談して」や「Antigravity にレビューして」と
依頼できる。Codex では `$ask-agy`、Claude Code では `/ask-agy` でも呼び出せる。
重要な設計判断・複雑な実装判断での能動的な相談も、既存の相談スキルと同じ方針。

前提は Python 3 とログイン済みの Antigravity CLI（`agy`）。agy 1.5.18 で動作確認。
モデル・推論設定は agy の既定値を引き継ぎ、`ASK_AGY_MODEL` でモデルを指定できる。
ファイル編集・コマンド・MCP・ブラウザ操作を拒否するセッション設定で呼び出す。
毎回新しい会話だが、会話・ログ保存やフック等の読み込みは無効化しない。
具体的な制約と呼び出し方法は [`ask-agy/SKILL.md`](ask-agy/SKILL.md) を参照。

3つの相談スクリプトは起動時に `ASK_CLAUDE=1` / `ASK_CODEX=1` / `ASK_AGY=1` を
子プロセスへ渡し、相談先からさらに別の相談先を呼ぶループを拒否する。
呼び出し先自身のセッションを示す環境変数でも再帰を検出する。

### Antigravity CLI から Codex・Claude に相談する

リポジトリ直下で `bash ai/antigravity/install.sh` を実行すると、両方の相談スキルを配置する。
起動中の `agy` では `/skills reload` を実行し、`/skills` で認識を確認できる。

```text
/ask-codex この設計の前提と代替案を検討して
/ask-claude この変更の失敗条件をレビューして
```

「Codex に相談して」「Claude にレビューして」という自然文でも利用できる。
重要な設計・実装判断では既存スキルと同じ基準で能動的に相談する。
相談先は読み取りと助言を担当し、返答を確かめて最終判断・実装を行うのは Antigravity。
ローカルの各 CLI と認証が必要で、モデル設定と再帰防止は上記と共通。

配置・再読み込みの仕様: [Antigravity のスキルドキュメント](https://antigravity.google/docs/skills)

## 外部skill（`npx skills add` でインストール）

再構築時は以下を手動で実行する。`-g` で user スコープ、`-y` で確認プロンプトをスキップ。

```bash
npx skills add shibayu36/agent-skills@gws-docs-to-markdown -g -y
```

更新確認: `npx skills check` / 一括更新: `npx skills update`

## 公式skill（Anthropic 提供）

本体は `~/.agents/skills/` 配下、`~/.claude/skills/<name> -> ../../.agents/skills/<name>` の symlink で有効化されている。本体は dotfiles で再現できないので、再構築時は `find-skills` 経由で手動再インストール。

- find-skills
- gws-docs
- gws-drive
- gws-sheets-read
