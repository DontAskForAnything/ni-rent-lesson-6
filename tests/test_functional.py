import pytest

from src.manager import Manager
from src.models import Parameters


APARTMENT_KEY = 'apart-test'


def _apartment() -> dict:
    return {
        APARTMENT_KEY: {
            'key': APARTMENT_KEY,
            'name': 'Test',
            'location': 'Testowa 1',
            'area_m2': 60,
            'rooms': {
                'room-a': {'name': 'Room A', 'area_m2': 20},
                'room-b': {'name': 'Room B', 'area_m2': 20},
                'room-c': {'name': 'Room C', 'area_m2': 20},
            },
        }
    }


def _tenant(name: str, room: str, rent_pln: float) -> dict:
    return {
        'name': name,
        'apartment': APARTMENT_KEY,
        'room': room,
        'rent_pln': rent_pln,
        'deposit_pln': 2 * rent_pln,
        'date_agreement_from': '2025-01-01',
        'date_agreement_to': '2025-12-31',
    }


def _tenants() -> dict:
    return {
        'tenant-a': _tenant('Anna Testowa', 'room-a', 1000.0),
        'tenant-b': _tenant('Bartek Testowy', 'room-b', 1200.0),
        'tenant-c': _tenant('Celina Testowa', 'room-c', 900.0),
    }


def _bill(amount_pln: float, year: int, month: int, bill_type: str) -> dict:
    return {
        'amount_pln': amount_pln,
        'date_due': f'{year}-{month:02d}-20',
        'apartment': APARTMENT_KEY,
        'settlement_year': year,
        'settlement_month': month,
        'type': bill_type,
    }


def _transfer(tenant_key: str, amount_pln: float, year: int, month: int) -> dict:
    return {
        'amount_pln': amount_pln,
        'date': f'{year}-{month:02d}-05',
        'settlement_year': year,
        'settlement_month': month,
        'tenant': tenant_key,
    }


# --- Integralność rozliczenia: pieniądze nie znikają i nie pojawiają się ---

def test_tenants_pay_exactly_what_the_apartment_costs():
    """Scenariusz z danymi z katalogu data/: suma obciążeń lokatorów = koszty mieszkania."""
    manager = Manager(Parameters())

    costs = manager.get_apartment_costs('apart-polanka', 2025, 1)
    settlement = manager.get_settlement('apart-polanka', 2025, 1)
    tenants_settlements = manager.create_tenants_settlements(settlement)

    assert costs == 910.0
    assert len(tenants_settlements) == 3
    total_charged = sum(ts.total_due_pln for ts in tenants_settlements)
    assert total_charged == pytest.approx(costs)


def test_split_that_does_not_divide_evenly_keeps_the_total(make_manager):
    """1000 zł na 3 osoby nie dzieli się równo, a suma i tak musi wynosić 1000 zł."""
    manager = make_manager(
        apartments=_apartment(),
        tenants=_tenants(),
        transfers=[],
        bills=[
            _bill(700.0, 2025, 3, 'rent'),
            _bill(300.0, 2025, 3, 'electricity'),
            _bill(450.0, 2025, 4, 'rent'),  # inny miesiąc, nie wchodzi do rozliczenia
        ],
    )

    settlement = manager.get_settlement(APARTMENT_KEY, 2025, 3)
    tenants_settlements = manager.create_tenants_settlements(settlement)

    assert settlement.total_due_pln == 1000.0
    assert {ts.tenant for ts in tenants_settlements} == {'Anna Testowa', 'Bartek Testowy', 'Celina Testowa'}
    assert sum(ts.total_due_pln for ts in tenants_settlements) == pytest.approx(1000.0)


def test_month_without_bills_charges_nobody(make_manager):
    manager = make_manager(apartments=_apartment(), tenants=_tenants(), transfers=[], bills=[])

    settlement = manager.get_settlement(APARTMENT_KEY, 2025, 3)
    tenants_settlements = manager.create_tenants_settlements(settlement)

    assert settlement.total_due_pln == 0.0
    assert all(ts.total_due_pln == 0.0 for ts in tenants_settlements)


# --- Zadanie 1: lista dłużników ---

def test_tenant_who_paid_rent_and_bills_share_is_not_a_debtor(make_manager):
    manager = make_manager(
        apartments=_apartment(),
        tenants=_tenants(),
        bills=[_bill(300.0, 2025, 3, 'electricity')],  # 100 zł na osobę
        transfers=[
            _transfer('tenant-a', 1100.0, 2025, 3),  # 1000 czynsz + 100 rachunki
            _transfer('tenant-b', 1300.0, 2025, 3),  # 1200 czynsz + 100 rachunki
            _transfer('tenant-c', 500.0, 2025, 3),   # wpłata w dwóch częściach
            _transfer('tenant-c', 500.0, 2025, 3),   # 900 czynsz + 100 rachunki
        ],
    )

    assert manager.get_debtors(APARTMENT_KEY, 2025, 3) == []


def test_tenants_who_paid_too_little_are_debtors(make_manager):
    manager = make_manager(
        apartments=_apartment(),
        tenants=_tenants(),
        bills=[_bill(300.0, 2025, 3, 'electricity')],
        transfers=[
            _transfer('tenant-a', 1100.0, 2025, 3),  # zapłaciła wszystko
            _transfer('tenant-b', 1200.0, 2025, 3),  # sam czynsz, brakuje 100 zł rachunków
            # tenant-c nic nie wpłaciła
        ],
    )

    assert manager.get_debtors(APARTMENT_KEY, 2025, 3) == ['Bartek Testowy', 'Celina Testowa']


def test_transfers_for_other_months_do_not_pay_off_the_debt(make_manager):
    manager = make_manager(
        apartments=_apartment(),
        tenants={'tenant-a': _tenant('Anna Testowa', 'room-a', 1000.0)},
        bills=[],
        transfers=[
            _transfer('tenant-a', 1000.0, 2025, 2),
            _transfer('tenant-a', 1000.0, 2024, 3),
        ],
    )

    assert manager.get_debtors(APARTMENT_KEY, 2025, 3) == ['Anna Testowa']


def test_debtors_with_data_from_data_directory():
    manager = Manager(Parameters())

    # Styczeń 2025: każdy wpłacił 2500 zł, czyli więcej niż czynsz + 1/3 z 910 zł rachunków.
    assert manager.get_debtors('apart-polanka', 2025, 1) == []
    # Luty 2025: brak przelewów, więc wszyscy zalegają z czynszem.
    assert manager.get_debtors('apart-polanka', 2025, 2) == ['Jan Nowak', 'Adam Kowalski', 'Ewa Adamska']


def test_debtors_for_unknown_apartment_or_invalid_month(make_manager):
    manager = make_manager(apartments=_apartment(), tenants=_tenants(), transfers=[], bills=[])

    assert manager.get_debtors('apart-unknown', 2025, 3) is None
    with pytest.raises(ValueError):
        manager.get_debtors(APARTMENT_KEY, 2025, 13)
