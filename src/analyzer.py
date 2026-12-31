import json
import sys
from pathlib import Path

from src.extract.prompt import SYSTEM_PROMPT
from src.extract.schema import Posting
from src.extract.tools import NORMALIZE_SKILL_TOOL, TOOL_MAP, normalize_skill
from src.llm import CallModel
from src.models import ModelResponse, ToolResult

TURN_CAP = 3


def drop_optional_from_required(posting: Posting) -> None:
    """A skill the model put in both lists stays only in nice to have."""
    optional = {s.lower() for s in normalize_skill(posting.nice_to_have_skills)}
    posting.required_skills = [
        skill
        for skill in posting.required_skills
        if not optional & {s.lower() for s in normalize_skill([skill])}
    ]


def analyze(llm: CallModel, text: str, tag: str, model: str) -> ModelResponse:
    """The extracted Posting is in .parsed; tokens, cost and latency are alongside."""
    msgs = [{"role": "user", "content": f"<posting>\n{text}\n</posting>"}]
    request = {
        "model": model,
        "messages": msgs,  # the same list, so later turns see what we add
        "system": SYSTEM_PROMPT,
        "tools": [NORMALIZE_SKILL_TOOL],
        "output_schema": Posting,
        "tag": tag,
    }
    out = llm.call_model(**request)
    turn = 1
    while out.tool_calls and turn < TURN_CAP:
        results: list[ToolResult] = []
        for tool_call in out.tool_calls:
            try:
                res = TOOL_MAP[tool_call.name](**(tool_call.args or {}))
                result = ToolResult(call_id=tool_call.id, content=json.dumps(res))
            except (KeyError, TypeError) as err:
                error = f"{type(err).__name__}: {err}"
                result = ToolResult(call_id=tool_call.id, content=error, is_error=True)
            results.append(result)
        msgs += llm.tool_result_messages(out, results)
        out = llm.call_model(**request)
        turn += 1
    if out.tool_calls:
        raise RuntimeError(f"{tag}: still calling tools after {TURN_CAP} turns")
    drop_optional_from_required(out.parsed)
    return out


if __name__ == "__main__":
    path = Path(sys.argv[1])
    text = path.read_text(encoding="utf-8")
    llm = CallModel()
    res = analyze(llm, text, path.stem, llm.config.model)
    print(res.parsed.model_dump_json(indent=2))
