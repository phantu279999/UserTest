"""Versioned case definitions compiled to the legacy execution contract."""
import argparse
import copy
import json
import re
from pathlib import Path

TOKEN = re.compile(r'\$\{(env|data)\.([A-Za-z_][\w]*)\}')


def migrate(legacy):
    from src.core.objects import resolve_objects
    from src.core.flows import expand_flows
    legacy = resolve_objects(expand_flows(legacy))
    from src.base_selenium.process_actions import ProcessActions
    ProcessActions.validate(legacy)
    cases = []
    for name, value in legacy.items():
        if name == 'run':
            continue
        case = copy.deepcopy(value)
        steps = case.pop('action')
        cases.append({'id': name, 'name': name, 'metadata': {'module': '', 'tags': [],
                      'priority': 'P1', 'target': 'web'}, 'steps': [
            {'id': f'{name}-S{i}', **s} for i, s in enumerate(steps, 1)], **case})
    return {'schema_version': 2, 'cases': cases, 'run': list(legacy['run']),
            'environments': {'default': {}}, 'datasets': {}}


def compile_config(document, environment=None):
    from src.core.objects import resolve_objects
    from src.core.flows import expand_flows
    document = resolve_objects(expand_flows(document))
    if 'schema_version' not in document:
        return document
    if document['schema_version'] != 2:
        raise ValueError('Unsupported schema_version')
    cases = document.get('cases')
    if not isinstance(cases, list) or not cases:
        raise ValueError('cases must be a non-empty list')
    profiles = document.get('environments', {})
    selected = environment or document.get('default_environment', 'default')
    if selected not in profiles or not isinstance(profiles[selected], dict):
        raise ValueError(f'Unknown environment: {selected}')
    env = profiles[selected]
    datasets = document.get('datasets', {})
    by_id = {}
    for case in cases:
        identity = case.get('id')
        if not isinstance(identity, str) or not identity or identity in by_id:
            raise ValueError('Case IDs must be unique non-empty strings')
        metadata = case.get('metadata', {})
        if not isinstance(metadata, dict) or not isinstance(metadata.get('tags', []), list):
            raise ValueError(f'{identity}: invalid metadata')
        steps = case.get('steps')
        if not isinstance(steps, list) or not steps:
            raise ValueError(f'{identity}: steps are required')
        ids = [s.get('id') for s in steps]
        if any(not isinstance(x, str) or not x for x in ids) or len(set(ids)) != len(ids):
            raise ValueError(f'{identity}: step IDs must be unique non-empty strings')
        by_id[identity] = case
    result = {'run': []}
    def resolve(value, row):
        if isinstance(value, dict):
            return {k: resolve(v, row) for k, v in value.items()}
        if isinstance(value, list):
            return [resolve(v, row) for v in value]
        if not isinstance(value, str):
            return value
        def lookup(match):
            source = env if match[1] == 'env' else row
            if match[2] not in source:
                raise ValueError(f'Undefined variable: {match[0]}')
            return copy.deepcopy(source[match[2]])
        match = TOKEN.fullmatch(value)
        if match:
            return lookup(match)
        return TOKEN.sub(lambda m: str(lookup(m)), value)
    runs = document.get('run')
    if not isinstance(runs, list) or not runs:
        raise ValueError('run must be a non-empty list')
    for identity in runs:
        if identity not in by_id:
            raise ValueError(f'Unknown case: {identity}')
        case = by_id[identity]
        dataset = case.get('dataset')
        rows = datasets.get(dataset) if dataset is not None else [{}]
        if not isinstance(rows, list) or not rows or any(not isinstance(r, dict) for r in rows):
            raise ValueError(f'{identity}: dataset must contain object rows')
        for index, row in enumerate(rows, 1):
            key = identity if dataset is None else f'{identity}[{index}]'
            if key in result:
                raise ValueError(f'Duplicate execution ID: {key}')
            result['run'].append(key)
            result[key] = {'action': resolve([
                {k: v for k, v in step.items() if k != 'id'} for step in case['steps']], row),
                'continue_on_failure': case.get('continue_on_failure', False),
                'time_sleep_action': case.get('time_sleep_action', 0)}
    from src.base_selenium.process_actions import ProcessActions
    ProcessActions.validate(result)
    return result


def main():
    parser = argparse.ArgumentParser(description='Convert legacy cases to schema v2')
    parser.add_argument('source')
    parser.add_argument('destination')
    args = parser.parse_args()
    output = Path(args.destination)
    if output.exists():
        parser.error('Destination already exists')
    document = migrate(json.loads(Path(args.source).read_text(encoding='utf-8-sig')))
    compile_config(document)
    output.write_text(json.dumps(document, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
