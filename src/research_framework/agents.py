from __future__ import annotations

from .experiment_logger import ExperimentLogger, sha256_text
from .models import CodeGenerationOutput, DesignOutput, RequirementsOutput
from .ollama_client import OllamaClient


class BaseAgent:
    agent_name = "base"
    prompt_version = "1.0"
    schema = None
    system_prompt = ""

    def __init__(self, client: OllamaClient, logger: ExperimentLogger) -> None:
        self.client = client
        self.logger = logger

    def run(self, task_id: str, user_prompt: str):
        result = self.client.generate(self.system_prompt, user_prompt, self.schema)
        self.logger.log(
            "agent_completed",
            {
                "task_id": task_id,
                "agent_name": self.agent_name,
                "prompt_version": self.prompt_version,
                "schema_version": "1.0",
                "schema_name": self.schema.__name__,
                "provider": "ollama_local",
                "model": result.model,
                "prompt_sha256": sha256_text(self.system_prompt + "\n" + user_prompt),
                "system_prompt": self.system_prompt,
                "user_prompt": user_prompt,
                "raw_response": result.raw_response,
                "prompt_eval_count": result.prompt_eval_count,
                "eval_count": result.eval_count,
                "latency_seconds": round(result.duration_seconds, 4),
                "structured_output_valid": True,
            },
        )
        return result.parsed


class RequirementAnalyst(BaseAgent):
    agent_name = "requirement_analyst"
    schema = RequirementsOutput
    system_prompt = """You are a rigorous software requirements analyst. Convert the task into
clear, atomic, testable requirements. Include measurable acceptance criteria, assumptions,
ambiguities, scope boundaries, priority and risk. Do not invent requirements unrelated to the
request. If essential details are unknown, state them as ambiguities and set clarification_needed.
Return only the required structured output."""

    def analyze(self, task_id: str, description: str) -> RequirementsOutput:
        return self.run(task_id, f"Analyze this software task:\n{description}")


class SoftwareDesigner(BaseAgent):
    agent_name = "software_designer"
    schema = DesignOutput
    system_prompt = """You are a software architect. Produce an implementable design from the
provided requirements. Specify modules, responsibilities, callable interfaces, data models,
error handling and tests. Map every requirement ID to one or more concrete modules/interfaces.
Do not omit requirements. Return only the required structured output."""

    def design(
        self,
        task_id: str,
        requirements: RequirementsOutput,
        interface_contract: str | None = None,
    ) -> DesignOutput:
        prompt = (
            "Design a solution for these requirements:\n"
            + requirements.model_dump_json(indent=2)
        )
        if interface_contract:
            prompt += (
                "\nCANONICAL BENCHMARK INTERFACE:\n"
                + interface_contract
                + "\nPreserve the exact entry-point file, callable names "
                "and signatures in the design."
            )
        return self.run(task_id, prompt)


class CodeGenerator(BaseAgent):
    agent_name = "code_generator"
    schema = CodeGenerationOutput
    system_prompt = """You are a careful Python software engineer. Implement the supplied design and
all mandatory requirements. Return complete source files with relative paths and raw file contents
(no Markdown fences inside content). The exact entry-point file must directly expose every required
public callable as a module-level function. Do not implement required callables only as class methods.
Do not replace the entry point with a wrapper or CLI placeholder. Keep helper modules optional,
but re-export or directly define every required public callable in the entry point. Include input
validation, explicit error handling and testable interfaces. Never execute code."""

    def generate(
        self,
        task_id: str,
        requirements: RequirementsOutput,
        design: DesignOutput,
        interface_contract: str | None = None,
    ) -> CodeGenerationOutput:
        prompt = (
            "Implement this software.\nREQUIREMENTS:\n"
            + requirements.model_dump_json(indent=2)
            + "\nDESIGN:\n"
            + design.model_dump_json(indent=2)
        )
        if interface_contract:
            prompt += (
                "\nREQUIRED GENERATION CONTRACT:\n"
                + interface_contract
                + "\nWrite the exact entry-point file and callable names "
                "from this contract. The entry-point filename is mandatory "
                "and must not be renamed. Every required callable must be "
                "defined or re-exported as a module-level function in that "
                "entry point. Organize helper modules as needed, but make "
                "the entry point importable and executable."
            )
        return self.run(task_id, prompt)
