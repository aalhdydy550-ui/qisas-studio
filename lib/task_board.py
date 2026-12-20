#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""لوحة مهام بالأدلة — جولة OpenWorker الثانية (2026-12-13).

أنماط مكيفة من الصفر من وصف لوحة فريق OpenWorker
(``docs/team-board-evidence.md`` عندهم): قراءات مضغوطة بمؤشرات
صريحة قابلة للإعادة، إيصالات تعديل صغيرة لا تعيد التاريخ،
تنسيق هادئ (التقدم لا يوقظ القائد؛ المراجعة/الحاجب/طلب الانتباه
يوقظ)، نشر أدلة معنونة بالمحتوى بإصدارات لا تُكتب فوقها،
وكلب حراسة للعمل الخامل غير المنتهي. لا كود منقول — الوصف
العلني فقط، والتنفيذ محلي بملف JSON واحد + مخزن blobs.

العقود:
- ``list_items`` صفوف مضغوطة، صفحة افتراضية 50 وأقصى 100،
  ومؤشر ``next_after_item`` صريح.
- ``get_item`` بلا تعليقات تاريخية؛ التعليقات تُقرأ صفحات
  بميزانية أحرف، والضخم يُعلَّم ولا يُقتطع صامتًا أبدًا.
- الانتقال إلى ``review``/``done`` يتطلب مراجع أدلة (refs)
  — التسليم إشارة مراجعة بأدلة منشورة أولًا.
- ``attach_file``: امتدادات آمنة فقط، ≤10MB، ملف عادي داخل
  جذر مسموح، نسخ إلى مخزن معنون بالمحتوى، إصدارات ملحقة
  لا تُستبدل، وتكرار البايتات يدمج التخزين لا الإصدارات.
- محتوى الأدلة والتعليقات دليل غير موثوق، لا تعليمة ولا منح.
"""
import hashlib
import json
import os
import time

STATES = ("todo", "doing", "review", "done", "blocked", "cancelled")
EVIDENCE_STATES = ("review", "done")
ALLOWED_EXTS = {".txt", ".md", ".log", ".csv", ".json",
                ".pdf", ".png", ".jpg", ".jpeg", ".gif", ".webp"}
MAX_ATTACH_BYTES = 10 * 1024 * 1024
PAGE_BUDGET_CHARS = 24000


class BoardError(ValueError):
    pass


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class TaskBoard:
    def __init__(self, path):
        self.path = path
        self.blob_dir = os.path.join(
            os.path.dirname(os.path.abspath(path)), "board-blobs")
        self.data = {"next_id": 1, "items": [], "artifacts": []}
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as fh:
                loaded = json.load(fh)
            if isinstance(loaded, dict) and "items" in loaded:
                self.data = loaded

    def save(self):
        os.makedirs(os.path.dirname(os.path.abspath(self.path)),
                    exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, ensure_ascii=False, indent=1, allow_nan=False)
        os.replace(tmp, self.path)

    def _item(self, item_id):
        for it in self.data["items"]:
            if it["id"] == int(item_id):
                return it
        raise BoardError("مهمة غير موجودة: %s" % item_id)

    # --- إنشاء وقراءة مضغوطة ---
    def add(self, title, assignee="", acceptance="", deps=(),
            description=""):
        if not str(title).strip():
            raise BoardError("العنوان فارغ")
        item = {"id": self.data["next_id"], "title": str(title),
                "state": "todo", "assignee": assignee or "",
                "acceptance": acceptance or "",
                "description": description or "",
                "deps": [int(d) for d in deps],
                "evidence_refs": [], "comments": [],
                "status_line": "", "created_at": _now(),
                "updated_at": _now()}
        self.data["next_id"] += 1
        self.data["items"].append(item)
        self.save()
        return {"id": item["id"], "state": "todo"}

    def list_items(self, state=None, assignee=None, after_item=0,
                   limit=50):
        limit = max(1, min(int(limit), 100))
        rows = []
        for it in self.data["items"]:
            if it["id"] <= int(after_item):
                continue
            if state and it["state"] != state:
                continue
            if assignee and it["assignee"] != assignee:
                continue
            rows.append(it)
        page = rows[:limit]
        return {
            "items": [{"id": it["id"], "title": it["title"],
                       "state": it["state"],
                       "assignee": it["assignee"],
                       "deps": it["deps"],
                       "comments": len(it["comments"]),
                       "evidence": len(it["evidence_refs"])}
                      for it in page],
            "has_more": len(rows) > limit,
            "next_after_item": page[-1]["id"] if page else None}

    def get_item(self, item_id):
        it = self._item(item_id)
        return {"id": it["id"], "title": it["title"],
                "description": it["description"],
                "acceptance": it["acceptance"],
                "assignee": it["assignee"], "state": it["state"],
                "deps": it["deps"],
                "evidence_refs": list(it["evidence_refs"]),
                "comment_count": len(it["comments"]),
                "latest_comment_seq":
                    it["comments"][-1]["seq"] if it["comments"] else 0,
                "status_line": it["status_line"]}

    def get_comments(self, item_id, after_seq=0, limit=20,
                     budget=PAGE_BUDGET_CHARS):
        it = self._item(item_id)
        limit = max(1, min(int(limit), 50))
        out, used = [], 0
        rest = [c for c in it["comments"] if c["seq"] > int(after_seq)]
        for c in rest[:limit]:
            size = len(json.dumps(c, ensure_ascii=False, allow_nan=False))
            if used + size > budget and out:
                break
            if size > budget:
                out.append({"seq": c["seq"], "oversized": True,
                            "read_exact_seq": c["seq"],
                            "author": c["author"]})
                used = budget
                break
            out.append(dict(c))
            used += size
        last = out[-1]["seq"] if out else int(after_seq)
        return {"comments": out,
                "has_more": any(c["seq"] > last for c in rest),
                "next_after_seq": last}

    def get_comment_text(self, item_id, seq, offset=0, max_chars=12000):
        it = self._item(item_id)
        max_chars = max(1, min(int(max_chars), 16000))
        for c in it["comments"]:
            if c["seq"] == int(seq):
                body = c["body"]
                chunk = body[int(offset):int(offset) + max_chars]
                nxt = int(offset) + len(chunk)
                return {"seq": c["seq"], "author": c["author"],
                        "text": chunk, "has_more": nxt < len(body),
                        "next_offset": nxt if nxt < len(body) else None,
                        "evidence_refs": c.get("refs", [])}
        raise BoardError("تعليق غير موجود: %s" % seq)

    # --- تعديلات بإيصالات صغيرة وتنسيق هادئ ---
    @staticmethod
    def wake_decision(event):
        """هل يوقظ الحدث القائد؟ التقدم هادئ، والحاجب يوقظ."""
        kind = event.get("kind", "")
        if kind in ("blocker", "approval_pending", "question",
                    "review_handoff", "changes_requested",
                    "prereq_completed_with_dependent"):
            return {"wake": True, "reason": kind}
        if kind == "comment" and event.get("needs_attention"):
            return {"wake": True, "reason": "needs_attention"}
        if kind in ("human_note", "lead_instruction"):
            return {"wake": True, "reason": kind}
        return {"wake": False, "reason": "quiet:" + (kind or "?")}

    def comment(self, item_id, author, body, refs=(),
                needs_attention=False):
        it = self._item(item_id)
        seq = (it["comments"][-1]["seq"] + 1) if it["comments"] else 1
        it["comments"].append(
            {"seq": seq, "author": author, "body": str(body),
             "refs": list(refs), "needs_attention": bool(needs_attention),
             "at": _now()})
        it["updated_at"] = _now()
        self.save()
        wake = self.wake_decision(
            {"kind": "comment", "needs_attention": needs_attention})
        return {"item": it["id"], "seq": seq, "wake_lead": wake["wake"]}

    def transition(self, item_id, to, refs=(), comment="",
                   author=""):
        if to not in STATES:
            raise BoardError("حالة غير معروفة: %s" % to)
        it = self._item(item_id)
        refs = list(refs)
        if to in EVIDENCE_STATES and not (refs or it["evidence_refs"]):
            raise BoardError(
                "الانتقال إلى %s يتطلب مراجع أدلة منشورة أولًا" % to)
        for dep in it["deps"]:
            if to in ("doing", "review", "done") and \
                    self._item(dep)["state"] != "done":
                raise BoardError("تبعية غير منتهية: %s" % dep)
        it["state"] = to
        it["evidence_refs"].extend(r for r in refs
                                    if r not in it["evidence_refs"])
        it["updated_at"] = _now()
        receipt = {"item": it["id"], "state": to}
        if comment:
            receipt.update(self.comment(item_id, author, comment,
                                        refs=refs))
            it = self._item(item_id)
        self.save()
        kind = {"review": "review_handoff", "blocked": "blocker"}.get(
            to, "progress")
        receipt["wake_lead"] = self.wake_decision({"kind": kind})["wake"]
        if to == "done":
            receipt["dependents_ready"] = [
                x["id"] for x in self.data["items"]
                if it["id"] in x["deps"] and x["state"] == "todo"
                and all(self._item(d)["state"] == "done"
                        for d in x["deps"])]
        return receipt

    def claim(self, item_id, assignee):
        it = self._item(item_id)
        it["assignee"] = assignee
        it["updated_at"] = _now()
        self.save()
        return {"item": it["id"], "assignee": assignee}

    def set_status(self, item_id, line):
        it = self._item(item_id)
        it["status_line"] = str(line)[:200]
        it["updated_at"] = _now()
        self.save()
        return {"item": it["id"], "wake_lead": False}

    def watchdog(self, idle_seconds=600, now=None,
                 pending_human_decision=False):
        """عمل خامل غير منتهٍ؛ يُكتم عند قرار بشري معلّق."""
        if pending_human_decision:
            return {"stalled": [], "suppressed": "pending_human"}
        now = now or time.time()
        stalled = []
        for it in self.data["items"]:
            if it["state"] in ("done", "cancelled", "review"):
                continue
            updated = time.mktime(time.strptime(
                it["updated_at"], "%Y-%m-%dT%H:%M:%SZ")) \
                - time.timezone
            if now - updated >= idle_seconds:
                stalled.append(it["id"])
        return {"stalled": stalled, "suppressed": None}

    # --- أدلة منشورة معنونة بالمحتوى ---
    def attach_file(self, item_id, path, caption="", author="",
                    allowed_roots=(), artifact_id=None):
        it = self._item(item_id)
        ext = os.path.splitext(path)[1].lower()
        if ext not in ALLOWED_EXTS:
            raise BoardError("امتداد مرفوض للنشر: %s" % (ext or "?"))
        real = os.path.realpath(path)
        if allowed_roots and not any(
                real.startswith(os.path.realpath(r) + os.sep)
                for r in allowed_roots):
            raise BoardError("الملف خارج الجذور الممنوحة")
        if not os.path.isfile(real) or os.path.islink(path):
            raise BoardError("ليس ملفًا عاديًا: %s" % path)
        size = os.path.getsize(real)
        if size > MAX_ATTACH_BYTES:
            raise BoardError("أكبر من حد 10MB")
        with open(real, "rb") as fh:
            blob = fh.read()
        if ext in (".txt", ".md", ".log", ".csv", ".json"):
            try:
                blob.decode("utf-8")
            except UnicodeDecodeError:
                raise BoardError("ملف نصي ثنائي مرفوض")
        digest = hashlib.sha256(blob).hexdigest()
        os.makedirs(self.blob_dir, exist_ok=True)
        blob_path = os.path.join(self.blob_dir, digest)
        if not os.path.exists(blob_path):
            with open(blob_path, "wb") as fh:
                fh.write(blob)
        if artifact_id:
            prior = [a for a in self.data["artifacts"]
                     if a["artifact_id"] == artifact_id]
            if not prior:
                raise BoardError("artifact غير موجود: %s" % artifact_id)
            version = max(a["version"] for a in prior) + 1
        else:
            artifact_id = "art-" + digest[:12]
            version = 1 + sum(1 for a in self.data["artifacts"]
                              if a["artifact_id"] == artifact_id)
        rec = {"artifact_id": artifact_id, "version": version,
               "item": it["id"], "caption": caption, "author": author,
               "sha256": digest, "size": size, "ext": ext,
               "at": _now(),
               "ref": "%s@v%d" % (artifact_id, version)}
        self.data["artifacts"].append(rec)
        if rec["ref"] not in it["evidence_refs"]:
            it["evidence_refs"].append(rec["ref"])
        self.save()
        return dict(rec)

    def list_artifacts(self, after_seq=0, limit=20):
        arts = self.data["artifacts"][int(after_seq):]
        page = arts[:max(1, min(int(limit), 50))]
        return {"artifacts": page,
                "next_after_seq": int(after_seq) + len(page),
                "has_more": len(arts) > len(page)}

    def read_artifact(self, artifact_id, version=0, offset=0,
                      max_chars=12000):
        cands = [a for a in self.data["artifacts"]
                 if a["artifact_id"] == artifact_id]
        if not cands:
            raise BoardError("artifact غير موجود: %s" % artifact_id)
        rec = max(cands, key=lambda a: a["version"]) \
            if not version else next(
                (a for a in cands if a["version"] == int(version)), None)
        if rec is None:
            raise BoardError("إصدار غير موجود: %s" % version)
        with open(os.path.join(self.blob_dir, rec["sha256"]),
                  "rb") as fh:
            blob = fh.read()
        if rec["ext"] in (".txt", ".md", ".log", ".csv", ".json"):
            text = blob.decode("utf-8", "replace")
            chunk = text[int(offset):int(offset) + int(max_chars)]
            nxt = int(offset) + len(chunk)
            return {"ref": rec["ref"], "text": chunk,
                    "has_more": nxt < len(text),
                    "next_offset": nxt if nxt < len(text) else None,
                    "untrusted_evidence": True}
        return {"ref": rec["ref"], "binary": True, "size": rec["size"],
                "ext": rec["ext"], "untrusted_evidence": True}
