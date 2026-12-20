import http.client
import json
import tempfile
import threading
import unittest
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from backend.assessments import (ApiError, create_quiz, read_quiz, submit_quiz,
    mark_lesson, state, handle_assessment_request)
from backend.courses import connect, enroll_student, unenroll_student
from database.migrate_assessments import migrate
from assessment_fixture import seed_demo, demo_progress

class AssessmentTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'assessments.db'; seed_demo(self.path)
        self.reader,self.writer=demo_progress(self.path)
        self.quiz=next(q for q in state(self.path,1,self.reader,self.writer,True)['quizzes'] if q['chapter_id']==1)
        self.quiz_id=self.quiz['id']
    def assert_api_error(self,status,fn,*args):
        with self.assertRaises(ApiError) as ctx:fn(*args)
        self.assertEqual(ctx.exception.status,status)
    def ready(self,student=1):
        enroll_student(student,1,self.path)
        for lesson in (1,4):mark_lesson(self.path,student,{'lesson_id':lesson},self.reader,self.writer)
        return read_quiz(self.path,student,self.quiz_id,self.reader)
    def test_lock_until_enrollment_and_all_lessons(self):
        self.assert_api_error(403,read_quiz,self.path,1,self.quiz_id,self.reader)
        self.assert_api_error(403,mark_lesson,self.path,1,{'lesson_id':1},self.reader,self.writer)
        enroll_student(1,1,self.path)
        self.assert_api_error(403,read_quiz,self.path,1,self.quiz_id,self.reader)
        mark_lesson(self.path,1,{'lesson_id':1},self.reader,self.writer)
        self.assert_api_error(403,read_quiz,self.path,1,self.quiz_id,self.reader)
        mark_lesson(self.path,1,{'lesson_id':4},self.reader,self.writer)
        data=read_quiz(self.path,1,self.quiz_id,self.reader)
        self.assertEqual(data['max_score'],20)
        self.assertNotIn('correct_index',json.dumps(data))
        self.assert_api_error(409,read_quiz,self.path,1,self.quiz_id,None)
    def test_grading_and_attempt_isolation(self):
        quiz=self.ready()
        qids=[str(q['id']) for q in quiz['questions']]
        answers=dict(zip(qids,[1,0,3]))
        result=submit_quiz(self.path,1,{'quiz_id':self.quiz_id,'answers':answers},self.reader)
        self.assertEqual((result['score'],result['max_score'],result['correct_count']),(20,20,3))
        second=submit_quiz(self.path,1,{'quiz_id':self.quiz_id,'answers':dict(zip(qids,[1,0,0]))},self.reader)
        self.assertEqual(second['score'],10)
        migrate(self.path)
        one=next(q for q in state(self.path,1,self.reader,self.writer,False)['quizzes'] if q['id']==self.quiz_id)
        two=next(q for q in state(self.path,2,self.reader,self.writer,False)['quizzes'] if q['id']==self.quiz_id)
        self.assertEqual((one['attempts'],one['best_score']),(2,20))
        self.assertEqual((two['attempts'],two['best_score']),(0,None))
        self.assertEqual([r['score'] for r in state(self.path,1,self.reader,self.writer,False)['recent_attempts']],[10,20])
        self.assertEqual(state(self.path,2,self.reader,self.writer,False)['recent_attempts'],[])
        unenroll_student(1,1,self.path)
        self.assert_api_error(403,read_quiz,self.path,1,self.quiz_id,self.reader)
        enroll_student(1,1,self.path)
        self.assertEqual(read_quiz(self.path,1,self.quiz_id,self.reader)['id'],self.quiz_id)
        self.assertEqual(state(self.path,1,self.reader,self.writer,False)['quizzes'][0]['best_score'],20)
    def test_invalid_answers_do_not_store_attempt(self):
        q=self.ready()
        ids=[str(x['id']) for x in q['questions']]
        for body in [
            {'quiz_id':self.quiz_id,'answers':{ids[0]:0}},
            {'quiz_id':self.quiz_id,'answers':dict(zip(ids,[True,0,3]))},
            {'quiz_id':self.quiz_id,'answers':dict(zip(ids,[8,0,3]))},
            {'quiz_id':self.quiz_id,'answers':dict(zip(ids,[1,0,3])),'score':100},
        ]:
            self.assert_api_error(400,submit_quiz,self.path,1,body,self.reader)
        with closing(connect(self.path)) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM quiz_attempts').fetchone()[0],0)
    def test_create_custom_assessment(self):
        body={'chapter_id':7,'title':'DOM assessment','questions':[
            {'text':'Pick a DOM method','options':['querySelector','print'],'correct_index':0,'points':7}
        ]}
        created=create_quiz(self.path,body)
        self.assertEqual(created['max_score'],7)
        self.assert_api_error(409,create_quiz,self.path,body)
        self.assert_api_error(400,create_quiz,self.path,{**body,'questions':[{'text':'bad','options':['same','same'],'correct_index':0,'points':1}]})
        enroll_student(1,4,self.path)
        for lesson in (13,14):mark_lesson(self.path,1,{'lesson_id':lesson},self.reader,self.writer)
        quiz=read_quiz(self.path,1,created['id'],self.reader)
        self.assertEqual(submit_quiz(self.path,1,{'quiz_id':created['id'],'answers':{str(quiz['questions'][0]['id']):0}},self.reader)['score'],7)
    def test_http_role_and_workflow(self):
        path=self.path;reader,writer=self.reader,self.writer
        class Handler(BaseHTTPRequestHandler):
            def api(self):
                if not handle_assessment_request(self,path,student_id=self.server.student_id,is_quiz_admin=self.server.admin,progress_reader=reader,progress_writer=writer):
                    self.send_error(404)
            do_GET=do_POST=api
            def log_message(self,*args):pass
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        server.student_id=1;server.admin=False
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        def stop():server.shutdown();server.server_close();thread.join()
        self.addCleanup(stop)
        def request(method,url,body=None,extra=None):
            c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
            try:
                headers=extra or {}
                if body is not None:body=json.dumps(body);headers={'Content-Type':'application/json',**headers}
                c.request(method,url,body=body,headers=headers)
                r=c.getresponse();return r.status,json.loads(r.read())
            finally:c.close()
        self.assertFalse(request('GET','/api/learning-state')[1]['can_create_quiz'])
        new={'chapter_id':7,'title':'New quiz','questions':[{'text':'Test','options':['Yes','No'],'correct_index':0,'points':3}]}
        self.assertEqual(request('POST','/api/quizzes',new)[0],403)
        self.assertEqual(request('GET','/api/quiz?id='+str(self.quiz_id))[0],403)
        enroll_student(1,1,path)
        for id in (1,4):self.assertEqual(request('POST','/api/lesson-completions',{'lesson_id':id})[0],200)
        status,quiz=request('GET','/api/quiz?id='+str(self.quiz_id));self.assertEqual(status,200)
        answers={str(q['id']):i for q,i in zip(quiz['questions'],[1,0,3])}
        status,result=request('POST','/api/quiz-attempts',{'quiz_id':self.quiz_id,'answers':answers})
        self.assertEqual((status,result['score']),(201,20))
        server.admin=True
        self.assertTrue(request('GET','/api/learning-state')[1]['can_create_quiz'])
        self.assertEqual(request('POST','/api/quizzes',new,{'Origin':'https://other.example'})[0],403)
        self.assertEqual(request('POST','/api/quizzes',new)[0],201)
        self.assertEqual(request('POST','/api/quizzes',new)[0],409)
        server.student_id=None
        self.assertEqual(request('GET','/api/learning-state')[0],401)
        self.assertEqual(request('POST','/api/quizzes',new)[0],401)
