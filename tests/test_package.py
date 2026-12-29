import unittest

import rootlens_ai


class PackageSmokeTest(unittest.TestCase):
    def test_application_package_is_importable(self):
        self.assertEqual(rootlens_ai.__name__, "rootlens_ai")


if __name__ == "__main__":
    unittest.main()
