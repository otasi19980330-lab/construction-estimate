import unittest

from decimal import Decimal
from unittest.mock import patch
from io import StringIO
from contextlib import redirect_stdout

from src.application.estimate_service import EstimateService
from src.presentation.cli import EstimateCLI
from src.domain.models import BuildingInfo, CalculationStatus


class TestEstimateCLI(unittest.TestCase):

    def setUp(self) -> None:
        self.service = EstimateService()
        self.cli = EstimateCLI(self.service)

    def test_input_text(self) -> None:
        with patch("builtins.input", return_value="RC"):
            result = self.cli.input_text("建物名称：")

        self.assertEqual(result, "RC")

    def test_input_text_cancel(self) -> None:
        with patch("builtins.input", return_value="cancel"):
            result = self.cli.input_text("建物名称：")

        self.assertIsNone(result)

    def test_input_int(self) -> None:
        with patch("builtins.input", return_value="3"):
            result = self.cli.input_int("階数：")

        self.assertEqual(result, 3)

    def test_input_decimal(self) -> None:
        with patch("builtins.input", return_value="200.5"):
            result = self.cli.input_decimal("床面積：")

        self.assertEqual(result, Decimal("200.5"))

    def test_input_int_retry(self) -> None:
        output = StringIO()

        with redirect_stdout(output):
            with patch(
                "builtins.input",
                side_effect=["abc", "3"]
            ):
                result = self.cli.input_int("階数：")

        self.assertEqual(result, 3)

        self.assertIn(
            "整数を入力してください。",
            output.getvalue()
        )

    def test_show_building_info_without_building(self) -> None:
        output = StringIO()

        with redirect_stdout(output):
            self.cli.show_building_info()

        self.assertIn(
            "建物情報が登録されていません。",
            output.getvalue()
        )

    def test_register_building(self) -> None:
        with redirect_stdout(StringIO()):
            with patch(
                "builtins.input",
                side_effect=["RC", "3", "200", "180", "150"]
            ):
                self.cli.register_building()

        building = self.service.building

        self.assertIsNotNone(building)
        self.assertEqual(building.name, "RC")
        self.assertEqual(building.floor_count, 3)
        self.assertEqual(
            self.service.get_total_area(),
            Decimal("530")
        )

    def test_same_overhead_rate_keeps_status(self) -> None:
        building = BuildingInfo(
            name="RC",
            floor_areas={1: Decimal("200")}
        )

        self.service.set_building(building)
        self.service.calculate()

        with redirect_stdout(StringIO()):
            with patch("builtins.input", return_value="0"):
                self.cli.change_overhead_rate()

        self.assertEqual(
            self.service.status,
            CalculationStatus.CALCULATED
        )

    def test_change_overhead_rate_status(self) -> None:
        building = BuildingInfo(
            name="RC",
            floor_areas={1: Decimal("200")}
        )

        self.service.set_building(building)
        self.service.calculate()

        with redirect_stdout(StringIO()):
            with patch("builtins.input", return_value="5"):
                self.cli.change_overhead_rate()

        self.assertEqual(
            self.service.rates.overhead_rate,
            Decimal("5")
        )

        self.assertEqual(
            self.service.status,
            CalculationStatus.RECALCULATION_REQUIRED
        )

    def test_export_excel_not_calculated(self) -> None:
        output = StringIO()

        with redirect_stdout(output):
            self.cli.export_excel()

        self.assertIn(
            "まだ計算されていません。",
            output.getvalue()
        )

    def test_export_excel_calculated(self) -> None:
        building = BuildingInfo(
            name="RC",
            floor_areas={1: Decimal("200")}
        )

        self.service.set_building(building)
        self.service.calculate()

        output = StringIO()

        with redirect_stdout(output):
            self.cli.export_excel()

        self.assertIn(
            "Excel出力が可能です。",
            output.getvalue()
        )

    def test_export_excel_recalculation_required(self) -> None:
        building = BuildingInfo(
            name="RC",
            floor_areas={1: Decimal("200")}
        )

        self.service.set_building(building)
        self.service.calculate()

        rates = self.service.rates
        rates.overhead_rate = Decimal("5")
        self.service.set_cost_rates(rates)

        output = StringIO()

        with redirect_stdout(output):
            self.cli.export_excel()

        self.assertIn(
            "再計算を実行してください。",
            output.getvalue()
        )

if __name__ == "__main__":
    unittest.main()