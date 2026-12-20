const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const root=path.join(__dirname,'..'),storage=new Map();
function boot(){
    const context=vm.createContext({window:{location:{protocol:'file:'}},localStorage:{
        getItem:key=>storage.get(key),setItem:(key,value)=>storage.set(key,value)
    }});
    for(const name of ['demo-data.js','course-utils.js','course-store.js'])
        vm.runInContext(fs.readFileSync(path.join(root,'js',name),'utf8'),context);
    return {U:context.window.CourseUtils,S:context.window.CourseStore};
}
(async()=>{
    let {U,S}=boot();
    await S.refresh();
    let courses=S.snapshot().courses;
    assert.equal(courses.length,4);
    assert.equal(U.filteredCourses(courses,{keyword:'بايثون'}).length,1);
    assert.equal(U.filteredCourses(courses,{keyword:'بايثون',category:'web'}).length,0);
    assert.equal(U.filteredCourses(courses,{level:'intermediate',category:'web'}).length,1);
    const names=sort=>Array.from(U.filteredCourses(courses,{sort}),c=>c.title);
    assert.deepEqual(names('asc'),names('desc').reverse());
    assert.equal(U.filteredCourses(courses,{mine:true}).length,0);
    await S.enroll(1);await S.enroll(1);
    assert.equal(U.filteredCourses(S.snapshot().courses,{mine:true}).length,1);
    const quiz=S.snapshot().learning.quizzes.find(q=>q.chapter_id===1);
    await assert.rejects(S.getQuiz(quiz.id));
    await S.completeLesson(1);
    await assert.rejects(S.getQuiz(quiz.id));
    await S.completeLesson(4);
    const q=await S.getQuiz(quiz.id);
    assert.equal(q.max_score,20);
    assert.equal(JSON.stringify(q).includes('correct_index'),false);
    await assert.rejects(S.submitQuiz(q.id,{}));
    const answers={};[1,0,3].forEach((choice,i)=>answers[q.questions[i].id]=choice);
    assert.equal((await S.submitQuiz(q.id,answers)).score,20);
    answers[q.questions[2].id]=0;
    assert.equal((await S.submitQuiz(q.id,answers)).score,10);
    assert.equal(S.snapshot().learning.quizzes.find(x=>x.id===q.id).best_score,20);
    assert.deepEqual(Array.from(S.snapshot().learning.recent_attempts,a=>a.score),[10,20]);
    await S.enroll(1,true);assert.equal(U.filteredCourses(S.snapshot().courses,{mine:true}).length,0);
    ({U,S}=boot());await S.refresh();
    assert.equal(U.filteredCourses(S.snapshot().courses,{mine:true}).length,0);
    assert.equal(S.snapshot().learning.quizzes.find(x=>x.id===q.id).attempts,2);
    await S.enroll(1);assert.equal((await S.getQuiz(q.id)).id,q.id);
    const custom={chapter_id:7,title:'DOM quiz',questions:[{text:'Question?',options:['A','B','C','D'],correct_index:0,points:7}]};
    const created=await S.createQuiz(custom);
    await assert.rejects(S.createQuiz(custom));
    await S.enroll(4);await S.completeLesson(13);await S.completeLesson(14);
    const newQuiz=await S.getQuiz(created.id);
    assert.equal((await S.submitQuiz(newQuiz.id,{[newQuiz.questions[0].id]:0})).score,7);
    console.log('PASS: search, filter, sort, enroll, cancel, completion gate, weighted grading, best score, persistence, authoring, re-enrollment.');
})().catch(e=>{console.error(e);process.exitCode=1;});
