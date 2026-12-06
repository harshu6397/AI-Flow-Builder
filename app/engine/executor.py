"""Runs a validated plan and records a step-by-step trace.

What each node sees (its "context"):
    the workflow input + the outputs of its direct parents
(later parents win if two parents produce the same key).

The run stops at the first failing node; nodes after it are marked "skipped".
The result is the merged outputs of the last nodes (the ones nothing depends on).
"""
import asyncio
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from app.engine.graph import Plan
from app.nodes.base import NodeError
from app.nodes.registry import NODE_TYPES
from app.schemas.workflow import StepTrace
from app.utils.logger import logger


@dataclass
class RunResult:
    status: str
    output: Dict[str, Any]
    steps: List[StepTrace]
    error: Optional[str]
    duration_ms: float


async def run_plan(plan: Plan, workflow_input: Dict[str, Any], node_timeout: float) -> RunResult:
    started = time.perf_counter()
    outputs: Dict[str, Dict[str, Any]] = {}
    steps: List[StepTrace] = []
    error: Optional[str] = None

    for index, node_id in enumerate(plan.order):
        node_type = plan.types[node_id]
        context: Dict[str, Any] = dict(workflow_input)
        for parent in plan.parents[node_id]:
            context.update(outputs[parent])

        node = NODE_TYPES[node_type]()
        step_start = time.perf_counter()
        try:
            result = await asyncio.wait_for(node.run(plan.params[node_id], context), timeout=node_timeout)
        except asyncio.TimeoutError:
            error = f"Node {node_id} timed out after {node_timeout:g}s"
        except NodeError as exc:
            error = f"Node {node_id}: {exc}"
        except Exception as exc:  # a bug in a node must not crash the API
            logger.error(f"Node {node_id} crashed: {exc!r}")
            error = f"Node {node_id} failed unexpectedly"

        duration = round((time.perf_counter() - step_start) * 1000, 1)
        if error:
            steps.append(StepTrace(node_id=node_id, type=node_type, status="error",
                                   inputs=context, error=error, duration_ms=duration))
            for skipped in plan.order[index + 1:]:
                steps.append(StepTrace(node_id=skipped, type=plan.types[skipped], status="skipped"))
            break

        outputs[node_id] = result.outputs
        steps.append(StepTrace(node_id=node_id, type=node_type, status="success", inputs=context,
                               outputs=result.outputs, meta=result.meta, duration_ms=duration))

    final: Dict[str, Any] = {}
    if not error:
        has_children = {p for parents in plan.parents.values() for p in parents}
        for node_id in plan.order:
            if node_id not in has_children:
                final.update(outputs[node_id])

    return RunResult(
        status="failed" if error else "success",
        output=final,
        steps=steps,
        error=error,
        duration_ms=round((time.perf_counter() - started) * 1000, 1),
    )
