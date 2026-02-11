import numpy
import pydantic
import yaml


def get_versions() -> str:
    return f"""[Library A]
- numpy: {numpy.__version__}
- pydantic: {pydantic.__version__}
- PyYAML: {yaml.__version__}"""


def get_a() -> str:
    return "Library A"
