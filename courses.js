const courseList = document.getElementById('course-list');
const statusText = document.getElementById('course-status');
const searchForm = document.getElementById('course-search');
const searchInput = document.getElementById('search-input');
let courses = [];
let myCoursesOnly = false;
const offline = window.location.protocol === 'file:';
const enrollStorageKey = 'learning-platform-team-enrollment-v1';
const enrollmentMessage = document.getElementById('enroll-message');
const allTab = document.getElementById('all-tab');
const myTab = document.getElementById('my-tab');
let localEnrollments = [];
let localStorageAvailable = true;
const pendingEnrollments = new Set();
const categoryFilter = document.getElementById('category-filter');
const levelFilter = document.getElementById('level-filter');
const sortOrder = document.getElementById('sort-order');
const categories = {programming:'البرمجة',web:'تطوير المواقع',data:'تحليل البيانات',uncategorized:'غير مصنف'};
const levels = {beginner:'مبتدئ',intermediate:'متوسط',advanced:'متقدم',unspecified:'غير محدد'};
function fillCategories() {
    const previous = categoryFilter.value;
    categoryFilter.replaceChildren(new Option('كل المجالات',''));
    const values = [...new Set(courses.map(c => c.category || 'uncategorized'))];
    values.forEach(value => categoryFilter.append(new Option(categories[value] || value,value)));
    if (values.includes(previous)) categoryFilter.value = previous;
}
[categoryFilter, levelFilter, sortOrder].forEach(node => node.addEventListener('change', searchCourses));
document.getElementById('reset-filters').addEventListener('click', () => {
    searchInput.value = categoryFilter.value = levelFilter.value = '';
    sortOrder.value = 'default';
    searchCourses();
});
try {
    if (offline) {
        const stored = JSON.parse(localStorage.getItem(enrollStorageKey) || '[]');
        if (Array.isArray(stored)) localEnrollments = stored.filter(Number.isInteger);
    }
} catch { localStorageAvailable = false; }

function setView(mine) {
    myCoursesOnly = mine;
    allTab.setAttribute('aria-pressed', String(!mine));
    myTab.setAttribute('aria-pressed', String(mine));
    document.getElementById('page-heading').textContent = mine ? 'كورساتي' : 'الكورسات';
    searchCourses();
}
allTab.addEventListener('click', () => setView(false));
myTab.addEventListener('click', () => setView(true));

async function enrollCourse(course) {
    if (course.enrolled || pendingEnrollments.has(course.id)) return;
    pendingEnrollments.add(course.id);
    searchCourses();
    enrollmentMessage.textContent = '';
    try {
        if (offline) {
            localEnrollments = [...new Set([...localEnrollments, course.id])];
            try { localStorage.setItem(enrollStorageKey, JSON.stringify(localEnrollments)); }
            catch { localStorageAvailable = false; }
        } else {
            const response = await fetch('/api/enrollments', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                credentials: 'same-origin',
                body: JSON.stringify({course_id: course.id})
            });
            if (response.status === 401) {
                location.assign('/login.html');
                return;
            }
            const data = await response.json();
            if (!response.ok && !(response.status === 409 && data.code === 'already_enrolled')) {
                throw new Error(data.error || 'تعذر التسجيل.');
            }
        }
        course.enrolled = true;
        enrollmentMessage.textContent = offline && !localStorageAvailable
            ? 'تم التسجيل للتجربة الحالية؛ التخزين المحلي غير متاح.'
            : 'تم التسجيل في الكورس بنجاح.';
    } catch (error) {
        enrollmentMessage.textContent = error.message || 'تعذر التسجيل.';
    } finally {
        pendingEnrollments.delete(course.id);
        searchCourses();
    }
}

async function unenrollCourse(course) {
    if (!course.enrolled || pendingEnrollments.has(course.id)) return;
    pendingEnrollments.add(course.id);
    searchCourses();
    enrollmentMessage.textContent = '';
    try {
        if (offline) {
            localEnrollments = localEnrollments.filter(id => id !== course.id);
            try { localStorage.setItem(enrollStorageKey, JSON.stringify(localEnrollments)); }
            catch { localStorageAvailable = false; }
        } else {
            const response = await fetch('/api/unenrollments', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                credentials: 'same-origin',
                body: JSON.stringify({course_id: course.id})
            });
            if (response.status === 401) {
                location.assign('/login.html');
                return;
            }
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || 'تعذر إلغاء التسجيل.');
        }
        course.enrolled = false;
        enrollmentMessage.textContent = 'تم إلغاء التسجيل. بيانات التقدم والمفضلة محفوظة.';
    } catch (error) {
        enrollmentMessage.textContent = error.message || 'تعذر إلغاء التسجيل.';
    } finally {
        pendingEnrollments.delete(course.id);
        searchCourses();
    }
}

function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
}

function courseProgress(course) {
    const box = element('div', 'course-progress');
    box.style.cssText = 'margin: 0 4% 18px; color: #18685D;';

    const label = element('div', 'progress-label');
    label.style.cssText = 'display: flex; justify-content: space-between; gap: 8px; flex-wrap: wrap;';
    const count = course.completed_lessons + ' من ' + course.total_lessons;
    const text = course.total_lessons ? 'الدروس المكتملة: ' + count : 'لا توجد دروس بعد';
    const percent = element('strong', '', course.progress_percent + '%');
    percent.dir = 'ltr';
    label.append(element('span', '', text), percent);

    const bar = element('progress', 'progress-bar');
    bar.max = 100;
    bar.value = course.progress_percent;
    bar.setAttribute('aria-label', 'نسبة إنجاز كورس ' + course.title);
    bar.style.cssText = 'display: block; width: 100%; height: 16px; margin-top: 6px; accent-color: #18685D;';
    box.append(label, bar);
    return box;
}

function favoriteButton(course) {
    const button = element('button', 'course-favorite');
    button.type = 'button';
    button.style.cssText = 'flex:0 0 44px; height:44px; border-radius:50%; cursor:pointer; font:26px Arial; padding:0;';
    button.setAttribute('aria-label', 'المفضلة: ' + course.title);

    function update() {
        const saved = course.is_favorite;
        button.textContent = saved ? '♥' : '♡';
        button.title = saved ? 'إزالة من المفضلة' : 'إضافة إلى المفضلة';
        button.setAttribute('aria-pressed', String(saved));
        button.style.background = saved ? '#FFF0F2' : '#F4FAF9';
        button.style.color = saved ? '#B52247' : '#18685D';
        button.style.border = saved ? '1px solid #F6C6D0' : '1px solid #C6DFDA';
        button.disabled = Boolean(course.savingFavorite);
    }

    button.addEventListener('click', async event => {
        event.preventDefault();
        event.stopPropagation();
        if (course.savingFavorite) return;
        course.savingFavorite = true;
        update();
        statusText.textContent = '';
        const add = !course.is_favorite;
        try {
            const response = await fetch('/api/favorites/' + (add ? 'add' : 'remove'), {
                method: 'POST',
                body: new URLSearchParams({course_id: course.id})
            });
            if (response.status === 401) {
                window.location.assign('/login.html');
                return;
            }
            if (!response.ok || !(await response.json()).success) {
                throw new Error('Favorite update failed');
            }
            course.is_favorite = add;
        } catch (error) {
            statusText.textContent = 'تعذر تحديث المفضلة. حاول مرة أخرى.';
        } finally {
            course.savingFavorite = false;
            // Search can replace the card while the request is in progress.
            if (button.isConnected) update();
            else searchCourses();
        }
    });
    update();
    return button;
}

function renderCourses(items) {
    courseList.replaceChildren();
    document.getElementById('result-count').textContent = items.length + ' كورسات';
    document.getElementById('my-count').textContent = courses.filter(c => c.enrolled).length;
    statusText.textContent = items.length ? '' : (
        myCoursesOnly && !courses.some(c => c.enrolled)
            ? 'لم تسجل في أي كورس حتى الآن' : 'لا توجد كورسات مطابقة للبحث');

    for (const course of items) {
        const card = element('details', 'courses-card');
        card.open = true;
        const heading = element('summary', 'courses-card-heading');
        heading.append(element('span', 'courses-arrow'));
        heading.append(element('span', 'courses-course-title', course.title));
        heading.append(element('span', 'courses-free', 'مجاني'));
        if (typeof course.is_favorite === 'boolean') {
            heading.append(favoriteButton(course));
        }
        card.append(heading);
        const metadata = element('p', 'course-metadata',
            (categories[course.category] || course.category || 'غير مصنف') + ' · ' +
            (levels[course.level] || course.level || 'غير محدد'));
        card.append(metadata);
        if (course.description) card.append(element('p','course-metadata',course.description));
        const actions = element('div', 'courses-enrollment-actions');
        const enroll = element('button', 'courses-enroll',
            course.enrolled ? 'تم التسجيل ✓' : pendingEnrollments.has(course.id) ? 'جاري التسجيل...' : 'التسجيل في الكورس');
        enroll.type = 'button';
        enroll.disabled = course.enrolled || pendingEnrollments.has(course.id);
        enroll.addEventListener('click', () => enrollCourse(course));
        actions.append(enroll);
        if (course.enrolled && myCoursesOnly) {
            const remove = element('button','courses-unenroll','إلغاء التسجيل');
            remove.type = 'button';
            remove.disabled = pendingEnrollments.has(course.id);
            remove.addEventListener('click', () => {
                if (window.confirm('هل تريد إلغاء التسجيل؟')) unenrollCourse(course);
            });
            actions.append(remove);
        }
        card.append(actions);
        if (Number.isFinite(course.progress_percent)) {
            card.append(courseProgress(course));
        }

        const chapters = element('div', 'courses-chapters');
        if (!course.chapters.length) {
            chapters.append(element('p', 'courses-empty', 'لا توجد فصول حاليًا'));
        }
        for (const chapter of course.chapters) {
            const section = element('details', 'courses-chapter');
            section.open = true;
            const title = element('summary', 'courses-chapter-heading');
            title.append(element('span', 'courses-arrow'));
            title.append(element('span', '', chapter.title));
            section.append(title);

            if (!chapter.lessons.length) {
                section.append(element('p', 'courses-empty', 'لا توجد دروس حاليًا'));
            }
            for (const lesson of chapter.lessons) {
                const link = element('a', 'courses-lesson');
                link.href = 'lesson.html?id=' + encodeURIComponent(lesson.id);
                const play = element('span', 'courses-play', '▶');
                play.setAttribute('aria-hidden', 'true');
                link.append(play, element('span', '', lesson.title));
                section.append(link);
            }
            chapters.append(section);
        }
        card.append(chapters);
        courseList.append(card);
    }
}

function normalize(text) {
    return String(text ?? '').toLowerCase().trim()
        .replace(/[أإآ]/g, 'ا')
        .replace(/[\u064B-\u065F\u0670]/g, '');
}

function searchCourses() {
    const keyword = normalize(searchInput.value);
    const results = courses.filter(course =>
        (!myCoursesOnly || course.enrolled) &&
        (!categoryFilter.value || (course.category || 'uncategorized') === categoryFilter.value) &&
        (!levelFilter.value || (course.level || 'unspecified') === levelFilter.value) &&
        [course.title, course.description, categories[course.category],
         ...course.chapters.flatMap(ch => [ch.title, ...ch.lessons.map(l => l.title)])]
            .some(value => normalize(value).includes(keyword))
    );
    if (sortOrder.value === 'asc' || sortOrder.value === 'desc') {
        results.sort((a,b) => a.title.localeCompare(b.title,'ar') * (sortOrder.value === 'asc' ? 1 : -1));
    }
    renderCourses(results);
}

searchForm.addEventListener('submit', event => {
    event.preventDefault();
    searchCourses();
});

searchInput.addEventListener('input', searchCourses);

async function loadCourses() {
    statusText.textContent = 'جاري تحميل الكورسات...';
    searchInput.disabled = true;
    searchForm.querySelector('button').disabled = true;
    try {
        const response = await fetch('/api/courses');
        if (!response.ok) throw new Error('Could not load courses');
        courses = await response.json();
        fillCategories();
        setView(new URLSearchParams(window.location.search).get('view') === 'my' || myCoursesOnly);
        searchInput.disabled = false;
        searchForm.querySelector('button').disabled = false;
    } catch (error) {
        statusText.textContent = 'تعذر تحميل الكورسات. تأكد من تشغيل السيرفر.';
        statusText.classList.add('courses-error');
    }
}

// Sample data for local testing only. The integrated site uses SQLite.
const demoCourses = [
    {
        id: 1,
        title: "مقدمة في البرمجة", category: "programming", level: "beginner", description: "تعلم أساسيات البرمجة باستخدام بايثون.",
        chapters: [{
            id: 1,
            title: "أساسيات بايثون",
            lessons: [{id: 1, title: "المتغيرات في بايثون"}]
        }]
    },
    {
        id: 2,
        title: "تصميم المواقع HTML و CSS", category: "web", level: "beginner", description: "تعلم هيكل صفحات الويب وتصميمها.",
        chapters: [{
            id: 2,
            title: "أساسيات HTML",
            lessons: [{id: 2, title: "إنشاء أول صفحة ويب"}]
        }]
    },
    {
        id: 3,
        title: "تحليل البيانات", category: "data", level: "intermediate", description: "مقدمة في أنواع البيانات وتنظيفها.",
        chapters: [{
            id: 3,
            title: "مقدمة في تحليل البيانات",
            lessons: [{id: 3, title: "أنواع البيانات"}]
        }]
    }
];

if (offline) {
    courses = demoCourses.map(course => ({...course, enrolled: localEnrollments.includes(course.id)}));
    fillCategories();
    setView(new URLSearchParams(window.location.search).get('view') === 'my');
} else {
    loadCourses();
    // Refresh progress when Back restores a cached page after a lesson.
    window.addEventListener('pageshow', event => {
        if (event.persisted) loadCourses();
    });
}
