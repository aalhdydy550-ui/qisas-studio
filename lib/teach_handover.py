# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تعليم إجراء وتسليم تحكم (مسح CopilotKit/OpenBot) — من الصفر.

نمطان:
1. «علّم البوت»: خطوات يمليها الإنسان تُحفظ مسودة، ولا تصبح
   إجراءً معتمدًا إلا باعتماد صريح منه (بطاقة اعتماد) — التعليمات
   ليست قدرات، والحفظ قبل الاعتماد لا يمنح شيئًا. كل تعديل
   إصدار جديد ملحق، لا استبدال صامت.
2. «خذ المقود»: عند جدار دخول أو تحقق ثنائي يطلب البوت مساعدة،
   ويُسلَّم التحكم للإنسان في اللوحة نفسها ويُسجَّل الطلب والأخذ
   والإطلاق. أثناء قيادة الإنسان تُرفض أفعال البوت ولا تُركن في
   طابور — ما رُكن قد ينفَّذ بعد تغيّر السياق.
الحالة ملف JSON محلي واحد.
"""
import json
import os
import time

MAX_STEPS = 50
MAX_STEP_CHARS = 500


class TeachError(ValueError):
    pass


class TeachStore:
    def __init__(self, path):
        self.path = os.path.expanduser(path)
        self.data = {"procedures": {}, "handover": None,
                     "handover_log": []}
        if os.path.isfile(self.path):
            with open(self.path, encoding="utf-8") as fh:
                loaded = json.load(fh)
            if isinstance(loaded, dict):
                for key in self.data:
                    if key in loaded:
                        self.data[key] = loaded[key]

    def _save(self):
        parent = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(parent, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, ensure_ascii=False, indent=1, allow_nan=False)
        os.replace(tmp, self.path)

    # --- تعليم إجراء -------------------------------------------------
    def record(self, name, steps, author=""):
        name = str(name or "").strip()
        if not name:
            raise TeachError("اسم الإجراء فارغ")
        clean = [str(s).strip() for s in (steps or []) if str(s).strip()]
        if not clean:
            raise TeachError("إجراء بلا خطوات لا يُعلَّم")
        if len(clean) > MAX_STEPS:
            raise TeachError("الخطوات فوق السقف %d" % MAX_STEPS)
        for step in clean:
            if len(step) > MAX_STEP_CHARS:
                raise TeachError(
                    "خطوة فوق %d حرفًا — قسّمها" % MAX_STEP_CHARS)
        proc = self.data["procedures"].setdefault(
            name, {"name": name, "versions": [], "approved": None})
        version = {"version": len(proc["versions"]) + 1,
                   "steps": clean, "author": str(author or ""),
                   "recorded_at": int(time.time()),
                   "status": "draft"}
        proc["versions"].append(version)
        self._save()
        return {"name": name, "version": version["version"],
                "status": "draft",
                "note": "مسودة — لا تُعتمد إلا باعتماد بشري صريح"}

    def approve(self, name, version=None, approved_by=""):
        proc = self.data["procedures"].get(name)
        if proc is None or not proc["versions"]:
            raise TeachError("إجراء مجهول: %s" % name)
        if not str(approved_by or "").strip():
            raise TeachError("الاعتماد يحتاج اسم المعتمِد البشري")
        target = version or proc["versions"][-1]["version"]
        for row in proc["versions"]:
            if row["version"] == target:
                row["status"] = "approved"
                row["approved_by"] = str(approved_by)
                row["approved_at"] = int(time.time())
                proc["approved"] = target
                self._save()
                return {"name": name, "approved": target,
                        "approved_by": str(approved_by)}
        raise TeachError("إصدار مجهول %r للإجراء %s" % (target, name))

    def show(self, name):
        proc = self.data["procedures"].get(name)
        if proc is None:
            raise TeachError("إجراء مجهول: %s" % name)
        approved = proc.get("approved")
        steps = []
        if approved:
            for row in proc["versions"]:
                if row["version"] == approved:
                    steps = row["steps"]
        return {"name": name, "approved": approved,
                "versions": len(proc["versions"]),
                "steps": steps,
                "usable": approved is not None}

    def list_procedures(self):
        return {"procedures": [
            {"name": p["name"], "approved": p.get("approved"),
             "versions": len(p["versions"])}
            for p in self.data["procedures"].values()]}

    # --- تسليم التحكم ------------------------------------------------
    def _log(self, event, who, reason=""):
        self.data["handover_log"].append(
            {"event": event, "who": str(who or ""),
             "reason": str(reason or ""), "at": int(time.time())})

    def handover(self, action, who="", reason=""):
        state = self.data.get("handover")
        if action == "request":
            if state:
                raise TeachError("تسليم تحكم قائم أصلًا: %s"
                                 % state.get("state"))
            self.data["handover"] = {
                "state": "help_requested", "requested_by": str(who),
                "reason": str(reason or ""), "at": int(time.time())}
            self._log("computer.help_requested", who, reason)
        elif action == "take":
            if not state or state.get("state") != "help_requested":
                raise TeachError("لا طلب مساعدة قائمًا لأخذ التحكم")
            state["state"] = "human_driving"
            state["driver"] = str(who)
            self._log("computer.control_taken", who, reason)
        elif action == "release":
            if not state or state.get("state") != "human_driving":
                raise TeachError("لا قيادة بشرية قائمة لإطلاقها")
            self._log("computer.control_released", who, reason)
            self.data["handover"] = None
        elif action == "status":
            pass
        else:
            raise TeachError("فعل تسليم مجهول: %s" % action)
        self._save()
        return {"handover": self.data.get("handover"),
                "log_tail": self.data["handover_log"][-3:]}

    def guard_action(self, action_name):
        """أثناء قيادة الإنسان تُرفض أفعال البوت ولا تُركن."""
        state = self.data.get("handover")
        if state and state.get("state") == "human_driving":
            return {"allowed": False, "action": action_name,
                    "reason": "الإنسان يقود الآن (%s) — الفعل مرفوض "
                              "لا مركون" % state.get("driver", "")}
        return {"allowed": True, "action": action_name,
                "reason": "لا قيادة بشرية قائمة"}
