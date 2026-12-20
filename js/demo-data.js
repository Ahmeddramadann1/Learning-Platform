// Local-only catalog preview. Not served by the shared server.
window.DEMO_CATALOG = {
  "courses": [
    {
      "id": 1,
      "title": "مقدمة في البرمجة",
      "description": "ابدأ من الصفر وتعلم المتغيرات وأنواع البيانات والشروط والحلقات باستخدام Python.",
      "category": "programming",
      "level": "beginner",
      "chapters": [
        {
          "id": 1,
          "title": "أساسيات بايثون",
          "lessons": [
            {
              "id": 1,
              "title": "المتغيرات في بايثون",
              "summary": "المتغير اسم يشير إلى قيمة. مثل name = \"Ali\" و age = 20."
            },
            {
              "id": 4,
              "title": "أنواع البيانات",
              "summary": "int للأعداد الصحيحة، float للأعداد العشرية، str للنصوص، bool للقيم المنطقية."
            }
          ]
        },
        {
          "id": 4,
          "title": "الشروط والحلقات",
          "lessons": [
            {
              "id": 7,
              "title": "جملة if",
              "summary": "تستخدم if لتنفيذ كود عند تحقق شرط. يمكن إضافة else لحالة عدم تحقق الشرط."
            },
            {
              "id": 8,
              "title": "حلقة for",
              "summary": "تكرر for مجموعة تعليمات لكل عنصر في قائمة أو نطاق أرقام."
            }
          ]
        }
      ]
    },
    {
      "id": 2,
      "title": "تصميم المواقع HTML و CSS",
      "description": "تعرف على هيكل الصفحة وتنسيق عناصرها وتصميم واجهة متجاوبة مع الموبايل.",
      "category": "web",
      "level": "beginner",
      "chapters": [
        {
          "id": 2,
          "title": "أساسيات HTML",
          "lessons": [
            {
              "id": 2,
              "title": "إنشاء أول صفحة ويب",
              "summary": "HTML تحدد هيكل الصفحة. h1 للعناوين و p للفقرات و a للروابط."
            },
            {
              "id": 5,
              "title": "النماذج والروابط",
              "summary": "form يجمع بيانات المستخدم، input يستقبل قيمة، و a مع href ينشئ رابطًا."
            }
          ]
        },
        {
          "id": 5,
          "title": "تنسيق CSS",
          "lessons": [
            {
              "id": 9,
              "title": "الألوان والمسافات",
              "summary": "color يحدد لون النص و padding المسافة الداخلية و margin المسافة الخارجية."
            },
            {
              "id": 10,
              "title": "التصميم المتجاوب",
              "summary": "تساعد media queries و flexbox و grid في تغيير توزيع العناصر حسب عرض الشاشة."
            }
          ]
        }
      ]
    },
    {
      "id": 3,
      "title": "تحليل البيانات",
      "description": "تعلم قراءة البيانات وفهم أنواعها وتنظيف القيم الناقصة قبل التحليل.",
      "category": "data",
      "level": "intermediate",
      "chapters": [
        {
          "id": 3,
          "title": "مقدمة في تحليل البيانات",
          "lessons": [
            {
              "id": 3,
              "title": "أنواع البيانات",
              "summary": "البيانات قد تكون رقمية أو فئوية أو زمنية. اختيار التحليل يعتمد على نوعها."
            },
            {
              "id": 6,
              "title": "تنظيف البيانات",
              "summary": "التنظيف يعالج القيم المفقودة والصفوف المكررة والتنسيقات غير الموحدة."
            }
          ]
        }
      ]
    },
    {
      "id": 4,
      "title": "JavaScript للمواقع",
      "description": "انتقل من الصفحة الثابتة إلى صفحة تفاعلية باستخدام الأحداث والدوال والتعامل مع DOM.",
      "category": "web",
      "level": "intermediate",
      "chapters": [
        {
          "id": 6,
          "title": "JavaScript والتفاعل",
          "lessons": [
            {
              "id": 11,
              "title": "الدوال في JavaScript",
              "summary": "الدالة تجمع تعليمات قابلة لإعادة الاستخدام ويمكن أن تقبل parameters وتعيد قيمة."
            },
            {
              "id": 12,
              "title": "معالجة الأحداث",
              "summary": "addEventListener يربط حدثًا مثل click بدالة يتم استدعاؤها عند حدوثه."
            }
          ]
        },
        {
          "id": 7,
          "title": "التعامل مع DOM",
          "lessons": [
            {
              "id": 13,
              "title": "اختيار عناصر الصفحة",
              "summary": "querySelector يعيد أول عنصر يطابق محدد CSS و getElementById يختار بالمعرف."
            },
            {
              "id": 14,
              "title": "تحديث المحتوى",
              "summary": "textContent يغير النص داخل العنصر و classList تعدل أصناف CSS."
            }
          ]
        }
      ]
    }
  ]
};
