import json
import pytest

from src.manager import Manager
from src.models import ApartmentSettlement, Parameters


def test_load_additional_data_and_apartment_events_report(tmp_path):
    """Pokrywa load_additional_data, generate_apartment_events_report oraz ApartmentEvent.from_json_file."""
    base_manager = Manager(Parameters())
    existing_apt_key = next(iter(base_manager.apartments.keys()))

    events_file = tmp_path / "apartment_events.json"
    events_data = [
        {
            "date": "2024-03-01",
            "apartment": existing_apt_key,
            "amount_pln": 300.0,
            "tenant": None,
            "description": "Awaria pralki",
            "solved": False,
        },
        {
            "date": "2024-02-15",
            "apartment": existing_apt_key,
            "amount_pln": 150.0,
            "tenant": None,
            "description": "Wymiana zamka",
            "solved": True,
        },
    ]
    events_file.write_text(json.dumps(events_data), encoding="utf-8")

    manager = Manager(Parameters(apartment_events_json_path=str(events_file)))
    manager.load_additional_data()

    unsolved_events = manager.generate_apartment_events_report(existing_apt_key)
    assert len(unsolved_events) == 1
    assert unsolved_events[0].description == "Awaria pralki"

    all_events = manager.generate_apartment_events_report(existing_apt_key, only_unsolved=False)
    assert len(all_events) == 2

    with pytest.raises(ValueError):
        manager.generate_apartment_events_report("NON_EXISTENT_APARTMENT")


def test_manager_validation_and_missing_apartment_branches():
    """Pokrywa brakujące gałęzie walidacji miesiąca i nieistniejących mieszkań w Manager."""
    manager = Manager(Parameters())
    existing_apt_key = next(iter(manager.apartments.keys()))

    with pytest.raises(ValueError):
        manager.get_settlement(existing_apt_key, 2024, 13)
    assert manager.get_settlement("NON_EXISTENT_APARTMENT", 2024, 3) is None

    invalid_month_settlement = ApartmentSettlement(
        key=f"{existing_apt_key}-2024-13",
        apartment=existing_apt_key,
        month=13,
        year=2024,
        total_due_pln=500.0,
    )
    with pytest.raises(ValueError):
        manager.create_tenants_settlements(invalid_month_settlement)

    unknown_apt_settlement = ApartmentSettlement(
        key="NON_EXISTENT-2024-3",
        apartment="NON_EXISTENT_APARTMENT",
        month=3,
        year=2024,
        total_due_pln=500.0,
    )
    assert manager.create_tenants_settlements(unknown_apt_settlement) is None

    with pytest.raises(ValueError):
        manager.get_debtors(existing_apt_key, 2024, 0)

    with pytest.raises(ValueError):
        manager.has_any_bills(existing_apt_key, 2024, 13)
    with pytest.raises(ValueError):
        manager.has_any_bills("NON_EXISTENT_APARTMENT", 2024, 3)