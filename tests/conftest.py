import json

import pytest

from src.manager import Manager
from src.models import Parameters


@pytest.fixture
def make_manager(tmp_path):
    """Build a Manager from data written to a temporary directory.

    Tests that use it do not depend on the files in data/, so changing
    those files cannot break them.
    """

    def _make_manager(apartments: dict, tenants: dict, transfers: list, bills: list) -> Manager:
        files = {
            'apartments_json_path': ('apartments.json', apartments),
            'tenants_json_path': ('tenants.json', tenants),
            'transfers_json_path': ('transfers.json', transfers),
            'bills_json_path': ('bills.json', bills),
        }
        paths = {}
        for parameter, (file_name, content) in files.items():
            path = tmp_path / file_name
            path.write_text(json.dumps(content), encoding='utf-8')
            paths[parameter] = str(path)
        return Manager(Parameters(**paths))

    return _make_manager
