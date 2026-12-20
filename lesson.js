const lessons = {
  "1": {
    "id": 1,
    "title": "المتغيرات في بايثون",
    "summary": "المتغير اسم يشير إلى قيمة. مثل name = \"Ali\" و age = 20.",
    "course": "مقدمة في البرمجة",
    "course_id": 1,
    "chapter_id": 1
  },
  "4": {
    "id": 4,
    "title": "أنواع البيانات",
    "summary": "int للأعداد الصحيحة، float للأعداد العشرية، str للنصوص، bool للقيم المنطقية.",
    "course": "مقدمة في البرمجة",
    "course_id": 1,
    "chapter_id": 1
  },
  "7": {
    "id": 7,
    "title": "جملة if",
    "summary": "تستخدم if لتنفيذ كود عند تحقق شرط. يمكن إضافة else لحالة عدم تحقق الشرط.",
    "course": "مقدمة في البرمجة",
    "course_id": 1,
    "chapter_id": 4
  },
  "8": {
    "id": 8,
    "title": "حلقة for",
    "summary": "تكرر for مجموعة تعليمات لكل عنصر في قائمة أو نطاق أرقام.",
    "course": "مقدمة في البرمجة",
    "course_id": 1,
    "chapter_id": 4
  },
  "2": {
    "id": 2,
    "title": "إنشاء أول صفحة ويب",
    "summary": "HTML تحدد هيكل الصفحة. h1 للعناوين و p للفقرات و a للروابط.",
    "course": "تصميم المواقع HTML و CSS",
    "course_id": 2,
    "chapter_id": 2
  },
  "5": {
    "id": 5,
    "title": "النماذج والروابط",
    "summary": "form يجمع بيانات المستخدم، input يستقبل قيمة، و a مع href ينشئ رابطًا.",
    "course": "تصميم المواقع HTML و CSS",
    "course_id": 2,
    "chapter_id": 2
  },
  "9": {
    "id": 9,
    "title": "الألوان والمسافات",
    "summary": "color يحدد لون النص و padding المسافة الداخلية و margin المسافة الخارجية.",
    "course": "تصميم المواقع HTML و CSS",
    "course_id": 2,
    "chapter_id": 5
  },
  "10": {
    "id": 10,
    "title": "التصميم المتجاوب",
    "summary": "تساعد media queries و flexbox و grid في تغيير توزيع العناصر حسب عرض الشاشة.",
    "course": "تصميم المواقع HTML و CSS",
    "course_id": 2,
    "chapter_id": 5
  },
  "3": {
    "id": 3,
    "title": "أنواع البيانات",
    "summary": "البيانات قد تكون رقمية أو فئوية أو زمنية. اختيار التحليل يعتمد على نوعها.",
    "course": "تحليل البيانات",
    "course_id": 3,
    "chapter_id": 3
  },
  "6": {
    "id": 6,
    "title": "تنظيف البيانات",
    "summary": "التنظيف يعالج القيم المفقودة والصفوف المكررة والتنسيقات غير الموحدة.",
    "course": "تحليل البيانات",
    "course_id": 3,
    "chapter_id": 3
  },
  "11": {
    "id": 11,
    "title": "الدوال في JavaScript",
    "summary": "الدالة تجمع تعليمات قابلة لإعادة الاستخدام ويمكن أن تقبل parameters وتعيد قيمة.",
    "course": "JavaScript للمواقع",
    "course_id": 4,
    "chapter_id": 6
  },
  "12": {
    "id": 12,
    "title": "معالجة الأحداث",
    "summary": "addEventListener يربط حدثًا مثل click بدالة يتم استدعاؤها عند حدوثه.",
    "course": "JavaScript للمواقع",
    "course_id": 4,
    "chapter_id": 6
  },
  "13": {
    "id": 13,
    "title": "اختيار عناصر الصفحة",
    "summary": "querySelector يعيد أول عنصر يطابق محدد CSS و getElementById يختار بالمعرف.",
    "course": "JavaScript للمواقع",
    "course_id": 4,
    "chapter_id": 7
  },
  "14": {
    "id": 14,
    "title": "تحديث المحتوى",
    "summary": "textContent يغير النص داخل العنصر و classList تعدل أصناف CSS.",
    "course": "JavaScript للمواقع",
    "course_id": 4,
    "chapter_id": 7
  }
};

const id=Number(new URLSearchParams(location.search).get('id'));
const lesson=lessons[id];
const $=name=>document.getElementById(name);
if(!lesson) {
    $('lesson-title').textContent='الدرس غير موجود';
    $('lesson-summary').textContent='ارجع إلى الكورسات لاختيار درس متاح.';
} else {
    $('lesson-title').textContent=lesson.title;$('lesson-course').textContent=lesson.course;
    $('lesson-summary').textContent=lesson.summary;
    $('return-courses').href='../courses.html?view=my&course='+lesson.course_id+'&chapter='+lesson.chapter_id;
    const message=$('lesson-message'),button=$('complete-lesson');
    if(location.protocol==='file:'){
        message.textContent='بعد قراءة الدرس، ارجع إلى كورساتي واضغط إكمال الدرس لفتح تقييم الفصل.';message.hidden=false;
    } else {
        button.hidden=false;
        button.addEventListener('click',async()=>{
            button.disabled=true;
            try {
                const response=await fetch('/api/lesson-completions',{method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',body:JSON.stringify({lesson_id:id})});
                const data=await response.json();
                if(!response.ok||!data.completed)throw new Error(data.error||'تعذر حفظ الدرس.');
                message.textContent='تم إكمال الدرس. ارجع إلى كورساتي للمتابعة.';
                message.classList.remove('error');button.textContent='✓ مكتمل';
            } catch(error){message.textContent=error.message;message.classList.add('error');button.disabled=false;}
            message.hidden=false;
        });
    }
}
