#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مخزن سياق محلي بمؤشر نصي كامل (مسح context-mode) — من الصفر.

الفكرة المأخوذة نمطًا لا كودًا: مخرجات الأدوات الطويلة والملفات
الكبيرة لا تدخل سياق الوكيل كاملة؛ تُفهرس محليًا في SQLite
بمؤشر FTS5، ويرجع للوكيل مقتطفات مطابقة محدودة فقط، مع بقاء
الأصل قابلًا للاسترجاع والبحث لاحقًا. وحدود صريحة تختلف عن
الأصل عمدًا:

- بلا تنفيذ كود أو أوامر (لا ctx_execute): التنفيذ يبقى بيد
  الوكيل وصلاحياته المعتادة، والمخزن للفهرسة والبحث فقط.
- بلا جلب روابط وبلا شبكة: الفهرسة من ملف محلي أو نص ممرَّر.
- بلا خدمة مستضافة: القاعدة ملف محلي واحد، افتراضيًا خارج
  المستودع في ``~/.config/qisas-studio/context-store.db``،
  وحذفها بـ``purge`` على مستوى مصدر أو جلسة أو الكل.
- «Sandbox» هنا ليست عزل تنفيذ — لا تنفيذ أصلًا؛ هي فقط إبقاء
  البيانات خارج السياق حتى تُطلب.

العمليات: ``index_text``/``index_file`` (تقطيع أسطرًا بمجموعات
حتى ~2000 حرف مع رقم أول سطر)، ``search`` (مقتطفات FTS5
مرتبة بالصلة، سقف نتائج وحروف)، ``batch_index`` (عدة ملفات
ثم بحث واحد)، ``snapshot``/``resume`` (حالة جلسة JSON لاسترجاعها
بعد اختصار المحادثة)، ``stats`` (أحجام ونسبة ما يرجع للسياق
مقابل الخام)، ``doctor`` (فحص FTS5 وسلامة القاعدة)، ``purge``.

إعادة فهرسة نفس (المصدر، الجلسة) تستبدل قطعها القديمة بدل
تكديس نسخ. البحث يستخدم عبارات FTS5 آمنة: كل كلمة تُقتبس
حرفيًا فلا تُفسَّر عوامل بحث من مدخل المستخدم.
"""
import hashlib
import json
import os
import sqlite3
import zlib
from datetime import datetime
from zoneinfo import ZoneInfo

CAIRO = ZoneInfo("Africa/Cairo")

DEFAULT_DB = os.path.join(
    os.path.expanduser("~"), ".config", "qisas-studio",
    "context-store.db")
CHUNK_CHARS = 2000
MAX_RESULTS = 20
MAX_SNIPPET_CHARS = 600
MAX_FILE_BYTES = 20 * 1024 * 1024
# سياق ساخن صغير كامل وبارد مضغوط: حدود مقاسة صريحة لجلسات
# الكتابة الطويلة — الساخن حرفيًا والبارد ملخص مضغوط فقط.
HOT_CONTEXT_MAX_CHARS = 4000
COLD_CONTEXT_MAX_CHARS = 2000

__all__ = [
    "DEFAULT_DB", "ContextStoreError", "index_text", "index_file",
    "batch_index", "search", "snapshot", "resume", "stats",
    "doctor", "purge", "hot_cold_context",
]


class ContextStoreError(ValueError):
    """خطأ مخزن السياق — رسالته عربية دائمًا."""


def _now():
    return datetime.now(tz=CAIRO).isoformat(timespec="seconds")


def _connect(db_path=None):
    path = os.path.expanduser(db_path or DEFAULT_DB)
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    try:
        conn = sqlite3.connect(path)
    except sqlite3.Error as exc:
        raise ContextStoreError(
            "تعذّر فتح قاعدة مخزن السياق %s: %s" % (path, exc))
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS chunks (
                id INTEGER PRIMARY KEY,
                source TEXT NOT NULL,
                session TEXT NOT NULL DEFAULT '',
                start_line INTEGER NOT NULL,
                body TEXT NOT NULL,
                raw_bytes INTEGER NOT NULL,
                indexed_at TEXT NOT NULL
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts
                USING fts5(body, content='chunks',
                           content_rowid='id',
                           tokenize='unicode61');
            CREATE TRIGGER IF NOT EXISTS chunks_ai
                AFTER INSERT ON chunks BEGIN
                INSERT INTO chunks_fts(rowid, body)
                VALUES (new.id, new.body);
            END;
            CREATE TRIGGER IF NOT EXISTS chunks_ad
                AFTER DELETE ON chunks BEGIN
                INSERT INTO chunks_fts(chunks_fts, rowid, body)
                VALUES ('delete', old.id, old.body);
            END;
            CREATE TABLE IF NOT EXISTS snapshots (
                session TEXT PRIMARY KEY,
                state TEXT NOT NULL,
                saved_at TEXT NOT NULL
            );
            """)
        conn.commit()
    except sqlite3.Error as exc:
        conn.close()
        raise ContextStoreError(
            "تهيئة مخزن السياق فشلت (FTS5 غير متاح؟): %s" % exc)
    return conn, path


def _chunks(text):
    """قطّع النص مجموعات أسطر حتى CHUNK_CHARS، مع أول سطر."""
    out = []
    buf = []
    size = 0
    start = 1
    for lineno, line in enumerate(text.splitlines(), start=1):
        if buf and size + len(line) + 1 > CHUNK_CHARS:
            out.append((start, "\n".join(buf)))
            buf, size, start = [], 0, lineno
        if not buf:
            start = lineno
        buf.append(line)
        size += len(line) + 1
    if buf:
        out.append((start, "\n".join(buf)))
    return [(s, b) for s, b in out if b.strip()]


def index_text(text, source, session="", db_path=None):
    """افهرس نصًا تحت مصدر/جلسة؛ إعادة الفهرسة تستبدل القديم."""
    if not isinstance(text, str) or not text.strip():
        raise ContextStoreError("لا نص للفهرسة — النص فارغ")
    if not str(source or "").strip():
        raise ContextStoreError("يلزم اسم مصدر للفهرسة")
    source = str(source).strip()
    session = str(session or "").strip()
    pieces = _chunks(text)
    conn, path = _connect(db_path)
    try:
        with conn:
            conn.execute(
                "DELETE FROM chunks WHERE source=? AND session=?",
                (source, session))
            conn.executemany(
                "INSERT INTO chunks(source, session, start_line,"
                " body, raw_bytes, indexed_at)"
                " VALUES (?,?,?,?,?,?)",
                [(source, session, start, body,
                  len(body.encode("utf-8")), _now())
                 for start, body in pieces])
    finally:
        conn.close()
    raw = len(text.encode("utf-8"))
    return {
        "source": source, "session": session,
        "chunks": len(pieces), "raw_bytes": raw,
        "fingerprint": hashlib.sha256(
            text.encode("utf-8")).hexdigest()[:16],
        "db": path,
        "note_ar": "فُهرس محليًا؛ يرجع للسياق مقتطفات البحث "
                   "فقط لا النص كاملًا",
    }


def index_file(file_path, source=None, session="", db_path=None):
    """افهرس ملفًا محليًا نصيًا (سقف 20MB، بلا شبكة)."""
    path = os.path.expanduser(str(file_path))
    if not os.path.isfile(path):
        raise ContextStoreError("الملف غير موجود: %s" % path)
    size = os.path.getsize(path)
    if size > MAX_FILE_BYTES:
        raise ContextStoreError(
            "الملف أكبر من سقف الفهرسة (%dMB): %s"
            % (MAX_FILE_BYTES // 1048576, path))
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:
        raise ContextStoreError(
            "تعذّرت قراءة الملف %s: %s" % (path, exc))
    return index_text(text, source or path, session=session,
                      db_path=db_path)


def _fts_query(query):
    words = [w for w in str(query or "").split() if w.strip()]
    if not words:
        raise ContextStoreError("استعلام البحث فارغ")
    return " ".join('"%s"' % w.replace('"', '""') for w in words)


def search(query, limit=5, session=None, db_path=None):
    """ابحث؛ ارجع مقتطفات محدودة مرتبة بالصلة لا النص كاملًا."""
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise ContextStoreError("حد النتائج يجب عددًا صحيحًا")
    limit = max(1, min(limit, MAX_RESULTS))
    match = _fts_query(query)
    conn, _path = _connect(db_path)
    try:
        sql = (
            "SELECT c.source, c.session, c.start_line,"
            " snippet(chunks_fts, 0, '«', '»', '…', 24) AS snip,"
            " bm25(chunks_fts) AS rank"
            " FROM chunks_fts JOIN chunks c"
            " ON c.id = chunks_fts.rowid"
            " WHERE chunks_fts MATCH ?")
        params = [match]
        if session is not None:
            sql += " AND c.session = ?"
            params.append(str(session))
        sql += " ORDER BY rank LIMIT ?"
        params.append(limit)
        try:
            rows = conn.execute(sql, params).fetchall()
        except sqlite3.Error as exc:
            raise ContextStoreError("البحث فشل: %s" % exc)
        total_raw = conn.execute(
            "SELECT COALESCE(SUM(raw_bytes),0) FROM chunks"
        ).fetchone()[0]
    finally:
        conn.close()
    results = []
    returned = 0
    for row in rows:
        snip = (row["snip"] or "")[:MAX_SNIPPET_CHARS]
        returned += len(snip.encode("utf-8"))
        results.append({
            "source": row["source"], "session": row["session"],
            "start_line": row["start_line"], "snippet": snip,
        })
    return {
        "query": str(query), "results": results,
        "count": len(results),
        "returned_bytes": returned,
        "indexed_raw_bytes": int(total_raw),
        "reduction_pct": (round(
            100.0 * (1 - returned / total_raw), 1)
            if total_raw else 0.0),
    }


def batch_index(files, query=None, session="", db_path=None):
    """افهرس عدة ملفات دفعة واحدة ثم ابحث فيها إن طُلب."""
    if not files:
        raise ContextStoreError("لا ملفات للفهرسة الجماعية")
    indexed = [index_file(f, session=session, db_path=db_path)
               for f in files]
    out = {"indexed": indexed,
           "total_chunks": sum(i["chunks"] for i in indexed),
           "total_raw_bytes": sum(i["raw_bytes"] for i in indexed)}
    if query:
        out["search"] = search(query, session=session or None,
                               db_path=db_path)
    return out


def snapshot(session, state, db_path=None):
    """احفظ حالة جلسة (JSON) لاسترجاعها بعد اختصار المحادثة."""
    if not str(session or "").strip():
        raise ContextStoreError("يلزم اسم جلسة للحفظ")
    try:
        payload = json.dumps(state, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ContextStoreError(
            "حالة الجلسة ليست JSON صالحًا: %s" % exc)
    conn, _path = _connect(db_path)
    try:
        with conn:
            conn.execute(
                "INSERT INTO snapshots(session, state, saved_at)"
                " VALUES (?,?,?) ON CONFLICT(session) DO UPDATE"
                " SET state=excluded.state,"
                " saved_at=excluded.saved_at",
                (str(session).strip(), payload, _now()))
    finally:
        conn.close()
    return {"session": str(session).strip(), "saved": True,
            "bytes": len(payload.encode("utf-8"))}


def resume(session, db_path=None):
    """استرجع حالة جلسة محفوظة؛ غيابها خطأ صريح لا تخمين."""
    conn, _path = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT state, saved_at FROM snapshots"
            " WHERE session=?", (str(session or "").strip(),)
        ).fetchone()
    finally:
        conn.close()
    if row is None:
        raise ContextStoreError(
            "لا حالة محفوظة للجلسة: %s" % session)
    return {"session": str(session).strip(),
            "state": json.loads(row["state"]),
            "saved_at": row["saved_at"]}


def stats(db_path=None):
    """أحجام المخزن: مصادر/قطع/بايتات خام وحجم القاعدة."""
    conn, path = _connect(db_path)
    try:
        row = conn.execute(
            "SELECT COUNT(*), COUNT(DISTINCT source),"
            " COUNT(DISTINCT session),"
            " COALESCE(SUM(raw_bytes),0) FROM chunks").fetchone()
        snaps = conn.execute(
            "SELECT COUNT(*) FROM snapshots").fetchone()[0]
    finally:
        conn.close()
    return {
        "chunks": row[0], "sources": row[1], "sessions": row[2],
        "raw_bytes": int(row[3]), "snapshots": snaps,
        "db": path,
        "db_bytes": (os.path.getsize(path)
                     if os.path.isfile(path) else 0),
    }


def doctor(db_path=None):
    """فحص سلامة: FTS5 يعمل والقاعدة سليمة والمسار محلي."""
    conn, path = _connect(db_path)
    try:
        integrity = conn.execute(
            "PRAGMA integrity_check").fetchone()[0]
        fts_ok = True
        try:
            conn.execute(
                "SELECT COUNT(*) FROM chunks_fts").fetchone()
        except sqlite3.Error:
            fts_ok = False
    finally:
        conn.close()
    return {
        "ok": integrity == "ok" and fts_ok,
        "integrity": integrity, "fts5": fts_ok, "db": path,
        "note_ar": "محلي بالكامل: لا شبكة، لا تنفيذ كود، "
                   "لا خدمة مستضافة",
    }


def purge(source=None, session=None, all_=False, db_path=None):
    """احذف مفهرسًا بمصدر أو جلسة أو الكل — تحديد صريح لازم."""
    if not all_ and source is None and session is None:
        raise ContextStoreError(
            "الحذف يحتاج --source أو --session أو --all صراحة")
    conn, _path = _connect(db_path)
    try:
        with conn:
            if all_:
                cur = conn.execute("DELETE FROM chunks")
                snaps = conn.execute(
                    "DELETE FROM snapshots").rowcount
            elif source is not None:
                cur = conn.execute(
                    "DELETE FROM chunks WHERE source=?",
                    (str(source),))
                snaps = 0
            else:
                cur = conn.execute(
                    "DELETE FROM chunks WHERE session=?",
                    (str(session),))
                snaps = conn.execute(
                    "DELETE FROM snapshots WHERE session=?",
                    (str(session),)).rowcount
    finally:
        conn.close()
    return {"deleted_chunks": cur.rowcount,
            "deleted_snapshots": snaps}


def hot_cold_context(items, hot_chars=HOT_CONTEXT_MAX_CHARS,
                     cold_chars=COLD_CONTEXT_MAX_CHARS):
    """سياق ساخن صغير كامل وبارد مضغوط بحدود مقاسة.

    items زمنيًا من الأقدم للأحدث (نصوص أو قواميس فيها
    text): الأحدث يدخل الساخن حرفيًا حتى حدّه، والأقدم
    يُضغط استخراجيًا حتميًا (أول سطر من كل بند) حتى حدّ
    البارد، مع قياس فعلي للحروف والبايتات قبل/بعد الضغط.
    حدود فوق السقوف المعلنة تُرفض — لا سياق بلا حد.
    """
    for name, value, cap in (
            ("hot_chars", hot_chars, HOT_CONTEXT_MAX_CHARS),
            ("cold_chars", cold_chars, COLD_CONTEXT_MAX_CHARS)):
        if type(value) is not int or not 1 <= value <= cap:
            raise ContextStoreError(
                "%s: حد صحيح بين 1 و%d" % (name, cap))
    texts = []
    for item in items or []:
        text = item.get("text") if isinstance(item, dict) else item
        if isinstance(text, str) and text.strip():
            texts.append(text.strip())
    hot_parts = []
    hot_used = 0
    split = len(texts)
    for index in range(len(texts) - 1, -1, -1):
        text = texts[index]
        extra = len(text) + (1 if hot_parts else 0)
        if hot_used + extra <= hot_chars:
            hot_parts.append(text)
            hot_used += extra
            split = index
        else:
            break
    hot_parts.reverse()
    hot_truncated = False
    if not hot_parts and texts:
        # أحدث بند وحده فوق الحد: يُقتطع صراحة لا يُبتلع كاملًا.
        hot_parts = [texts[-1][-hot_chars:]]
        hot_used = len(hot_parts[0])
        split = len(texts) - 1
        hot_truncated = True
    cold_items = texts[:split]
    cold_lines = []
    for text in cold_items:
        first = " ".join(text.splitlines()[0].split())
        if first:
            cold_lines.append(first)
    cold = "\n".join(cold_lines)
    cold_raw_bytes = len(cold.encode("utf-8"))
    if len(cold) > cold_chars:
        cold = cold[:cold_chars].rstrip()
    cold_bytes = cold.encode("utf-8")
    return {
        "hot": "\n".join(hot_parts),
        "cold_summary": cold,
        "hot_items": len(hot_parts),
        "cold_items": len(cold_items),
        "hot_truncated": hot_truncated,
        "limits": {"hot_chars": hot_chars,
                   "cold_chars": cold_chars},
        "measured": {
            "hot_chars_used": len("\n".join(hot_parts)),
            "cold_chars_used": len(cold),
            "cold_raw_bytes": cold_raw_bytes,
            "cold_summary_bytes": len(cold_bytes),
            "cold_compressed_bytes": len(zlib.compress(
                cold_bytes)),
            "total_returned_chars":
                len("\n".join(hot_parts)) + len(cold),
        },
        "note_ar": "الساخن حرفيًا حتى حدّه والبارد ملخص "
                   "مضغوط مقاس؛ الأصل الكامل في المخزن",
    }
