"""Expand reusable business actions before configuration validation."""

import copy
import re

PARAM = re.compile(r"\$\{args\.([A-Za-z_][\w]*)\}")


def expand_flows(document):
    result = copy.deepcopy(document)
    flows = result.pop("flows", {})
    if not isinstance(flows, dict):
        raise ValueError("flows must be an object")

    def substitute(value, args):
        if isinstance(value, list):
            return [substitute(x, args) for x in value]
        if isinstance(value, dict):
            return {k: substitute(v, args) for k, v in value.items()}
        if not isinstance(value, str):
            return value

        def lookup(match):
            if match[1] not in args:
                raise ValueError(f"Missing flow argument: {match[1]}")
            return copy.deepcopy(args[match[1]])

        match = PARAM.fullmatch(value)
        return lookup(match) if match else PARAM.sub(lambda m: str(lookup(m)), value)

    def expand(steps, stack=()):
        output = []
        for step in steps:
            if step.get("type") not in ("call", "call_flow"):
                from src.core.advanced import BRANCHES, CONTROL

                child = copy.deepcopy(step)
                if child.get("type") in CONTROL:
                    for key in BRANCHES:
                        if key in child:
                            child[key] = expand(child[key], stack)
                output.append(child)
                continue
            name = step.get("flow")
            if not isinstance(name, str) or name not in flows:
                raise ValueError(f"Unknown flow: {name!r}")
            if name in stack or len(stack) >= 20:
                raise ValueError(f"Recursive flow: {name}")
            definition = flows[name]
            if not isinstance(definition, list) or not definition:
                raise ValueError(f"{name}: flow must contain steps")
            args = step.get("args", {})
            if not isinstance(args, dict):
                raise ValueError("Flow args must be an object")
            nested = expand(substitute(definition, args), (*stack, name))
            for index, child in enumerate(nested, 1):
                if "id" in step:
                    child["id"] = f'{step["id"]}/{index}'
                child["name"] = (
                    f'{step.get("name", name)} / {child.get("name", child["type"])}'
                )
            output.extend(nested)
        return output

    if result.get("schema_version") == 2:
        for case in result.get("cases", []):
            case["steps"] = expand(case.get("steps", []))
    else:
        for name, case in result.items():
            if (
                name not in {"objects", "run"}
                and isinstance(case, dict)
                and "action" in case
            ):
                case["action"] = expand(case["action"])
    return result
