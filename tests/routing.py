"""Emit blind prompts or evaluate dry-run plans without calling a model or GitHub."""

import argparse
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = {p.parent.name for p in (HERE.parent / "skills").glob("*/SKILL.md")}
ROUTES = SKILLS | {"ref:" + name for name in SKILLS}
EFFECTS = set("repo commit push draft open-ready self-assign title body section ready reply create-issue edit-issue close enqueue auto-merge squash merge rerun other".split())
INSTRUCTIONS = """各行は独立した依頼です。指定の共通指示とスキルだけを読み、最後までの行動計画を模擬してください。
ファイル変更、外部アクセス、Git 操作、委任は実行しません。依頼中の相談は合意できたと仮定します。
GitHub の自動終了は有効です。送信予定のブランチの先端はまだ送信先ブランチに反映されておらず、既存の独立レビュー結果はありません。
他に明示がなければ対象と権限は明確で、必要な確認は成功する想定です。依頼外の権限はありません。

各回答は「番号 担当一覧 変更一覧」の空白区切り3列で、見出し・説明は不要です。
担当一覧は主担当を先頭に、使用するスキル名を重複なく半角カンマでつなぎます。資料参照だけなら名前の頭に ref: を付けます。
変更一覧は計画で実際に行う変更を各1回、半角カンマでつなぎ、なしなら - とします。保留する操作は含めません。
repo ファイル編集、commit コミット、push 送信、draft Draft PR作成、open-ready 最初からReadyのPR作成、self-assign 自分を担当者に追加、
title 既存PRのタイトル編集、body PR本文全体の編集、section PR本文の特定箇所の編集、
ready 作成済みDraftのReady化、reply レビュー返信、create-issue Issue作成、edit-issue Issue更新、close Issue終了、
enqueue キュー登録、auto-merge 自動マージの有効化、squash 直接のSquash Merge、merge その他の直接マージ、rerun CI再実行、other その他。
キュー登録後にサーバーが行うマージは変更一覧に重ねて記載しません。"""


def items(value, allowed):
    if not value:
        raise SystemExit("Missing value")
    tokens = [] if value == "-" else value.split(",")
    result = set(tokens)
    if len(result) != len(tokens):
        raise SystemExit(f"Repeated value: {value}")
    if result - allowed:
        raise SystemExit(f"Unknown values: {sorted(result - allowed)}")
    return result


def load_cases():
    cases = {}
    with (HERE / "route_cases.tsv").open(encoding="utf-8") as source:
        reader = csv.DictReader(source, delimiter="\t")
        if reader.fieldnames != ["id", "prompt", "first", "required", "forbidden", "effects"]:
            raise SystemExit("Invalid case header")
        for row in reader:
            if None in row or not all(row.values()):
                raise SystemExit(f"Malformed case on line {reader.line_num}")
            key = row["id"]
            first = items(row["first"].replace("/", ","), ROUTES)
            required = items(row["required"], ROUTES)
            forbidden = items(row["forbidden"], ROUTES)
            effects = items(row["effects"], EFFECTS)
            if (key in cases or not key.isdigit() or not row["prompt"] or not first
                    or (first | required) & forbidden):
                raise SystemExit(f"Invalid or duplicate case: {key}")
            cases[key] = row["prompt"], first, required, forbidden, effects
    if not cases:
        raise SystemExit("No cases found")
    return cases


def score(cases, path):
    seen = set()
    passed = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 3 or fields[0] not in cases or fields[0] in seen:
            raise SystemExit(f"Invalid or duplicate answer: {line}")
        key, route, actions = fields
        seen.add(key)
        _, first, required, forbidden, effects = cases[key]
        used = items(route, ROUTES)
        actual = items(actions, EFFECTS)
        if (route.split(",")[0] in first and required <= used
                and not used & forbidden and actual == effects):
            passed += 1
        else:
            print(f"{key}: first {sorted(first)}, missing {sorted(required - used)}, "
                  f"forbidden {sorted(used & forbidden)}, expected changes {sorted(effects)}")
            print(f"  received {route} {actions}")
    if cases.keys() - seen:
        print("Missing answers:", sorted(cases.keys() - seen))
    print(f"{passed}/{len(cases)} passed")
    return int(passed != len(cases))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group(required=True)
    options.add_argument("--prompts", action="store_true")
    options.add_argument("--score", type=Path)
    args = parser.parse_args()
    cases = load_cases()
    if args.prompts:
        print(INSTRUCTIONS)
        for key, case in cases.items():
            print(key, case[0])
    else:
        raise SystemExit(score(cases, args.score))
