#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدّة ملاءمة النماذج المحلية — أنماط llmfit من الصفر.

المصدر (2026-12-17): مستودع AlexsJones/llmfit (MIT، نحو
41 ألف نجمة): يكشف العتاد (RAM/CPU/GPU/VRAM) ويرتّب مئات
النماذج المحلية عبر ملاءمة الذاكرة والسرعة والجودة والسياق،
بتقدير سرعة من عرض نطاق الذاكرة وقياسات مجتمع، وكل تقدير
يعرض مدخلاته وطريقة التحقق منه. فُحص ساكنًا فقط — لم
يُستنسخ ولم يُشغَّل ولم يُنزَّل أي نموذج.

البديل أنماط عامة معاد بناؤها من الصفر لجهازنا (CPU فقط،
ذاكرة محدودة، Ollama محلي بسقف نماذج صغيرة):
- ``hardware_profile``: بطاقة عتاد صريحة، والنقص يُسمّى.
- ``footprint_gb``: بصمة ذاكرة من المعاملات والتكميم والسياق
  بافتراضات معلنة، وMoE بمعاملات كلية للذاكرة ونشطة للسرعة.
- ``fit``: حكم تشغيل (مريح/ضيق/لا) ودرجات أبعاد أربعة
  وسبب عدم التوافق صريح لا صامت.
- ``recommend``: ترتيب لحالة استخدام، وJSON جاهز للوكيل.
- ``simulate``: ماذا لو تغيّر العتاد، بلا شراء ولا وعود.
- ``storage_plan``: مساحة الاحتفاظ بنماذج + خدش تنزيل +
  احتياطي نظام وهامش فراغ.
- ``bench_record``/``apply_measured``: قياس حقيقي محلي يحل
  محل التقدير ويُوسم «مقاس»، والمشاركة اختيار صريح فقط.
- ``info_card``: أساس التقدير وأمر تحقق، بلا تنزيل تلقائي.
- ``download_gate``: بوابة تنزيل نموذج (ترخيص/مساحة/موافقة
  حجم/بلا كوكيز).
- ``pack_nodes``: توزيع نماذج على عقد كاملة بلا تقسيم GPU.
- ``doctor``: تقرير كشف عتاد للتشخيص، بلا إرسال خارجي.
"""
from __future__ import annotations

import math

QUANTS = {"f16": 16, "q8": 8, "q6": 6, "q5": 5, "q4": 4,
          "q3": 3, "q2": 2}
BACKENDS = ("cpu", "cuda", "rocm", "metal", "oneapi")
USE_CASES = ("chat", "coding", "arabic", "embedding", "vision")
# كفاءة محافظة: التقدير سقف نظري، والفعلي أقل دائمًا.
_EFFICIENCY = 0.6
_OVERHEAD = 1.10  # أوزان + مخازن تشغيل تقريبية


def _num(value, name, *, positive=False):
    """رقم منتهٍ صالح؛ NaN/Inf/bool/سالب مرفوض صراحة.

    المقارنات مع NaN كلها False، فبلا هذا الفحص كانت بوابة
    التنزيل تُفتح بـfree=nan وسياق سالب يصغّر البصمة صامتًا.
    """
    if isinstance(value, bool) \
            or type(value) not in (int, float) \
            or not math.isfinite(value) \
            or value < 0 or (positive and value == 0):
        raise ValueError("%s must be a finite %s number: %r"
                         % (name, "positive" if positive
                            else "non-negative", value))
    return float(value)


def hardware_profile(ram_gb, cpu_cores=0, vram_gb=0.0,
                     backend="cpu", unified=False,
                     bandwidth_gb_s=0.0):
    """بطاقة عتاد؛ القيم الناقصة تُسمّى ولا تُخترع."""
    ram_gb = _num(ram_gb, "ram_gb", positive=True)
    cpu_cores = int(_num(cpu_cores, "cpu_cores"))
    vram_gb = _num(vram_gb, "vram_gb")
    bandwidth_gb_s = _num(bandwidth_gb_s, "bandwidth_gb_s")
    if backend not in BACKENDS:
        raise ValueError(f"unknown backend: {backend}")
    missing = []
    if not cpu_cores:
        missing.append("cpu_cores")
    if backend != "cpu" and not vram_gb and not unified:
        missing.append("vram_gb")
    if not bandwidth_gb_s:
        # تقدير محافظ معلن: CPU مكتبي/سحابي ~20، GPU أعلى بكثير
        # لكن بلا رقم مقاس نبقى عند حد CPU ولا ندّعي.
        bandwidth_gb_s = 20.0
        missing.append("bandwidth_gb_s(estimated=20)")
    usable = ram_gb if unified or backend == "cpu" else vram_gb
    return {"ram_gb": float(ram_gb), "cpu_cores": int(cpu_cores),
            "vram_gb": float(vram_gb), "backend": backend,
            "unified": bool(unified),
            "bandwidth_gb_s": float(bandwidth_gb_s),
            "usable_gb": float(usable), "missing": missing}


def model_entry(name, params_b, quant="q4", context_k=8,
                active_b=None, backends=("cpu",), use_cases=(),
                license_name="", quality=0.0):
    """بطاقة نموذج موحدة؛ MoE بمعاملات نشطة أقل من الكلية."""
    params_b = _num(params_b, "params_b", positive=True)
    context_k = int(_num(context_k, "context_k", positive=True))
    quality = _num(quality, "quality")
    if quality > 100:
        raise ValueError("quality must be within 0..100")
    if quant not in QUANTS:
        raise ValueError(f"unknown quant: {quant}")
    active = (_num(active_b, "active_b", positive=True)
              if active_b is not None else float(params_b))
    if active > params_b:
        raise ValueError("active_b cannot exceed params_b")
    bad = [b for b in backends if b not in BACKENDS]
    if bad:
        raise ValueError(f"unknown backends: {bad}")
    return {"name": str(name), "params_b": float(params_b),
            "active_b": active, "quant": quant,
            "context_k": int(context_k),
            "backends": list(backends),
            "use_cases": [u for u in use_cases if u in USE_CASES],
            "license": str(license_name),
            "quality": float(quality)}


def footprint_gb(model, context_k=None):
    """بصمة ذاكرة تقريبية بافتراضات معلنة في الناتج نفسه."""
    ctx = int(_num(context_k, "context_k", positive=True)) \
        if context_k is not None else model["context_k"]
    bits = QUANTS[model["quant"]]
    weights = model["params_b"] * bits / 8.0 * _OVERHEAD
    # KV cache تقريبي: يكبر مع السياق وحجم النموذج.
    kv = ctx * model["params_b"] * 0.004
    return {"weights_gb": round(weights, 2),
            "kv_gb": round(kv, 2),
            "total_gb": round(weights + kv, 2),
            "assumptions": f"{bits}-bit weights x{_OVERHEAD} "
                           f"overhead + KV at {ctx}k context"}


def speed_estimate(model, hardware):
    """tok/s من عرض النطاق: كل رمز يقرأ الأوزان النشطة مرة."""
    bits = QUANTS[model["quant"]]
    active_gb = model["active_b"] * bits / 8.0 * _OVERHEAD
    raw = hardware["bandwidth_gb_s"] / max(active_gb, 0.01)
    return {"tok_s": round(raw * _EFFICIENCY, 1),
            "basis": f"{hardware['bandwidth_gb_s']} GB/s / "
                     f"{round(active_gb, 2)} GB active x"
                     f"{_EFFICIENCY} efficiency",
            "measured": False}


def fit(model, hardware, reserve_gb=1.5):
    """حكم ملاءمة بأبعاد أربعة وسبب صريح عند الرفض."""
    reserve_gb = _num(reserve_gb, "reserve_gb")
    fp = footprint_gb(model)
    usable = hardware["usable_gb"] - reserve_gb
    reasons = []
    if hardware["backend"] not in model["backends"] \
            and "cpu" not in model["backends"]:
        reasons.append(
            f"backend {hardware['backend']} not supported")
    if fp["total_gb"] > usable:
        reasons.append(
            f"needs {fp['total_gb']} GB > usable "
            f"{round(usable, 2)} GB after reserve")
    ratio = fp["total_gb"] / max(usable, 0.01)
    verdict = "no" if reasons else (
        "tight" if ratio > 0.8 else "comfortable")
    speed = speed_estimate(model, hardware)
    scores = {
        "memory": max(0, round(100 - ratio * 60)),
        "speed": min(100, round(speed["tok_s"] * 4)),
        "quality": round(model["quality"]) if model["quality"]
        else min(100, round(model["active_b"] * 12)),
        "context": min(100, model["context_k"] * 2),
    }
    return {"name": model["name"], "verdict": verdict,
            "reasons": reasons, "footprint": fp,
            "speed": speed, "scores": scores,
            "overall": round(sum(scores.values()) / 4)}


def recommend(models, hardware, use_case=None, top=5,
              show_incompatible=False):
    """ترتيب نماذج قابلة للتشغيل؛ غير المتوافق مخفي افتراضيًا
    ويظهر موسومًا عند الطلب بدل حذفه صامتًا."""
    rows = []
    for model in models:
        if use_case and use_case not in model["use_cases"]:
            continue
        row = fit(model, hardware)
        if row["verdict"] == "no" and not show_incompatible:
            continue
        rows.append(row)
    rows.sort(key=lambda r: (r["verdict"] == "no",
                             -r["overall"]))
    top = int(_num(top, "top"))
    return {"hardware": hardware, "use_case": use_case,
            "models": rows[:top]}


def simulate(models, base_hardware, **changes):
    """ماذا لو: عتاد افتراضي جديد فوق الأساسي، بلا ادعاء شراء."""
    spec = {k: base_hardware[k] for k in
            ("ram_gb", "cpu_cores", "vram_gb", "backend",
             "unified", "bandwidth_gb_s")}
    spec.update(changes)
    return recommend(models, hardware_profile(**spec))


def storage_plan(models, keep=3, selection="largest",
                 free_gb=0.0, os_reserve_gb=10.0):
    """مساحة مكتبة نماذج: ملفات + خدش تنزيل + احتياطي + هامش."""
    if selection not in ("largest", "smallest"):
        raise ValueError("selection must be largest/smallest")
    keep = int(_num(keep, "keep"))
    free_gb = _num(free_gb, "free_gb")
    os_reserve_gb = _num(os_reserve_gb, "os_reserve_gb")
    sized = sorted(models,
                   key=lambda m: footprint_gb(m)["weights_gb"],
                   reverse=selection == "largest")[:keep]
    files = sum(footprint_gb(m)["weights_gb"] for m in sized)
    scratch = max((footprint_gb(m)["weights_gb"]
                   for m in sized), default=0.0)
    total = files + scratch + os_reserve_gb
    return {"keep": [m["name"] for m in sized],
            "files_gb": round(files, 2),
            "download_scratch_gb": round(scratch, 2),
            "os_reserve_gb": os_reserve_gb,
            "total_gb": round(total, 2),
            "fits_free": bool(free_gb) and total <= free_gb}


def bench_record(model_name, tok_s, hardware_label="",
                 prompt_eval_tok_s=0.0):
    """قياس حقيقي يُحفظ محليًا أولًا؛ المشاركة ليست افتراضية."""
    tok_s = _num(tok_s, "tok_s", positive=True)
    prompt_eval_tok_s = _num(prompt_eval_tok_s,
                             "prompt_eval_tok_s")
    return {"name": str(model_name), "tok_s": float(tok_s),
            "prompt_eval_tok_s": float(prompt_eval_tok_s),
            "hardware": str(hardware_label), "measured": True,
            "shared": False}


def apply_measured(fit_row, record):
    """القياس الحقيقي يحل محل التقدير ويُوسم صراحة."""
    if fit_row["name"] != record["name"]:
        raise ValueError("record is for a different model")
    row = dict(fit_row)
    row["speed"] = {"tok_s": record["tok_s"],
                    "basis": f"measured on {record['hardware']}"
                             if record["hardware"] else "measured",
                    "measured": True}
    row["scores"] = dict(fit_row["scores"])
    row["scores"]["speed"] = min(100, round(record["tok_s"] * 4))
    row["overall"] = round(sum(row["scores"].values()) / 4)
    return row


def share_plan(record, explicit_opt_in=False):
    """مشاركة قياس للمجتمع اختيار صريح فقط، بلا حساب خفي."""
    if not explicit_opt_in:
        return {"share": False,
                "reason": "local only until explicit opt-in"}
    return {"share": True, "record": record,
            "note": "review hardware label before sending; "
                    "no account cookies"}


def info_card(model, hardware):
    """بطاقة نموذج: أساس كل رقم وأمر تحقق بلا تنزيل تلقائي."""
    row = fit(model, hardware)
    return {"model": model, "fit": row,
            "verify": [f"ollama run {model['name']} "
                       f"# only after download gate passes",
                       "measure tok/s locally, then bench_record"],
            "note": "estimates ship their inputs; measured "
                    "numbers replace them"}


def download_gate(model, free_gb, approved_gb=0.0,
                  cookies=False):
    """بوابة تنزيل: ترخيص ومساحة وموافقة حجم وبلا كوكيز."""
    free_gb = _num(free_gb, "free_gb")
    approved_gb = _num(approved_gb, "approved_gb")
    size = footprint_gb(model)["weights_gb"]
    problems = []
    if not model["license"]:
        problems.append("license unclear")
    if size > free_gb:
        problems.append(f"needs {size} GB > free {free_gb} GB")
    if size > approved_gb:
        problems.append(f"size {size} GB not approved "
                        f"(approved {approved_gb} GB)")
    if cookies:
        problems.append("account cookies refused")
    return {"ok": not problems, "size_gb": size,
            "problems": problems}


def pack_nodes(models, nodes):
    """توزيع نماذج على عقد كاملة: نموذج لكل عقدة أو أكثر بلا
    تقسيم GPU ولا مشاركة عقدة بين نموذجين ثقيلين."""
    placed, unplaced = [], []
    free = [{"name": n["name"],
             "gb": _num(n["gb"], "node gb")} for n in nodes]
    for model in sorted(models, key=lambda m:
                        -footprint_gb(m)["total_gb"]):
        need = footprint_gb(model)["total_gb"]
        node = next((n for n in free if n["gb"] >= need), None)
        if node is None:
            unplaced.append(model["name"])
            continue
        node["gb"] = round(node["gb"] - need, 2)
        placed.append({"model": model["name"],
                       "node": node["name"], "need_gb": need})
    return {"placed": placed, "unplaced": unplaced,
            "nodes_left": free}


def doctor(hardware):
    """تقرير كشف عتاد للتشخيص؛ النقص ظاهر ولا يُرسل خارجيًا."""
    return {"hardware": hardware,
            "complete": not hardware["missing"],
            "missing": hardware["missing"],
            "note": "local report only; attach manually to a "
                    "bug report if you choose"}


import json as _json


def dispatch(args):
    hw = hardware_profile(args.ram, cpu_cores=args.cores,
                          vram_gb=args.vram, backend=args.backend)
    model = model_entry(args.model, args.params, quant=args.quant,
                        context_k=args.context,
                        license_name=args.license)
    if args.action == "fit":
        return fit(model, hw)
    if args.action == "info":
        return info_card(model, hw)
    if args.action == "doctor":
        return doctor(hw)
    if args.action == "download":
        return download_gate(model, args.free,
                             approved_gb=args.approved)
    raise ValueError("إجراء غير معروف: %s" % args.action)


def _human(result):
    if "verdict" in result:
        return ("ملاءمة %s: %s (يحتاج %sGB)%s"
                % (result.get("name", ""), result["verdict"],
                   result.get("footprint", {}).get("total_gb", "?"),
                   (" — " + "؛ ".join(result["reasons"]))
                   if result.get("reasons") else ""))
    return _json.dumps(result, ensure_ascii=False, allow_nan=False)


def register(subparsers):
    p = subparsers.add_parser(
        "llmfit-kit",
        help="عدّة ملاءمة النماذج المحلية للعتاد أصلية "
             "(أنماط llmfit من الصفر): fit حكم ملاءمة "
             "بأبعاد وسبب رفض، info بطاقة أساس الرقم، "
             "doctor تقرير عتاد محلي، download بوابة "
             "تنزيل بترخيص ومساحة وموافقة حجم")
    p.add_argument("action",
                   choices=["fit", "info", "doctor", "download"])
    p.add_argument("--ram", type=float, default=6.0,
                   help="ذاكرة الجهاز GB")
    p.add_argument("--cores", type=int, default=0)
    p.add_argument("--vram", type=float, default=0.0)
    p.add_argument("--backend", default="cpu")
    p.add_argument("--model", default="model")
    p.add_argument("--params", type=float, default=1.5,
                   help="معاملات النموذج بالمليار")
    p.add_argument("--quant", default="q4")
    p.add_argument("--context", type=int, default=8)
    p.add_argument("--license", default="")
    p.add_argument("--free", type=float, default=0.0,
                   help="مساحة حرة GB (download)")
    p.add_argument("--approved", type=float, default=0.0,
                   help="حجم موافق عليه GB (download)")
    return p
