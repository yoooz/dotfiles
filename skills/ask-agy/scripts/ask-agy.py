#!/usr/bin/env python3
"""Send one consultation to agy and print its final response."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


FRAMING = """あなたは相談元エージェントの相談相手として、設計・実装上の意思決定を独立に、批判的に検討します。日本語で回答してください。
相談元の案や説明を正しいと仮定せず、ユーザーの目的・制約、確認できる事実、相談元の解釈を区別してください。
結論に影響する前提の誤りや不足、具体的な反例・失敗条件、最も強い反論を検討してください。正しさ、互換性、性能、保守性などを比較し、より単純な代替案や、将来どの変更で案が破綻するかを示してください。
対象コードを必要に応じて直接読み、重要な指摘にはファイル名・行番号、具体例などの根拠を添えてください。未確認の推測は事実と区別し、情報が足りなければ結論が変わる条件を示してください。
批判のために欠点を捏造したり、無理に代替案を増やしたりしないでください。案が妥当なら、その理由と成立条件を説明してください。
担当は読み取りと助言のみです。ファイル編集、コマンド実行、MCP・ブラウザ利用、他エージェントやスキルへの委任は行いません。作業計画ファイルも作らず、返答は文章で返してください。

以下が相談内容です:
"""


def consultation_settings():
    # --settings で既存の read_file の拒否などを消さないよう、権限全体を引き継ぐ。
    path = Path.home() / ".gemini/antigravity-cli/settings.json"
    saved = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    permissions = saved.get("permissions", {}).copy()
    permissions["deny"] = list(permissions.get("deny", [])) + [
        "write_file(*)",
        "command(*)",
        "mcp(*)",
        "read_url(*)",
        "execute_url(*)",
    ]
    return {
        "agentMode": "",
        "toolPermission": "request-review",
        "permissions": permissions,
    }


def final_response(output):
    results = []
    for line in output.splitlines():
        if not line.strip():
            continue
        event = json.loads(line)
        if event.get("event") == "result":
            results.append(event["result"])
    if len(results) != 1:
        raise ValueError("agy の最終結果が1件ではありません。")
    result = results[0]
    if result.get("status") != "SUCCESS":
        raise ValueError(f"agy が失敗しました: {result.get('error') or result.get('status')}")
    response = result.get("response")
    if not isinstance(response, str) or not response.strip():
        raise ValueError("agy から返答を取得できませんでした。")
    return response


def main():
    parser = argparse.ArgumentParser(
        description="agy に相談する。相談文は --input-file または標準入力、返答は標準出力。",
        epilog="モデルを指定する場合: ASK_AGY_MODEL=... python3 ask-agy.py ...",
    )
    parser.add_argument("project_directory", nargs="?", default=".")
    parser.add_argument("--input-file", type=Path, help="UTF-8 の相談文ファイル。省略時は標準入力。")
    args = parser.parse_args()
    if any(os.environ.get(key) for key in (
        "ASK_AGY", "ASK_CLAUDE", "ASK_CODEX", "ANTIGRAVITY_CONVERSATION_ID"
    )):
        parser.error("Codex または Claude Code から使ってください。相談先からの再帰呼び出しはできません。")
    agy = shutil.which("agy")
    if agy is None:
        print("Error: Antigravity CLI (agy) が PATH にありません。", file=sys.stderr)
        return 127
    project = Path(args.project_directory).resolve()
    if not project.is_dir():
        parser.error(f"プロジェクトディレクトリが存在しません: {project}")
    if args.input_file is None and sys.stdin.isatty():
        parser.error("相談文を標準入力で渡してください。")
    try:
        consultation = args.input_file.read_text(encoding="utf-8") if args.input_file is not None else sys.stdin.read()
    except (OSError, UnicodeError) as error:
        parser.error(f"相談文を読み取れません: {error}")
    if not consultation.strip():
        parser.error("相談文が空です。")

    try:
        command = [
            agy,
            "--input-format", "stream-json",
            "--output-format", "stream-json",
            "--disable-slash-commands",
            "--settings", json.dumps(consultation_settings(), ensure_ascii=False),
        ]
        if os.environ.get("ASK_AGY_MODEL"):
            command.extend(["--model", os.environ["ASK_AGY_MODEL"]])
        message = {"event": "user", "message": {"content": FRAMING + consultation}}
        completed = subprocess.run(
            command,
            input=json.dumps(message, ensure_ascii=False) + "\n",
            stdout=subprocess.PIPE,
            encoding="utf-8",
            cwd=project,
            env={**os.environ, "ASK_AGY": "1"},
        )
        if completed.returncode:
            return completed.returncode if completed.returncode > 0 else 128 - completed.returncode
        print(final_response(completed.stdout))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
