import unittest

from prices import parse_api_price


def payload(history):
    return {"result": {"data": {"itemId": 767337,
            "enhancementLevels": [{"enhancementLevel": 0, "history": history}]}}}


class ParseApiPriceTest(unittest.TestCase):
    def test_latest_price(self):
        p = payload([
            {"time": "2026-12-22T22:00:00", "price": 2160000000, "inStock": 93},
            {"time": "2026-12-22T23:00:00", "price": 2160000000, "inStock": 90},
        ])
        self.assertEqual(parse_api_price(p), 21.6)

    def test_empty_history(self):
        self.assertIsNone(parse_api_price(payload([])))

    def test_bad_shape(self):
        self.assertIsNone(parse_api_price({"error": {"message": "x"}}))
        self.assertIsNone(parse_api_price({}))

    def test_anomalous_low_price_rejected(self):
        p = payload([{"time": "2026-12-22T23:00:00", "price": 100}])
        self.assertIsNone(parse_api_price(p))


if __name__ == "__main__":
    unittest.main()
