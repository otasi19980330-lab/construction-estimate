from src.application.estimate_service import EstimateService
from src.presentation.cli import EstimateCLI


def main() -> None:
    service = EstimateService()
    cli = EstimateCLI(service)
    cli.run()

if __name__ == "__main__":
    main()