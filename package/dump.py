import lib_a
import numpy
import pydantic
import lib_b
import transformations

print(lib_a.get_versions())
print(lib_b.get_versions())

print(f"""[Package]
- numpy: {numpy.__version__}
- pydantic: {pydantic.__version__}
- transformations: {transformations.__version__}""")
