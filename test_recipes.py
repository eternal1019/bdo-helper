"""Run with: python -m unittest -v"""

import unittest

from recipes import categories, load_recipes, search


class RecipesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recipes = load_recipes()

    def test_data_loaded(self):
        self.assertGreaterEqual(len(self.recipes), 400)
        kinds = {r.kind for r in self.recipes}
        self.assertEqual(kinds, {"料理", "煉金", "加工"})
        # 同名允許（替代配方/不同份量），但名稱+材料不可完全重複
        keys = [(r.kind, r.name, r.ingredients, r.note) for r in self.recipes]
        self.assertEqual(len(keys), len(set(keys)))

    def test_search_by_name_and_ingredient(self):
        by_name = search(self.recipes, "奶茶")
        self.assertTrue(any(r.name == "奶茶" for r in by_name))
        by_ingredient = search(self.recipes, "蜂蜜")
        self.assertTrue(by_ingredient)
        self.assertTrue(all(
            "蜂蜜" in r.name or "蜂蜜" in r.effect
            or any("蜂蜜" in n for n, _ in r.ingredients)
            for r in by_ingredient
        ))

    def test_filter(self):
        alchemy = search(self.recipes, "", kind="煉金", category="香水類")
        self.assertTrue(alchemy)
        self.assertTrue(all(r.kind == "煉金" and r.category == "香水類" for r in alchemy))
        self.assertIn("克羅恩套餐", categories(self.recipes, "料理"))

    def test_shifted_rows_kept_ingredients(self):
        # 試算表部分列材料欄多一個空欄位，匯入時曾整列遺失材料
        by_name = {r.name: r for r in self.recipes}
        for name in ("簡單製作的克羅恩套餐", "風味獨特的克羅恩套餐",
                     "神奇的桑黃菇蔘雞湯", "神奇的艾亦爾套餐",
                     "神奇的艾亦爾特產品特餐"):
            self.assertTrue(by_name[name].ingredients, name)
        self.assertIn(("騎士團的戰鬥糧食", 1),
                      by_name["簡單製作的克羅恩套餐"].ingredients)
        # 皇室藥品箱續列（替代配方）不可遺失、名稱不可巢狀重複
        self.assertIn(("艾達尼亞的秘藥", 6),
                      by_name["道人藥品箱（替代配方）"].ingredients)
        self.assertFalse(any("（替代配方）（替代配方）" in r.name
                             for r in self.recipes))

    def test_ingredient_text_times(self):
        recipe = next(r for r in self.recipes if r.name == "醋")
        self.assertIn("×10", recipe.ingredient_text(10))


if __name__ == "__main__":
    unittest.main()
