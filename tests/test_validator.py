import unittest
from decimal import Decimal

from src.domain.validator import (
    validate_decimal,
    validate_decimal_range,
    validate_decimal_places,
    validate_building_info,
    validate_quantity_coefficients,
    validate_unit_prices,
    validate_cost_rates,
    validate_estimate_inputs
)

from src.domain.models import (
    BuildingInfo,
    QuantityCoefficients,
    UnitPrices,
    CostRates
)


class TestValidator(unittest.TestCase):
    def test_Decimal_type(self):
        result = validate_decimal(Decimal("100"),
                                  "テスト項目"
                                  )
        self.assertIsNone(result)
    def test_str_type(self):
        with self.assertRaisesRegex(ValueError, "Decimal型"):
            validate_decimal("100", "テスト項目")
    def test_int_type(self):
        with self.assertRaisesRegex(ValueError, "Decimal型"):
            validate_decimal(100, "テスト項目")
    def test_NaN_type(self):
        with self.assertRaisesRegex(ValueError, "有限"):
            validate_decimal(Decimal("NaN"), "テスト項目")
    def test_Infinity_type(self):
        with self.assertRaisesRegex(ValueError, "有限"):
            validate_decimal(Decimal("Infinity"), "テスト項目")

    def test_range_50(self):
        result = validate_decimal_range(
            Decimal("50"),
            "テスト項目",
            Decimal("0"),
            Decimal("100")
            )
        self.assertIsNone(result)
    def test_range_0(self):
        result = validate_decimal_range(
            Decimal("0"),
            "テスト項目",
            Decimal("0"),
            Decimal("100")
            )
        self.assertIsNone(result)  
    def test_range_100(self):
        result = validate_decimal_range(
            Decimal("100"),
            "テスト項目",
            Decimal("0"),
            Decimal("100")
            )
        self.assertIsNone(result)
    def test_range_m1(self):
        with self.assertRaisesRegex(ValueError, "以上の値を"):
            validate_decimal_range(Decimal("-1"), "テスト項目", Decimal("0"), Decimal("100"))
    def test_range_101(self):
        with self.assertRaisesRegex(ValueError, "以下の値を"):
            validate_decimal_range(Decimal("101"), "テスト項目", Decimal("0"), Decimal("100"))
    def test_range_NaN(self):
        with self.assertRaisesRegex(ValueError, "有限"):
            validate_decimal_range(Decimal("NaN"), "テスト項目", Decimal("0"), Decimal("100"))
    def test_range_str50(self):
        with self.assertRaisesRegex(ValueError, "Decimal型"):
            validate_decimal_range("50", "テスト項目", Decimal("0"), Decimal("100"))
    def test_places_100(self):
        result = validate_decimal_places(
            Decimal("100"),
            "テスト項目",
            2
            )
        self.assertIsNone(result)
    def test_places_100_5(self):
        result = validate_decimal_places(
            Decimal("100.5"),
            "テスト項目",
            2
            )
        self.assertIsNone(result)
    def test_places_100_55(self):
        result = validate_decimal_places(
            Decimal("100.55"),
            "テスト項目",
            2
            )
        self.assertIsNone(result)
    def test_places_100_555(self):
        with self.assertRaisesRegex(ValueError, "小数点以下"):
            validate_decimal_places(Decimal("100.555"), "テスト項目", 2)
    def test_places_100_000(self):
        with self.assertRaisesRegex(ValueError, "小数点以下"):
            validate_decimal_places(Decimal("100.000"), "テスト項目", 2)
    def test_places_1E_3(self):
        result =validate_decimal_places(
            Decimal("1E+3"),
            "テスト項目",
            2
            )
        self.assertIsNone(result)
    def test_places_NaN(self):
        with self.assertRaisesRegex(ValueError, "有限"):
            validate_decimal_places(Decimal("NaN"), "テスト項目", 2)

    def test_building_info_normal(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                1: Decimal("200"),
                2: Decimal("180.5")
            }
            )
        result = validate_building_info(building)
        self.assertIsNone(result)
    def test_building_min_floors(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                1: Decimal("200"),
            }
            )
        result = validate_building_info(building)
        self.assertIsNone(result)
    def test_building_info_max_floors(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                i: Decimal("200") for i in range(1, 101)
                }
            )
        result = validate_building_info(building)
        self.assertIsNone(result)
    def test_building_info_unordered_floors(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                2: Decimal("200"),
                1: Decimal("200")
            }
            )
        result = validate_building_info(building)
        self.assertIsNone(result)
    def test_building_info_area_boundaries(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                1: Decimal("0.01"),
                2: Decimal("1000000")
            }
            )
        result = validate_building_info(building)
        self.assertIsNone(result)
    def test_building_info_name_empty(self):
        building = BuildingInfo(
            name="",
            floor_areas={
                1: Decimal("200"),
                2: Decimal("180.5")
            }
            )
        with self.assertRaisesRegex(ValueError, "空白"):
            validate_building_info(building)
    def test_building_info_name_empty_2(self):
        building = BuildingInfo(
            name=" ",
            floor_areas={
                1: Decimal("200"),
                2: Decimal("180.5")
            }
            )
        with self.assertRaisesRegex(ValueError, "空白"):
            validate_building_info(building)
    def test_building_info_name_123(self):
        building = BuildingInfo(
            name=123,
            floor_areas={
                1: Decimal("200"),
                2: Decimal("180.5")
            }
            )
        with self.assertRaisesRegex(ValueError, "str型"):
            validate_building_info(building)
    def test_building_info_name_0floor(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
            }
            )
        with self.assertRaisesRegex(ValueError, "1以上"):
            validate_building_info(building)
    def test_building_info_name_101floors_(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                i: Decimal("200") for i in range(1, 102)
            }
            )
        with self.assertRaisesRegex(ValueError, "以下"):
            validate_building_info(building)
    def test_building_info_name_1_3floor(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                1: Decimal("200"),
                3: Decimal("180.5")
            }
            )
        with self.assertRaisesRegex(ValueError, "連続"):
            validate_building_info(building)
    def test_building_info_name_0floor_2(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                0: Decimal("200")
            }
            )
        with self.assertRaisesRegex(ValueError, "連続"):
            validate_building_info(building)
    def test_building_info_name_1_str(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                "1": Decimal("200"),
            }
            )
        with self.assertRaisesRegex(ValueError, "整数"):
            validate_building_info(building)
    def test_building_info_name_True(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                True: Decimal("200"),
            }
            )
        with self.assertRaisesRegex(ValueError, "整数"):
            validate_building_info(building)
    def test_building_info_name_None(self):
        building = BuildingInfo(
                name="テスト建物",
                floor_areas=None
            )
        with self.assertRaisesRegex(ValueError, "dict型"):
            validate_building_info(building)
    def test_building_info_area_0(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                1: Decimal("0"),
            }
            )
        with self.assertRaisesRegex(ValueError, "0.01以上"):
            validate_building_info(building)

    def test_building_info_area_m100(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                1: Decimal("-100"),
            }
            )
        with self.assertRaisesRegex(ValueError, "0.01以上"):
            validate_building_info(building)   
    def test_building_info_area_1000001(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                1: Decimal("1000001"),
            }
            )
        with self.assertRaisesRegex(ValueError, "1000000以下"):
            validate_building_info(building)
    def test_building_info_area_100_555(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                1: Decimal("100.555"),
            }
            )
        with self.assertRaisesRegex(ValueError, "小数点以下"):
            validate_building_info(building)
    def test_invalid_building_info_type(self):
        with self.assertRaisesRegex(ValueError, "BuildingInfo型"):
            validate_building_info(None)

    def test_quantity_coefficients_normal(self):
        coefficients = QuantityCoefficients(
            concrete=Decimal("0.6"),
            rebar=Decimal("150"),
            formwork=Decimal("3.5")
        )
        result = validate_quantity_coefficients(coefficients)
        self.assertIsNone(result)
    def test_quantity_coefficients_concrete_0(self):
        coefficients = QuantityCoefficients(
            concrete=Decimal("0"),
            rebar=Decimal("150"),
            formwork=Decimal("3.5")
        )
        with self.assertRaisesRegex(ValueError, "0.0001以上"):
            validate_quantity_coefficients(coefficients)
    def test_quantity_coefficients_rebar_m150(self):
        coefficients = QuantityCoefficients(
            concrete=Decimal("0.6"),
            rebar=Decimal("-150"),
            formwork=Decimal("3.5")
        )
        with self.assertRaisesRegex(ValueError, "0.0001以上"):
            validate_quantity_coefficients(coefficients)
    def test_quantity_coefficients_formwork_10001(self):
        coefficients = QuantityCoefficients(
            concrete=Decimal("0.6"),
            rebar=Decimal("150"),
            formwork=Decimal("10001")
        )
        with self.assertRaisesRegex(ValueError, "10000以下"):
            validate_quantity_coefficients(coefficients)
    def test_quantity_coefficients_concrete_0_12345(self):
        coefficients = QuantityCoefficients(
            concrete=Decimal("0.12345"),
            rebar=Decimal("150"),
            formwork=Decimal("3.5")
        )
        with self.assertRaisesRegex(ValueError, "小数点以下"):
            validate_quantity_coefficients(coefficients)
    def test_quantity_coefficients_concrete_str(self):
        coefficients = QuantityCoefficients(
            concrete="0.6",
            rebar=Decimal("150"),
            formwork=Decimal("3.5")
        )
        with self.assertRaisesRegex(ValueError, "Decimal型"):
            validate_quantity_coefficients(coefficients)
    def test_quantity_coefficients_invalid_type(self):
        with self.assertRaisesRegex(ValueError, "QuantityCoefficients型"):
            validate_quantity_coefficients(None)

    def test_unit_prices_normal(self):
        prices = UnitPrices(
            concrete=Decimal("20000"),
            rebar=Decimal("150000"),
            formwork=Decimal("7000")
        )
        result = validate_unit_prices(prices)
        self.assertIsNone(result)
    def test_unit_prices_concrete_0(self):
        prices = UnitPrices(
            concrete=Decimal("0"),
            rebar=Decimal("150000"),
            formwork=Decimal("7000")
        )
        with self.assertRaisesRegex(ValueError, "0.01以上"):
            validate_unit_prices(prices)
    def test_unit_prices_rebar_m150000(self):
        prices = UnitPrices(
            concrete=Decimal("20000"),
            rebar=Decimal("-150000"),
            formwork=Decimal("7000")
        )
        with self.assertRaisesRegex(ValueError, "0.01以上"):
            validate_unit_prices(prices)
    def test_unit_prices_formwork_100000001(self):
        prices = UnitPrices(
            concrete=Decimal("20000"),
            rebar=Decimal("150000"),
            formwork=Decimal("100000001")
        )
        with self.assertRaisesRegex(ValueError, "100000000以下"):
            validate_unit_prices(prices)
    def test_unit_prices_concrete_20000_123(self):
        prices = UnitPrices(
            concrete=Decimal("20000.123"),
            rebar=Decimal("150000"),
            formwork=Decimal("7000")
        )
        with self.assertRaisesRegex(ValueError, "小数点以下"):
            validate_unit_prices(prices)
    def test_unit_prices_concrete_NaN(self):
        prices = UnitPrices(
            concrete=Decimal("NaN"),
            rebar=Decimal("150000"),
            formwork=Decimal("7000")
        )
        with self.assertRaisesRegex(ValueError, "有限値"):
            validate_unit_prices(prices)
    def test_unit_prices_invalid_type(self):
        with self.assertRaisesRegex(ValueError, "UnitPrices型"):
            validate_unit_prices(None)

    def test_cost_rates_normal(self):
        rates = CostRates(
            overhead_rate=Decimal("5"),
            tax_rate=Decimal("10")
            )
        result = validate_cost_rates(rates)
        self.assertIsNone(result)
    def test_cost_rates_0(self):
        rates = CostRates(
            overhead_rate=Decimal("0"),
            tax_rate=Decimal("0")
            )
        result = validate_cost_rates(rates)
        self.assertIsNone(result)
    def test_cost_rates_100(self):
        rates = CostRates(
            overhead_rate=Decimal("100"),
            tax_rate=Decimal("100")
            )
        result = validate_cost_rates(rates)
        self.assertIsNone(result)
    def test_cost_rates_overhead_m1(self):
        rates = CostRates(
            overhead_rate=Decimal("-1"),
            tax_rate=Decimal("10")
            )
        with self.assertRaisesRegex(ValueError, "0以上"):
            validate_cost_rates(rates)
    def test_cost_rates_tax_101(self):
        rates = CostRates(
            overhead_rate=Decimal("5"),
            tax_rate=Decimal("101")
            )
        with self.assertRaisesRegex(ValueError, "100以下"):
            validate_cost_rates(rates)
    def test_cost_rates_overhead_5_123(self):
        rates = CostRates(
            overhead_rate=Decimal("5.123"),
            tax_rate=Decimal("10")
            )
        with self.assertRaisesRegex(ValueError, "小数点以下"):
            validate_cost_rates(rates)
    def test_cost_rates_overhead_int(self):
        rates = CostRates(
            overhead_rate=5,
            tax_rate=Decimal("10")
            )
        with self.assertRaisesRegex(ValueError, "Decimal型"):
            validate_cost_rates(rates)
    def test_cost_rates_invalid_type(self):
        with self.assertRaisesRegex(ValueError, "CostRates型"):
            validate_cost_rates(None)

    def test_estimate_inputs_normal(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                1: Decimal("200"),
                2: Decimal("180.5")
            }
        )
        coefficients = QuantityCoefficients(
            concrete=Decimal("0.6"),
            rebar=Decimal("150"),
            formwork=Decimal("3.5")
        )
        prices = UnitPrices(
            concrete=Decimal("20000"),
            rebar=Decimal("150000"),
            formwork=Decimal("7000")
        )
        rates = CostRates(
            overhead_rate=Decimal("5"),
            tax_rate=Decimal("10")
        )
        result = validate_estimate_inputs(
            building,
            coefficients,
            prices,
            rates
        )
        self.assertIsNone(result)
    def test_estimate_inputs_building_name_empty(self):
        building = BuildingInfo(
            name="",
            floor_areas={
                1: Decimal("200"),
                2: Decimal("180.5")
            }
        )
        coefficients = QuantityCoefficients(
            concrete=Decimal("0.6"),
            rebar=Decimal("150"),
            formwork=Decimal("3.5")
        )
        prices = UnitPrices(
            concrete=Decimal("20000"),
            rebar=Decimal("150000"),
            formwork=Decimal("7000")
        )
        rates = CostRates(
            overhead_rate=Decimal("5"),
            tax_rate=Decimal("10")
        )
        with self.assertRaisesRegex(ValueError, "空白"):
            validate_estimate_inputs(
                building,
                coefficients,
                prices,
                rates
            )
    def test_estimate_inputs_coefficients_concrete_0(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                1: Decimal("200"),
                2: Decimal("180.5")
            }
        )
        coefficients = QuantityCoefficients(
            concrete=Decimal("0"),
            rebar=Decimal("150"),
            formwork=Decimal("3.5")
        )
        prices = UnitPrices(
            concrete=Decimal("20000"),
            rebar=Decimal("150000"),
            formwork=Decimal("7000")
        )
        rates = CostRates(
            overhead_rate=Decimal("5"),
            tax_rate=Decimal("10")
        )
        with self.assertRaisesRegex(ValueError, "0.0001以上"):
            validate_estimate_inputs(
                building,
                coefficients,
                prices,
                rates
            )
    def test_estimate_inputs_prices_rebar_m150000(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                1: Decimal("200"),
                2: Decimal("180.5")
            }
        )
        coefficients = QuantityCoefficients(
            concrete=Decimal("0.6"),
            rebar=Decimal("150"),
            formwork=Decimal("3.5")
        )
        prices = UnitPrices(
            concrete=Decimal("20000"),
            rebar=Decimal("-150000"),
            formwork=Decimal("7000")
        )
        rates = CostRates(
            overhead_rate=Decimal("5"),
            tax_rate=Decimal("10")
        )
        with self.assertRaisesRegex(ValueError, "0.01以上"):
            validate_estimate_inputs(
                building,
                coefficients,
                prices,
                rates
            )
    def test_estimate_inputs_rates_overhead_101(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                1: Decimal("200"),
                2: Decimal("180.5")
            }
        )
        coefficients = QuantityCoefficients(
            concrete=Decimal("0.6"),
            rebar=Decimal("150"),
            formwork=Decimal("3.5")
        )
        prices = UnitPrices(
            concrete=Decimal("20000"),
            rebar=Decimal("150000"),
            formwork=Decimal("7000")
        )
        rates = CostRates(
            overhead_rate=Decimal("101"),
            tax_rate=Decimal("10")
        )
        with self.assertRaisesRegex(ValueError, "100以下"):
            validate_estimate_inputs(
                building,
                coefficients,
                prices,
                rates
            )

    def test_range_0_01_1000000_200(self):
        result = validate_decimal_range(
            Decimal("200"),
            "テスト項目",
            Decimal("0.01"),
            Decimal("1000000")
            )
        self.assertIsNone(result)
    def test_range_0_01_1000000_0(self):
        with self.assertRaisesRegex(ValueError, r"0\.01以上"):
            validate_decimal_range(
                Decimal("0"),
                "テスト項目",
                Decimal("0.01"),
                Decimal("1000000")
            )
    def test_places_Infinity(self):
        with self.assertRaisesRegex(ValueError, "有限"):
            validate_decimal_places(Decimal("Infinity"), "テスト項目", 2)
    def test_places_str(self):
        with self.assertRaisesRegex(ValueError, "Decimal型"):
            validate_decimal_places("100", "テスト項目", 2)
    def test_building_info_area_str(self):
        building = BuildingInfo(
            name="テスト建物",
            floor_areas={
                1: "200"
            }
            )
        with self.assertRaisesRegex(ValueError, "Decimal型"):
            validate_building_info(building)
    def test_building_info_area_None(self):
        building = BuildingInfo(
            name="テスト建物",
            
            floor_areas={
                1: None
            }
            )
        with self.assertRaisesRegex(ValueError, "Decimal型"):
            validate_building_info(building)
    def test_quantity_coefficients_0_0001(self):
        coefficients = QuantityCoefficients(
            concrete=Decimal("0.0001"),
            rebar=Decimal("0.0001"),
            formwork=Decimal("0.0001")
        )
        result = validate_quantity_coefficients(coefficients)
        self.assertIsNone(result)
    def test_quantity_coefficients_10000(self):
        coefficients = QuantityCoefficients(
            concrete=Decimal("10000"),
            rebar=Decimal("10000"),
            formwork=Decimal("10000")
        )
        result = validate_quantity_coefficients(coefficients)
        self.assertIsNone(result)
    def test_unit_prices_0_01(self):
        prices = UnitPrices(
            concrete=Decimal("0.01"),
            rebar=Decimal("0.01"),
            formwork=Decimal("0.01")
        )
        result = validate_unit_prices(prices)
        self.assertIsNone(result)
    def test_unit_prices_100000000(self):
        prices = UnitPrices(
            concrete=Decimal("100000000"),
            rebar=Decimal("100000000"),
            formwork=Decimal("100000000")
        )
        result = validate_unit_prices(prices)
        self.assertIsNone(result)

if __name__ == "__main__":
    unittest.main()