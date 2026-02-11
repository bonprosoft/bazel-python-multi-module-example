import lib_a
import unittest


class Test(unittest.TestCase):
    def test_get_a(self) -> None:
        assert lib_a.get_a() == "Library A"


if __name__ == "__main__":
    unittest.main()
