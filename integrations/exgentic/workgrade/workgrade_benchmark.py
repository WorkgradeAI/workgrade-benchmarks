"""Run five Workgrade tasks through Exgentic's standard runner."""

from typing import ClassVar, Literal

from ...core.benchmark import Benchmark


class WorkgradeBenchmark(Benchmark):
    display_name: ClassVar[str] = "Workgrade · Changing instructions"
    slug_name: ClassVar[str] = "workgrade"
    subset: Literal["changing_instructions"] = "changing_instructions"

    @classmethod
    def _get_evaluator_class(cls):
        return "exgentic.benchmarks.workgrade.workgrade_eval:WorkgradeEvaluator"

    @classmethod
    def _get_session_class(cls):
        return "exgentic.benchmarks.workgrade.workgrade_eval:WorkgradeSession"
