/* Data access boundary. The actual team session and progress routes remain authoritative. */
(() => {
    'use strict';
    const offline = window.location.protocol === 'file:';
    const key = 'learning-platform-team-plus-v1';
    let local = {enrollments:[],completed:[],favorites:[]};
    let catalog = null, storageAvailable = true, initialized = false, courses = [];
    function persist() {
        try { localStorage.setItem(key,JSON.stringify(local)); }
        catch { storageAvailable=false; }
    }
    async function loadDemo() {
        if(!window.DEMO_CATALOG) await new Promise((resolve,reject)=>{
            const script=document.createElement('script');script.src='js/demo-data.js';
            script.onload=resolve;script.onerror=()=>reject(new Error('تعذر تحميل بيانات التجربة.'));
            document.head.append(script);
        });
        catalog=window.DEMO_CATALOG;
        try {
            const raw=localStorage.getItem(key);
            if(raw) {
                const saved=JSON.parse(raw);
                for(const k of Object.keys(local))if(Array.isArray(saved[k]))local[k]=saved[k];
            } else {
                const previous=JSON.parse(localStorage.getItem('learning-platform-team-enrollment-v1')||'[]');
                if(Array.isArray(previous))local.enrollments=previous.filter(Number.isInteger);
            }
        } catch {storageAvailable=false;}
    }
    function refreshLocal() {
        courses=catalog.courses.map(c=>({...c,enrolled:local.enrollments.includes(c.id),
            is_favorite:local.favorites.includes(c.id),chapters:c.chapters.map(ch=>({...ch,
                lessons:ch.lessons.map(l=>({...l,completed:local.completed.includes(l.id)}))}))}));
    }
    async function request(url,body,form=false) {
        const response=await fetch(url,body===undefined?{credentials:'same-origin'}:{
            method:'POST', credentials:'same-origin',
            ...(form?{body:new URLSearchParams(body)}:{headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
        });
        if(response.status===401) {
            window.location.assign('/login.html');
            throw new Error('سجّل الدخول أولًا.');
        }
        let data;
        try {data=await response.json();} catch {data={error:'تعذر قراءة استجابة السيرفر.'};}
        if(!response.ok) {
            const error=new Error(data?.error||'تعذر إتمام الطلب.');
            error.status=response.status;error.code=data?.code;throw error;
        }
        return data;
    }
    async function refresh() {
        if(offline) {
            if(!initialized)await loadDemo();
            initialized=true;refreshLocal();
        } else {
            courses=await request('/api/courses');
        }
        return snapshot();
    }
    function snapshot() {
        return {courses,offline,storageAvailable,
            completed: courses.flatMap(c=>c.chapters.flatMap(ch=>ch.lessons.filter(l=>l.completed).map(l=>l.id)))};
    }
    async function enroll(id,remove=false) {
        if(offline) {
            if(!courses.some(c=>c.id===id))throw new Error('الكورس غير موجود.');
            local.enrollments=remove?local.enrollments.filter(x=>x!==id):[...new Set([...local.enrollments,id])];
            persist();
        } else {
            try {await request(remove?'/api/unenrollments':'/api/enrollments',{course_id:id});}
            catch(e){if(remove||e.status!==409||e.code!=='already_enrolled')throw e;}
        }
        return refresh();
    }
    async function favorite(id,remove=false) {
        if(offline) {
            local.favorites=remove?local.favorites.filter(x=>x!==id):[...new Set([...local.favorites,id])];
            persist();
        } else await request('/api/favorites/'+(remove?'remove':'add'),{course_id:id},true);
        return refresh();
    }
    async function completeLesson(id) {
        if(offline) {
            local.completed=[...new Set([...local.completed,id])];persist();
        } else {
            const data=await request('/api/progress/complete',{lesson_id:id},true);
            if(!data.success)throw new Error('لم يتم حفظ إكمال الدرس.');
        }
        return refresh();
    }
    window.CourseStore={refresh,snapshot,enroll,favorite,completeLesson};
})();
