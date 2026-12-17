"""Select versioned cases before dataset expansion, without mutating input."""
import copy


def select_cases(document, suite=None, include=(), exclude=()):
    result = copy.deepcopy(document)
    if not suite and not include and not exclude:
        return result
    if result.get('schema_version') != 2:
        raise ValueError('Suite/tag selection requires schema v2; migrate legacy JSON first')
    cases = result.get('cases', [])
    by_id = {c['id']:c for c in cases}
    selected = result.get('run', [])
    if suite:
        suites = result.get('suites', {})
        if suite not in suites or not isinstance(suites[suite],list):
            raise ValueError(f'Unknown or invalid suite: {suite}')
        selected = suites[suite]
    output = []
    for identity in selected:
        if not isinstance(identity,str) or identity not in by_id:
            raise ValueError(f'Unknown selected case: {identity!r}')
        tags = by_id[identity].get('metadata',{}).get('tags',[])
        if not isinstance(tags,list) or any(not isinstance(t,str) for t in tags):
            raise ValueError(f'{identity}: tags must be strings')
        if include and not set(include).intersection(tags): continue
        if set(exclude).intersection(tags): continue
        if identity not in output: output.append(identity)
    if not output:
        raise ValueError('No cases matched selection')
    result['run'] = output
    return result
