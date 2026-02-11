import lib_b
import unittest


class Test(unittest.TestCase):
    def test_get_b(self) -> None:
        assert lib_b.get_b() == "Library B"


if __name__ == "__main__":
    unittest.main()
