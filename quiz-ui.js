/* Quiz delivery and authoring. No answer key is rendered in the student form. */
(() => {
    'use strict';
    const U=window.CourseUtils,S=window.CourseStore;
    const $=id=>document.getElementById(id);
    const dialog=$('quiz-dialog'),content=$('quiz-content'),close=$('quiz-close');
    const builder=$('quiz-builder'),editor=$('question-editor'),chapterSelect=$('quiz-chapter');
    const builderMessage=$('builder-message'),publish=$('publish-quiz'),add=$('add-question');
    let currentQuiz=null,submitting=false,creating=false,serial=0, onRefresh=async()=>{};
    function init(refresh) {
        onRefresh=refresh;
        close.addEventListener('click',()=>{if(!submitting) dialog.close();});
        dialog.addEventListener('cancel',event=>{if(submitting)event.preventDefault();});
        dialog.addEventListener('close',()=>{serial++;currentQuiz=null;});
        add.addEventListener('click',addQuestion);
        builder.addEventListener('submit',publishQuiz);
        addQuestion();
    }
    async function openQuiz(id) {
        if(submitting)return;
        const token=++serial;
        currentQuiz=null;$('quiz-dialog-title').textContent='الاختبار';
        content.replaceChildren(U.el('p','','جاري تحميل الاختبار...'));
        if(!dialog.open) dialog.showModal();
        try {
            const quiz=await S.getQuiz(id);
            if(token!==serial||!dialog.open)return;
            currentQuiz=quiz;renderQuiz(quiz);
        } catch(error) {
            if(token===serial)content.replaceChildren(U.el('p','inline-message error',error.message));
        }
    }
    function renderQuiz(quiz) {
        $('quiz-dialog-title').textContent=quiz.title;
        const intro=U.el('p','',quiz.questions.length+' أسئلة · الدرجة الكلية: '+quiz.max_score);
        const form=U.el('form','quiz-form');
        for(const [index,q] of quiz.questions.entries()) {
            const field=U.el('fieldset','quiz-question');
            field.append(U.el('legend','',(index+1)+'. '+q.text+' ('+q.points+' درجات)'));
            q.options.forEach((choice,i)=>{
                const label=U.el('label','choice'),input=U.el('input');
                input.type='radio';input.name='q-'+q.id;input.value=String(i);input.required=true;
                label.append(input,U.el('span','',choice));field.append(label);
            });
            form.append(field);
        }
        const error=U.el('p','inline-message');error.hidden=true;error.setAttribute('role','alert');
        const submit=U.el('button','primary-button','تسليم الإجابات');submit.type='submit';
        form.append(error,submit);
        form.addEventListener('submit',async event=>{
            event.preventDefault();
            if(submitting||!form.reportValidity())return;
            const values=new FormData(form),answers={};
            for(const q of quiz.questions) {
                const answer=values.get('q-'+q.id);
                if(answer===null){U.status(error,'أجب عن كل الأسئلة.',true);return;}
                answers[q.id]=Number(answer);
            }
            submitting=true;submit.disabled=true;close.disabled=true;
            submit.textContent='جاري التصحيح...';U.status(error,'');
            try {
                const result=await S.submitQuiz(quiz.id,answers);
                renderResult(quiz,result);
                // Result is already persisted. A refresh failure must not allow accidental resubmission.
                try {await onRefresh();} catch {}
            } catch(err) {U.status(error,err.message,true);submit.disabled=false;submit.textContent='تسليم الإجابات';}
            finally {submitting=false;close.disabled=false;}
        });
        content.replaceChildren(intro,form);
    }
    function renderResult(quiz,result) {
        const pass=U.passed(result.score,result.max_score),box=U.el('div','quiz-result');
        box.append(U.el('span','tag '+(pass?'enrolled':''),pass?'تم اجتياز الاختبار':'تحتاج إلى مراجعة الفصل'));
        box.append(U.el('div','quiz-grade',result.score+' / '+result.max_score));
        box.append(U.el('p','',Math.round(result.score/result.max_score*100)+'% · '+result.correct_count+' من '+result.question_count+' إجابات صحيحة'));
        box.append(U.el('p','','تم حفظ درجتك. يمكنك المحاولة مرة أخرى لرفع أفضل درجة.'));
        const actions=U.el('div','course-actions');
        actions.append(U.button('العودة للكورسات','primary-button',()=>dialog.close()),
                       U.button('إعادة المحاولة','secondary-button',()=>openQuiz(quiz.id)));
        box.append(actions);content.replaceChildren(box);
    }
    function field(labelText,control) {
        const label=U.el('label','',labelText);label.append(control);return label;
    }
    function input(type,placeholder='',maxLength) {
        const node=U.el('input');node.type=type;node.placeholder=placeholder;node.required=true;
        if(maxLength)node.maxLength=maxLength;return node;
    }
    function addQuestion() {
        if(editor.children.length>=20)return;
        const card=U.el('div','question-edit');
        const heading=U.el('div','question-head'),title=U.el('h3','');
        const remove=U.button('حذف السؤال','danger-button',()=>{if(editor.children.length>1){card.remove();renumber();}});
        heading.append(title,remove);
        const prompt=input('text','اكتب نص السؤال',500);prompt.className='question-text';
        const choices=U.el('div','option-editor');
        for(let i=0;i<4;i++) {
            const choice=input('text','الاختيار '+(i+1),250);choice.className='question-choice';
            choices.append(field('الاختيار '+(i+1),choice));
        }
        const row=U.el('div','answer-editor');
        const correct=U.el('select','correct-index');correct.required=true;
        for(let i=0;i<4;i++)correct.append(new Option('الاختيار '+(i+1),String(i)));
        const points=input('number');points.className='question-points';points.min='1';points.max='100';points.step='1';points.value='5';
        points.addEventListener('input',updateTotal);
        row.append(field('الإجابة الصحيحة',correct),field('الدرجة',points));
        card.append(heading,field('السؤال',prompt),choices,row);
        editor.append(card);renumber();
    }
    function renumber() {
        const cards=[...editor.children];
        cards.forEach((card,i)=>{
            card.querySelector('h3').textContent='سؤال '+(i+1);
            card.querySelector('.danger-button').disabled=cards.length===1;
        });
        add.disabled=cards.length>=20;updateTotal();
    }
    function updateTotal() {
        const sum=[...editor.querySelectorAll('.question-points')].reduce((n,i)=>n+(Number(i.value)||0),0);
        $('builder-total').textContent='إجمالي الدرجات: '+sum;
    }
    function refreshBuilder() {
        const {courses,learning}=S.snapshot();
        const existing=new Map(learning.quizzes.map(q=>[q.chapter_id,q]));
        const selected=chapterSelect.value;
        chapterSelect.replaceChildren(new Option('اختر الفصل',''));
        let available=0;
        for(const c of courses) {
            const group=U.el('optgroup');group.label=c.title;
            for(const ch of c.chapters) {
                if(existing.has(ch.id))continue;
                const option=new Option(ch.title,String(ch.id));group.append(option);available++;
            }
            if(group.children.length)chapterSelect.append(group);
        }
        if([...chapterSelect.options].some(o=>o.value===selected))chapterSelect.value=selected;
        publish.disabled=creating||available===0||!learning.can_create_quiz;
        if(!available)chapterSelect.options[0].textContent='كل الفصول لديها اختبارات';
        const published=$('published-quizzes');published.replaceChildren();
        const map=new Map(courses.flatMap(c=>c.chapters.map(ch=>[ch.id,c.title+' · '+ch.title])));
        for(const q of learning.quizzes){
            const item=U.el('div','published-quiz');
            item.append(U.el('strong','',q.title),U.el('small','',(map.get(q.chapter_id)||'الفصل')+' | '+q.question_count+' أسئلة · '+q.max_score+' درجة'));
            published.append(item);
        }
        if(!learning.quizzes.length)published.append(U.el('p','','لا توجد اختبارات منشورة بعد.'));
    }
    async function publishQuiz(event) {
        event.preventDefault();
        if(creating||!builder.reportValidity())return;
        const questions=[...editor.children].map(card=>({
            text:card.querySelector('.question-text').value.trim(),
            options:[...card.querySelectorAll('.question-choice')].map(o=>o.value.trim()),
            correct_index:Number(card.querySelector('.correct-index').value),
            points:Number(card.querySelector('.question-points').value)
        }));
        const data={chapter_id:Number(chapterSelect.value),title:$('quiz-title').value.trim(),questions};
        creating=true;publish.disabled=true;publish.textContent='جاري النشر...';
        U.status(builderMessage,'');
        try {
            await S.createQuiz(data);
            builder.reset();editor.replaceChildren();addQuestion();
            U.status(builderMessage,'تم نشر الاختبار. سيظهر للطالب بعد إنهاء دروس الفصل.');
            try {await onRefresh();} catch{}
        } catch(error) {U.status(builderMessage,error.message,true);}
        finally {creating=false;publish.textContent='نشر الاختبار';refreshBuilder();}
    }
    window.QuizUI={init,openQuiz,refreshBuilder};
})();
