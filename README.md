# Bazel Python Multi-Module Example

An example of managing pip dependencies across multiple Bazel modules using [rules\_python](https://github.com/bazel-contrib/rules_python) + bzlmod.

## Motivation

Consider a project with multiple Bazel modules.
Each Bazel module contains a Python library with its own pip constraints (e.g., `numpy>=2.0`).

For library development, each module should be buildable and testable standalone.
That means each module resolves pip dependencies independently, which may result in different versions of the same package across modules (e.g., `module_a` uses `numpy==1.26.4`, `module_b` uses `numpy==2.4.2`).

However, when modules are combined in a root module for integration, all modules must share a single, consistent set of dependency versions.

This repository demonstrates how sub-modules can build standalone with their own lock files, while the root module overrides them with a unified resolution.

## Directory structure

```
├── MODULE.bazel                  # Root module
├── BUILD.bazel
├── requirements.txt              # Resolved unified lock file (all modules + package)
├── modules/
│   ├── module_a/                 # module_a
│   │   ├── MODULE.bazel
│   │   ├── BUILD.bazel
│   │   ├── requirements.in       # numpy>=1.25,<3.0 / pydantic>=1.10 / PyYAML>=6.0
│   │   ├── requirements_dev.txt  # Resolved for standalone development of module_a
│   │   └── lib_a/
│   └── module_b/                 # module_b
│       ├── MODULE.bazel
│       ├── BUILD.bazel
│       ├── requirements.in       # numpy>=2.0,<3.0 / pydantic>=1.10,<2.0 / tomlkit
│       ├── requirements_dev.txt  # Resolved for standalone development of module_b
│       └── lib_b/
└── package/
    ├── BUILD.bazel               # py_binary that depends on module_a and module_b
    ├── requirements.in           # numpy<2.2.0 / transformations
    └── dump.py
```

## Standalone builds

Each module can be built and tested independently. Dependencies are resolved from their own `requirements.in`:

```shell
$ cd modules/module_a/

$ bazel run //:lock_requirements
$ bazel run //:dump
[Library A]
- numpy: 1.26.4
- pydantic: 2.12.5
- PyYAML: 6.0.3

$ bazel test //:test_lib_a
//:test_lib_a   PASSED in 1.0s

$ cd ../module_b/
$ bazel run //:lock_requirements
$ bazel run //:dump
[Library B]
- numpy: 2.4.2
- pydantic: 1.10.26
- tomlkit: 0.14.0

$ bazel test //:test_lib_b
//:test_lib_b   PASSED in 0.9s
```

## Integrated build

When built from the root, all modules share a single resolution.
The root module merges every `requirements.in` and resolves all dependency versions at once.

```shell
$ bazel run //:lock_requirements
$ bazel run //package:dump

[Library A]
- numpy: 2.1.3
- pydantic: 1.10.26
- PyYAML: 6.0.3
[Library B]
- numpy: 2.1.3
- pydantic: 1.10.26
- tomlkit: 0.14.0
[Package]
- numpy: 2.1.3
- pydantic: 1.10.26
- transformations: 2026.1.18

$ bazel run @module_a//:dump

[Library A]
- numpy: 2.1.3
- pydantic: 1.10.26
- PyYAML: 6.0.3

$ bazel run @module_b//:dump

[Library B]
- numpy: 2.1.3
- pydantic: 1.10.26
- tomlkit: 0.14.0
```

All modules now use `numpy==2.1.3`, a version that satisfies all constraints (`>=1.25,<3.0` from `module_a`, `>=2.0,<3.0` from `module_b`, and `<2.2.0` from `package`).

## How it works

### 1. Each sub-module exposes `requirements.in`

In each module's `BUILD.bazel`:

```python
exports_files(["requirements.in"])
```

This allows the root module to read each module's dependency constraints.

### 2. Sub-modules use `dev_dependency = True` for standalone toolchain and pip

In each sub-module's `MODULE.bazel`:

```python
# MODULE.bazel (each module)
# ...

# Only used in standalone builds
# These are IGNORED when module_a is not the root module.
python_dev = use_extension(
    "@rules_python//python/extensions:python.bzl", "python",
    dev_dependency = True,  # <-- this
)
python_dev.toolchain(is_default = True, python_version = "3.12")

pip_dev = use_extension(
    "@rules_python//python/extensions:pip.bzl", "pip",
    dev_dependency = True,  # <-- this
)
pip_dev.parse(
    hub_name = "pip",
    python_version = "3.12",
    requirements_lock = "//:requirements_dev.txt",  # module's own lock file
)

# This use_repo makes @pip available in BUILD files.
# When standalone: @pip is populated by `pip_dev.parse`.
# When under root: @pip is populated by the root's `pip.parse`.

pip = use_extension("@rules_python//python/extensions:pip.bzl", "pip")
use_repo(pip, "pip")
```

### 3. The root module merges all requirements and provides `@pip`

The root module's `MODULE.bazel` configures the toolchain and the `@pip` hub with unified dependencies:

```python
# MODULE.bazel (root)
# ...

# Python toolchain
python = use_extension("@rules_python//python/extensions:python.bzl", "python")
python.toolchain(is_default = True, python_version = "3.12")

# pip dependencies
pip = use_extension("@rules_python//python/extensions:pip.bzl", "pip")
pip.parse(
    hub_name = "pip",
    python_version = "3.12",
    requirements_lock = "//:requirements.txt",  # <-- unified lock file
)
use_repo(pip, "pip")
```

The root module's `BUILD.bazel` merges all `requirements.in` files and generates the unified lock:

```python
# BUILD.bazel (root)

genrule(
    name = "merged_requirements_in",
    srcs = [
        "@module_a//:requirements.in",
        "@module_b//:requirements.in",
        "//package:requirements.in",
    ],
    outs = ["_merged_requirements.in"],
    cmd = "cat $(SRCS) > $@",
)

pip_compile(
    name = "lock_requirements",
    requirements_in = ":_merged_requirements.in",
    requirements_txt = "requirements.txt",
)
```
