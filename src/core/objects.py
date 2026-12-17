"""Resolve shared UI targets without changing source cases."""
import copy


def resolve_objects(document):
    result = copy.deepcopy(document)
    objects = result.pop('objects', {})
    if not isinstance(objects, dict):
        raise ValueError('objects must be an object')
    def visit(value):
        if isinstance(value, list):
            return [visit(v) for v in value]
        if not isinstance(value, dict):
            return value
        value = {k: visit(v) for k, v in value.items()}
        for field, locator, locator_type in [('target', 'locator', 'locator_type'), ('target_2', 'locator_2', 'locator_type_2')]:
            if field in value and 'type' in value:
                name = value.pop(field)
                if not isinstance(name, str) or name not in objects:
                    raise ValueError(f'Unknown shared target: {name!r}')
                entry = objects[name]
                if not isinstance(entry, dict) or not entry.get('locator'):
                    raise ValueError(f'Invalid shared target: {name}')
                if locator in value:
                    raise ValueError(f'Cannot combine {field} and {locator}')
                if '_element' in entry:
                    spec = entry['_element']
                    if not spec.get('selectors') and not spec.get('role'):
                        raise ValueError(f'{name}: provide selectors or role and name')
                    value['_element' if field == 'target' else '_element_2'] = spec
                value[locator] = entry['locator']
                value[locator_type] = entry.get('locator_type', 'xpath')
        return value
    return visit(result)
