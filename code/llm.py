"""Local LLM access through Ollama with an on-disk cache. A cached answer makes every
grounder a deterministic function of its prompt."""
import json, os, sqlite3, threading, time, hashlib, urllib.request

URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODEL = os.environ.get("LLM_MODEL", "qwen2.5:7b")
BACKEND = os.environ.get("LLM_BACKEND", "ollama")      # "ollama" or "openai" (vLLM server)
OPENAI_URL = os.environ.get("OPENAI_URL", "http://localhost:8000")
_DB = os.path.join(os.path.dirname(__file__), "..", "results", os.environ.get("LLM_CACHE", "llm_cache.sqlite"))
_lock = threading.Lock()
_con = None

def _db():
    global _con
    if _con is None:
        os.makedirs(os.path.dirname(_DB), exist_ok=True)
        _con = sqlite3.connect(_DB, check_same_thread=False, timeout=120)
        _con.execute("create table if not exists c (k text primary key, model text, prompt text, out text, ptok int, otok int, secs real, ts text)")
        _con.commit()
    return _con

def chat(prompt, model=None, num_predict=8, tag="", use_cache=True, choices=None):
    """choices: optional list of allowed answers; enforced by guided decoding on the OpenAI-compatible
    backend (vLLM guided_choice) and by a JSON-schema enum on Ollama."""
    model = model or MODEL
    opts = {"temperature": 0, "seed": 0, "num_predict": num_predict}
    if choices: opts["choices"] = list(choices)
    k = hashlib.sha256(json.dumps([model, prompt, opts]).encode()).hexdigest()
    if use_cache:
        with _lock:
            r = _db().execute("select out from c where k=?", (k,)).fetchone()
        if r: return r[0]
    oopts = {k: v for k, v in opts.items() if k != "choices"}
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False, "options": oopts, "keep_alive": "30m"}
    if choices:
        body["format"] = {"type": "object", "properties": {"answer": {"type": "string", "enum": list(choices)}}, "required": ["answer"]}
    last = None
    for attempt in range(6):
        try:
            t0 = time.time()
            if BACKEND == "openai":
                b2 = {"model": model, "messages": body["messages"], "temperature": 0, "seed": 0, "max_tokens": num_predict}
                if choices: b2["guided_choice"] = list(choices)
                req = urllib.request.Request(OPENAI_URL + "/v1/chat/completions", data=json.dumps(b2).encode(), headers={"Content-Type": "application/json"})
                o2 = json.load(urllib.request.urlopen(req, timeout=900))
                out = o2["choices"][0]["message"]["content"] or ""
                o = {"prompt_eval_count": o2["usage"]["prompt_tokens"], "eval_count": o2["usage"]["completion_tokens"]}
            else:
                req = urllib.request.Request(URL + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
                o = json.load(urllib.request.urlopen(req, timeout=900))
                out = o["message"]["content"]
                if choices:
                    try: out = json.loads(out)["answer"]
                    except Exception: pass
            if use_cache:
                with _lock:
                    _db().execute("insert or replace into c values (?,?,?,?,?,?,?,?)", (k, model, prompt, out, o.get("prompt_eval_count", 0), o.get("eval_count", 0), time.time() - t0, time.strftime("%Y-%m-%dT%H:%M:%S")))
                    _db().commit()
            return out
        except Exception as e:
            last = e; time.sleep(5 * (attempt + 1))
    raise RuntimeError("ollama failed: %r" % last)


def yes_prob(prompt, model=None):
    """P(yes) / (P(yes) + P(no)) for the first generated token. Uses token log-probabilities on the
    OpenAI-compatible backend; on Ollama it falls back to the hard answer (1.0 or 0.0)."""
    import math
    model = model or MODEL
    if BACKEND != "openai":
        return 1.0 if chat(prompt, model, num_predict=3).strip().lower().startswith("y") else 0.0
    k = hashlib.sha256(json.dumps([model, prompt, "yes_prob"]).encode()).hexdigest()
    with _lock:
        r = _db().execute("select out from c where k=?", (k,)).fetchone()
    if r: return float(r[0])
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0, "seed": 0, "max_tokens": 1,
            "logprobs": True, "top_logprobs": 20}
    last = None
    for attempt in range(6):
        try:
            t0 = time.time()
            req = urllib.request.Request(OPENAI_URL + "/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            o = json.load(urllib.request.urlopen(req, timeout=900))
            top = o["choices"][0]["logprobs"]["content"][0]["top_logprobs"]
            py = sum(math.exp(t["logprob"]) for t in top if t["token"].strip().lower().startswith("yes"))
            pn = sum(math.exp(t["logprob"]) for t in top if t["token"].strip().lower().startswith("no"))
            p = py / (py + pn) if py + pn > 0 else 0.5
            with _lock:
                _db().execute("insert or replace into c values (?,?,?,?,?,?,?,?)", (k, model, prompt, repr(p), o["usage"]["prompt_tokens"], 1, time.time() - t0, time.strftime("%Y-%m-%dT%H:%M:%S")))
                _db().commit()
            return p
        except Exception as e:
            last = e; time.sleep(3 * (attempt + 1))
    raise RuntimeError("yes_prob failed: %r" % last)
