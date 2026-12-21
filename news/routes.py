"""Build a dependency-ordered plan without loading translation models."""
import json
from pathlib import Path


def plan(targets, config=Path("configs/routes.json")):
    routes = json.loads(Path(config).read_text(encoding="utf-8"))
    requested = list(dict.fromkeys(targets))
    if not requested:
        raise ValueError("Choose at least one target")
    steps = []
    seen = set()
    for target in requested:
        if target not in routes:
            raise ValueError(f"Unknown target {target}. Choose from {', '.join(routes)}")
        route = routes[target]
        if (not isinstance(route, list) or len(route) < 2 or route[0] != "eng"
                or route[-1] != target or len(set(route)) != len(route)):
            raise ValueError(f"Invalid route for {target}")
        for source, dest in zip(route, route[1:]):
            if (source, dest) in seen:
                continue
            steps.append({"source": source, "target": dest,
                          "mode": "human_required" if dest == "dug" else "model_candidate"})
            seen.add((source, dest))
    return {"status": "plan_only", "requested": requested, "steps": steps}
