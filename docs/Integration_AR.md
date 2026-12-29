# خريطة دمج المهارات

المرجع [Governed Multi-Agent Skill Suite](https://github.com/Aggour1088/governed-multi-agent-skill-suite/tree/a9853084658ca5f8d0e768e59ffa59f9a745231b) عند مراجعة a9853084658ca5f8d0e768e59ffa59f9a745231b. طابقت بصمات 127 ملفًا من ملفات المهارات، شملت التعليمات والمراجع والقوالب والبرامج وملفات تعريف العميل. استبعدت الأيقونات وملفات التجاهل. قائمة الملفات في Source_inventory.txt. لم تُشغّل برامج المصدر. لا تتطلب هذه الحزمة الاتصال بالمستودع.

كل صف يقابله إجراء يحمل نفس الرقم في assets/procedures.json مع دليل مطلوب. الموجّه يختار الإجراءات من الإشارات المعلنة. كلمة «إجراء» تعني تعليمات يُطبقها الوكيل ويقيّمها على العمل الحقيقي. لا تعني تشغيل البرامج الأصلية أو إثبات التزام الوكيل بها.

|رقم|المصدر|ما انتقل للهارنس|طريقة التطبيق|
|---|---|---|---|
|1|[using-governed-suite](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/using-governed-suite/SKILL.md)|تصنيف النية والأثر والتفويض قبل العمل|قواعد توجيه على حقائق يقدمها الوكيل|
|2|[orchestrate-owner-governed-delivery](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/orchestrate-owner-governed-delivery/SKILL.md)|تنسيق النتيجة وحدود التكليف وطلب القرار الضروري فقط|إجراء مع توزيع آلي حسب الأثر|
|3|[init-owner-governance](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/init-owner-governance/SKILL.md)|تهيئة المشروع وصون التعليمات السابقة|فحص التعارض والبصمات بالمثبّت|
|4|[shape-feature-foundation](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/shape-feature-foundation/SKILL.md)|فحص الحاجة وإعادة استخدام الموجود وربط التغيير بالهدف|إجراء|
|5|[design-human-centered-experience](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/design-human-centered-experience/SKILL.md)|تصميم المسار الأقصر مع بقاء القرار البشري|إجراء وفحص عملي ينجزه الوكيل|
|6|[specify-approved-change](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/specify-approved-change/SKILL.md)|ربط المواصفات بالنتيجة والاستثناءات|إجراء|
|7|[architect-system-deliberately](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/architect-system-deliberately/SKILL.md)|اختيار أبسط معمارية مستدامة|إجراء|
|8|[plan-governed-implementation](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/plan-governed-implementation/SKILL.md)|ترتيب التبعيات والتراجع والتغطية|إجراء|
|9|[guard-approved-artifacts](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/guard-approved-artifacts/SKILL.md)|حماية المراجع واعتمادات المالك|بصمات للنطاق المصرح به وإجراء لمراجعة الاعتماد|
|10|[prepare-safe-workspace](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/prepare-safe-workspace/SKILL.md)|التأكد من هوية المشروع وتعديلات المستخدم|ربط الجذر محليًا وفحص الفرع والتشغيل بواسطة الوكيل|
|11|[coordinate-isolated-agent-execution](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/coordinate-isolated-agent-execution/SKILL.md)|تنظيم الأدوار ومنع الكتابة المتعارضة|فحص المسارات المعلنة، دون قفل فعلي أو إنشاء worktree|
|12|[execute-approved-work](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/execute-approved-work/SKILL.md)|تنفيذ أصغر تغيير متماسك|إجراء مع إعادة فحص البصمة|
|13|[engineer-backend-and-data](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/engineer-backend-and-data/SKILL.md)|عقود الخادم والمعاملات ومنع التكرار|إجراء|
|14|[govern-data-change-safely](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/govern-data-change-safely/SKILL.md)|توسيع متوافق وترحيل قابل للاستئناف وتحقق واسترداد|فحص هيكل الخطة وحجب الاعتماد المحلي|
|15|[engineer-frontend-accessibly](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/engineer-frontend-accessibly/SKILL.md)|الوصول وواجهة عربية وحالات الإدخال|إجراء|
|16|[develop-test-first](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/develop-test-first/SKILL.md)|اختبار سلوكي مركّز قبل الإصلاح وبعده|إجراء عند انطباقه|
|17|[debug-from-root-cause](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/debug-from-root-cause/SKILL.md)|اختبار فرضية السبب الجذري ومنع التكرار|إجراء مع كشف نمط تكرار من الحالات المقدمة|
|18|[assure-quality-systematically](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/assure-quality-systematically/SKILL.md)|مراجعة التغطية وتجربة المستخدم حسب المخاطر|إجراء|
|19|[secure-and-protect-system](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/secure-and-protect-system/SKILL.md)|الخصوصية وحدود الثقة والصلاحيات|إجراء وتصنيف للمخاطر|
|20|[engineer-performance-and-reliability](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/engineer-performance-and-reliability/SKILL.md)|الأداء والأحمال والتعافي|إجراء وتصعيد الحمل المرتفع|
|21|[review-governed-change](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/review-governed-change/SKILL.md)|مراجعة التغيير دون خلط المراجع بالمنفذ|فحص الأدوار المعلنة دون توثيق هوية|
|22|[verify-implementation](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/verify-implementation/SKILL.md)|التحقق من الأدلة وربطها بالنسخة|فحص ملفات ومراحل مستقل عن تصديق التنفيذ|
|23|[verify-production-release](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/verify-production-release/SKILL.md)|النشر والتحقق من النسخة الحية|إجراء مع حجب التصريح المحلي بالإنتاج|
|24|[evaluate-governed-agent-behavior](https://github.com/Aggour1088/governed-multi-agent-skill-suite/blob/a9853084658ca5f8d0e768e59ffa59f9a745231b/skills/evaluate-governed-agent-behavior/SKILL.md)|اختبار سلوك الوكيل في سياق جديد|إجراء للمشرف مع اختبارات محلية للمنطق فقط|

## قرارات دمج متعمدة

- السياسة الكاملة هي أصل قواعد المالك. لا يُنشأ دستور منافس أو نموذج يعبئه المستخدم. الوكيل يستخلص وصف المهمة ويعيد استخدام التفويض الموجود داخل حدوده.
- أُخذ من العزل فصل المسؤوليات وحدود الكتابة والاستئناف. استبعدنا نسخ المشروع والانتقال لفرع بديل. لا ينشئ الهارنس وكلاء ولا يدّعي استقلال مراجعتين نفذهما نفس الشخص. عند اشتراط استقلال حقيقي يتوقف الاعتماد المحلي.
- مسارات الاختبار تتناسب مع المخاطر. لا يُعاد تشغيل اختبار دون تغيير أو فجوة دليل. لا يُعتبر تقرير واجهة أو لقطة شاشة إثباتًا لتشغيل المسار الكامل. لا يُفعّل النشر لاختبار تعديل بصري.
- عند تعارض مصدرين يُحفظ الفرق ظاهرًا. يمكن تطبيق قاعدة مفوّضة أو تقديم مقترح واضح. لا يحوّل الوكيل التقدير إلى حقيقة معتمدة.
- عند تعارض صلاحية زر مع البيانات المتاحة يُراجع الدور ونطاق السجلات وسبب الفراغ. عند اختلاف حد الحقل يُقارن قبول الواجهة بالخادم مع الحفاظ على المدخلات. تطابق العدد يستلزم فحص هوية العناصر عند ادعاء الاكتمال.

## حدود التحكم

الإجراءات تتطلب عميلًا يتبع مدخل المشروع. اختيار الإشارات مسؤولية الوكيل. لا توجد مراقبة مستمرة لكل أمر أو بصمة تلقائية لكل ملف غير مصرّح به. فحص تعارض الكتابة داخل قائمة التكليفات المقدمة فقط. لا توجد مصادقة على هوية مصدر الدليل، ولا إثبات بأن محتوى ملف موجود صادق. ثقة التنفيذ وموافقة الإنتاج والتحكم في الأدوات خارج مسار العميل تتطلب تكاملًا مستقلًا مع المنصة. لا تستعمل القبول المحلي كتصريح نشر.
