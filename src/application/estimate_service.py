import os
from pathlib import Path
from src.infrastructure.excel_exporter import ExcelExporter
from decimal import Decimal
from copy import deepcopy
from src.domain.defaults import (
    create_default_coefficients,
    create_default_unit_prices,
    create_default_cost_rates
)
from src.domain.models import (
    BuildingInfo,
    QuantityCoefficients,
    UnitPrices,
    CostRates,
    EstimateResult,
    CalculationStatus
)
from src.domain.validator import (
    validate_building_info,
    validate_quantity_coefficients,
    validate_unit_prices,
    validate_cost_rates,
    validate_estimate_inputs,
    validate_estimate_result
)
from src.domain.calculator import (
    calculate_estimate,
    calculate_total_area
)


class EstimateService:

    def __init__(self) -> None:
        self._building: BuildingInfo | None = None
        self._coefficients: QuantityCoefficients = create_default_coefficients()
        self._prices: UnitPrices = create_default_unit_prices()
        self._rates: CostRates = create_default_cost_rates()
        self._result: EstimateResult | None = None
        self._status: CalculationStatus = CalculationStatus.NOT_CALCULATED

    @property
    def building(self) -> BuildingInfo | None:
        return deepcopy(self._building)

    @property
    def coefficients(self) -> QuantityCoefficients:
        return deepcopy(self._coefficients)

    @property
    def prices(self) -> UnitPrices:
        return deepcopy(self._prices)

    @property
    def rates(self) -> CostRates:
        return deepcopy(self._rates)

    @property
    def result(self) -> EstimateResult | None:
        return deepcopy(self._result)

    @property
    def status(self) -> CalculationStatus:
        return self._status

    def _mark_as_changed(self) -> None:
        if self._status == CalculationStatus.CALCULATED:
            self._status = CalculationStatus.RECALCULATION_REQUIRED

    def set_building(self, building: BuildingInfo) -> None:
        ex_building = deepcopy(building)
        validate_building_info(ex_building)
        if ex_building != self._building:
            self._building = ex_building
            self._mark_as_changed()

    def set_coefficients(self, coefficients: QuantityCoefficients) -> None:
        ex_coefficients = deepcopy(coefficients)
        validate_quantity_coefficients(ex_coefficients)
        if ex_coefficients != self._coefficients:
            self._coefficients = ex_coefficients
            self._mark_as_changed()

    def set_unit_prices(self, prices: UnitPrices) -> None:
        ex_prices = deepcopy(prices)
        validate_unit_prices(ex_prices)
        if ex_prices != self._prices:
            self._prices = ex_prices
            self._mark_as_changed()

    def set_cost_rates(self, rates: CostRates) -> None:
        ex_rates = deepcopy(rates)
        validate_cost_rates(ex_rates)
        if ex_rates != self._rates:
            self._rates = ex_rates
            self._mark_as_changed()

    def calculate(self) -> EstimateResult:
        try:
            if self._building is None:
                raise ValueError("建物情報が登録されていません。")
            
            validate_estimate_inputs(
                self._building,
                self._coefficients,
                self._prices,
                self._rates
            )
            new_result = calculate_estimate(
                self._building,
                self._coefficients,
                self._prices,
                self._rates
            )

            # 計算結果の検証
            validate_estimate_result(new_result)

            return_result = deepcopy(new_result)
        except Exception:
            self._mark_as_changed()
            raise

        self._result = new_result
        self._status = CalculationStatus.CALCULATED
        return return_result

    def can_export_excel(self) -> bool:
        return (
            self._status == CalculationStatus.CALCULATED
            and self._building is not None
            and self._result is not None
        )

    def get_total_area(self) -> Decimal:
        if self._building is None:
            raise ValueError("建物情報が登録されていません。")

        return calculate_total_area(self._building)

    def export_excel(
        self,
        path: Path,
        overwrite: bool = False,
        expected_stat: os.stat_result | None = None
    ) -> None:

        if not self.can_export_excel():
            raise ValueError(
                "Excel出力には最新の計算結果が必要です。"
            )

        exporter = ExcelExporter()

        exporter.export(
            building=self._building,
            coefficients=self._coefficients,
            prices=self._prices,
            rates=self._rates,
            result=self._result,
            path=path,
            overwrite=overwrite,
            expected_stat=expected_stat
        )