import sys

from src.manager import Manager
from src.models import Parameters


def print_section_header(title: str):
    """Print a formatted section header"""
    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print(f"{'=' * 70}")


def print_subsection_header(title: str):
    """Print a formatted subsection header"""
    print(f"\n  {title}")
    print(f"  {'-' * 40}")


def format_currency(amount: float) -> str:
    """Format amount as currency"""
    return f"{amount:,.2f} PLN"


def display_apartments(manager):
    """Display all apartments with their rooms and bills"""
    print_section_header("APARTMENTS")
    
    for apartment in manager.apartments.values():
        print(f"\n📍 {apartment.name} ({apartment.key})")
        print(f"   Location: {apartment.location}")
        print(f"   Total Area: {apartment.area_m2} m²")
        
        print_subsection_header("Rooms")
        for room in apartment.rooms.values():
            print(f"      • {room.name:<25} {room.area_m2:>6} m²")
        
        # Find bills for this apartment
        apartment_bills = [bill for bill in manager.bills if bill.apartment == apartment.key]
        if apartment_bills:
            print_subsection_header("Bills")
            for bill in apartment_bills:
                month_year = f"{bill.settlement_month}/{bill.settlement_year}" if bill.settlement_month and bill.settlement_year else "N/A"
                print(f"      • {bill.type:<15} {format_currency(bill.amount_pln):>15}  Due: {bill.date_due}  Period: {month_year}")


def display_tenants(manager):
    """Display all tenants with their details and transfers"""
    print_section_header("TENANTS")
    
    for tenant in manager.tenants.values():
        print(f"\n👤 {tenant.name}")
        print(f"   Apartment: {tenant.apartment}")
        print(f"   Room: {tenant.room}")
        print(f"   Rent: {format_currency(tenant.rent_pln)}/month")
        print(f"   Deposit: {format_currency(tenant.deposit_pln)}")
        print(f"   Agreement: {tenant.date_agreement_from} to {tenant.date_agreement_to}")
        
        # Find transfers for this tenant
        tenant_transfers = [transfer for transfer in manager.transfers if transfer.tenant == tenant.name]
        if tenant_transfers:
            print_subsection_header("Transfers")
            for transfer in tenant_transfers:
                month_year = f"{transfer.settlement_month}/{transfer.settlement_year}" if transfer.settlement_month and transfer.settlement_year else "N/A"
                print(f"      • {format_currency(transfer.amount_pln):>15}  Date: {transfer.date}  Period: {month_year}")


USAGE = """Usage:
  python main.py                              summary of all apartments and tenants
  python main.py <apartment_key> <year> <month>   settlement for one apartment and month

Example:
  python main.py apart-polanka 2025 1"""


def display_settlement(manager, apartment_key: str, year: int, month: int) -> bool:
    """Display the settlement of one apartment for one month. Return False if it cannot be made."""
    apartment = manager.apartments.get(apartment_key)
    if apartment is None:
        known_keys = ', '.join(manager.apartments) or '(none)'
        print(f"Error: apartment '{apartment_key}' does not exist. Known apartments: {known_keys}", file=sys.stderr)
        return False

    settlement = manager.get_settlement(apartment_key, year, month)
    tenants_settlements = manager.create_tenants_settlements(settlement)
    debtors = manager.get_debtors(apartment_key, year, month)

    print_section_header(f"SETTLEMENT  {apartment.name} ({apartment_key})  {month:02d}/{year}")

    print_subsection_header("Bills")
    bills = [
        bill for bill in manager.bills
        if bill.apartment == apartment_key and bill.settlement_year == year and bill.settlement_month == month
    ]
    if not bills:
        print("      (no bills in this month)")
    for bill in bills:
        print(f"      • {bill.type:<15} {format_currency(bill.amount_pln):>15}  Due: {bill.date_due}")
    print(f"      {'TOTAL':<17} {format_currency(settlement.total_due_pln):>15}")

    print_subsection_header("Tenants")
    if not tenants_settlements:
        print("      (no tenants in this apartment)")
    tenant_keys = {tenant.name: key for key, tenant in manager.tenants.items() if tenant.apartment == apartment_key}
    for tenant_settlement in tenants_settlements:
        name = tenant_settlement.tenant
        tenant_key = tenant_keys[name]
        rent = manager.tenants[tenant_key].rent_pln
        paid = sum(
            transfer.amount_pln for transfer in manager.transfers
            if transfer.tenant == tenant_key and transfer.settlement_year == year and transfer.settlement_month == month
        )
        status = "DEBT" if name in debtors else "OK"
        print(f"\n      {name}  [{status}]")
        print(f"          Rent:          {format_currency(rent):>15}")
        print(f"          Bills share:   {format_currency(tenant_settlement.total_due_pln):>15}")
        print(f"          Total due:     {format_currency(rent + tenant_settlement.total_due_pln):>15}")
        print(f"          Paid:          {format_currency(paid):>15}")

    print(f"\n{'=' * 70}\n")
    return True


def main(argv: list[str]) -> int:
    if len(argv) == 0:
        manager = Manager(Parameters())
        display_apartments(manager)
        display_tenants(manager)
        print(f"\n{'=' * 70}\n")
        return 0

    if len(argv) != 3:
        print(USAGE, file=sys.stderr)
        return 2

    apartment_key = argv[0]
    try:
        year = int(argv[1])
        month = int(argv[2])
    except ValueError:
        print("Error: year and month must be whole numbers.", file=sys.stderr)
        print(USAGE, file=sys.stderr)
        return 2
    if not 1 <= month <= 12:
        print("Error: month must be between 1 and 12.", file=sys.stderr)
        return 2

    manager = Manager(Parameters())
    return 0 if display_settlement(manager, apartment_key, year, month) else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
