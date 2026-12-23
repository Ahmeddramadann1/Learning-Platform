/* Student catalog controller. Data/API and assessment UI live in js/. */
(() => {
    'use strict';
    const U=window.CourseUtils,S=window.CourseStore,Q=window.QuizUI;
    const $=id=>document.getElementById(id);
    const list=$('course-list'), search=$('search-input'), category=$('category-filter'),
        level=$('level-filter'),sort=$('sort-order'),notice=$('demo-notice'),message=$('enroll-message');
    let view='all',ready=false;
    const pending=new Set(),openCourses=new Set(),openChapters=new Set();
    const categories=U.categories,levels=U.levels;
    const categoryIcons={programming:'Py',web:'</>',data:'▥'};
    const tabs={all:$('all-tab'),my:$('my-tab'),favorites:$('favorites-tab'),results:$('results-tab'),builder:$('builder-tab')};
    function setView(next) {
        const {learning}=S.snapshot();
        if(next==='builder'&&!learning.can_create_quiz)next='all';
        view=next;
        for(const [key,node] of Object.entries(tabs))node.setAttribute('aria-pressed',String(key===view));
        $('catalog-view').hidden=view==='builder'||view==='results';$('builder-view').hidden=view!=='builder';
        $('results-view').hidden=view!=='results';
        $('overview').hidden=view==='builder';
        $('page-kicker').textContent=view==='builder'?'إدارة التقييمات':view==='results'?'تقييماتك':view==='my'?'مسار التعلّم':view==='favorites'?'الكورسات المفضلة':'تعلّم بالوتيرة التي تناسبك';
        $('page-heading').textContent=view==='builder'?'إنشاء اختبار':view==='results'?'نتائجي':view==='my'?'كورساتي':view==='favorites'?'المفضلة':'استكشف الكورسات';
        $('page-description').textContent=view==='builder'?'أنشئ اختبارًا للفصل، حدد الإجابات الصحيحة، ووزّع الدرجات.'
            :view==='results'?'شاهد أفضل درجة لكل اختبار والمحاولات التي أجريتها.':view==='my'?'أكمل الدروس وافتح الاختبارات وتابع أفضل درجاتك.':view==='favorites'?'الكورسات التي حفظتها للرجوع إليها لاحقًا.':'اختر المجال المناسب، تابع دروسك، واختبر معرفتك بعد كل فصل.';
        if(view==='builder')Q.refreshBuilder();else if(view==='results')renderGrades();else render();
    }
    function fillCategories() {
        const selected=category.value;
        category.replaceChildren(new Option('كل المجالات',''));
        const values=[...new Set(S.snapshot().courses.map(c=>c.category))];
        values.forEach(value=>category.append(new Option(categories[value]||value,value)));
        if(values.includes(selected))category.value=selected;
    }
    function updateOverview() {
        const {courses,learning}=S.snapshot(),enrolled=courses.filter(c=>c.enrolled);
        $('stat-courses').textContent=courses.length;
        $('stat-enrolled').textContent=enrolled.length;$('my-count').textContent=enrolled.length;
        $('favorites-count').textContent=courses.filter(c=>c.is_favorite).length;
        const chapters=new Set(enrolled.flatMap(c=>c.chapters.map(ch=>ch.id)));
        $('stat-assessments').textContent=learning.quizzes.filter(q=>chapters.has(q.chapter_id)&&U.passed(q.best_score,q.max_score)).length;
        tabs.builder.hidden=!learning.can_create_quiz;
        if(S.snapshot().offline) {
            notice.hidden=false;
            notice.textContent='وضع تجربة محلية — بيانات ودرجات تجريبية فقط.'+
                (S.snapshot().storageAvailable?'':' التخزين المحلي غير متاح؛ قد لا تُحفظ التغييرات بعد إغلاق الصفحة.');
        } else if(document.body.dataset.preview==='true') {
            notice.hidden=false;notice.textContent='تجربة Python + SQLite محلية — حساب تجريبي وصلاحيات اختبارية؛ ليست حسابات أو درجات حقيقية.';
        } else if(learning.unavailable||!learning.progress_available) {
            notice.hidden=false;notice.textContent='خدمة التقدم أو الاختبارات لم تُربط بعد؛ الاختبارات لن تُفتح حتى تكتمل عملية الربط.';
        } else notice.hidden=true;
    }
    function metric(label,count) {
        const node=U.el('span','metric');node.append(U.el('strong','',count),' '+label);return node;
    }
    function makeCard(c,learning) {
        const complete=new Set(learning.completed_lesson_ids),quizzes=new Map(learning.quizzes.map(q=>[q.chapter_id,q]));
        const progress=U.progress(c,complete);
        const card=U.el('article','course-card'),main=U.el('div','course-card-main');
        const top=U.el('div','card-top'),icon=U.el('div','card-icon',categoryIcons[c.category]||'•');
        icon.dataset.category=c.category;icon.setAttribute('aria-hidden','true');
        const tags=U.el('div','card-tags');
        tags.append(U.el('span','tag',categories[c.category]||c.category),U.el('span','tag',levels[c.level]||c.level),U.el('span','tag free','مجاني'));
        const favorite=U.button(c.is_favorite?'♥':'♡','favorite-button',()=>toggleFavorite(c.id,c.is_favorite),pending.has('favorite'+c.id));
        favorite.setAttribute('aria-pressed',String(!!c.is_favorite));
        favorite.setAttribute('aria-label',(c.is_favorite?'إزالة من المفضلة: ':'إضافة للمفضلة: ')+c.title);
        favorite.title=c.is_favorite?'إزالة من المفضلة':'إضافة للمفضلة';
        top.append(icon,tags,favorite);
        const metrics=U.el('div','course-metrics');
        metrics.append(metric('فصول',c.chapters.length),metric('دروس',progress.total),
                       metric('اختبارات',c.chapters.filter(ch=>quizzes.has(ch.id)).length));
        main.append(top,U.el('h3','',c.title),U.el('p','course-description',c.description||'لا يوجد وصف للكورس حاليًا.'),metrics);
        if(c.enrolled&&learning.progress_available) {
            const p=U.el('div','course-progress'),row=U.el('div','progress-label');
            row.append(U.el('span','',progress.count+' من '+progress.total+' دروس مكتملة'),U.el('strong','',progress.percent+'%'));
            const bar=U.el('progress');bar.max=100;bar.value=progress.percent;bar.setAttribute('aria-label','نسبة إكمال الدروس');
            p.append(row,bar);main.append(p);
        }
        const actions=U.el('div','course-actions'),busy=pending.has('course'+c.id);
        if(c.enrolled) {
            actions.append(U.button('تم التسجيل ✓','primary-button status-button',()=>{},true));
            if(view==='my')actions.append(U.button(busy?'جاري الإلغاء...':'إلغاء التسجيل','danger-button',()=>{
                if(window.confirm('هل تريد إلغاء تسجيلك في هذا الكورس؟ ستظل درجات الاختبارات محفوظة.'))mutateEnrollment(c.id,true);
            },busy));
            else actions.append(U.button('كورساتي','secondary-button',()=>setView('my')));
        } else actions.append(U.button(busy?'جاري التسجيل...':'التسجيل في الكورس','primary-button',()=>mutateEnrollment(c.id,false),busy));
        main.append(actions);card.append(main);
        const details=U.el('details','course-content');
        details.open=openCourses.has(c.id);
        const detailSummary=U.el('summary','','عرض المحتوى ('+c.chapters.length+' فصل)');
        details.append(detailSummary);
        const chapters=U.el('div','chapter-list');
        if(!c.chapters.length)chapters.append(U.el('p','','لا توجد فصول حاليًا.'));
        for(const ch of c.chapters) {
            const section=U.el('details','chapter');section.open=openChapters.has(ch.id);
            const summary=U.el('summary'),count=ch.lessons.filter(l=>complete.has(l.id)).length;
            summary.append(U.el('span','chapter-title',ch.title),U.el('span','chapter-progress',count+'/'+ch.lessons.length+' دروس'));
            section.append(summary);
            if(!ch.lessons.length)section.append(U.el('p','','لا توجد دروس حاليًا.'));
            for(const lesson of ch.lessons) {
                const row=U.el('div','lesson-row'),link=U.el('a','',lesson.title);
                link.href=(S.snapshot().offline?'demo/lesson.html?id=':'lesson.html?id=')+encodeURIComponent(lesson.id);
                row.append(link);
                if(c.enrolled&&learning.progress_available) {
                    if(complete.has(lesson.id))row.append(U.el('span','lesson-done','✓ مكتمل'));
                    else if(learning.can_mark_complete) row.append(U.button('إكمال الدرس','small-button',()=>markComplete(lesson.id),pending.has('lesson'+lesson.id)));
                }
                section.append(row);
            }
            const quiz=quizzes.get(ch.id);
            const quizRow=U.el('div','quiz-row'),info=U.el('div','quiz-summary');
            if(!quiz) {
                info.append(U.el('strong','','اختبار الفصل'),U.el('small','','لم يُنشر اختبار لهذا الفصل بعد.'));
                quizRow.append(info);
            } else {
                const unlocked=c.enrolled&&learning.progress_available&&U.chapterReady(ch,complete);
                info.append(U.el('strong','',quiz.title));
                let hint=quiz.question_count+' أسئلة · '+quiz.max_score+' درجة';
                if(quiz.attempts)hint+=' · أفضل درجة '+quiz.best_score+'/'+quiz.max_score+' ('+quiz.attempts+' محاولة)';
                info.append(U.el('small','',hint));
                if(!unlocked)info.append(U.el('small','',!c.enrolled?'سجّل في الكورس لفتح الاختبار':!learning.progress_available?'بانتظار ربط خدمة التقدم':'أكمل جميع دروس الفصل أولًا'));
                quizRow.append(info,U.button(unlocked?(quiz.attempts?'إعادة الاختبار':'ابدأ الاختبار'):'اختبار مقفل',
                    unlocked?'primary-button':'small-button',()=>Q.openQuiz(quiz.id),!unlocked));
            }
            section.append(quizRow);
            section.addEventListener('toggle',()=>{if(!section.isConnected)return;section.open?openChapters.add(ch.id):openChapters.delete(ch.id);});
            chapters.append(section);
        }
        details.append(chapters);
        details.addEventListener('toggle',()=>{if(!details.isConnected)return;details.open?openCourses.add(c.id):openCourses.delete(c.id);});
        card.append(details);return card;
    }
    function render() {
        if(!ready)return;
        updateOverview();
        if(view==='builder'||view==='results')return;
        const {courses,learning}=S.snapshot();
        // Capture native detail state before rebuilding cards.
        const results=U.filteredCourses(view==='favorites'?courses.filter(c=>c.is_favorite):courses,{keyword:search.value,category:category.value,level:level.value,sort:sort.value,mine:view==='my'});
        $('result-heading').textContent=view==='my'?'الكورسات المسجل فيها':view==='favorites'?'الكورسات المفضلة':'الكورسات المتاحة';
        $('result-count').textContent=results.length+' كورس';
        $('course-status').textContent='';
        list.replaceChildren();
        if(!results.length) {
            const empty=U.el('div','empty-state');
            const noEnrollment=view==='my'&&!courses.some(c=>c.enrolled);
            const noFavorites=view==='favorites'&&!courses.some(c=>c.is_favorite);
            empty.append(U.el('h3','',noEnrollment?'ابدأ رحلة تعلّمك':noFavorites?'لا توجد كورسات مفضلة':'لا توجد نتائج مطابقة'),
              U.el('p','',noEnrollment?'سجّل في أي كورس مجاني حتى يظهر هنا.':noFavorites?'اضغط على زر القلب في أي كورس لحفظه هنا.':'جرّب كلمة بحث أخرى أو امسح الفلاتر.'));
            empty.append(U.button((noEnrollment||noFavorites)?'استكشف الكورسات':'مسح الفلاتر','secondary-button',()=>{
                clearFilters();if(noEnrollment||noFavorites)setView('all');
            }));
            list.append(empty);
        } else for(const c of results)list.append(makeCard(c,learning));
    }
    function renderGrades() {
        const {courses,learning}=S.snapshot();
        const gradeList=$('grade-list'),attemptList=$('attempt-list');
        const labels=new Map(courses.flatMap(c=>c.chapters.map(ch=>[ch.id,c.title+' · '+ch.title])));
        const gradeMap=new Map(learning.quizzes.map(q=>[q.id,q]));
        const attempted=learning.quizzes.filter(q=>q.attempts>0);
        $('grade-count').textContent=attempted.length+' اختبار';
        gradeList.replaceChildren();attemptList.replaceChildren();
        if(!attempted.length) {
            const empty=U.el('div','empty-state');
            empty.append(U.el('h3','','لا توجد درجات بعد'),U.el('p','','أكمل فصلًا وحل اختباره لتظهر نتائجك هنا.'),
                         U.button('الذهاب إلى كورساتي','secondary-button',()=>setView('my')));
            gradeList.append(empty);
        } else for(const q of attempted) {
            const box=U.el('article','grade-card');
            const top=U.el('div','grade-top');
            top.append(U.el('strong','',q.title),U.el('span','tag '+(U.passed(q.best_score,q.max_score)?'enrolled':''),
                          U.passed(q.best_score,q.max_score)?'مجتاز':'لم يجتز بعد'));
            box.append(top,U.el('p','grade-subtitle',labels.get(q.chapter_id)||'اختبار فصل'));
            box.append(U.el('div','grade-score',q.best_score+' / '+q.max_score),
                       U.el('p','grade-subtitle',Math.round(q.best_score/q.max_score*100)+'% · '+q.attempts+' محاولة'));
            gradeList.append(box);
        }
        const attempts=learning.recent_attempts||[];
        if(!attempts.length)attemptList.append(U.el('p','grade-subtitle','ستظهر محاولاتك بعد أول اختبار.'));
        for(const a of attempts) {
            const row=U.el('div','attempt-row'),q=gradeMap.get(a.quiz_id),left=U.el('div');
            let date='';
            if(a.submitted_at) {
                const value=new Date(a.submitted_at.includes('T')?a.submitted_at:a.submitted_at.replace(' ','T')+'Z');
                if(!Number.isNaN(value.getTime()))date=value.toLocaleString('ar-EG',{dateStyle:'medium',timeStyle:'short'});
            }
            left.append(U.el('strong','',q?.title||'اختبار'),U.el('small','',date+' · '+a.correct_count+'/'+a.question_count+' إجابات صحيحة'));
            row.append(left,U.el('strong','',a.score+'/'+a.max_score));attemptList.append(row);
        }
    }
    function clearFilters() {search.value=category.value=level.value='';sort.value='default';render();}
    async function mutateEnrollment(id,remove) {
        const key='course'+id;if(pending.has(key))return;
        pending.add(key);U.status(message,'');render();
        try {
            await S.enroll(id,remove);
            if(!remove)openCourses.add(id);
            U.status(message,remove?'تم إلغاء التسجيل. درجاتك محفوظة.':'تم التسجيل بنجاح. يمكنك الآن بدء الدروس والاختبارات.');
        } catch(error) {U.status(message,error.message,true);}
        finally{pending.delete(key);render();}
    }
    async function toggleFavorite(id,remove) {
        const key='favorite'+id;if(pending.has(key))return;
        pending.add(key);U.status(message,'');render();
        try {
            await S.favorite(id,remove);
            U.status(message,remove?'تمت إزالة الكورس من المفضلة.':'تمت إضافة الكورس للمفضلة.');
        } catch(error) {U.status(message,error.message,true);}
        finally{pending.delete(key);render();}
    }
    async function markComplete(id) {
        const key='lesson'+id;if(pending.has(key))return;
        pending.add(key);U.status(message,'');render();
        try {
            await S.completeLesson(id);
            U.status(message,'تم إكمال الدرس. يظهر اختبار الفصل عند إكمال جميع دروسه.');
        } catch(error) {U.status(message,error.message,true);}
        finally{pending.delete(key);render();}
    }
    async function refresh() {
        await S.refresh();fillCategories();updateOverview();
        if(view==='builder')Q.refreshBuilder();else if(view==='results')renderGrades();else render();
    }
    async function boot() {
        Q.init(refresh);
        for(const [key,node] of Object.entries(tabs))node.addEventListener('click',()=>setView(key));
        $('course-search').addEventListener('submit',e=>{e.preventDefault();render();});
        search.addEventListener('input',render);
        [category,level,sort].forEach(node=>node.addEventListener('change',render));
        $('reset-filters').addEventListener('click',clearFilters);
        $('course-status').textContent='جاري تحميل الكورسات...';
        try {
            await S.refresh();ready=true;fillCategories();updateOverview();
            const params=new URLSearchParams(window.location.search);
            const courseId=Number(params.get('course')),chapterId=Number(params.get('chapter'));
            if(courseId>0)openCourses.add(courseId);if(chapterId>0)openChapters.add(chapterId);
            setView(['my','favorites','results'].includes(params.get('view'))?params.get('view'):'all');
        } catch(err) {
            $('course-status').classList.add('error');
            $('course-status').textContent=err.status===401?'سجّل الدخول أولًا.':err.message||'تعذر تحميل الكورسات.';
        }
    }
    boot();
})();
