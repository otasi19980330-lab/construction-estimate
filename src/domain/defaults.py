from decimal import Decimal
from src.domain.models import(
    QuantityCoefficients,
    UnitPrices,
    CostRates
)

def create_default_coefficients() -> QuantityCoefficients:
    return QuantityCoefficients(
        Decimal("0.6"),
        Decimal("150"),
        Decimal("3.5")
        )


def create_default_unit_prices() -> UnitPrices:
    return UnitPrices(Decimal("35000"),
        Decimal("300000"),
        Decimal("17000")
        )


def create_default_cost_rates() -> CostRates:
    return CostRates(Decimal("0"),
        Decimal("10")
        )

if __name__ == "__main__":
    coefficients = create_default_coefficients()
    prices = create_default_unit_prices()
    rates = create_default_cost_rates()

    print(coefficients)
    print(prices)
    print(rates)

    # インスタンスの独立性を確認
    a = create_default_coefficients()
    b = create_default_coefficients()

    a.concrete = Decimal("0.8")

    print(f"a：{a.concrete}")
    print(f"b：{b.concrete}")
    print(f"初期値：{create_default_coefficients().concrete}")
    print(f"同一インスタンス：{a is b}")