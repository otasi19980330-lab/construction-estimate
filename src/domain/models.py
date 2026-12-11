from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

# 建物名称、階数、床面積を管理
@dataclass
class BuildingInfo:
    name: str
    floor_areas: dict[int, Decimal] 

    @property
    def floor_count(self) -> int:
        return len(self.floor_areas)


# 数量係数を管理
@dataclass
class QuantityCoefficients:
    concrete: Decimal
    rebar: Decimal
    formwork: Decimal


# 各工事の概算複合単価を管理
@dataclass
class UnitPrices:
    concrete: Decimal
    rebar: Decimal
    formwork: Decimal


# 諸経費率、消費税率の管理
@dataclass
class CostRates:
    overhead_rate: Decimal
    tax_rate: Decimal


#計算結果をまとめるクラス
@dataclass
class EstimateResult:
    total_area: Decimal
    concrete_volume: Decimal
    rebar_weight: Decimal
    formwork_area: Decimal

    concrete_cost: Decimal
    rebar_cost: Decimal
    formwork_cost: Decimal
    direct_cost: Decimal
    overhead_cost: Decimal
    subtotal: Decimal
    tax_amount: Decimal
    total_cost: Decimal
    cost_per_area: Decimal


#
class CalculationStatus(Enum):
    NOT_CALCULATED = "未計算"
    CALCULATED = "計算済み"
    RECALCULATION_REQUIRED = "再計算待ち"

if __name__ == "__main__": 
    model = BuildingInfo("サンプルビル",{ 1: Decimal("250.5"), 2: Decimal("200.0"), 3: Decimal("180.5")})

    print(f"建物名称：{model.name}")
    print(f"地上階数：{model.floor_count}階")
    for floor_num, area in model.floor_areas.items():
        print(f"{floor_num}階床面積：{area}㎡")

    quantity = QuantityCoefficients(Decimal("0.6"), Decimal("150"), Decimal("3.5"))
    unit = UnitPrices(Decimal("20000"), Decimal("150000"), Decimal("7000"))
    cost = CostRates(Decimal("0"), Decimal("10"))
    print("【数量係数】")
    print(f"\nコンクリート係数：{quantity.concrete}")
    print(f"鉄筋係数：{quantity.rebar}")
    print(f"型枠係数：{quantity.formwork}\n")
    print("【工事単価】")
    print(f"コンクリート単価：{unit.concrete}円/m³")
    print(f"鉄筋単価：{unit.rebar}円/t")
    print(f"型枠単価：{unit.formwork}円/㎡\n")
    print("【計算条件】")
    print(f"諸経費率：{cost.overhead_rate}%")
    print(f"消費税率：{cost.tax_rate}%")   

    print(type(quantity.concrete))
    print(type(unit.concrete))
    print(type(cost.tax_rate))

    result = EstimateResult(
    total_area= Decimal("1000"),
    concrete_volume= Decimal("600"),
    rebar_weight= Decimal("90"),
    formwork_area= Decimal("3500"),

    concrete_cost=Decimal("12000000"),
    rebar_cost=Decimal("13500000"),
    formwork_cost=Decimal("24500000"),
    direct_cost=Decimal("50000000"),
    overhead_cost=Decimal("0"),
    subtotal=Decimal("50000000"),
    tax_amount=Decimal("5000000"),
    total_cost=Decimal("55000000"),
    cost_per_area=Decimal("50000")
)

    print(f"延べ床面積：{result.total_area:,.0f}㎡")
    print(f"コンクリート数量：{result.concrete_volume:,.0f}m³")   
    print(f"鉄筋数量：{result.rebar_weight:,.0f}t")
    print(f"型枠数量：{result.formwork_area:,.0f}㎡")
    print(f"コンクリート工事費：{result.concrete_cost:,.0f}円")   
    print(f"鉄筋工事費：{result.rebar_cost:,.0f}円") 
    print(f"型枠工事費：{result.formwork_cost:,.0f}円")   
    print(f"直接工事費：{result.direct_cost:,.0f}円")   
    print(f"諸経費：{result.overhead_cost:,.0f}円")   
    print(f"税抜工事費：{result.subtotal:,.0f}円")   
    print(f"消費税額：{result.tax_amount:,.0f}円")   
    print(f"税込工事費：{result.total_cost:,.0f}円")   
    print(f"面積当たり工事費：{result.cost_per_area:,.0f}円/㎡")   

    
    status = CalculationStatus.NOT_CALCULATED
    print("【計算状態】")
    print(f"初期状態：{status.value}")
    print(f"状態名：{status.name}")
    status = CalculationStatus.CALCULATED
    print(f"変更後の初期状態：{status.value}")
    if status == CalculationStatus.CALCULATED:
        print("Excel出力可能")