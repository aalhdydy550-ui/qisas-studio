#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""Mesa Vulkan (lavapipe) منزلي — حل دائم لمسح apt (2026-12-12).

مشغّل lavapipe البرمجي كان حزمة apt (mesa-vulkan-drivers) تُمسح
مع كل إعادة تشغيل للـVM، فيفشل تجميع Concat برسالة
STUDIO-CONCAT-001 («no GPU or software renderer is available»)
حتى يعيد الحارس تثبيتها عبر apt (~10 دقائق: apt-get update
البطيء + قفل os-intent replay). الآن المشغّل مستخرج من الـ.deb
إلى ``~/opt/mesa`` (الـhome ينجو من الريستارت):

- ``~/opt/mesa/usr/lib/x86_64-linux-gnu/libvulkan_lvp.so``
- ``~/opt/mesa/lvp_icd.json`` — ICD بمسار مكتبة مطلق منزلي.

نقاط الاستدعاء (Concat وmelt) تمرّر ``vulkan_env()`` في بيئة
العملية الفرعية فتُضبط ``VK_ICD_FILENAMES`` على الـICD المنزلي
دائمًا، ويعمل التجميع سواء وُجدت حزمة النظام أم مُسحت. إن غابت
الملفات المنزلية تُترك البيئة كما هي (ICD النظام إن وُجد) —
لا كسر لأي مسار قائم. غلاف melt المنزلي نفسه لا يضبط المتغير
(اختبار T2: melt لا يحتاج lavapipe)؛ الضبط هنا عند الاستدعاء.
"""
import os

# مجلد Mesa المنزلي؛ قابل للتجاوز للاختبار فقط.
MESA_HOME_ENV = "STUDIO_MESA_HOME"


def mesa_home():
    """مجلد Mesa المنزلي (~/opt/mesa افتراضيًا)."""
    return os.environ.get(MESA_HOME_ENV) or os.path.expanduser(
        "~/opt/mesa")


def icd_path():
    """مسار ICD المنزلي إن وُجد هو ومكتبته، وإلا None."""
    home = mesa_home()
    icd = os.path.join(home, "lvp_icd.json")
    lib = os.path.join(
        home, "usr", "lib", "x86_64-linux-gnu", "libvulkan_lvp.so")
    if os.path.isfile(icd) and os.path.isfile(lib):
        return icd
    return None


def vulkan_env(base=None):
    """بيئة عملية فرعية مع VK_ICD_FILENAMES منزلي عند توفره.

    يرجع نسخة من ``base`` (أو os.environ)؛ بلا ملفات منزلية
    يرجعها كما هي فلا يتغير أي سلوك قائم. LD_LIBRARY_PATH
    يُسبق بمجلد مكتبات Mesa المنزلي تحسبًا لتبعيات مستخرجة معها.
    """
    env = dict(os.environ if base is None else base)
    icd = icd_path()
    if icd is None:
        return env
    env["VK_ICD_FILENAMES"] = icd
    lib_dir = os.path.join(
        mesa_home(), "usr", "lib", "x86_64-linux-gnu")
    old = env.get("LD_LIBRARY_PATH", "")
    env["LD_LIBRARY_PATH"] = lib_dir + (":" + old if old else "")
    return env
