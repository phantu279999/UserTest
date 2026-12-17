import copy
import pytest
from src.core.selection import select_cases


def sample():
    return {'schema_version':2,'run':['A','B'], 'suites':{'smoke':['B','A','B']},
        'cases':[{'id':'A','metadata':{'tags':['smoke','web']}}, {'id':'B','metadata':{'tags':['api']}}]}


def test_suite_and_filters():
    data=sample();original=copy.deepcopy(data)
    assert select_cases(data,suite='smoke')['run']==['B','A']
    assert select_cases(data,include=['smoke'])['run']==['A']
    assert select_cases(data,exclude=['web'])['run']==['B']
    assert data==original


@pytest.mark.parametrize('options',[{'suite':'missing'},{'include':['absent']},{'exclude':['smoke','api']}])
def test_empty_or_unknown_selection_fails(options):
    with pytest.raises(ValueError):select_cases(sample(),**options)


def test_legacy_selection_requires_migration():
    with pytest.raises(ValueError):select_cases({'run':['A']},include=['smoke'])
