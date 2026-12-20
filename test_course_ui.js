// No third-party packages: exercise the actual catalog data layer and filters.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const storage=new Map();
function boot(){
    const ctx=vm.createContext({window:{location:{protocol:'file:'}},localStorage:{
        getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)}});
    for(const name of ['js/demo-data.js','js/course-utils.js','js/course-store.js'])
        vm.runInContext(fs.readFileSync(name,'utf8'),ctx);
    return {U:ctx.window.CourseUtils,S:ctx.window.CourseStore};
}
(async()=>{
    let {U,S}=boot();await S.refresh();
    const names=sort=>Array.from(U.filteredCourses(S.snapshot().courses,{sort}),c=>c.title);
    assert.equal(U.filteredCourses(S.snapshot().courses,{keyword:'بايثون'}).length,1);
    assert.equal(U.filteredCourses(S.snapshot().courses,{keyword:'بايثون',category:'web'}).length,0);
    assert.deepEqual(names('asc'),names('desc').reverse());
    await S.enroll(1);await S.favorite(1);await S.completeLesson(1);
    assert.equal(U.filteredCourses(S.snapshot().courses,{mine:true}).length,1);
    assert.equal(U.progress(S.snapshot().courses[0],new Set(S.snapshot().completed)).count,1);
    assert.equal(S.snapshot().courses[0].is_favorite,true);
    await S.enroll(1,true);
    ({U,S}=boot());await S.refresh();
    assert.equal(U.filteredCourses(S.snapshot().courses,{mine:true}).length,0);
    assert.equal(S.snapshot().courses[0].is_favorite,true);
    assert.ok(S.snapshot().completed.includes(1));
    console.log('PASS: search, filters, sorting, enrollment, cancellation, progress and favorites.');
})().catch(err=>{console.error(err);process.exitCode=1});
