#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حركة بصرية حقيقية لمشاهد القصص الثابتة (2026-12-17).

طلب المستخدم «خلي الفيديوهات كأنها تتحرك»: الزوم القديم
(1.0↔1.08 ببطء منتظم) بالكاد يُرى. هنا خطة حركة لكل مشهد
بكاميرا متنوعة ومقاسة على مدة المشهد: دفع سريع في الهوك
(punch)، بان أفقي، انجراف عمودي، قطري، وابتعاد ختامي —
بتسارع ناعم (smoothstep) لا سرعة ثابتة، ومشهد أطول من
5.2ث يُقسَّم لقطات فرعية ~3.4ث بنقاط تركيز متبادلة
(مقاطعات بصرية) فلا تبقى صورة ثابتة طوال عبارة طويلة.

التنفيذ ffmpeg zoompan على نسخة مكبّرة 2× من الصورة
(يقلل اهتزاز التقريب)، والناتج 720×1280 افتراضيًا.
بلا توليد مدفوع وبلا شبكة — حركة كاميرا على الصورة نفسها،
لا ادعاء تحريك شخصيات.
"""
import math
import os
import subprocess
import tempfile

__all__ = ["MOVES", "plan_motion", "auto_moments",
           "ffmpeg_filter", "render_scene_clip", "MotionError"]


class MotionError(RuntimeError):
    """خطأ حركة مشهد (رسالته عربية)."""


MOVES = ("punch_in", "pan_left", "drift_up", "zoom_out",
         "pan_right", "diagonal", "push_in")
_CYCLE = ("punch_in", "pan_left", "drift_up", "pan_right",
          "diagonal", "zoom_out", "push_in")
_MAX_SHOT = 5.2
_TARGET_SHOT = 3.4


def _move_for(index, count, text):
    text = str(text or "")
    if index == 0:
        return "punch_in"
    if index == count - 1 and count > 1:
        return "zoom_out"
    if "؟" in text or "?" in text:
        return "punch_in"
    return _CYCLE[index % len(_CYCLE)]


def plan_motion(durations, texts=None):
    """خطة حركة: [{index, move, duration, subshots:[...]}].

    durations مدد المشاهد/العبارات بالثواني؛ texts نصوصها
    اختيارية (السؤال يأخذ punch). كل لقطة فرعية ≤5.2ث.
    """
    durations = [float(d) for d in durations]
    if not durations or any(d <= 0 for d in durations):
        raise MotionError("مدد مشاهد الحركة يجب أن تكون موجبة")
    texts = list(texts or [""] * len(durations))
    plan = []
    for i, dur in enumerate(durations):
        move = _move_for(i, len(durations),
                         texts[i] if i < len(texts) else "")
        n = max(1, math.ceil(dur / _TARGET_SHOT)) \
            if dur > _MAX_SHOT else 1
        sub_dur = dur / n
        subs = []
        for j in range(n):
            sub_move = move if j == 0 else _CYCLE[
                (i + j) % len(_CYCLE)]
            subs.append({
                "move": sub_move,
                "duration": round(sub_dur, 3),
                # نقاط تركيز متبادلة: المقاطعة تغيّر الإطار
                # فعلًا لا تعيد الحركة نفسها من الصفر.
                "focus_x": 0.35 if j % 2 == 0 else 0.65,
                "focus_y": 0.42 if j % 2 == 0 else 0.58,
            })
        plan.append({"index": i, "move": move,
                     "duration": round(dur, 3),
                     "subshots": subs})
    return {"scenes": plan,
            "detail_ar": "حركة كاميرا: %s (%d لقطة فرعية)"
            % ("، ".join(p["move"] for p in plan),
               sum(len(p["subshots"]) for p in plan))}


def auto_moments(count, texts=None):
    """لحظات MLT تلقائية قوية لكل مشهد (لـbuild_mlt).

    ترجع قائمة قواميس {moment, zoom_to, direction} — زوم
    أوضح من الافتراضي القديم، واتجاه بان متناوب، وبلا
    hold ثابت إلا إن طلب البيان ذلك صراحة.
    """
    texts = list(texts or [""] * count)
    out = []
    kinds = ("tension", "pan", "cta", "pan", "tension",
             "payoff", "hook")
    for i in range(count):
        if i == 0:
            out.append({"moment": "twist", "zoom_to": 1.24})
        elif i == count - 1 and count > 1:
            out.append({"moment": "payoff", "zoom_to": 1.0})
        elif "؟" in str(texts[i] if i < len(texts) else ""):
            out.append({"moment": "twist", "zoom_to": 1.22})
        else:
            kind = kinds[i % len(kinds)]
            item = {"moment": kind, "zoom_to": 1.2}
            if kind == "pan":
                item["direction"] = \
                    "forward" if i % 2 else "back"
            out.append(item)
    return out


def ffmpeg_filter(move, duration, width=720, height=1280,
                  fps=30, focus_x=0.5, focus_y=0.5):
    """فلتر ffmpeg لحركة كاميرا واحدة بتسارع ناعم."""
    if move not in MOVES:
        raise MotionError("حركة غير معروفة: %s" % move)
    frames = max(2, int(round(float(duration) * fps)))
    p = "(on/%d)" % (frames - 1)
    e = "(%s*%s*(3-2*%s))" % (p, p, p)  # smoothstep
    fx, fy = float(focus_x), float(focus_y)
    if move == "punch_in":
        z = "1+0.20*min(%s/0.35,1)+0.07*%s" % (p, e)
        xf, yf = fx, fy
    elif move == "push_in":
        z = "1.02+0.20*%s" % e
        xf, yf = fx, fy
    elif move == "zoom_out":
        z = "1.27-0.19*%s" % e
        xf, yf = fx, fy
    elif move == "pan_left":
        z = "1.18+0.05*%s" % e
        xf, yf = "0.85-0.70*%s" % e, fy
    elif move == "pan_right":
        z = "1.18+0.05*%s" % e
        xf, yf = "0.15+0.70*%s" % e, fy
    elif move == "drift_up":
        z = "1.16+0.06*%s" % e
        xf, yf = fx, "0.80-0.60*%s" % e
    else:  # diagonal
        z = "1.12+0.15*%s" % e
        xf = "0.20+0.60*%s" % e
        yf = "0.75-0.50*%s" % e
    x = "(iw-iw/zoom)*(%s)" % xf
    y = "(ih-ih/zoom)*(%s)" % yf
    return ("scale=%d:%d:force_original_aspect_ratio=increase,"
            "crop=%d:%d,"
            "zoompan=z='%s':d=1:x='%s':y='%s':s=%dx%d:fps=%d,"
            "format=yuv420p"
            % (width * 2, height * 2, width * 2, height * 2,
               z, x, y, width, height, fps))


def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                       timeout=600)
    if r.returncode != 0:
        raise MotionError("فشل ffmpeg للحركة: %s"
                          % (r.stderr or "")[-800:])
    return r


def render_scene_clip(image, duration, out_path, move="push_in",
                      width=720, height=1280, fps=30,
                      focus_x=0.5, focus_y=0.5, parallax=True,
                      people_landmarks=None, people_boxes=None):
    """ريندر مقطع مشهد متحرك (يقسّم الطويل لمقاطعات).

    إن مُرّرت نقاط/صناديق أشخاص فالأولوية لتحريك الأشخاص
    أنفسهم داخل الصورة (رؤوس/صدور/أيدٍ — توضيح المستخدم
    2026-12-17)؛ وإلا بارالاكس طبقات داخل الصورة، و
    parallax=False يرجع لحركة الكاميرا القديمة.
    """
    if not os.path.isfile(image):
        raise MotionError("صورة المشهد غير موجودة: %s" % image)
    if people_landmarks or people_boxes:
        from lib import person_motion
        points = people_landmarks or \
            person_motion.landmarks_from_boxes(people_boxes)
        r = person_motion.render_person_clip(
            image, duration, out_path, points,
            size=(width, height), fps=min(fps, 24), strength=1.8)
        return {"output": out_path, "move": "people_moving",
                "subshots": 1, "duration": float(duration),
                "frames": r["frames"], "points": r["points"]}
    if parallax:
        from lib import image_parallax
        os.makedirs(os.path.dirname(os.path.abspath(out_path)),
                    exist_ok=True)
        r = image_parallax.render_parallax_clip(
            image, duration, out_path, size=(width, height),
            fps=min(fps, 24), strength=1.6)
        return {"output": out_path, "move": "parallax_layers",
                "subshots": 1, "duration": float(duration),
                "frames": r["frames"]}
    plan = plan_motion([duration])["scenes"][0]
    # الحركة المطلوبة للمشهد، والمقاطعات تتناوب بعدها.
    subs = plan["subshots"]
    subs[0]["move"] = move
    os.makedirs(os.path.dirname(os.path.abspath(out_path)),
                exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        parts = []
        for j, sub in enumerate(subs):
            part = os.path.join(tmp, "part%d.mp4" % j)
            frames = max(2, int(round(sub["duration"] * fps)))
            _run(["ffmpeg", "-v", "error", "-y", "-loop", "1",
                  "-i", image, "-vf",
                  ffmpeg_filter(sub["move"], sub["duration"],
                                width, height, fps,
                                sub["focus_x"] if j else focus_x,
                                sub["focus_y"] if j else focus_y),
                  "-frames:v", str(frames), "-c:v", "libx264",
                  "-preset", "medium", "-crf", "20",
                  "-pix_fmt", "yuv420p", "-r", str(fps),
                  "-an", part])
            parts.append(part)
        if len(parts) == 1:
            _run(["ffmpeg", "-v", "error", "-y", "-i", parts[0],
                  "-c", "copy", out_path])
        else:
            listing = os.path.join(tmp, "list.txt")
            with open(listing, "w", encoding="utf-8") as fh:
                fh.write("\n".join("file '%s'" % p
                                   for p in parts))
            _run(["ffmpeg", "-v", "error", "-y", "-f", "concat",
                  "-safe", "0", "-i", listing, "-c", "copy",
                  out_path])
    return {"output": out_path, "move": move,
            "subshots": len(subs), "duration": float(duration)}
