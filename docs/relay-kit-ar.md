<!-- Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui) -->
<!-- Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE. -->
<!-- Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md. -->
# relay-kit — عدة الترحيل الآمن

أنماط من مسح `xsser/agx` (2026-12-14، قراءة ساكنة فقط) مبنية
من الصفر بلا نسخ كود. الأداة نفسها **مرفوضة**: تمسح كوكيز
جلسات جوجل من المتصفحات المحلية وتضاعف الحصة بتحويل مجمّع
ويب Gemini إلى خادم MCP — يتعارض مع قاعدة الاستوديو (بلا
أدوات كوكيز/جلسات على حساب جوجل الواحد، وبلا التفاف حصص).
المأخوذ أنماط أمان وإدارة مهام عامة:

| النمط | الاستخدام عندنا |
|---|---|
| توكن HMAC قصير العمر مقيد النطاق/CIDR قابل للإلغاء | تعريض لوحة محلية عبر Tailscale بلا مفتاح رئيسي في رابط |
| حارس Origin + حظر بعد فشل متكرر | حماية أي خادم محلي من CSRF وإعادة ربط DNS |
| مهمة غير متزامنة ببوابة `needs_approval` | رد لا يمر إلا بتأكيد بشري صريح |
| استطلاع مرحّل بتراجع أسي | فحص الحالة بلا نموذج/رخيص، والرئيسي للنتيجة فقط |
| توسعة `@file` محلية بجذور وسقف | ممنوعة في الوضع البعيد/MCP |
| دمج `mcpServers` آمن مع undo | معاينة افتراضيًا وكتابة 600 |
| كتلة كود رقم N + ترجمة حقول بروتوكولات | OpenAI/Anthropic/Gemini كجدول تعيين نقي |

```bash
export QISAS_RELAY_SECRET=...   # لا يُكتب في الشات ولا في المستودع
python3 studio.py relay-kit token-mint --scope readonly --ttl 1800
python3 studio.py relay-kit token-verify <token> --need readonly
python3 studio.py relay-kit origin-check https://example.com
python3 studio.py relay-kit poll-plan --minutes 30
python3 studio.py relay-kit task-state needs_approval approve --user-confirmed
python3 studio.py relay-kit config-merge ~/.config/mcp.json --name studio --command studio.py
python3 studio.py relay-kit translate req.json --from openai --to gemini
```

لا شبكة ولا تنفيذ أوامر ولا قراءة كوكيز في هذا الأمر.
