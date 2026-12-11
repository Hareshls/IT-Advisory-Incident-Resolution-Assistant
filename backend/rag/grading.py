"""Stage 1 deterministic metadata checks before LLM relevance grading."""


def passes_rules(section: dict, state: dict) -> bool:
    """Verify service, OS compatibility, and error-code match before calling the LLM grader."""
    if section.get("service", state["service"]) != state["service"]:
        return False

    os_name = state.get("operating_system")
    if os_name and section.get("os", "Any") not in ("Any", os_name):
        return False

    code = state.get("error_code", "")
    known = section.get("error_codes", "None")
    if code and known not in ("", "None") and code.lower() not in known.lower():
        return False

    return True
