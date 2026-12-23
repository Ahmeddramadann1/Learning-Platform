// Minimal DOM simulation for controller wiring. It does not verify browser layout or native validation.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=path.join(__dirname,'..');
class Node {
    constructor(tag='div'){
        this.tag=tag;this.children=[];this.events={};this.dataset={};this.attributes={};
        this._text='';this.value='';this.className='';this.disabled=false;this.hidden=false;this.open=false;this.isConnected=true;
        this.classList={add:(c)=>{if(!this.className.split(' ').includes(c))this.className+=' '+c;},
            remove:(c)=>{this.className=this.className.split(' ').filter(x=>x!==c).join(' ');},
            toggle:(c,flag)=>{if(flag)this.classList.add(c);else this.classList.remove(c);}};
    }
    get textContent(){return this._text+this.children.map(c=>c.textContent).join('')}
    set textContent(t){this._text=String(t);this.children=[]}
    append(...children){for(const item of children){const n=typeof item==='string'?Object.assign(new Node('#text'),{textContent:item}):item;n.parent=this;this.children.push(n);}}
    replaceChildren(...children){this.children.forEach(n=>n.isConnected=false);this.children=[];this._text='';this.append(...children)}
    addEventListener(type,fn){(this.events[type]??=[]).push(fn)}
    setAttribute(k,v){this.attributes[k]=String(v)}
    remove(){if(this.parent)this.parent.children=this.parent.children.filter(n=>n!==this)}
    querySelectorAll(selector){
        const matches=n=>selector.startsWith('.')?n.className.split(' ').includes(selector.slice(1)):n.tag===selector;
        const found=[];const visit=n=>{for(const child of n.children){if(matches(child))found.push(child);visit(child);}};visit(this);return found;
    }
    querySelector(selector){return this.querySelectorAll(selector)[0]||null}
    get options(){return this.querySelectorAll('option')}
    showModal(){this.open=true}
    close(){this.open=false;this.fire('close')}
    reportValidity(){return true}
    reset(){}
    fire(type){return Promise.all((this.events[type]||[]).map(fn=>fn({preventDefault(){}})))}
}
const html=fs.readFileSync(path.join(root,'courses.html'),'utf8');
const nodes=Object.fromEntries([...html.matchAll(/<([a-z-]+)[^>]*\bid="([^"]+)"/g)].map(m=>[m[2],new Node(m[1])]));
nodes['sort-order'].value='default';
const storage=new Map();
const context=vm.createContext({
    window:{location:{protocol:'file:',search:''},confirm:()=>true,addEventListener:()=>{}},URLSearchParams,
    document:{getElementById:id=>nodes[id],createElement:tag=>new Node(tag),body:new Node('body'),head:new Node('head')},
    Option:function(t,v){const n=new Node('option');n.textContent=t;n.value=v;return n},
    FormData:function(form){this.get=name=>form.querySelectorAll('input').find(i=>i.name===name&&i.checked)?.value??null},
    localStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)}
});
function flush(){return new Promise(resolve=>setImmediate(resolve))}
(async()=>{
    for(const file of ['js/demo-data.js','js/course-utils.js','js/course-store.js','js/quiz-ui.js','courses.js'])
        vm.runInContext(fs.readFileSync(path.join(root,file),'utf8'),context,{filename:file});
    await flush();
    const list=nodes['course-list'];
    assert.equal(list.querySelectorAll('.course-card').length,4);
    const click=async(label,scope=list)=>{
        const b=scope.querySelectorAll('button').find(n=>n.textContent===label&&!n.disabled);
        assert.ok(b,'Button: '+label);await b.fire('click');await flush();
    };
    await click('♡');
    assert.equal(nodes['favorites-count'].textContent,'1');
    assert.equal(list.querySelector('.favorite-button').attributes['aria-pressed'],'true');
    await nodes['favorites-tab'].fire('click');await flush();
    assert.equal(list.querySelectorAll('.course-card').length,1);
    await click('♥');
    assert.equal(nodes['favorites-count'].textContent,'0');
    assert.equal(list.querySelectorAll('.course-card').length,0);
    await nodes['all-tab'].fire('click');await flush();
    await click('التسجيل في الكورس');
    await nodes['my-tab'].fire('click');await flush();
    assert.equal(list.querySelectorAll('.course-card').length,1);
    await click('إكمال الدرس');await click('إكمال الدرس');
    await click('ابدأ الاختبار');
    const form=nodes['quiz-content'].querySelector('form');assert.ok(form);
    // Select a known correct answer for each of the first demo quiz questions.
    const radios=form.querySelectorAll('input');
    for(const [index,choice] of [1,0,3].entries())radios[index*4+choice].checked=true;
    await form.fire('submit');await flush();
    assert.equal(nodes['quiz-content'].querySelector('.quiz-grade').textContent,'20 / 20');
    await nodes['quiz-close'].fire('click');await flush();
    await nodes['results-tab'].fire('click');await flush();
    assert.equal(nodes['grade-list'].querySelector('.grade-score').textContent,'20 / 20');
    assert.equal(nodes['attempt-list'].querySelectorAll('.attempt-row').length,1);
    await nodes['builder-tab'].fire('click');await flush();
    assert.equal(nodes['builder-view'].hidden,false);
    nodes['quiz-chapter'].value='7';nodes['quiz-title'].value='DOM test';
    const editor=nodes['question-editor'];
    editor.querySelector('.question-text').value='What selects an element?';
    editor.querySelectorAll('.question-choice').forEach((input,i)=>input.value=['querySelector','print','alert','Math'][i]);
    editor.querySelector('.correct-index').value='0';
    await nodes['quiz-builder'].fire('submit');await flush();
    assert.match(nodes['builder-message'].textContent,/تم نشر الاختبار/);
    assert.equal(context.window.CourseStore.snapshot().learning.quizzes.length,7);
    await nodes['my-tab'].fire('click');await flush();
    await click('إلغاء التسجيل');
    assert.equal(list.querySelectorAll('.course-card').length,0);
    console.log('PASS: page wiring, favorite toggle and list, enroll, My Courses, lesson completion, quiz dialog/submit/grade, author form/publish, cancel.');
})().catch(error=>{console.error(error);process.exitCode=1;});
