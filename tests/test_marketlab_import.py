import unittest

import MarketLab


class MarketLabImportTest(unittest.TestCase):
    def test_marketlab_importable(self):
        self.assertEqual(MarketLab.__version__, "0.1.5")
        self.assertTrue(callable(MarketLab.main))


if __name__ == "__main__":
    unittest.main()
