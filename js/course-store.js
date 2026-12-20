/* Data access boundary: the integrated server grades assessments; file mode is a mock. */
(() => {
    'use strict';
    const {chapterReady}=window.CourseUtils;
    const offline=window.location.protocol==='file:';
    const key='learning-platform-team-plus-v1';
    let local={enrollments:[],completed:[],customQuizzes:[],attempts:[],favorites:[]};
    let catalog=null,storageAvailable=true, initialized=false;
    let courses=[],learning=emptyLearning();
    function emptyLearning() {
        return {completed_lesson_ids:[],quizzes:[],recent_attempts:[],progress_available:false,can_mark_complete:false,can_create_quiz:false};
    }
    function persist() {
        try {localStorage.setItem(key,JSON.stringify(local));}
        catch {storageAvailable=false;}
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
                for(const k of Object.keys(local)) if(Array.isArray(saved[k])) local[k]=saved[k];
            } else {
                const old=JSON.parse(localStorage.getItem('learning-platform-team-enrollment-v1')||'[]');
                if(Array.isArray(old)) local.enrollments=old.filter(Number.isInteger);
            }
        } catch {storageAvailable=false;}
    }
    function localQuizzes() {
        // Keep fixture IDs and custom IDs deterministic across reloads.
        return [...catalog.quizzes.map((q,i)=>({...q,id:i+1,
            questions:q.questions.map((item,j)=>({...item,id:(i+1)*100+j+1}))})),...local.customQuizzes];
    }
    function refreshLocal() {
        courses=catalog.courses.map(c=>({...c,enrolled:local.enrollments.includes(c.id),
            is_favorite:local.favorites.includes(c.id),chapters:c.chapters.map(ch=>({...ch,
                lessons:ch.lessons.map(l=>({...l,completed:local.completed.includes(l.id)}))}))}));
        learning={completed_lesson_ids:[...local.completed],recent_attempts:local.attempts.slice(-50).reverse(),progress_available:true,
            can_mark_complete:true,can_create_quiz:true,
            quizzes:localQuizzes().map(q=>{
                const attempts=local.attempts.filter(a=>a.quiz_id===q.id);
                return {id:q.id,chapter_id:q.chapter_id,title:q.title,question_count:q.questions.length,
                    max_score:q.questions.reduce((n,item)=>n+item.points,0),
                    attempts:attempts.length,best_score:attempts.length?Math.max(...attempts.map(a=>a.score)):null};
            })};
    }
    async function request(url,body,form=false) {
        const response=await fetch(url,body===undefined?{credentials:'same-origin'}:{
            method:'POST',credentials:'same-origin',
            ...(form?{body:new URLSearchParams(body)}:{headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})});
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
            if(!initialized) await loadDemo();
            initialized=true;refreshLocal();
        } else {
            courses=await request('/api/courses');
            try {learning=await request('/api/learning-state');}
            catch {
                learning=emptyLearning();learning.unavailable=true;
                learning.completed_lesson_ids=courses.flatMap(c=>c.chapters.flatMap(ch=>ch.lessons.filter(l=>l.completed).map(l=>l.id)));
                learning.progress_available=true;learning.can_mark_complete=true;
            }
        }
        return snapshot();
    }
    function snapshot() {return {courses,learning,offline,storageAvailable,completed:learning.completed_lesson_ids};}
    function findChapter(id) {
        for(const course of courses) {
            const chapter=course.chapters.find(ch=>ch.id===id);
            if(chapter) return {course,chapter};
        }
        throw new Error('الفصل غير موجود.');
    }
    function assertLocalAccess(quiz) {
        if(!quiz) throw new Error('الاختبار غير موجود.');
        const {course,chapter}=findChapter(quiz.chapter_id);
        if(!course.enrolled) throw new Error('سجّل في الكورس أولًا.');
        if(!chapterReady(chapter,new Set(local.completed))) throw new Error('أكمل جميع دروس الفصل أولًا.');
    }
    async function enroll(id,remove=false) {
        if(offline) {
            if(!courses.some(c=>c.id===id)) throw new Error('الكورس غير موجود.');
            local.enrollments=remove?local.enrollments.filter(x=>x!==id):[...new Set([...local.enrollments,id])];
            persist();
        } else {
            try {await request(remove?'/api/unenrollments':'/api/enrollments',{course_id:id});}
            catch(error) {if(remove||error.status!==409||error.code!=='already_enrolled') throw error;}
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
            if(!courses.some(c=>c.enrolled&&c.chapters.some(ch=>ch.lessons.some(l=>l.id===id))))
                throw new Error('سجّل في الكورس أولًا.');
            local.completed=[...new Set([...local.completed,id])];persist();
        } else {
            const result=await request('/api/progress/complete',{lesson_id:id},true);
            if(!result.success) throw new Error('لم يتم حفظ إكمال الدرس.');
        }
        return refresh();
    }
    async function getQuiz(id) {
        if(!offline) return request('/api/quiz?id='+encodeURIComponent(id));
        const quiz=localQuizzes().find(q=>q.id===id);
        assertLocalAccess(quiz);
        return {id,title:quiz.title,max_score:quiz.questions.reduce((n,q)=>n+q.points,0),
            questions:quiz.questions.map(({id,text,options,points})=>({id,text,options,points}))};
    }
    async function submitQuiz(id,answers) {
        if(!offline) return request('/api/quiz-attempts',{quiz_id:id,answers});
        const quiz=localQuizzes().find(q=>q.id===id);assertLocalAccess(quiz);
        if(Object.keys(answers).length!==quiz.questions.length) throw new Error('أجب عن كل الأسئلة.');
        let score=0,correct_count=0,max_score=0;
        for(const q of quiz.questions) {
            const answer=answers[q.id];
            if(!Number.isInteger(answer)||answer<0||answer>=q.options.length) throw new Error('اختر إجابة لكل سؤال.');
            max_score+=q.points;
            if(answer===q.correct_index) {score+=q.points;correct_count++;}
        }
        const result={attempt_id:local.attempts.length+1,quiz_id:id,score,max_score,correct_count,question_count:quiz.questions.length,submitted_at:new Date().toISOString()};
        local.attempts.push(result);persist();refreshLocal();return result;
    }
    async function createQuiz(body) {
        if(!offline) return request('/api/quizzes',body);
        findChapter(body.chapter_id);
        if(localQuizzes().some(q=>q.chapter_id===body.chapter_id)) throw new Error('هذا الفصل لديه اختبار بالفعل.');
        const {title,questions}=body;
        if(!title.trim()||title.trim().length>150||!Array.isArray(questions)||!questions.length||questions.length>20)
            throw new Error('أدخل عنوانًا ومن سؤال واحد إلى 20 سؤالًا.');
        for(const q of questions) {
            if(!q.text.trim()||q.text.trim().length>500||!Array.isArray(q.options)||q.options.length<2||q.options.length>6||
               q.options.some(o=>!o.trim()||o.trim().length>250)||
               new Set(q.options.map(o=>o.trim().toLowerCase())).size!==q.options.length||
               !Number.isInteger(q.correct_index)||q.correct_index<0||q.correct_index>=q.options.length||
               !Number.isInteger(q.points)||q.points<1||q.points>100) throw new Error('راجع نص السؤال والاختيارات والإجابة والدرجة.');
        }
        const id=Math.max(0,...localQuizzes().map(q=>q.id))+1;
        const quiz={...body,id,questions:questions.map((q,i)=>({...q,id:id*100+i+1}))};
        local.customQuizzes.push(quiz);persist();refreshLocal();
        return {id,chapter_id:body.chapter_id,title:body.title};
    }
    window.CourseStore={refresh,snapshot,enroll,favorite,completeLesson,getQuiz,submitQuiz,createQuiz};
})();
