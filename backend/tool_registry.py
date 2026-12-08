"""Fixed allowlisted backend tool endpoint resolver for Agent 1 invocations."""

from fastapi import HTTPException

TOOL_REGISTRY: dict[str, str] = {
    "tool_a": "/api/v1/tools/a/consent/verify",
    "tool_b": "/api/v1/tools/b/policy/verify",
    "tool_c": "/api/v1/tools/c/cashflow",
    "tool_d": "/api/v1/tools/d/bcri",
    "tool_e": "/api/v1/tools/e/dossier",
    "mock_aa": "/api/v1/mock/aa",
    "mock_uli_dic": "/api/v1/mock/uli-dic",
    "mock_cbs": "/api/v1/mock/cbs",
}


def resolve_tool_endpoint(tool_name: str) -> str:
    if not isinstance(tool_name, str) or not tool_name:
        raise ValueError("tool_name must be a non-empty allowlisted key.")

    lowered = tool_name.lower()
    if (
        "://" in lowered
        or tool_name.startswith("/")
        or "/" in tool_name
        or "\\" in tool_name
        or ".." in tool_name
    ):
        raise ValueError(
            f"Raw URLs and filesystem paths are forbidden in tool_name: {tool_name!r}"
        )

    endpoint = TOOL_REGISTRY.get(tool_name)
    if endpoint is None:
        raise ValueError(
            f"Unknown tool_name {tool_name!r}; allowed keys: {sorted(TOOL_REGISTRY.keys())}"
        )
    return endpoint


def resolve_tool_endpoint_or_400(tool_name: str) -> str:
    try:
        return resolve_tool_endpoint(tool_name)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={
                "error_code": "UNKNOWN_TOOL_NAME",
                "message": str(exc),
            },
        ) from exc


def resolve_agent1_invocations(tool_invocations: list[dict[str, str]]) -> list[str]:
    resolved_paths: list[str] = []
    for index, item in enumerate(tool_invocations):
        if not isinstance(item, dict) or set(item.keys()) != {"tool_name"}:
            raise ValueError(
                f"tool_invocations[{index}] must contain strictly the single key 'tool_name'."
            )
        resolved_paths.append(resolve_tool_endpoint(item["tool_name"]))
    return resolved_paths
