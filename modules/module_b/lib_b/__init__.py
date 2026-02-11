import numpy
import pydantic
import tomlkit


def get_versions() -> str:
    return f"""[Library B]
- numpy: {numpy.__version__}
- pydantic: {pydantic.__version__}
- tomlkit: {tomlkit.__version__}"""


def get_b() -> str:
    return "Library B"
