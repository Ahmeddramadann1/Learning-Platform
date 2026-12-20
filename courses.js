/* Catalog controller: data access and presentation helpers are separate modules. */
(() => {
    'use strict';
    const U=window.CourseUtils,S=window.CourseStore;
    const $=id=>document.getElementById(id);
    const list=$('course-list'),search=$('search-input'),category=$('category-filter'),
        level=$('level-filter'),sort=$('sort-order'),notice=$('demo-notice'),message=$('enroll-message');
    let view='all',ready=false;
    const pending=new Set(),openCourses=new Set(),openChapters=new Set();
    const categories=U.categories,levels=U.levels,categoryIcons={programming:'Py',web:'</>',data:'▥'};
    const tabs={all:$('all-tab'),my:$('my-tab')};
    function setView(next) {
        view=next==='my'?'my':'all';
        for(const [key,node] of Object.entries(tabs))node.setAttribute('aria-pressed',String(key===view));
        $('page-kicker').textContent=view==='my'?'مسار التعلّم':'تعلّم بالوتيرة التي تناسبك';
        $('page-heading').textContent=view==='my'?'كورساتي':'استكشف الكورسات';
        $('page-description').textContent=view==='my'?'تابع دروسك ونسبة إنجازك.':'اختر المجال المناسب وتابع دروسك ونسبة إنجازك.';
        render();
    }
    function fillCategories() {
        const selected=category.value;
        category.replaceChildren(new Option('كل المجالات',''));
        const values=[...new Set(S.snapshot().courses.map(c=>c.category))];
        values.forEach(value=>category.append(new Option(categories[value]||value,value)));
        if(values.includes(selected))category.value=selected;
    }
    function updateOverview() {
        const {courses,completed,offline,storageAvailable}=S.snapshot(),enrolled=courses.filter(c=>c.enrolled);
        $('stat-courses').textContent=courses.length;
        $('stat-enrolled').textContent=enrolled.length;$('my-count').textContent=enrolled.length;
        $('stat-lessons').textContent=new Set(completed).size;
        notice.hidden=!offline;
        if(offline)notice.textContent='وضع تجربة محلية — بيانات تجريبية فقط.'+
            (storageAvailable?'':' التخزين المحلي غير متاح؛ قد لا تُحفظ التغييرات.');
    }
    function metric(label,count) {
        const node=U.el('span','metric');node.append(U.el('strong','',count),' '+label);return node;
    }
    function makeCard(c,completed) {
        const progress=U.progress(c,completed);
        const card=U.el('article','course-card'),main=U.el('div','course-card-main');
        const top=U.el('div','card-top'),icon=U.el('div','card-icon',categoryIcons[c.category]||'•');
        icon.dataset.category=c.category;icon.setAttribute('aria-hidden','true');
        const tags=U.el('div','card-tags');
        tags.append(U.el('span','tag',categories[c.category]||c.category),U.el('span','tag',levels[c.level]||c.level),U.el('span','tag free','مجاني'));
        const favorite=U.button(c.is_favorite?'♥':'♡','favorite-button',()=>mutateFavorite(c),pending.has('favorite'+c.id));
        favorite.setAttribute('aria-label',c.is_favorite?'إزالة من المفضلة':'إضافة إلى المفضلة');
        favorite.setAttribute('aria-pressed',String(!!c.is_favorite));
        top.append(icon,tags,favorite);
        const metrics=U.el('div','course-metrics');
        metrics.append(metric('فصول',c.chapters.length),metric('دروس',progress.total));
        main.append(top,U.el('h3','',c.title),U.el('p','course-description',c.description||'لا يوجد وصف للكورس حاليًا.'),metrics);
        if(progress.total) {
            const p=U.el('div','course-progress'),row=U.el('div','progress-label');
            row.append(U.el('span','',progress.count+' من '+progress.total+' دروس مكتملة'),U.el('strong','',progress.percent+'%'));
            const bar=U.el('progress');bar.max=100;bar.value=progress.percent;bar.setAttribute('aria-label','نسبة إكمال الدروس');
            p.append(row,bar);main.append(p);
        }
        const actions=U.el('div','course-actions'),busy=pending.has('course'+c.id);
        if(c.enrolled) {
            actions.append(U.button('تم التسجيل ✓','primary-button status-button',()=>{},true));
            if(view==='my')actions.append(U.button(busy?'جاري الإلغاء...':'إلغاء التسجيل','danger-button',()=>{
                if(window.confirm('هل تريد إلغاء تسجيلك؟ سيظل التقدم محفوظًا.'))mutateEnrollment(c.id,true);
            },busy));
            else actions.append(U.button('كورساتي','secondary-button',()=>setView('my')));
        } else actions.append(U.button(busy?'جاري التسجيل...':'التسجيل في الكورس','primary-button',()=>mutateEnrollment(c.id,false),busy));
        main.append(actions);card.append(main);
        const details=U.el('details','course-content');details.open=openCourses.has(c.id);
        details.append(U.el('summary','','عرض المحتوى ('+c.chapters.length+' فصل)'));
        const chapters=U.el('div','chapter-list');
        if(!c.chapters.length)chapters.append(U.el('p','','لا توجد فصول حاليًا.'));
        for(const ch of c.chapters) {
            const section=U.el('details','chapter');section.open=openChapters.has(ch.id);
            const summary=U.el('summary'),count=ch.lessons.filter(l=>completed.has(l.id)).length;
            summary.append(U.el('span','chapter-title',ch.title),U.el('span','chapter-progress',count+'/'+ch.lessons.length+' دروس'));
            section.append(summary);
            if(!ch.lessons.length)section.append(U.el('p','','لا توجد دروس حاليًا.'));
            for(const lesson of ch.lessons) {
                const row=U.el('div','lesson-row'),link=U.el('a','',lesson.title);
                link.href=(S.snapshot().offline?'demo/lesson.html?id=':'lesson.html?id=')+encodeURIComponent(lesson.id);
                row.append(link);
                if(completed.has(lesson.id))row.append(U.el('span','lesson-done','✓ مكتمل'));
                else if(c.enrolled)row.append(U.button('إكمال الدرس','small-button',()=>markComplete(lesson.id),pending.has('lesson'+lesson.id)));
                section.append(row);
            }
            section.addEventListener('toggle',()=>{if(section.isConnected)section.open?openChapters.add(ch.id):openChapters.delete(ch.id);});
            chapters.append(section);
        }
        details.append(chapters);
        details.addEventListener('toggle',()=>{if(details.isConnected)details.open?openCourses.add(c.id):openCourses.delete(c.id);});
        card.append(details);return card;
    }
    function render() {
        if(!ready)return;
        updateOverview();
        const {courses,completed}=S.snapshot();
        const results=U.filteredCourses(courses,{keyword:search.value,category:category.value,level:level.value,sort:sort.value,mine:view==='my'});
        $('result-heading').textContent=view==='my'?'الكورسات المسجل فيها':'الكورسات المتاحة';
        $('result-count').textContent=results.length+' كورس';$('course-status').textContent='';
        list.replaceChildren();
        if(!results.length) {
            const empty=U.el('div','empty-state'),noEnrollment=view==='my'&&!courses.some(c=>c.enrolled);
            empty.append(U.el('h3','',noEnrollment?'ابدأ رحلة تعلّمك':'لا توجد نتائج مطابقة'),
                U.el('p','',noEnrollment?'سجّل في أي كورس مجاني حتى يظهر هنا.':'جرّب كلمة بحث أخرى أو امسح الفلاتر.'),
                U.button(noEnrollment?'استكشف الكورسات':'مسح الفلاتر','secondary-button',()=>{clearFilters();if(noEnrollment)setView('all');}));
            list.append(empty);
        } else for(const c of results)list.append(makeCard(c,new Set(completed)));
    }
    function clearFilters() {search.value=category.value=level.value='';sort.value='default';render();}
    async function mutateEnrollment(id,remove) {
        const key='course'+id;if(pending.has(key))return;
        pending.add(key);U.status(message,'');render();
        try {
            await S.enroll(id,remove);if(!remove)openCourses.add(id);
            U.status(message,remove?'تم إلغاء التسجيل. تقدمك ومفضلتك محفوظان.':'تم التسجيل بنجاح.');
        } catch(e){U.status(message,e.message,true);}
        finally{pending.delete(key);render();}
    }
    async function mutateFavorite(c) {
        const key='favorite'+c.id;if(pending.has(key))return;
        pending.add(key);U.status(message,'');render();
        try {await S.favorite(c.id,c.is_favorite);U.status(message,c.is_favorite?'تمت الإزالة من المفضلة.':'تمت الإضافة للمفضلة.');}
        catch(e){U.status(message,e.message,true);}
        finally{pending.delete(key);render();}
    }
    async function markComplete(id) {
        const key='lesson'+id;if(pending.has(key))return;
        pending.add(key);U.status(message,'');render();
        try {await S.completeLesson(id);U.status(message,'تم إكمال الدرس.');}
        catch(e){U.status(message,e.message,true);}
        finally{pending.delete(key);render();}
    }
    async function refresh() {await S.refresh();fillCategories();render();}
    async function boot() {
        for(const [key,node] of Object.entries(tabs))node.addEventListener('click',()=>setView(key));
        $('course-search').addEventListener('submit',e=>{e.preventDefault();render();});
        search.addEventListener('input',render);
        [category,level,sort].forEach(node=>node.addEventListener('change',render));
        $('reset-filters').addEventListener('click',clearFilters);
        $('course-status').textContent='جاري تحميل الكورسات...';
        try {
            await S.refresh();ready=true;fillCategories();
            const params=new URLSearchParams(window.location.search);
            const cid=Number(params.get('course')),chid=Number(params.get('chapter'));
            if(cid>0)openCourses.add(cid);if(chid>0)openChapters.add(chid);
            setView(params.get('view')==='my'?'my':'all');
        } catch(err) {
            $('course-status').classList.add('error');$('course-status').textContent=err.message||'تعذر تحميل الكورسات.';
        }
    }
    window.addEventListener('pageshow',event=>{if(event.persisted&&ready&&!S.snapshot().offline)refresh().catch(e=>U.status(message,e.message,true));});
    boot();
})();
