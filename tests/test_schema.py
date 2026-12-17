import copy
import json
from pathlib import Path
import pytest
from src.core.schema import migrate, compile_config


def sample():
    return {'schema_version': 2, 'run': ['LOGIN'], 'environments': {'qa': {'url': 'https://qa.example.test'}},
            'default_environment': 'qa', 'datasets': {'users': [{'name': 'A'}, {'name': 'B'}]},
            'cases': [{'id': 'LOGIN', 'dataset': 'users', 'metadata': {'tags': ['smoke']},
                       'steps': [{'id': 'S1', 'type': 'get_domain', 'value': '${env.url}/${data.name}'}]}]}


def test_migration_preserves_original_execution():
    legacy = json.loads(Path('config_actions.json').read_text())
    assert compile_config(migrate(legacy)) == {
        'run': legacy['run'], **{k: {**legacy[k], 'continue_on_failure': False} for k in legacy['run']}}


def test_dataset_expansion_and_no_mutation():
    data = sample()
    original = copy.deepcopy(data)
    result = compile_config(data)
    assert result['run'] == ['LOGIN[1]', 'LOGIN[2]']
    assert result['LOGIN[2]']['action'][0]['value'] == 'https://qa.example.test/B'
    assert data == original


@pytest.mark.parametrize('change', ['variable', 'environment', 'duplicate', 'dataset', 'version', 'step'])
def test_invalid_documents(change):
    data = sample()
    if change == 'variable': data['cases'][0]['steps'][0]['value'] = '${data.missing}'
    if change == 'environment': data['default_environment'] = 'missing'
    if change == 'duplicate': data['cases'].append(copy.deepcopy(data['cases'][0]))
    if change == 'dataset': data['datasets']['users'] = []
    if change == 'version': data['schema_version'] = 3
    if change == 'step': data['cases'][0]['steps'][0].pop('id')
    with pytest.raises(ValueError): compile_config(data)
