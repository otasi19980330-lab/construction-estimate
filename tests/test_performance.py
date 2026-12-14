
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from openpyxl import load_workbook

from src.application.estimate_service import EstimateService
from src.domain.models import BuildingInfo


class TestPerformance(unittest.TestCase):

    def test_maximum_floor_performance(self) -> None:
        service = EstimateService()

        building = BuildingInfo(
            name="性能テスト用建物",
            floor_areas={
                floor: Decimal("200")
                for floor in range(1, 101)
            }
        )

        service.set_building(building)

        # 計算処理時間の計測
        start = perf_counter()

        result = service.calculate()

        calculation_time = perf_counter() - start

        self.assertEqual(
            result.total_area,
            Decimal("20000")
        )

        self.assertEqual(
            result.total_cost,
            Decimal("2365000000")
        )

        self.assertLessEqual(
            calculation_time,
            1
        )

        # Excel出力時間の計測
        with TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "performance.xlsx"

            start = perf_counter()

            service.export_excel(path)

            export_time = perf_counter() - start

            self.assertLessEqual(
                export_time,
                3
            )

            self.assertTrue(path.is_file())

            wb = load_workbook(path)

            try:
                self.assertEqual(
                    wb["建物情報"]["B5"].value,
                    100
                )

                self.assertEqual(
                    wb["建物情報"]["B109"].value,
                    20000
                )

                self.assertEqual(
                    wb["見積書"]["E12"].value,
                    Decimal("2365000000")
                )

            finally:
                wb.close()

        print("\n【性能テスト結果】")
        print(f"計算時間：{calculation_time:.6f} 秒")
        print(f"Excel出力時間：{export_time:.6f} 秒")


if __name__ == "__main__":
    unittest.main()
