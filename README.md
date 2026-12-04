# QA Assistant System & Smart AI-Powered Bug Triage

نظام مساعد لفرق اختبار الجودة: يستقبل تقرير الباج، يقترح له درجة خطورة وأولوية وتصنيفا وملخصا والفريق المسؤول، ينبه على الباجات المتكررة، ويترك القرار النهائي للفريق البشري.

- فريق العمل: Bug Busters1
- المشرف الأكاديمي: Ahmed Abd Elhafez
- مهندس الخوادم وقواعد البيانات (Backend & Database): Abd Elrahman Esmat
- السنة الدراسية: 2026-2027

## المشكلة

كتابة تقرير باج كامل تأخذ وقتا، وقراءته وتصنيفه تأخذ وقتا أطول. في العادة يصل التقرير ناقصا، وتقدَّر الخطورة بالعين، ويتسجل الباج المتكرر مرتين، ويصل إلى المطور المسؤول بعد يومين. النظام يقوم بالخطوات المتكررة في هذا المسار ويترك الحكم النهائي للفريق.

## الأدوار والصلاحيات

| الدور | ما يفعله |
| :--- | :--- |
| QA Engineers & Testers | تسجيل الباجات، كتابة حالات الاختبار وتنفيذها، مراجعة مقترحات الـ AI، ومتابعة الحل. |
| QA Team Leaders | مراجعة العيوب وترتيب أولوياتها، متابعة نشاط الفريق في الاختبار، توزيع المهام وتحليل الأداء. |
| Software Developers | استعراض الباجات المسندة إليهم، مراجعة خطوات إعادة إنتاج الخطأ، تحديث حالة الباج وتسجيل الحل. |
| Project Managers | متابعة تقدم المشروع، مراجعة إحصائيات العيوب، تحديد اختناقات الاختبار وتقييم الجودة. |

الصلاحيات المبنية على الدور (RBAC) مطلوبة في FR-AUTH-02، لكنها **لم تُنفَّذ بعد** في هذا الإصدار. لا يوجد تسجيل دخول، وأي مستخدم للواجهة يستطيع تنفيذ كل الوظائف. شاشات الدخول وإدارة المستخدمين مصممة كشاشات مخططة في `design/`.

## المتطلبات الوظيفية

### إدارة المستخدمين والمصادقة

- FR-AUTH-01: واجهة آمنة لتسجيل الحساب وتسجيل الدخول.
- FR-AUTH-02: تطبيق صلاحيات الوصول (RBAC) حسب دور المستخدم.
- FR-AUTH-03: إدارة الملف الشخصي للمستخدم وتحديثه.

### إدارة الباجات

- FR-BUG-01: إنشاء تقرير باج كامل: العنوان، الوصف، خطوات إعادة الإنتاج، النتيجة المتوقعة والنتيجة الفعلية، وبيئة التشغيل.
- FR-BUG-02: تتبع حالة الباج وتحديثها (Open، Resolved، Closed).
- FR-BUG-03: بحث متقدم وفلاتر للوصول السريع إلى الباجات.

### الفرز الذكي بالذكاء الاصطناعي

- FR-AI-01: قراءة وصف التقرير وتحليله آليا.
- FR-AI-02: اقتراح درجة الخطورة (Severity) والأولوية (Priority).
- FR-AI-03: تصنيف الباج إلى فئته.
- FR-AI-04: فحص قاعدة البيانات لكشف الباجات المتكررة (Potential Duplicates).
- FR-AI-05: توليد ملخص قصير للتقرير.
- FR-AI-06: اقتراح الفريق أو المطور الأنسب لإسناد الباج إليه.

### إدارة حالات الاختبار

- FR-TC-01: إنشاء حالات الاختبار وتعديلها.
- FR-TC-02: تسجيل نتيجة التنفيذ (Pass / Fail / Blocked).
- FR-TC-03: ربط حالة الاختبار بتقارير الأخطاء المرتبطة بها.

### لوحة التحكم والتقارير

- FR-DASH-01: إحصائيات عامة لإجمالي الباجات في مكان واحد.
- FR-DASH-02: عدادات حية للباجات (المفتوحة، قيد الحل، المغلقة).
- FR-DASH-03: رسوم بيانية لتوزيع الأخطاء حسب الشدة والنوع.
- FR-DASH-04: متابعة مؤشرات أداء الجودة (KPIs).

### المراجعة البشرية والتغذية الراجعة

- FR-REV-01: السماح للمستخدم بقبول مقترح الذكاء الاصطناعي أو تعديله.
- FR-REV-02: حفظ القرار النهائي المعتمد بشريا.
- FR-REV-03: تجميع الـ Feedback لقياس دقة الـ AI بعد ذلك.

## التقنيات

ما بُني فعلا في هذا المستودع، بالتفصيل في README_MVP.md:

- Frontend: React 18 مع Vite، JavaScript، CSS
- Backend: Python 3.10 أو أحدث (تم التحقق على Python 3.15.2)، FastAPI
- Database: SQLite (و PostgreSQL معد في docker-compose.yml ولم يُشغَّل)
- AI Layer: نموذج محلي (TF-IDF مع Logistic Regression) يعمل بدون مفتاح API، وكشف التكرار بالتشابه الجيبي
- Tests: pytest للـ backend

## خريطة الطريق

- [x] تحليل المتطلبات الوظيفية وتوثيقها (FRD)
- [x] تصميم قاعدة البيانات وواجهات المستخدم (UI/UX)
- [ ] وحدة المصادقة وإدارة الصلاحيات (Auth Module)
- [x] وحدة الإبلاغ عن الأخطاء (Bug Management)
- [x] دمج طبقة الذكاء الاصطناعي (AI Triage & Duplicate Detection)
- [ ] وحدة حالات الاختبار (Test Cases)
- [x] لوحة التحكم: العدادات والرسوم البيانية (Analytics) عبر `GET /api/analytics`
- [x] نظام المراجعة البشرية والتغذية الراجعة
- [x] الاختبارات: 108 اختبارا آليا للـ backend، وحزمة اختبار يدوي موثقة في `docs/testing/`
- [ ] النشر (Deployment): الـ API بدون مصادقة، فلا يُنشر على الإنترنت بشكله الحالي

## مخرجات التسليم النهائي

| المخرج | المكان |
| :--- | :--- |
| قائمة التسليم النهائي (ما هو موجود وما ينقص) | [FINAL_DELIVERY_CHECKLIST.md](FINAL_DELIVERY_CHECKLIST.md) |
| خطة الاختبار اليدوي | [docs/testing/MANUAL_TEST_PLAN.md](docs/testing/MANUAL_TEST_PLAN.md) |
| حالات الاختبار اليدوي | [docs/testing/MANUAL_TEST_CASES.md](docs/testing/MANUAL_TEST_CASES.md) |
| تقرير تنفيذ الاختبارات | [docs/testing/TEST_EXECUTION_REPORT.md](docs/testing/TEST_EXECUTION_REPORT.md) |
| تقارير الأخطاء المكتشفة | [docs/testing/BUG_REPORTS.md](docs/testing/BUG_REPORTS.md) |
| مصفوفة تتبع المتطلبات | [docs/testing/TRACEABILITY_MATRIX.md](docs/testing/TRACEABILITY_MATRIX.md) |
| تصميم الواجهات (Design System، Mockups، Prototype، User Flows) | [design/README.md](design/README.md) |
| تقييم المخاطر، ومراجعة قاعدة البيانات والـ API | مستودع [System-Analysis-Design](https://github.com/Bug-Busters1/System-Analysis-Design) |

## مستودعات المشروع

| المستودع | المحتوى |
| :--- | :--- |
| [qa-ai-bug-triage](https://github.com/Bug-Busters1/qa-ai-bug-triage) | الكود ودليل التشغيل (هذا المستودع) |
| [System-Analysis-Design](https://github.com/Bug-Busters1/System-Analysis-Design) | تحليل وتصميم النظام، تصميم قاعدة البيانات، توثيق الـ API |
| [QA-KPIs](https://github.com/Bug-Busters1/QA-KPIs) | خطة الاختبار، سجل حالات الاختبار، وتقارير M3 وM5 وM6 |
| [Task-Assignment-and-roles](https://github.com/Bug-Busters1/Task-Assignment-and-roles) | الأدوار وRACI، قصص المستخدم، والتوثيق العام |
| [-Project-Plan](https://github.com/Bug-Busters1/-Project-Plan) | خطة المشروع، WBS، والجدول الزمني |
| [Risk-Assessment-and-Mitigation-Plan](https://github.com/Bug-Busters1/Risk-Assessment-and-Mitigation-Plan) | سجل المخاطر وخطة التخفيف |
| [diagrams](https://github.com/Bug-Busters1/diagrams) | مخططات M3: DFD، Class، Sequence، Activity، State |
| [migrations](https://github.com/Bug-Busters1/migrations) | تصميم قاعدة البيانات المبدئي (13 جدول) |
| [stakeholders-analysis](https://github.com/Bug-Busters1/stakeholders-analysis) | تحليل أصحاب المصلحة |
| [Project-Proposal-](https://github.com/Bug-Busters1/Project-Proposal-) | مقترح المشروع |

## هيكل المشروع

```text
qa-ai-bug-triage/
├── frontend/             # واجهة المستخدم (React + Vite)
├── backend/              # خادم الـ API والاختبارات الآلية (backend/tests)
├── scripts/              # بيانات تجريبية للعرض (seed_demo.py)
├── docs/                 # لقطات الشاشة، وحزمة الاختبار اليدوي (docs/testing)
├── design/               # تصميم الواجهات: Design Tokens، Mockups، Prototype، User Flows
├── postman/              # مجموعة Postman للـ API (24 طلبا)
├── docker-compose.yml    # PostgreSQL اختياري
├── README_MVP.md         # دليل التشغيل وقائمة الـ API
└── README.md             # توثيق المشروع الرئيسي
```
