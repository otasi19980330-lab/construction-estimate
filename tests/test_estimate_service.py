from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from decimal import Decimal
from dataclasses import replace

from src.domain.models import (
    CalculationStatus,
    BuildingInfo,
    QuantityCoefficients,
    CostRates,
    UnitPrices,
    EstimateResult
)

from src.application.estimate_service import EstimateService


class TestEstimateService(unittest.TestCase):

    def setUp(self):
        self.service = EstimateService()

    def test_initial_building(self):
        self.assertIsNone(self.service.building)

    def test_initial_result(self):
        self.assertIsNone(self.service.result)

    def test_initial_status(self):
        self.assertEqual(self.service.status, CalculationStatus.NOT_CALCULATED)

    def test_initial_settings(self):
        self.assertEqual(self.service.coefficients.concrete, Decimal("0.6"))
        self.assertEqual(self.service.coefficients.rebar, Decimal("150"))
        self.assertEqual(self.service.coefficients.formwork, Decimal("3.5"))
        self.assertEqual(self.service.prices.concrete, Decimal("35000"))
        self.assertEqual(self.service.prices.rebar, Decimal("300000"))
        self.assertEqual(self.service.prices.formwork, Decimal("17000"))
        self.assertEqual(self.service.rates.overhead_rate, Decimal("0"))
        self.assertEqual(self.service.rates.tax_rate, Decimal("10"))

    def test_instance_independence(self):
        other_service = EstimateService()

        coefficients = other_service.coefficients
        coefficients.concrete = Decimal("0.8")
        other_service.set_coefficients(coefficients)
        self.assertEqual(self.service.coefficients.concrete, Decimal("0.6"))
        self.assertEqual(other_service.coefficients.concrete, Decimal("0.8"))

    def test_set_building(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.assertEqual(self.service.building.name, "テスト建物")
        self.assertEqual(self.service.building.floor_areas, {1: Decimal("200")})
        self.assertEqual(self.service.status, CalculationStatus.NOT_CALCULATED)

    def test_building_input_protection(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        building.floor_areas[1] = Decimal("150")
        self.assertEqual(self.service.building.floor_areas, {1: Decimal("200")})

    def test_building_getter_protection(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        external_building = self.service.building
        external_building.floor_areas[1] = Decimal("150")
        self.assertEqual(self.service.building.floor_areas, {1: Decimal("200")})

    def test_building_change_after_calculation(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        building.floor_areas[1] = Decimal("150")
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        self.service.set_building(building)
        self.assertEqual(self.service.status, CalculationStatus.RECALCULATION_REQUIRED)
        self.assertEqual(self.service.building.floor_areas, {1: Decimal("150")})

    def test_same_building_after_calculation(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        building2 = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building2)
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        self.assertEqual(self.service.building.floor_areas, {1: Decimal("200")})

    def test_invalid_building(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        building2 = BuildingInfo(
            "テスト建物",
            {1: Decimal("-100")}
        )
        with self.assertRaisesRegex(ValueError, "以上の値"):
            self.service.set_building(building2)
        self.assertEqual(self.service.building.floor_areas, {1: Decimal("200")})
        self.assertEqual(self.service.building.name, "テスト建物")
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)

    def test_set_coefficients(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        new_coefficients = QuantityCoefficients(
            Decimal("0.8"),
            Decimal("150"),
            Decimal("3.5")
        )
        self.service.set_coefficients(new_coefficients)
        self.assertEqual(self.service.coefficients.concrete, Decimal("0.8"))
        self.assertEqual(self.service.coefficients.rebar, Decimal("150"))
        self.assertEqual(self.service.coefficients.formwork, Decimal("3.5"))
        self.assertEqual(self.service.status, CalculationStatus.RECALCULATION_REQUIRED)

    def test_same_coefficients(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        new_coefficients = QuantityCoefficients(
            Decimal("0.6"),
            Decimal("150"),
            Decimal("3.5")
        )
        self.service.set_coefficients(new_coefficients)
        self.assertEqual(self.service.coefficients.concrete, Decimal("0.6"))
        self.assertEqual(self.service.coefficients.rebar, Decimal("150"))
        self.assertEqual(self.service.coefficients.formwork, Decimal("3.5"))
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)

    def test_invalid_coefficients(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        new_coefficients = QuantityCoefficients(
            Decimal("-1"),
            Decimal("160"),
            Decimal("4.0")
        )
        with self.assertRaisesRegex(ValueError, "以上の値"):
            self.service.set_coefficients(new_coefficients)
        self.assertEqual(self.service.coefficients.concrete, Decimal("0.6"))
        self.assertEqual(self.service.coefficients.rebar, Decimal("150"))
        self.assertEqual(self.service.coefficients.formwork, Decimal("3.5"))
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)

    def test_coefficients_input_protection(self):
        new_coefficients = QuantityCoefficients(
            Decimal("0.8"),
            Decimal("150"),
            Decimal("3.5")
        )
        self.service.set_coefficients(new_coefficients)
        new_coefficients.concrete = Decimal("0.9")
        self.assertEqual(new_coefficients.concrete, Decimal("0.9"))
        self.assertEqual(self.service.coefficients.concrete, Decimal("0.8"))
        self.assertEqual(self.service.coefficients.rebar, Decimal("150"))
        self.assertEqual(self.service.coefficients.formwork, Decimal("3.5"))

    def test_set_unit_prices(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        new_prices = UnitPrices(
            Decimal("25000"),
            Decimal("300000"),
            Decimal("17000")
        )
        self.service.set_unit_prices(new_prices)
        self.assertEqual(self.service.prices.concrete, Decimal("25000"))
        self.assertEqual(self.service.prices.rebar, Decimal("300000"))
        self.assertEqual(self.service.prices.formwork, Decimal("17000"))
        self.assertEqual(self.service.status, CalculationStatus.RECALCULATION_REQUIRED)

    def test_same_unit_prices(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        new_prices = UnitPrices(
            Decimal("35000"),
            Decimal("300000"),
            Decimal("17000")
        )
        self.service.set_unit_prices(new_prices)
        self.assertEqual(self.service.prices.concrete, Decimal("35000"))
        self.assertEqual(self.service.prices.rebar, Decimal("300000"))
        self.assertEqual(self.service.prices.formwork, Decimal("17000"))
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)

    def test_invalid_unit_prices(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        new_prices = UnitPrices(
            Decimal("-1000"),
            Decimal("160000"),
            Decimal("8000")
        )
        with self.assertRaisesRegex(ValueError, "以上の"):
            self.service.set_unit_prices(new_prices)
        self.assertEqual(self.service.prices.concrete, Decimal("35000"))
        self.assertEqual(self.service.prices.rebar, Decimal("300000"))
        self.assertEqual(self.service.prices.formwork, Decimal("17000"))
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)

    def test_unit_prices_input_protection(self):
        new_prices = UnitPrices(
            Decimal("25000"),
            Decimal("300000"),
            Decimal("17000")
        )
        self.service.set_unit_prices(new_prices)
        new_prices.concrete = Decimal("30000")
        self.assertEqual(new_prices.concrete, Decimal("30000"))
        self.assertEqual(self.service.prices.concrete, Decimal("25000"))
        self.assertEqual(self.service.prices.rebar, Decimal("300000"))
        self.assertEqual(self.service.prices.formwork, Decimal("17000"))

    def test_set_cost_rates(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        new_rates = CostRates(
            Decimal("5"),
            Decimal("10"),
        )
        self.service.set_cost_rates(new_rates)
        self.assertEqual(self.service.rates.overhead_rate, Decimal("5"))
        self.assertEqual(self.service.rates.tax_rate, Decimal("10"))
        self.assertEqual(self.service.status, CalculationStatus.RECALCULATION_REQUIRED)

    def test_same_cost_rates(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        new_rates = CostRates(
            Decimal("0"),
            Decimal("10"),
        )
        self.service.set_cost_rates(new_rates)
        self.assertEqual(self.service.rates.overhead_rate, Decimal("0"))
        self.assertEqual(self.service.rates.tax_rate, Decimal("10"))
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)

    def test_invalid_cost_rates(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        new_rates = CostRates(
            Decimal("101"),
            Decimal("8"),
        )
        with self.assertRaisesRegex(ValueError, "以下の"):
            self.service.set_cost_rates(new_rates)
        self.assertEqual(self.service.rates.overhead_rate, Decimal("0"))
        self.assertEqual(self.service.rates.tax_rate, Decimal("10"))
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)

    def test_cost_rates_input_protection(self):
        new_rates = CostRates(
            Decimal("5"),
            Decimal("10"),
        )
        self.service.set_cost_rates(new_rates)
        new_rates.overhead_rate = Decimal("10")
        self.assertEqual(new_rates.overhead_rate, Decimal("10"))
        self.assertEqual(self.service.rates.overhead_rate, Decimal("5"))
        self.assertEqual(self.service.rates.tax_rate, Decimal("10"))

    def test_calculate(self):
        building = BuildingInfo(
            "テスト建物",
            {i: Decimal("200") for i in range(1, 6)}
        )
        self.service.set_building(building)
        result = self.service.calculate()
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
        self.assertIsInstance(result, EstimateResult)
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)

    def test_calculation_result_saved(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )

        self.service.set_building(building)
        self.assertIsNone(self.service.result)
        result = self.service.calculate()
        self.assertIsInstance(self.service.result, EstimateResult)
        self.assertEqual(result, self.service.result)
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)

    def test_recalculation(self):
        building = BuildingInfo(
            "テスト建物",
            {i: Decimal("200") for i in range(1, 6)}
        )
        self.service.set_building(building)
        result = self.service.calculate()
        self.assertEqual(result.concrete_volume, Decimal("600"))
        self.assertEqual(result.total_cost, Decimal("118250000"))
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        new_coefficients = QuantityCoefficients(
            Decimal("0.8"),
            Decimal("150"),
            Decimal("3.5")
        )
        self.service.set_coefficients(new_coefficients)
        self.assertEqual(self.service.status, CalculationStatus.RECALCULATION_REQUIRED)
        new_result = self.service.calculate()
        self.assertEqual(new_result.total_area, Decimal("1000"))  
        self.assertEqual(new_result.concrete_volume, Decimal("800"))
        self.assertEqual(new_result.rebar_weight, Decimal("120"))
        self.assertEqual(new_result.formwork_area, Decimal("3500"))
        self.assertEqual(new_result.concrete_cost, Decimal("28000000"))
        self.assertEqual(new_result.rebar_cost, Decimal("36000000"))
        self.assertEqual(new_result.formwork_cost, Decimal("59500000"))
        self.assertEqual(new_result.direct_cost, Decimal("123500000"))
        self.assertEqual(new_result.overhead_cost, Decimal("0"))
        self.assertEqual(new_result.subtotal, Decimal("123500000"))
        self.assertEqual(new_result.tax_amount, Decimal("12350000"))
        self.assertEqual(new_result.total_cost, Decimal("135850000"))
        self.assertEqual(new_result.cost_per_area, Decimal("123500"))
        self.assertNotEqual(result, new_result)
        self.assertEqual(new_result, self.service.result)
        self.assertIsInstance(new_result, EstimateResult)
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)

    def test_previous_result_retained(self):
        building = BuildingInfo(
            "テスト建物",
            {i: Decimal("200") for i in range(1, 6)}
        )
        self.service.set_building(building)
        result = self.service.calculate()
        self.assertEqual(result.concrete_volume, Decimal("600"))
        self.assertEqual(result.total_cost, Decimal("118250000"))
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        new_coefficients = QuantityCoefficients(
            Decimal("0.8"),
            Decimal("150"),
            Decimal("3.5")
        )
        self.service.set_coefficients(new_coefficients)
        self.assertEqual(self.service.coefficients.concrete, Decimal("0.8"))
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
        self.assertEqual(result, self.service.result)
        self.assertIsInstance(result, EstimateResult)
        self.assertEqual(self.service.status, CalculationStatus.RECALCULATION_REQUIRED)
  
    def test_result_getter_protection(self):
        building = BuildingInfo(
            "テスト建物",
            {i: Decimal("200") for i in range(1, 6)}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.result.concrete_volume, Decimal("600"))
        ex_result = self.service.result
        ex_result.concrete_volume = Decimal("999")
        self.assertEqual(self.service.result.concrete_volume, Decimal("600"))
        self.assertEqual(ex_result.concrete_volume, Decimal("999"))
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)

    def test_calculate_return_protection(self):
        building = BuildingInfo(
            "テスト建物",
            {i: Decimal("200") for i in range(1, 6)}
        )
        self.service.set_building(building)
        result = self.service.calculate()
        self.assertEqual(result.concrete_volume, Decimal("600"))
        result.concrete_volume = Decimal("999")
        self.assertEqual(result.concrete_volume, Decimal("999"))
        self.assertEqual(self.service.result.concrete_volume, Decimal("600"))
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)

    def test_calculate_without_building(self):
        self.assertIsNone(self.service.building)
        self.assertIsNone(self.service.result)
        with self.assertRaisesRegex(ValueError, "建物情報が登録されていません"):
            self.service.calculate()
        self.assertIsNone(self.service.result)
        self.assertEqual(self.service.status, CalculationStatus.NOT_CALCULATED)

    def test_calculation_failure_initial(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.assertEqual(self.service.status, CalculationStatus.NOT_CALCULATED)
        self.assertIsNone(self.service.result)
        with self.assertRaisesRegex(RuntimeError, "テスト用計算エラー"):
            with patch(
                "src.application.estimate_service.calculate_estimate",
                side_effect=RuntimeError("テスト用計算エラー")
            ):
                self.service.calculate()
        self.assertIsNone(self.service.result)
        self.assertEqual(self.service.status, CalculationStatus.NOT_CALCULATED)

    def test_calculation_failure_after_calculation(self): 
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        result = self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        self.assertIsInstance(self.service.result, EstimateResult)
        self.assertEqual(self.service.result.total_cost, Decimal("23650000"))

        with self.assertRaisesRegex(RuntimeError, "テスト用計算エラー"):
            with patch(
                "src.application.estimate_service.calculate_estimate",
                side_effect=RuntimeError("テスト用計算エラー")
            ):
                self.service.calculate()
        self.assertEqual(result, self.service.result)
        self.assertEqual(self.service.status, CalculationStatus.RECALCULATION_REQUIRED)

    def test_calculation_failure_after_change(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        coefficients = QuantityCoefficients(
            Decimal("0.8"),
            Decimal("150"),
            Decimal("3.5")
        )
        self.service.set_building(building)
        result = self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        self.assertEqual(self.service.result.total_cost, Decimal("23650000"))
        self.service.set_coefficients(coefficients)
        self.assertEqual(self.service.status, CalculationStatus.RECALCULATION_REQUIRED)
        with self.assertRaisesRegex(RuntimeError, "テスト用計算エラー"):
            with patch(
                "src.application.estimate_service.calculate_estimate",
                side_effect=RuntimeError("テスト用計算エラー")
            ):
                self.service.calculate()
        self.assertEqual(result, self.service.result)
        self.assertEqual(self.service.coefficients.concrete, Decimal("0.8"))
        self.assertEqual(self.service.status, CalculationStatus.RECALCULATION_REQUIRED)

    def test_can_export_excel_initial(self):
        self.assertEqual(self.service.status, CalculationStatus.NOT_CALCULATED)
        self.assertFalse(self.service.can_export_excel())

    def test_can_export_excel_after_calculation(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        self.assertTrue(self.service.can_export_excel())

    def test_cannot_export_excel_after_change(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        self.assertTrue(self.service.can_export_excel())
        building2 = BuildingInfo(
            "テスト建物",
            {1: Decimal("150")}
        )
        self.service.set_building(building2)
        self.assertEqual(self.service.status, CalculationStatus.RECALCULATION_REQUIRED)
        self.assertFalse(self.service.can_export_excel())

    def test_can_export_excel_after_recalculation(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        self.assertTrue(self.service.can_export_excel())
        building2 = BuildingInfo(
            "テスト建物",
            {1: Decimal("150")}
        )
        self.service.set_building(building2)
        self.assertFalse(self.service.can_export_excel())
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        self.assertTrue(self.service.can_export_excel())

    def test_can_export_excel_after_invalid_change(self):
        building = BuildingInfo(
            "テスト建物",
            {1: Decimal("200")}
        )
        self.service.set_building(building)
        self.service.calculate()
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        self.assertTrue(self.service.can_export_excel())
        coefficients = QuantityCoefficients(
            Decimal("-1"),
            Decimal("150"),
            Decimal("3.5")
        )
        with self.assertRaisesRegex(ValueError, "以上の値"):
            self.service.set_coefficients(coefficients)
        self.assertEqual(self.service.coefficients.concrete, Decimal("0.6"))
        self.assertEqual(self.service.status, CalculationStatus.CALCULATED)
        self.assertTrue(self.service.can_export_excel())

    def test_get_total_area(self) -> None:
        building = BuildingInfo(
            name="RC",
            floor_areas={
                1: Decimal("200"),
                2: Decimal("180"),
                3: Decimal("150")
            }
        )

        self.service.set_building(building)

        result = self.service.get_total_area()

        self.assertEqual(result, Decimal("530"))

    def test_get_total_area_without_building(self) -> None:
        with self.assertRaisesRegex(ValueError, "登録されていません"):
            self.service.get_total_area()

    def test_export_excel_not_calculated(self) -> None:
        service = EstimateService()

        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "estimate.xlsx"

            with self.assertRaises(ValueError):
                service.export_excel(path)

            self.assertFalse(path.exists())

    def test_export_excel_calculated(self) -> None:
        service = EstimateService()

        building = BuildingInfo(
            name="RC造事務所",
            floor_areas={1: Decimal("200")}
        )

        service.set_building(building)
        service.calculate()

        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "estimate.xlsx"

            service.export_excel(path)

            self.assertTrue(path.is_file())

            self.assertEqual(
                service.status,
                CalculationStatus.CALCULATED
            )

    def test_export_excel_recalculation_required(self) -> None:
        service = EstimateService()

        building = BuildingInfo(
            name="RC造事務所",
            floor_areas={1: Decimal("200")}
        )

        service.set_building(building)
        service.calculate()

        rates = service.rates
        rates.overhead_rate = Decimal("5")

        service.set_cost_rates(rates)

        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "estimate.xlsx"

            with self.assertRaises(ValueError):
                service.export_excel(path)

            self.assertFalse(path.exists())

            self.assertEqual(
                service.status,
                CalculationStatus.RECALCULATION_REQUIRED
            )

    def test_export_failure_preserves_state(self) -> None:
        service = EstimateService()

        building = BuildingInfo(
            name="RC造事務所",
            floor_areas={1: Decimal("200")}
        )

        service.set_building(building)
        original_result = service.calculate()

        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "estimate.xlsx"

            with patch(
                "src.application.estimate_service.ExcelExporter.export",
                side_effect=OSError("テスト用保存エラー")
            ):
                with self.assertRaises(OSError):
                    service.export_excel(path)

            self.assertEqual(
                service.status,
                CalculationStatus.CALCULATED
            )

            self.assertEqual(
                service.result,
                original_result
            )

            self.assertFalse(path.exists())

            # エラー解消後に再保存できることを確認
            service.export_excel(path)
            self.assertTrue(path.is_file())

    def test_calculate_rejects_non_finite_result(self):
        building = BuildingInfo(
            name="非有限数テスト用建物",
            floor_areas={1: Decimal("100")}
        )
        self.service.set_building(building)
        normal_result = self.service.calculate()

        for invalid_value in (
            Decimal("NaN"),
            Decimal("Infinity"),
            Decimal("-Infinity")
        ):
            with self.subTest(value=invalid_value):

                # 計算済み状態に戻す
                self.service.calculate()

                # 異常な計算結果を生成
                invalid_result = replace(
                    normal_result,
                    total_cost=invalid_value
                )

                # 計算処理をモックに置き換える
                with patch(
                    "src.application.estimate_service.calculate_estimate",
                    return_value=invalid_result
                ):
                    with self.assertRaisesRegex(ValueError, "有限値"):
                        self.service.calculate()

                # 状態の確認
                self.assertEqual(
                    self.service.status,
                    CalculationStatus.RECALCULATION_REQUIRED
                )

                # 以前の正常結果が保持されていること
                self.assertEqual(
                    self.service.result,
                    normal_result
                )

                # Excel出力不可の確認
                self.assertFalse(
                    self.service.can_export_excel()
                )

    def test_first_calculation_rejects_non_finite_result(self):
        building = BuildingInfo(
            name="非有限数テスト用建物",
            floor_areas={1: Decimal("100")}
        )
        self.service.set_building(building)

        # 正常な計算結果を別のサービスで準備
        reference_service = EstimateService()
        reference_service.set_building(building)
        normal_result = reference_service.calculate()

        for invalid_value in (
            Decimal("NaN"),
            Decimal("Infinity"),
            Decimal("-Infinity")
        ):
            with self.subTest(value=invalid_value):

                invalid_result = replace(
                    normal_result,
                    total_cost=invalid_value
                )

                with patch(
                    "src.application.estimate_service.calculate_estimate",
                    return_value=invalid_result
                ):
                    with self.assertRaisesRegex(ValueError, "有限値"):
                        self.service.calculate()

                # 未計算状態を維持
                self.assertEqual(
                    self.service.status,
                    CalculationStatus.NOT_CALCULATED
                )

                # 計算結果が保存されていないこと
                self.assertIsNone(self.service.result)

                # Excel出力不可
                self.assertFalse(
                    self.service.can_export_excel()
                )

if __name__ == "__main__":

    unittest.main()