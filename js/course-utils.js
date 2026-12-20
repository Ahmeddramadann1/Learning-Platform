/* Pure course helpers + safe DOM creation. Classic scripts also work from file://. */
(() => {
    'use strict';
    const categories = {programming:'البرمجة', web:'تطوير المواقع', data:'تحليل البيانات', uncategorized:'غير مصنف'};
    const levels = {beginner:'مبتدئ', intermediate:'متوسط', advanced:'متقدم', unspecified:'غير محدد'};
    function normalize(text) {
        return String(text ?? '').toLowerCase().trim()
            .replace(/[أإآ]/g,'ا').replace(/[\u064B-\u065F\u0670]/g,'');
    }
    function filteredCourses(items, {keyword='',category='',level='',sort='default',mine=false}={}) {
        const term=normalize(keyword);
        const results=items.filter(c =>
            (!mine || c.enrolled) && (!category || c.category===category) && (!level || c.level===level) &&
            [c.title,c.description,categories[c.category],...c.chapters.flatMap(ch=>[ch.title,...ch.lessons.map(l=>l.title)])]
                .some(value=>normalize(value).includes(term))
        );
        if(sort==='asc'||sort==='desc') results.sort((a,b)=>a.title.localeCompare(b.title,'ar')*(sort==='asc'?1:-1));
        return results;
    }
    function el(tag,className='',text) {
        const node=document.createElement(tag); if(className) node.className=className;
        if(text!==undefined) node.textContent=String(text); return node;
    }
    function button(label,style,fn,disabled=false) {
        const b=el('button',style,label);b.type='button';b.disabled=disabled;b.addEventListener('click',fn);return b;
    }
    function progress(course,completed) {
        const ids=course.chapters.flatMap(ch=>ch.lessons.map(l=>l.id));
        const count=ids.filter(id=>completed.has(id)).length;
        return {count,total:ids.length,percent:ids.length?Math.round(count/ids.length*100):0};
    }
    function chapterReady(chapter,completed) {
        return chapter.lessons.length>0 && chapter.lessons.every(l=>completed.has(l.id));
    }
    function passed(score,max) {return score!==null && max>0 && score*100>=60*max}
    function status(node,text,error=false) {
        node.textContent=text||'';node.hidden=!text;node.classList.toggle('error',error);
    }
    window.CourseUtils={categories,levels,normalize,filteredCourses,el,button,progress,chapterReady,passed,status};
})();
