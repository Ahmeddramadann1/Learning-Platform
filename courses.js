const courseList = document.getElementById('course-list');
const statusText = document.getElementById('course-status');
const searchForm = document.getElementById('course-search');
const searchInput = document.getElementById('search-input');
let courses = [];

function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
}

function renderCourses(items) {
    courseList.replaceChildren();
    statusText.textContent = items.length ? '' : 'لا توجد كورسات مطابقة للبحث';

    for (const course of items) {
        const card = element('details', 'courses-card');
        card.open = true;
        const heading = element('summary', 'courses-card-heading');
        heading.append(element('span', 'courses-arrow'));
        heading.append(element('span', 'courses-course-title', course.title));
        heading.append(element('span', 'courses-free', 'مجاني'));
        card.append(heading);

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
    return text.toLowerCase().trim()
        .replace(/[أإآ]/g, 'ا')
        .replace(/[\u064B-\u065F\u0670]/g, '');
}

function searchCourses() {
    const keyword = normalize(searchInput.value);
    const results = courses.filter(course =>
        normalize(course.title).includes(keyword) ||
        course.chapters.some(chapter =>
            normalize(chapter.title).includes(keyword) ||
            chapter.lessons.some(lesson =>
                normalize(lesson.title).includes(keyword)
            )
        )
    );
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
        renderCourses(courses);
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
        title: "مقدمة في البرمجة",
        chapters: [{
            id: 1,
            title: "أساسيات بايثون",
            lessons: [{id: 1, title: "المتغيرات في بايثون"}]
        }]
    },
    {
        id: 2,
        title: "تصميم المواقع HTML و CSS",
        chapters: [{
            id: 2,
            title: "أساسيات HTML",
            lessons: [{id: 2, title: "إنشاء أول صفحة ويب"}]
        }]
    },
    {
        id: 3,
        title: "تحليل البيانات",
        chapters: [{
            id: 3,
            title: "مقدمة في تحليل البيانات",
            lessons: [{id: 3, title: "أنواع البيانات"}]
        }]
    }
];

if (window.location.protocol === 'file:' ||
    new URLSearchParams(window.location.search).get('demo') === '1') {
    courses = demoCourses;
    renderCourses(courses);
} else {
    loadCourses();
}
