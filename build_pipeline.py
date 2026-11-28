"""Ordered build stages with explicit dependencies and failure boundaries."""
from contextlib import nullcontext
from dataclasses import dataclass
from typing import Callable
from pathlib import PurePosixPath, PureWindowsPath


class BuildPlanError(ValueError):
    """The complete plan is invalid; no stage may run."""


class BuildStageError(RuntimeError):
    """A stage failed; later stages and packaging must not run."""


@dataclass(frozen=True)
class Stage:
    name: str
    action: Callable
    requires: tuple
    provides: tuple
    files: tuple = ()


def validate_plan(stages):
    names = set()
    available = set()
    for stage in stages:
        if not stage.name or stage.name in names:
            raise BuildPlanError(f'Duplicate or empty stage name: {stage.name!r}')
        if not callable(stage.action):
            raise BuildPlanError(f'{stage.name}: action is not callable')
        missing = set(stage.requires) - available
        if missing:
            raise BuildPlanError(f'{stage.name}: missing earlier inputs: {sorted(missing)}')
        overlap = set(stage.provides) & available
        if overlap or len(set(stage.provides)) != len(stage.provides):
            raise BuildPlanError(f'{stage.name}: output already provided: {sorted(overlap)}')
        for path in stage.files:
            # Output contracts are relative to the generated mod directory.
            relative = PurePosixPath(path)
            windows = PureWindowsPath(path)
            if not path or relative.is_absolute() or windows.drive or windows.root or '..' in relative.parts or '..' in windows.parts:
                raise BuildPlanError(f'{stage.name}: invalid output path: {path}')
        names.add(stage.name)
        available.update(stage.provides)
    return frozenset(available)


def run_pipeline(context, stages, *, stage_scope=nullcontext):
    stages = tuple(stages)
    validate_plan(stages)  # Validate the whole plan before any generation/write.
    completed = []
    for stage in stages:
        print(f'Build stage: {stage.name}', flush=True)
        try:
            with stage_scope(stage.name):
                stage.action(context)
            for relative in stage.files:
                if not (context.mod / relative).is_file():
                    raise FileNotFoundError(f'Missing stage output: {relative}')
        except Exception as error:
            raise BuildStageError(f'Build stage {stage.name!r} failed: {error}') from error
        completed.append(stage.name)
    return tuple(completed)
