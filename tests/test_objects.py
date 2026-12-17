import pytest
from src.core.schema import compile_config, migrate


def config():
    return {'objects': {'Account': {'locator': 'username', 'locator_type': 'id'}},
            'run': ['login'], 'login': {'action': [{'type': 'input', 'target': 'Account', 'value': 'QA'}]}}


def test_shared_object_and_migration():
    data = config()
    result = compile_config(data)
    assert result['login']['action'][0]['locator'] == 'username'
    assert data['login']['action'][0]['target'] == 'Account'
    assert compile_config(migrate(data))['login']['action'] == result['login']['action']


def test_missing_object_rejected():
    data = config()
    data['objects'] = {}
    with pytest.raises(ValueError): compile_config(data)


def test_conflicting_locator_rejected():
    data = config()
    data['login']['action'][0]['locator'] = 'other'
    with pytest.raises(ValueError): compile_config(data)
