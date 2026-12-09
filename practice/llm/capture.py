"""Сохранить текст локальной модели для учебного помощника."""
import argparse
import hashlib
import http.client
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

DEMO = Path(__file__).resolve().parents[1] / "lab" / "demo.py"


def request(path, payload=None):
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    client = http.client.HTTPConnection("127.0.0.1", 11434, timeout=120)
    try:
        client.request("GET" if body is None else "POST", "/api/" + path, body,
                       headers={"Content-Type": "application/json"})
        response = client.getresponse()
        if response.status != 200:
            raise ValueError(f"Ollama ответила HTTP {response.status} на /api/{path}.")
        data = response.read(2_000_001)
        if len(data) > 2_000_000:
            raise ValueError("Ответ Ollama превышает учебный лимит.")
        result = json.loads(data.decode("utf-8"))
        if not isinstance(result, dict):
            raise ValueError("Неожиданный формат ответа Ollama.")
        return result
    finally:
        client.close()


def local_digest(model, api):
    items = api("tags").get("models")
    if not isinstance(items, list):
        raise ValueError("Ollama не вернула список установленных моделей.")
    for item in items:
        if not isinstance(item, dict) or item.get("name") != model:
            continue
        if item.get("remote_host") or item.get("remote_model") or "cloud" in model.lower():
            raise ValueError("Для эксперимента выберите локальную модель.")
        digest = item.get("digest")
        if not isinstance(digest, str) or not re.fullmatch(r"(?:sha256:)?[0-9a-fA-F]{64}", digest):
            raise ValueError("У модели нет ожидаемого SHA-256 digest.")
        return digest
    raise ValueError("Укажите полное имя установленной модели из ollama list.")


def capture(model, prompt, api=request):
    if not re.fullmatch(r"[A-Za-z0-9_./:-]{1,200}", model):
        raise ValueError("Имя модели должно совпадать с тегом из ollama list.")
    digest = local_digest(model, api)
    parameters = {"model": model, "prompt": prompt, "stream": False,
                  "options": {"temperature": 0.2, "num_predict": 128}}
    answer = api("generate", parameters)
    if (answer.get("model") != model or answer.get("done") is not True or
            answer.get("remote_host") or answer.get("remote_model")):
        raise ValueError("Ollama не подтвердила завершение локальной генерации выбранной моделью.")
    draft = answer.get("response")
    if not isinstance(draft, str) or not draft.strip() or len(draft.encode("utf-8")) > 4096:
        raise ValueError("Нужен непустой черновик до 4096 байт UTF-8.")
    if any(unicodedata.category(c).startswith("C") and c not in "\n\r\t" for c in draft):
        raise ValueError("Черновик содержит управляющий символ.")
    if local_digest(model, api) != digest:
        raise ValueError("Версия модели изменилась во время эксперимента, повторите запись.")
    return {"model": model, "draft": draft, "digest": digest,
            "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
            "options": parameters["options"]}


def read_prompt(demo=DEMO):
    return subprocess.check_output(
        [sys.executable, str(demo), "--show-prompt"],
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        encoding="utf-8",
    ).rstrip("\r\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, help="Полное имя уже установленной локальной модели.")
    parser.add_argument("--output", type=Path, help="Новый JSON-файл. По умолчанию выводится в терминал.")
    args = parser.parse_args()
    try:
        prompt = read_prompt()
        result = json.dumps(capture(args.model, prompt), ensure_ascii=False, indent=2) + "\n"
        if args.output:
            with args.output.open("x", encoding="utf-8") as target:
                target.write(result)
        else:
            print(result, end="")
    except (OSError, ValueError, subprocess.CalledProcessError, http.client.HTTPException) as exc:
        parser.exit(1, f"Не удалось сохранить черновик: {exc}\n")


if __name__ == "__main__":
    main()
