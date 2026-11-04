"""Run artifact/code/audit_inputs.py unchanged, except that its two output files go to
results/revision/ instead of results/ (the historical
rows are not in this tree). Run from artifact/: python code/revision_a2_run_audit.py. No LLM, no GPU, no network
(the AX engine blocks all requests and disables JavaScript, as in the original)."""
import os, sys
from pathlib import Path

CODE = Path(__file__).resolve().parent
OUT = CODE.parent / "results/revision"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(CODE))
src = (CODE / "audit_inputs.py").read_text(encoding="utf-8")
for name in ("input_audit_rows.jsonl", "input_audit.json"):
    old = '(ROOT / "results/%s")' % name
    assert src.count(old) == 1, name
    src = src.replace(old, "(Path(%r))" % str(OUT / name))
ns = {"__name__": "audit_inputs_a2", "__file__": str(CODE / "audit_inputs.py")}
exec(compile(src, str(CODE / "audit_inputs.py"), "exec"), ns)
ns["main"]()
