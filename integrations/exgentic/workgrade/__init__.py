"""Workgrade's local registration for the Exgentic Python API."""


def register():
    """Make Workgrade available by name in this process. Preserve other entries."""
    from ...interfaces.registry import BENCHMARKS, RegistryEntry

    entry = RegistryEntry(
        slug_name="workgrade",
        display_name="Workgrade · Changing instructions",
        module="exgentic.benchmarks.workgrade.workgrade_benchmark",
        attr="WorkgradeBenchmark",
        kind="benchmark",
        subsets=("changing_instructions",),
        subset_arg="subset",
        task_id_type="str",
    )
    if BENCHMARKS.setdefault(entry.slug_name, entry) != entry:
        raise ValueError("A different registration already uses the Workgrade name")
