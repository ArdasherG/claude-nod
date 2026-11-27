#!/usr/bin/env python3
"""Хук Claude Code: закрывает вопросы в Telegram, на которые ответили в терминале.

События:
  PostToolUse, PostToolUseFailure — инструмент выполнился, значит его
      разрешили. Закрываем вопрос именно про этот инструмент.
  UserPromptSubmit — человек пишет в терминале, значит Claude сейчас ничего
      не ждёт. Закрываем все вопросы этой сессии.
  (Stop делает то же самое в tg_notify.py.)

Запрет в терминале отдельного события не даёт, но после него ход
прерывается, и вопрос закроется по следующему UserPromptSubmit или Stop.

Хук срабатывает после каждого инструмента, поэтому без открытых вопросов
выходит сразу, ничего не читая и не трогая сеть. Ничего не печатает и
всегда выходит с кодом 0.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tg_common as tg                                            # noqa: E402

BY_TOOL = ("PostToolUse", "PostToolUseFailure")


def main():
    try:
        if not any(tg.STATE_DIR.glob("pending-*.json")):
            return                          # частый случай: закрывать нечего
    except Exception:
        return
    raw = sys.stdin.read()
    payload = json.loads(raw) if raw and raw.strip() else {}
    if not isinstance(payload, dict):
        return
    session = payload.get("session_id")
    event = str(payload.get("hook_event_name") or "")
    key = None
    if event in BY_TOOL:
        key = tg.request_key(str(payload.get("tool_name") or "?"),
                             payload.get("tool_input") or {})
    token = tg.read_env().get("TG_TOKEN", "")
    closed = tg.close_answered(token, session, key)
    if closed:
        tg.log({"tool": event, "session": session, "via": "closed_in_terminal",
                "count": closed})


if __name__ == "__main__":
    try:
        main()
    except BaseException as exc:          # молчать обязаны при любой ошибке
        tg.debug("ошибка: %r" % exc)
    sys.exit(0)
