import asyncio
import subprocess

import pytest

from pytest_subprocess.utils import Any
from pytest_subprocess.utils import Command
from pytest_subprocess.utils import Program
from pytest_subprocess.utils import Regex


@pytest.mark.parametrize("command_type", [list, tuple, "string"])
@pytest.mark.parametrize(
    "pattern, arguments",
    [
        (["tool", Any(min=1), "end"], ["tool", "end", "end"]),
        (["tool", Any(), "end"], ["tool", "end", "end"]),
        (
            ["tool", Any(), "end", "ok"],
            ["tool", "end", "wrong", "end", "ok"],
        ),
        (
            ["tool", Any(min=1, max=2), "middle", Any(max=1), "end"],
            ["tool", "middle", "middle", "end"],
        ),
        (["tool", Any(min=1), Regex("end")], ["tool", "end", "end"]),
        (
            ["tool", Any(min=1), Program("python")],
            ["tool", "first/python", "second/python"],
        ),
    ],
)
def test_wildcard_can_consume_an_earlier_matching_argument(
    pattern, arguments, command_type
):
    command = (
        " ".join(arguments) if command_type == "string" else command_type(arguments)
    )
    assert Command(pattern) == command


@pytest.mark.parametrize(
    "pattern, arguments",
    [
        (["tool", Any(min=1), "end"], ["tool", "end"]),
        (["tool", Any(max=1), "end"], ["tool", "a", "b", "end"]),
        (["tool", Any(), "end", "ok"], ["tool", "end", "wrong"]),
        (
            ["tool", Any(min=1, max=2), "middle", Any(max=1), "end"],
            ["tool", "middle", "end"],
        ),
        (["tool", Any(max=-1)], ["tool"]),
    ],
)
def test_wildcard_still_requires_all_arguments_and_bounds(pattern, arguments):
    assert Command(pattern) != arguments


@pytest.mark.parametrize("command_type", [list, tuple, "string"])
def test_register_matches_a_complete_suffix_after_repeated_anchors(fp, command_type):
    fp.register(["tool", fp.any(min=1), "end", "ok"], stdout="matched")
    arguments = ["tool", "end", "wrong", "end", "ok"]
    command = (
        " ".join(arguments) if command_type == "string" else command_type(arguments)
    )
    assert subprocess.check_output(command) == b"matched"


@pytest.mark.asyncio
async def test_async_registration_matches_a_later_anchor(fp):
    fp.register(["tool", fp.any(min=1), "end"], stdout="matched")
    process = await asyncio.create_subprocess_exec(
        "tool", "end", "end", stdout=subprocess.PIPE
    )
    stdout, stderr = await process.communicate()
    assert stdout == b"matched"
    assert stderr is None
    assert process.returncode == 0


def test_call_count_includes_repeated_anchors(fp):
    fp.register(["tool", "end", "end"])
    subprocess.run(["tool", "end", "end"], check=True)
    assert fp.call_count(["tool", fp.any(min=1), "end"]) == 1


def test_many_wildcards_do_not_depend_on_python_recursion_depth():
    command = Command(["tool"] + [Any(max=1), "end"] * 1100)
    assert command == ["tool"] + ["end"] * 1100


def test_large_wildcard_bound_does_not_require_that_many_arguments():
    command = Command(["tool", Any(max=10**20), "end"])
    assert command == ["tool", "end", "end"]
