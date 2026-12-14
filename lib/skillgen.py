#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مولّد مرجع أوامر SKILL.md من مخطط الأوامر الحي (جولة CLI-Anything، المرحلة 3).

دوال نقية — بلا كتابة ملفات وبلا استيراد ``studio.py``: تأخذ
مخططًا من ``lib.command_schema.export_schema`` وقائمة
``lib.help_ar.COMMANDS``، وتعيد نصًا جاهزًا للإلحاق أو
الاستبدال في ``docs/skill/SKILL.md`` (المنسّق هو من يشغّل
المولّد ويكتب المخرجات).

قواعد التوليد (جزء من العقد):

- الوصف والمثال من ``COMMANDS`` حيثما وُجدا — مطابقة بالمسار
  الكامل (``queue add``، ``usage caps show``)؛ وإن لم يوجد
  إدخال بالمسار الكامل قُبل إدخال صيغة (``schedule --watch``
  يوصف الأمر ``schedule``) لأن الصيغة هي الاستخدام الموثق
  الوحيد له؛ أما إدخال أمر فرعي (``queue add``) فلا يوصف
  الأمر المجمّع نفسه (``queue``).
- الأمر الغائب عن ``COMMANDS`` يأخذ إدخالًا مولّدًا من نص
  ``help`` في المخطط نفسه مع علامة صريحة أنه يحتاج مراجعة
  عربية — ولا تُخترع أوصاف عربية من عند المولّد أبدًا.
- كل أمر في المخطط — بما فيه الأوامر المجمّعة نفسها
  (``queue``، ``usage caps``) — له إدخال واحد بالضبط،
  وبالترتيب الذي في المخطط؛ ولا إدخال لأمر ليس في المخطط.
- ``drift_report`` يقارن أيضًا ترويسة «نسخة الاستوديو: vX»
  مع ``schema["version"]`` — ترويسة قديمة أو غائبة انحراف
  يُسقط ``ok`` ولو تطابقت الأوامر كلها. ويقرأ الأوامر
  الموثقة في نص SKILL.md من
  صيغتين فقط: استدعاءات ``python3 studio.py <أمر> ...``
  (تُحلّ لأطول مسار صحيح في شجرة المخطط، فيتجاهل الحل
  الرايات والوسائط الموضعية) وأسماء منفردة بين backticks
  تطابق مسارًا في المخطط حرفيًا (قائمة «الأوامر الكاملة»)؛
  وأي اسم منفرد آخر (``halign``، ``ask``، ``cwd``...) يُتجاهل
  لأنه ليس أمرًا موثقًا.
- ``check_routed_ids`` (نمط 4.10): كل معرّف يوجَّه إليه
  النظام يجب أن يحلّ إلى مفتاح حقيقي — لا «كل المفاتيح
  موجودة» فقط، بل «كل معرّف موجَّه يحلّ». يفحص مفاتيح
  ``COMMANDS`` (كلمات الأمر قبل أول راية، فيحلّ المفتاح
  الصيغي مثل ``schedule --watch`` إلى ``schedule``) وأعضاء
  المجموعات الاسمية (يجب أن تكون أسماء عليا في المخطط —
  فاسم أمر فرعي مثل ``add`` وحده لا يحلّ)؛ وأي معرّف لا
  يحلّ يُبلَّغ بالاسم لا بصمت.

من الصفر بالكامل — بلا كود منسوخ من أي مستودع.
"""
import re

# علامة صريحة على إدخال مولّد بلا وصف عربي في COMMANDS.
NEEDS_ARABIC_REVIEW = "يحتاج مراجعة عربية"

# صيغة استدعاء أمر في SKILL.md: `python3 studio.py <أمر> ...`
_INVOCATION_RE = re.compile(r"python3\s+studio\.py\s+([^\n`]+)")
# اسم منفرد بين backticks: `doctor` أو `queue add` أو `schedule --watch`
_CODE_SPAN_RE = re.compile(r"`([^`\n]+)`")
# اسم أمر مفرد: أحرف/أرقام/شرطات، ومسار من كلمتين كحد أقصى.
_COMMAND_WORD_RE = re.compile(r"^[a-z][a-z0-9-]*$")


def render_version_header(version):
    """ارجع سطر ترويسة النسخة في SKILL.md.

    ``version`` سلسلة إصدار (``"0.1.63"`` أو ``"v0.1.63"`` —
    البادئة ``v`` اختيارية ولا تُكرَّر)؛ يرفع ``ValueError``
    على سلسلة فارغة.
    """
    text = str(version).strip()
    if not text:
        raise ValueError("version must not be empty")
    if text.startswith("v"):
        text = text[1:]
    return "> نسخة الاستوديو: v%s — أوامر حقيقية فقط من `studio.py`." % text


def _normalize_commands_help(commands_help):
    """حوّل COMMANDS إلى قاموس ``مسار -> (وصف، مثال)``.

    يقبل قائمة ثلاثيات ``(name, description, example)`` كما
    في ``lib.help_ar.COMMANDS``، أو قاموسًا ``name -> (وصف،
    مثال)`` أو ``name -> {"description": ...، "example": ...}``؛
    و``None`` تعني لا مساعدة عربية إطلاقًا. ترتيب الإدخال
    محفوظ (ترتيب القائمة، أو ترتيب إدراج القاموس).
    """
    lookup = {}
    if not commands_help:
        return lookup
    if isinstance(commands_help, dict):
        items = commands_help.items()
    else:
        items = commands_help
    for item in items:
        if isinstance(commands_help, dict):
            name, value = item
            if isinstance(value, dict):
                desc = value.get("description", value.get("desc", ""))
                example = value.get("example", "")
            else:
                desc, example = value[0], value[1]
        else:
            name, desc, example = item[0], item[1], item[2]
        lookup[str(name).strip()] = (str(desc), str(example))
    return lookup


def _command_words(key):
    """كلمات الأمر في مفتاح COMMANDS — ما قبل أول راية ``--``."""
    words = []
    for token in str(key).split():
        if token.startswith("--"):
            break
        words.append(token)
    return words


def _lookup_help(path, lookup):
    """ارجع (وصف، مثال) لمسار أمر، أو None إن غاب عن COMMANDS.

    مطابقة بالمسار الكامل أولًا؛ ثم صيغة (المسار + رايات،
    مثل ``schedule --watch`` للأمر ``schedule``)؛ أما مفتاح
    أمر فرعي (``queue add``) فلا يطابق الأمر المجمّع (``queue``).
    """
    if path in lookup:
        return lookup[path]
    for key, value in lookup.items():
        if _command_words(key) == path.split() and key != path:
            return value
    return None


def _flatten_commands(commands, prefix=""):
    """سطّح أوامر المخطط إلى ``[(مسار كامل، إدخال)]`` بالترتيب.

    الأوامر المجمّعة نفسها إدخالات (``queue`` ثم ``queue add``)،
    والمسار الكامل كلمات مفصولة بمسافة واحدة.
    """
    flat = []
    for entry in commands or []:
        path = (prefix + " " + entry["name"]).strip()
        flat.append((path, entry))
        flat.extend(_flatten_commands(entry.get("subcommands") or [],
                                      path))
    return flat


def _schema_paths(schema):
    """مجموعة كل مسارات الأوامر في المخطط (مجمّعة وورقية)."""
    if not isinstance(schema, dict):
        raise TypeError("schema must be a dict from export_schema")
    return {path for path, _ in
            _flatten_commands(schema.get("commands") or [])}


def _entry_text(path, entry, lookup):
    """نص إدخال مرجع واحد: الاسم + الوصف العربي + مثال."""
    found = _lookup_help(path, lookup)
    if found is not None:
        desc, example = found
        return ("- `%s` — %s\n"
                "  مثال: `%s`" % (path, desc, example))
    help_text = (entry.get("help") or "").strip()
    if help_text:
        desc = help_text
    else:
        desc = "بلا وصف في المخطط."
    return ("- `%s` — %s\n"
            "  ⚠ %s — هذا الوصف مولّد من نص `help` في المخطط الحي، لا من `COMMANDS`؛ راجعه قبل النشر.\n"
            "  مثال: `python3 studio.py %s`"
            % (path, desc, NEEDS_ARABIC_REVIEW, path))


def render_command_entries(schema, commands_help):
    """ارجع نص إدخالات مرجع الأوامر لكل أمر في المخطط.

    إدخال واحد لكل أمر في المخطط وبالترتيب الذي فيه — ولا
    إدخال لأمر ليس فيه. ``commands_help`` قائمة COMMANDS
    (أو قاموس)؛ و``None`` تعني بلا مساعدة عربية.
    """
    if not isinstance(schema, dict):
        raise TypeError("schema must be a dict from export_schema")
    lookup = _normalize_commands_help(commands_help)
    flat = _flatten_commands(schema.get("commands") or [])
    return "\n".join(_entry_text(path, entry, lookup)
                     for path, entry in flat)


def _resolve_invocation(tokens, tree):
    """حلّ رموز استدعاء لأطول مسار صحيح في شجرة المخطط.

    ``tree`` قاموس متداخل ``{اسم: {اسم فرعي: ...}}``؛ يمشي
    الرموز ما دامت أوامر فرعية صحيحة ويتوقف عند أول رمز ليس
    أمرًا (راية أو وسيط موضعي)؛ ويرجع المسار أو None إن لم
    يكن الرمز الأول أمرًا في المستوى الأعلى.
    """
    if not tokens or tokens[0] not in tree:
        return None
    path = [tokens[0]]
    node = tree[tokens[0]]
    for token in tokens[1:]:
        if token.startswith("--") or token not in node:
            break
        path.append(token)
        node = node[token]
    return " ".join(path)


def _schema_tree(schema):
    """شجرة أوامر المخطط: ``{اسم: {اسم فرعي: ...}}``."""
    tree = {}
    for path, _ in _flatten_commands(schema.get("commands") or []):
        node = tree
        for word in path.split():
            node = node.setdefault(word, {})
    return tree


def _documented_commands(schema, skill_text):
    """مجموعة الأوامر الموثقة في نص SKILL.md.

    من استدعاءات ``python3 studio.py ...`` (تُحلّ لأطول مسار
    صحيح؛ ورمز أول ليس أمرًا يُسجَّل كما هو ليظهر زائدًا) ومن
    أسماء منفردة بين backticks تطابق مسارًا في المخطط حرفيًا
    أو مسارًا + رايات (``schedule --watch`` ← ``schedule``).
    """
    paths = _schema_paths(schema)
    tree = _schema_tree(schema)
    documented = set()
    for match in _INVOCATION_RE.finditer(skill_text or ""):
        # رموز ما قبل أول راية فقط — الرايات والوسائط الموضعية
        # بعد الأمر لا تغيّر المسار؛ والحلّ نفسه يتوقف عندها.
        tokens = []
        for token in match.group(1).split():
            if token.startswith("--"):
                break
            tokens.append(token)
        resolved = _resolve_invocation(tokens, tree)
        if resolved is not None:
            documented.add(resolved)
        elif tokens:
            documented.add(tokens[0])
    for match in _CODE_SPAN_RE.finditer(skill_text or ""):
        span = match.group(1).strip()
        if span in paths:
            documented.add(span)
            continue
        words = _command_words(span)
        if (len(words) == len(span.split()) and
                1 <= len(words) <= 3 and
                all(_COMMAND_WORD_RE.match(w) for w in words)):
            joined = " ".join(words)
            if joined in paths:
                documented.add(joined)
    return documented


def check_routed_ids(schema, commands_help, groups=None):
    """تحقق أن كل معرّف موجَّه يحلّ إلى مفتاح مضمّن حقيقي (نمط 4.10).

    المعرّفات الموجَّهة مصدران:

    - مفاتيح ``commands_help`` (``lib.help_ar.COMMANDS``): كل
      مفتاح تُؤخذ كلمات أمره قبل أول راية (``_command_words``)
      ويجب أن تطابق مسارًا في المخطط — فيحلّ المفتاح الصيغي
      (``schedule --watch``) إلى الأمر المجرّد (``schedule``)،
      أما مفتاح أمر فرعي وحده فلا يوصف به الأمر المجمّع.
    - أعضاء ``groups`` (قاموس ``مجموعة -> [أوامر]`` مثل
      ``lib.command_groups.GROUPS``): كل عضو يجب أن يكون اسم
      أمر علوي في المخطط — فاسم أمر فرعي (``add``) أو اسم
      وصفي لا وجود له لا يحلّ، ولو بدا معقولًا.

    يرجع ``{"ok", "unresolved", "routed", "detail"}``:
    ``unresolved`` قائمة مرتبة بالمعرّفات التي لا تحلّ
    (``COMMANDS '...'`` أو ``group '...': '...'``)، و``routed``
    عدد المعرّفات المفحوصة كلها، و``ok`` صحيح فقط عند خلو
    القائمة. مخطط ليس قاموسًا أو مجموعات ليست قاموسًا يرفع
    ``TypeError`` (مثل باقي دوال هذه الوحدة)؛ و``None`` تعني
    بلا مساعدة عربية / بلا مجموعات لفحصها.
    """
    if not isinstance(schema, dict):
        raise TypeError("schema must be a dict from export_schema")
    if groups is not None and not isinstance(groups, dict):
        raise TypeError("groups must be a dict of group -> [commands]")
    paths = _schema_paths(schema)
    top_level = {entry.get("name")
                 for entry in schema.get("commands") or []
                 if isinstance(entry, dict)}
    unresolved = []
    routed = 0
    for key in _normalize_commands_help(commands_help):
        routed += 1
        resolved = " ".join(_command_words(key))
        if resolved not in paths:
            unresolved.append("COMMANDS %r" % key)
    for group in sorted(groups or {}):
        for member in groups[group] or []:
            routed += 1
            if not isinstance(member, str) or member not in top_level:
                unresolved.append("group %r: %r" % (group, member))
    unresolved.sort()
    ok = not unresolved
    if ok:
        detail = ("كل المعرّفات الموجَّهة تحلّ: %d معرّفًا "
                  "(مفاتيح COMMANDS + أعضاء مجموعات)" % routed)
    else:
        detail = ("معرّفات موجَّهة لا تحلّ إلى مفتاح مضمّن: %s"
                  % ", ".join(unresolved))
    return {"ok": ok, "unresolved": unresolved, "routed": routed,
            "detail": detail}


_VERSION_HEADER_RE = re.compile(
    r"^> نسخة الاستوديو: v([0-9]+(?:\.[0-9]+)*) —", re.MULTILINE)


def drift_report(schema, skill_text):
    """قارن أوامر المخطط الحي بالأوامر الموثقة في نص SKILL.md.

    يرجع ``{"missing": [...], "extra": [...], "version": ...,
    "documented_version": ..., "version_ok": bool, "ok": bool}``:
    ``missing`` أوامر في المخطط بلا توثيق، و``extra`` أوامر
    موثقة ليست في المخطط، و``version_ok`` يطابق ترويسة
    «نسخة الاستوديو: vX» في النص مع ``schema["version"]``
    (غياب أيٍّ منهما انحراف — ترويسة قديمة لا تمرّ صامتة كما
    حدث مع v0.2.0 مقابل 0.2.1)، و``ok`` صحيح فقط عند خلو
    القائمتين وتطابق النسخة. القائمتان مرتبتان أبجديًا.
    """
    paths = _schema_paths(schema)
    documented = _documented_commands(schema, skill_text)
    missing = sorted(paths - documented)
    extra = sorted(documented - paths)
    version = str(schema.get("version") or "").strip().lstrip("v")
    header = _VERSION_HEADER_RE.search(skill_text or "")
    documented_version = header.group(1) if header else None
    version_ok = bool(version) and documented_version == version
    return {"missing": missing, "extra": extra,
            "version": version or None,
            "documented_version": documented_version,
            "version_ok": version_ok,
            "ok": not missing and not extra and version_ok}


def render_skill_commands_section(schema, commands_help, version):
    """اجمع الترويسة + الإدخالات في قسم واحد لـSKILL.md.

    قسم جاهز للإلحاق أو الاستبدال: سطر ترويسة النسخة، ثم
    عنوان القسم وسطر يبيّن مصدر التوليد، ثم إدخالات مرجع
    الأوامر كلها.
    """
    header = render_version_header(version)
    entries = render_command_entries(schema, commands_help)
    lines = [header, "",
             "## مرجع الأوامر (مولّد من المخطط الحي)",
             "",
             "كل إدخال أدناه مولّد من مخطط الأوامر الحي "
             "(`lib/command_schema.py`)؛ والإدخالات المعلَّمة "
             "«%s» بلا وصف عربي في `COMMANDS` بعد." % NEEDS_ARABIC_REVIEW,
             ""]
    if entries:
        lines.append(entries)
    return "\n".join(lines) + "\n"
