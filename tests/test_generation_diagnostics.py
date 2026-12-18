from types import SimpleNamespace

from research_framework.experiments.generation_diagnostics import (
    create_diagnostic_report,
)
from research_framework.models import CodeGenerationOutput


class FakeClient:
    model = "test-model"
    temperature = 0.1

    def environment_metadata(self):
        return {"model": self.model}

    def generate(self, system_prompt, user_prompt, schema):
        del system_prompt, user_prompt, schema
        code = CodeGenerationOutput(
            implementation_summary="test",
            files=[
                {
                    "path": "application.py",
                    "purpose": "test",
                    "content": "def create(item_id: str, name: str) -> dict:\n"
                    "    return {'item_id': item_id, 'name': name}\n",
                }
            ],
        )
        return SimpleNamespace(
            parsed=code,
            model=self.model,
            prompt_eval_count=10,
            eval_count=20,
            duration_seconds=0.01,
            raw_response=code.model_dump_json(),
        )


def test_generation_diagnostic_report_is_created(tmp_path):
    report = create_diagnostic_report(
        task_id="TASK-P5-001",
        baseline_id="B1",
        run_number=1,
        output_dir=tmp_path,
        model="test-model",
        experiment_id="P5-3-4-DIAGNOSTIC-B1",
        client=FakeClient(),
    )

    assert report["experiment_id"] == "P5-3-4-DIAGNOSTIC-B1"
    assert report["common_generation_prompt"]
    assert report["raw_ollama_responses"]
    assert report["raw_ollama_responses"][0]["raw_response"]
    assert report["raw_ollama_responses"][0]["raw_response_sha256"]
    assert report["interface_compliance"]["status"] in {
        "PASS",
        "FAIL",
    }
    assert (
        tmp_path
        / "TASK-P5-001"
        / "B1"
        / "run-1"
        / "TASK-P5-001"
        / "generation_diagnostic.json"
    ).exists()
