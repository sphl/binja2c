# binja2c

Extracts pseudo-C code from binaries using Binary Ninja.

## Requirements

- Python 3.14+
- [uv](https://docs.astral.sh/uv/) (Python package and project manager)
- [Binary Ninja](https://binary.ninja) with its Python API installed

## Installation

Clone the repository and sync the environment with uv:

```bash
uv sync
```

## Usage

### Library

```python
from binja2c import get_pseudo_c_code

code = get_pseudo_c_code("<BINARY_FILE>")
print(code)
```

By default, the sections `.text`, `.rodata`, `.data`, and `.bss` are extracted. You can specify a custom list of section names:

```python
code = get_pseudo_c_code("<BINARY_FILE>", section_names=[".text"])
```

To run the extraction in a separate process (recommended; isolates crashes and segfaults in Binary Ninja):

```python
from binja2c import get_pseudo_c_code_proc

code = get_pseudo_c_code_proc("<BINARY_FILE>", timeout=60)
print(code)
```

### CLI

```bash
uv run binja2c <BINARY_FILE>
```
