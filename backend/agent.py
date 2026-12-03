"""وكيل التنبيهات: يحوّل الأخطار وخيارات المسار إلى رسالة عربية للسائق."""
from datetime import date, datetime

TYPE_AR = {"pothole": "حفرة", "water": "تجمع مياه", "construction": "أعمال إنشاء"}
LABEL_AR = {"fastest": "الأسرع", "safest": "الأكثر أماناً", "balanced": "المتوازن"}


def severity_text(s: int) -> str:
    return {1: "طفيفة", 2: "منخفضة", 3: "متوسطة", 4: "عالية", 5: "خطيرة جداً"}.get(s, "غير معروفة")


def build_alert(hazard: dict, today: date | None = None) -> str:
    kind = TYPE_AR.get(hazard["type"], "خطر")
    end = hazard.get("end_date", "")
    if hazard["type"] == "construction":
        start = hazard.get("start_date", "")
        return f"⚠️ أعمال إنشاء على طريقك من {start} إلى {end}. درجة الخطورة {severity_text(hazard['severity'])}. تبي مسار بديل؟"
    return (f"⚠️ {kind} على طريقك (الخطورة: {severity_text(hazard['severity'])})"
            f" ومتوقع استمرارها حتى {end}. تبي مسار بديل؟")


def build_options_text(plan: dict) -> str:
    lines = []
    for key in ("fastest", "safest", "balanced"):
        r = plan[key]
        lines.append(f"• {LABEL_AR[key]}: {round(r['duration_min'])} دقيقة، {r['distance_km']:.0f} كم، "
                     f"أخطار على المسار: {len(r['hazards'])}")
    return "\n".join(lines)


def build_full_message(plan: dict) -> str:
    fast = plan["fastest"]
    if not fast["hazards"]:
        return "✅ الطريق الأسرع خالٍ من الأخطار المبلّغ عنها. رحلة موفقة."
    worst = max(fast["hazards"], key=lambda h: h["severity"])
    return build_alert(worst) + "\n\nالخيارات المتاحة:\n" + build_options_text(plan)


def impact(plan: dict) -> dict:
    f, s = plan["fastest"], plan["safest"]
    return {"hazards_avoided": len(f["hazards"]) - len(s["hazards"]),
            "extra_minutes": round(s["duration_min"] - f["duration_min"], 1)}


def build_report(plan: dict, choice: str, from_city: str, to_city: str) -> str:
    """يبني نص تقرير الرحلة الكامل بالعربي للمسار المختار فقط."""
    r = plan[choice]
    lines = [
        "=" * 40,
        "       تقرير رحلة MASAR Drone",
        "=" * 40,
        f"تاريخ التقرير : {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"المسار        : {from_city} ← {to_city}",
        f"النوع المختار : {LABEL_AR[choice]}",
        f"الوقت المقدر  : {round(r['duration_min'])} دقيقة",
        f"المسافة       : {r['distance_km']:.0f} كم",
        "-" * 40,
        "الأخطار على المسار المختار:",
    ]
    if r["hazards"]:
        for i, h in enumerate(r["hazards"], 1):
            lines.append(
                f"  {i}. {TYPE_AR.get(h['type'], h['type'])}"
                f" — خطورة: {severity_text(h['severity'])}"
                f" — ينتهي: {h.get('end_date', '—')}"
            )
    else:
        lines.append("  لا توجد أخطار على هذا المسار.")
    lines.append("=" * 40)
    return "\n".join(lines)
