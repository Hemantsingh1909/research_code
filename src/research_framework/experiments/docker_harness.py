from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any


def load_module(entry_point: str) -> Any:
    path = Path("/workspace") / entry_point
    spec = importlib.util.spec_from_file_location("generated_application", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load entry point: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run() -> None:
    adapter = json.loads(os.environ["ADAPTER_JSON"])
    test = json.loads(os.environ["TEST_JSON"])
    adapter_type = adapter["adapter_type"]
    entry_point = adapter["entry_point"]

    try:
        sys.path.insert(0, "/workspace")
        for action in test.get("setup", []):
            if action["action"] == "write_file":
                path = Path(action["path"])
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(action["content"], encoding="utf-8")

        if adapter_type == "python_callable":
            module = load_module(entry_point)
            captures = {}
            steps = test.get("operation_sequence", [])
            if not steps:
                operation = adapter["operation_map"].get(
                    test["operation"],
                    test["operation"],
                )
                steps = [{"callable_name": operation, "input": test["input"]}]
            actual = None
            for step in steps:
                callable_object = getattr(module, step["callable_name"])
                actual = callable_object(**step.get("input", {}))
                if step.get("mutate_result") == "clear":
                    actual.clear()
                if step.get("capture"):
                    captures[step["capture"]] = actual
                if step.get("result_transform") == "first":
                    actual = actual[0]
                elif step.get("result_transform") == "titles":
                    actual = [item["title"] for item in actual]
            if captures:
                actual = captures
            if test.get("result_source") == "file":
                actual = Path(test["result_path"]).read_text(encoding="utf-8")
            print(json.dumps({"actual": actual, "error": None}))
        elif adapter_type == "json":
            result = subprocess.run(
                [sys.executable, str(Path("/workspace") / entry_point)],
                input=json.dumps(test["input"]),
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0:
                print(json.dumps({"actual": None, "error": result.stderr}))
            else:
                print(json.dumps({"actual": json.loads(result.stdout), "error": None}))
        elif adapter_type == "cli":
            command = [sys.executable, str(Path("/workspace") / entry_point)]
            command.extend(str(value) for value in test["input"].values())
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=False,
            )
            print(json.dumps({
                "actual": result.stdout.strip(),
                "error": result.stderr if result.returncode != 0 else None,
            }))
        else:
            raise ValueError(f"Unsupported Docker adapter: {adapter_type}")
    except Exception as exc:
        print(json.dumps({"actual": None, "error": f"{type(exc).__name__}: {exc}"}))


if __name__ == "__main__":
    run()
