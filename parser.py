"""Парсер Telegram через API GramGPT — каналы, группы, участники, комментаторы. Только stdlib.

    export GRAMGPT_API_KEY=ggk_live_...           # панель → Настройки → API-ключи
    python parser.py                              # список готовых настроек
    python parser.py members 101 102              # dry run на аккаунтах 101, 102
    python parser.py members 101 102 --launch     # запуск по-настоящему
    python parser.py results <task_id>            # забрать собранное

Замените плейсхолдеры @your_… на свои цели. Каждый payload — тело
POST /api/v1/tools/launch_parsing/, все поля: https://gramgpt.io/api/v1/docs/?lang=ru
"""

import json
import os
import sys
import urllib.error
import urllib.request
import uuid

API = "https://gramgpt.io/api/v1"

# name: (tool, payload without account_ids, what it does)
EXAMPLES = {
    # ── Площадки: поиск по ключевым словам и похожие ─────────────────────────
    "channels": ("launch_parsing", {
        "kind": "channels",
        "search_keywords": ["крипта", "трейдинг"],
        "config": {"results_limit": 200, "comments_filter": "only_open", "activity_filter": "only_active"},
    }, "каналы по ключевым словам: только активные и с открытыми комментариями"),
    "similar": ("launch_parsing", {
        "kind": "channels",
        "config": {"seed_links": ["@your_seed_channel"], "recursive_depth": 1},
    }, "похожие каналы от списка каналов-источников (рекомендации Telegram)"),
    "groups": ("launch_parsing", {
        "kind": "groups",
        "search_keywords": ["крипта", "трейдинг"],
        "config": {"suffixes_mode": "manual", "search_suffixes": ["чат"], "comments_filter": "only_open"},
    }, "группы по ключевым словам + окончание «чат», только где может писать любой"),

    # ── Люди: из чатов и из комментариев ─────────────────────────────────────
    "members": ("launch_parsing", {
        "kind": "users",
        "targets": ["@your_target_chat"],
        "config": {"members_limit": 1000, "skip_bots": True, "only_with_username": True},
    }, "участники открытой группы"),
    "authors": ("launch_parsing", {
        "kind": "messages",
        "targets": ["@your_target_chat"],
        "config": {"days_filter": 30, "messages_limit": 1000},
    }, "авторы сообщений в чате — когда список участников скрыт"),
    "commenters": ("launch_parsing", {
        "kind": "comments",
        "targets": ["@your_target_channel"],
        "config": {"posts_limit": 20, "comments_per_post": 100, "min_comment_length": 0,
                   "include_comment_text": True},
    }, "кто пишет в комментариях под последними постами канала"),
}


def call(method, path, key, payload=None):
    req = urllib.request.Request(
        f"{API}{path}",
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Idempotency-Key": str(uuid.uuid4()),
        },
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.load(e)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) == 2 and args[0] == "results":
        key = os.environ.get("GRAMGPT_API_KEY") or sys.exit("set GRAMGPT_API_KEY=ggk_live_...")
        print(json.dumps(call("GET", f"/tasks/{args[1]}/results/", key), ensure_ascii=False, indent=2))
        sys.exit(0)
    if len(args) < 2 or args[0] not in EXAMPLES:
        for name, (tool, _, what) in EXAMPLES.items():
            print(f"{name:12} {what}")
        print(f"{'results':12} python parser.py results <task_id> — забрать собранное")
        sys.exit(0 if not args else 1)
    key = os.environ.get("GRAMGPT_API_KEY") or sys.exit("set GRAMGPT_API_KEY=ggk_live_...")
    tool, payload, _ = EXAMPLES[args[0]]
    body = {**payload, "account_ids": [int(a) for a in args[1:]],
            "dry_run": "--launch" not in sys.argv, "skip_unavailable": True}
    print(json.dumps(call("POST", f"/tools/{tool}/", key, body), ensure_ascii=False, indent=2))
