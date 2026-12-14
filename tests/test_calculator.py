import unittest
from decimal import Decimal

from src.domain.models import BuildingInfo, EstimateResult
from src.domain.calculator import (
    calculate_total_area,
    calculate_concrete_volume,
    calculate_rebar_weight,
    calculate_formwork_area,
    calculate_item_cost,
    calculate_direct_cost,
    calculate_overhead_cost,
    calculate_subtotal,
    calculate_tax_amount,
    calculate_total_cost,
    calculate_cost_per_area,
    round_currency,
    calculate_estimate,
)
from src.domain.defaults import (
    create_default_coefficients,
    create_default_unit_prices,
    create_default_cost_rates,
)

class TestCalculator(unittest.TestCase):

    def test_total_area_multiple_floors(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                1: Decimal("250.5"),
                2: Decimal("200.0"),
                3: Decimal("180.5"),
            },
        )

        result = calculate_total_area(building)

        self.assertEqual(result, Decimal("631.0"))


    def test_total_area_single_floor(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                1: Decimal("150.5")
            }
        )

        result = calculate_total_area(building)

        self.assertEqual(result, Decimal("150.5"))

    def test_total_area_empty(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={}
        ) 

        result = calculate_total_area(building)
        
        self.assertEqual(result, Decimal("0"))
        self.assertIsInstance(result, Decimal)

    def test_concrete_volume_standard(self):
        result = calculate_concrete_volume(
            Decimal("1000"), Decimal("0.6")
        )

        self.assertEqual(result, Decimal("600"))

    def test_concrete_volume_decimal(self):
        result = calculate_concrete_volume(
            Decimal("631"), Decimal("0.6")
        )

        self.assertEqual(result, Decimal("378.6"))

    def test_rebar_weight_standard(self):
        result = calculate_rebar_weight(
            Decimal("600"), Decimal("150")
        )

        self.assertEqual(result, Decimal("90"))

    def test_rebar_weight_decimal(self):
        result = calculate_rebar_weight(
            Decimal("378.6"), Decimal("150")
        )

        self.assertEqual(result, Decimal("56.79"))

    def test_formwork_area_standard(self):
        result = calculate_formwork_area(
            Decimal("1000"), Decimal("3.5")
        )

        self.assertEqual(result, Decimal("3500"))

    def test_formwork_area_decimal(self):
        result = calculate_formwork_area(
            Decimal("631"), Decimal("3.5")
        )

        self.assertEqual(result, Decimal("2208.5"))

    def test_item_cost_standard(self):
        result = calculate_item_cost(
            Decimal("600"), Decimal("20000")
        )

        self.assertEqual(result, Decimal("12000000"))

    def test_item_cost_rounding(self):
        result = calculate_item_cost(
            Decimal("1.25"), Decimal("101")
        )

        self.assertEqual(result, Decimal("126"))

    def test_direct_cost(self):
        result = calculate_direct_cost(
            Decimal("12000000"), Decimal("13500000"), Decimal("24500000")
        )

        self.assertEqual(result, Decimal("50000000"))

    def test_overhead_cost_zero(self):
        result = calculate_overhead_cost(
            Decimal("50000000"), Decimal("0")
        )

        self.assertEqual(result, Decimal("0"))

    def test_overhead_cost_standard(self):
        result = calculate_overhead_cost(
            Decimal("50000000"), Decimal("5")
        )

        self.assertEqual(result, Decimal("2500000"))

    def test_subtotal(self):
        result = calculate_subtotal(
            Decimal("50000000"), Decimal("2500000")
        )

        self.assertEqual(result, Decimal("52500000"))

    def test_tax_amount_standard(self):
        result = calculate_tax_amount(
            Decimal("52500000"), Decimal("10")
        )

        self.assertEqual(result, Decimal("5250000"))

    def test_tax_amount_rounding(self):
        result = calculate_tax_amount(
            Decimal("105"), Decimal("10")
        )

        self.assertEqual(result, Decimal("11"))

    def test_total_cost(self):
        result = calculate_total_cost(
            Decimal("52500000"), Decimal("5250000")
        )

        self.assertEqual(result, Decimal("57750000"))

    def test_cost_per_area_standard(self):
        result = calculate_cost_per_area(
            Decimal("50000000"), Decimal("1000")
        )

        self.assertEqual(result, Decimal("50000"))

    def test_cost_per_area_rounding(self):
        result = calculate_cost_per_area(
            Decimal("1005"), Decimal("10")
        )

        self.assertEqual(result, Decimal("101"))

    def test_round_currency_below_half(self):
        result = round_currency(
            Decimal("100.4"),
        )

        self.assertEqual(result, Decimal("100"))

    def test_round_currency_half(self):
        result = round_currency(
            Decimal("100.5"),
        )

        self.assertEqual(result, Decimal("101"))

    def test_round_currency_above_half(self):
        result = round_currency(
            Decimal("100.6"),
        )

        self.assertEqual(result, Decimal("101"))

    def test_calculate_estimate_standard(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                i: Decimal("200")
                for i in range(1, 6)
            },
        )

        coefficients = create_default_coefficients()
        prices = create_default_unit_prices()
        rates = create_default_cost_rates()

        # Act：統合計算を実行する
        result = calculate_estimate(
            building,
            coefficients,
            prices,
            rates,
            )
        # Assert：戻り値の型を確認する
        self.assertIsInstance(result, EstimateResult)

        # Assert：13項目の計算結果を確認する
        self.assertEqual(result.total_area, Decimal("1000"))
        self.assertEqual(result.concrete_volume, Decimal("600"))
        self.assertEqual(result.rebar_weight, Decimal("90"))
        self.assertEqual(result.formwork_area, Decimal("3500"))
        self.assertEqual(result.concrete_cost, Decimal("21000000"))
        self.assertEqual(result.rebar_cost, Decimal("27000000"))
        self.assertEqual(result.formwork_cost, Decimal("59500000"))
        self.assertEqual(result.direct_cost, Decimal("107500000"))
        self.assertEqual(result.overhead_cost, Decimal("0"))
        self.assertEqual(result.subtotal, Decimal("107500000"))
        self.assertEqual(result.tax_amount, Decimal("10750000"))
        self.assertEqual(result.total_cost, Decimal("118250000"))
        self.assertEqual(result.cost_per_area, Decimal("107500"))

    def test_calculate_estimate_custom_settings(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                i: Decimal("200")
                for i in range(1, 6)
            },
        )

        coefficients = create_default_coefficients()
        prices = create_default_unit_prices()
        rates = create_default_cost_rates()

        # Arrange：4項目の設定値を変更する

        coefficients.concrete = Decimal("0.8")
        prices.concrete = Decimal("25000")
        rates.overhead_rate = Decimal("5")
        rates.tax_rate = Decimal("8")

        # Act：統合計算を実行する
        result = calculate_estimate(
            building,
            coefficients,
            prices,
            rates,
            )
        # Assert：戻り値の型を確認する
        self.assertIsInstance(result, EstimateResult)

        # Assert：13項目の計算結果を確認する
        self.assertEqual(result.total_area, Decimal("1000"))
        self.assertEqual(result.concrete_volume, Decimal("800"))
        self.assertEqual(result.rebar_weight, Decimal("120"))
        self.assertEqual(result.formwork_area, Decimal("3500"))
        self.assertEqual(result.concrete_cost, Decimal("20000000"))
        self.assertEqual(result.rebar_cost, Decimal("36000000"))
        self.assertEqual(result.formwork_cost, Decimal("59500000"))
        self.assertEqual(result.direct_cost, Decimal("115500000"))
        self.assertEqual(result.overhead_cost, Decimal("5775000"))
        self.assertEqual(result.subtotal, Decimal("121275000"))
        self.assertEqual(result.tax_amount, Decimal("9702000"))
        self.assertEqual(result.total_cost, Decimal("130977000"))
        self.assertEqual(result.cost_per_area, Decimal("115500"))

if __name__ == "__main__":
    unittest.main()