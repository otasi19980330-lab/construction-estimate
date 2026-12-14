from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from decimal import Decimal
from unittest.mock import patch
from io import StringIO
from contextlib import redirect_stdout

from src.application.estimate_service import EstimateService
from src.presentation.cli import EstimateCLI
from src.domain.models import BuildingInfo, CalculationStatus
from src.exceptions import ExcelPrecisionError
from src.domain.defaults import (
    SYSTEM_VERSION,
    COEFFICIENT_BASIS,
    UNIT_PRICE_BASIS,
    UNIT_PRICE_SCOPE,
    OVERHEAD_RATE_BASIS,
)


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
        cli = self.prepare_calculated_cli()

        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "estimate.xlsx"

            with patch(
                "builtins.input",
                return_value=str(path)
            ):
                with patch("builtins.print") as mock_print:
                    cli.export_excel()

            self.assertTrue(path.is_file())

            mock_print.assert_any_call(
                "Excel出力が完了しました。"
            )

    def test_export_excel_cancel(self) -> None:
        cli = self.prepare_calculated_cli()

        with patch(
            "builtins.input",
            return_value="cancel"
        ):
            with patch("builtins.print") as mock_print:
                cli.export_excel()

        mock_print.assert_any_call(
            "Excel出力を中止しました。"
        )

    def test_export_excel_overwrite_rejected(self) -> None:
        cli = self.prepare_calculated_cli()

        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "estimate.xlsx"
            path.write_bytes(b"original data")

            with patch(
                "builtins.input",
                side_effect=[str(path), "n"]
            ):
                with patch("builtins.print") as mock_print:
                    cli.export_excel()

            self.assertEqual(
                path.read_bytes(),
                b"original data"
            )

            mock_print.assert_any_call(
                "Excel出力を中止しました。"
            )

    def test_export_excel_invalid_extension_retry(self) -> None:
        cli = self.prepare_calculated_cli()

        with TemporaryDirectory() as temp_dir:
            invalid_path = Path(temp_dir) / "estimate.txt"
            valid_path = Path(temp_dir) / "estimate.xlsx"

            with patch(
                "builtins.input",
                side_effect=[
                    str(invalid_path),
                    str(valid_path)
                ]
            ):
                with patch("builtins.print") as mock_print:
                    cli.export_excel()

            self.assertFalse(invalid_path.exists())
            self.assertTrue(valid_path.is_file())

            mock_print.assert_any_call(
                "拡張子は.xlsxを指定してください。"
            )

    def test_export_excel_permission_error_retry(self) -> None:
        cli = self.prepare_calculated_cli()

        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "estimate.xlsx"

            with patch(
                "src.application.estimate_service."
                "EstimateService.export_excel",
                side_effect=[
                    PermissionError("テスト用権限エラー"),
                    None
                ]
            ) as mock_export:

                with patch(
                    "builtins.input",
                    side_effect=[str(path), str(path)]
                ):
                    with patch("builtins.print") as mock_print:
                        cli.export_excel()

            self.assertEqual(
                mock_export.call_count,
                2
            )

            mock_print.assert_any_call(
                "保存できませんでした。"
                "Excelファイルが開いていないか、"
                "書き込み権限があるか確認してください。"
            )

            mock_print.assert_any_call(
                "Excel出力が完了しました。"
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

    def prepare_calculated_cli(self):
        service = EstimateService()

        building = BuildingInfo(
            name="RC造事務所",
            floor_areas={1: Decimal("200")}
        )

        service.set_building(building)
        service.calculate()

        return EstimateCLI(service)


    def test_export_excel_precision_error(self) -> None:
        cli = self.prepare_calculated_cli()

        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "estimate.xlsx"

            with patch.object(
                cli._service,
                "export_excel",
                side_effect=ExcelPrecisionError("テスト用数値精度エラー")
            ) as mock_export:

                with patch(
                    "builtins.input",
                    side_effect=[str(path)]
                ) as mock_input:

                    with patch("sys.stdout", new_callable=StringIO) as output:
                        cli.export_excel()

            self.assertEqual(
                mock_export.call_count,
                1
            )

            self.assertEqual(
                mock_input.call_count,
                1
            )

            self.assertIn(
                "入力値や計算条件を見直してください。",
                output.getvalue()
            )

            self.assertFalse(
                path.exists()
            )


    def test_export_excel_path_permission_error(self) -> None:
        cli = self.prepare_calculated_cli()

        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "estimate.xlsx"

            with patch.object(
                Path,
                "is_dir",
                side_effect=PermissionError("テスト用パス確認エラー")
            ):
                with patch(
                    "builtins.input",
                    side_effect=[str(path), "cancel"]
                ) as mock_input:

                    with patch("builtins.print") as mock_print:
                        cli.export_excel()

            self.assertEqual(
                mock_input.call_count,
                2
            )

            mock_print.assert_any_call(
                "保存できませんでした。"
                "Excelファイルが開いていないか、"
                "書き込み権限があるか確認してください。"
            )

            mock_print.assert_any_call(
                "Excel出力を中止しました。"
            )

            self.assertFalse(
                path.exists()
            )

            self.assertEqual(
                cli._service.status,
                CalculationStatus.CALCULATED
            )

    def test_main_menu_displays_version(self):
        cli = EstimateCLI(EstimateService())
        output = StringIO()

        with redirect_stdout(output):
            cli.show_main_menu()

        self.assertIn(
            f"Version {SYSTEM_VERSION}",
            output.getvalue()
        )

    def test_settings_displays_basis(self):
        cli = EstimateCLI(EstimateService())
        output = StringIO()

        with redirect_stdout(output):
            cli.show_settings()

        text = output.getvalue()

        for expected in (
            COEFFICIENT_BASIS,
            UNIT_PRICE_BASIS,
            UNIT_PRICE_SCOPE,
            OVERHEAD_RATE_BASIS,
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)

if __name__ == "__main__":
    unittest.main()