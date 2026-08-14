# Copyright 2026 Stephan Lipp
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import sys
from collections.abc import Sequence
from multiprocessing import Process, Queue
from pathlib import Path

import binaryninja as bn
from binaryninja import LinearViewCursor, LinearViewObject


def get_pseudo_c_code(binary_file: str | Path, section_names: Sequence[str] | None = None) -> str:
    """Extract the pseudo C code from the specified sections of a binary file.

    Args:
        binary_file (str | Path): Path to the binary file to analyze.
        section_names (Sequence[str] | None, optional): Names of the sections to extract pseudo C code from. Defaults to
        None, which means the sections .text, .rodata, .data, and .bss will be used.

    Returns:
        str: Extracted pseudo C code.
    """
    if section_names is None:
        section_names = [".text", ".rodata", ".data", ".bss"]

    with bn.load(binary_file, update_analysis=True) as bv:
        linear_view = LinearViewObject.language_representation(bv, language="Pseudo C")
        cursor = LinearViewCursor(linear_view)

        # Get the start and end addresses of the specified sections
        section_infos = [
            (section.name, section.start, section.end)
            for section_name in section_names
            if (section := bv.get_section_by_name(section_name)) is not None
        ]

        code_lines = []

        for _, section_start, section_end in section_infos:
            # Move the cursor to the start of the section
            cursor.seek_to_address(section_start)

            while True:
                if cursor.current_object.start >= section_end:
                    break

                if cursor.current_object.identifier.name != "Hex line":
                    for line in cursor.lines:
                        line_tokens = line.contents.tokens
                        if len(line_tokens) > 1:
                            # Skip the first token (address) and join the rest to form the code line
                            line_text = "".join(token.text for token in line_tokens[1:])
                            code_lines.append(line_text)

                if not cursor.next():
                    break

        return os.linesep.join(code_lines)


def _worker(queue: Queue[tuple[str, str]], binary_file: str | Path, section_names: Sequence[str] | None) -> None:
    """Helper function to run "get_pseudo_c_code" in a separate process."""
    try:
        result = get_pseudo_c_code(binary_file, section_names)
        queue.put(("success", result))
    except Exception as err:
        queue.put(("error", str(err)))


def get_pseudo_c_code_proc(
    binary_file: str | Path, section_names: Sequence[str] | None = None, timeout: int = 60
) -> str:
    """Extract the pseudo C code from the specified sections of a binary file in a separate process.

    This function calls "get_pseudo_c_code" in a separate process to prevent the entire application from crashing if
    Binary Ninja encounters a segmentation fault.

    Args:
        binary_file (str | Path): Path to the binary file to analyze.
        section_names (Sequence[str] | None, optional): Names of the sections to extract pseudo C code from. Defaults to
        None, which means the sections .text, .rodata, .data, and .bss will be used.
        timeout (int, optional): Timeout in seconds for the subprocess. Defaults to 60 seconds.

    Returns:
        str: Extracted pseudo C code.
    """
    queue: Queue[tuple[str, str]] = Queue()

    process = Process(target=_worker, args=(queue, binary_file, section_names))
    process.start()

    try:
        # Using a timeout is critical here! If Binary Ninja segfaults, "_worker" will crash BEFORE putting anything in
        # the queue. A blocking "queue.get()" would hang forever.
        status, result = queue.get(timeout=timeout)
    except Exception:
        # Catch any exception (incl. "queue.Empty")
        status, result = "error", "Subprocess crashed or timed out before returning a result."

    process.join()

    if process.exitcode != 0:
        raise RuntimeError(
            f"Subprocess terminated with a non-zero exit code ({process.exitcode}), likely due to a segmentation fault "
            "in Binary Ninja."
        )

    if status == "error":
        raise RuntimeError(f"Failed to extract pseudo C code: {result}")

    return result


def main() -> None:
    print(get_pseudo_c_code_proc(sys.argv[1]))


if __name__ == "__main__":
    main()
