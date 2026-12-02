# Usage & Examples

## Python API

```python
from fuzz_state_machine import FSMOracle, PlanFuzzValidator, TaskState

val = PlanFuzzValidator("examples/valid_plan.md")
ok, errors = val.validate_invariants()
print("Valid:", ok, errors)

seq_ok, reason = FSMOracle.validate_sequence(
    [TaskState.REASONING, TaskState.CRITIQUE_GATE, TaskState.MUTATION_PREPARE, TaskState.SYNTHESIS],
    is_mutation_task=True,
)
print("Sequence:", seq_ok, reason)
```

## Running the Examples

```bash
PYTHONPATH=src python examples/01_quickstart.py
PYTHONPATH=src python examples/02_real_world_pipeline.py
PYTHONPATH=src python examples/03_edge_cases_and_benchmark.py
```
