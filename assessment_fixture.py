"""Small independent test fixture: no preview server or demo/catalog needed."""
from contextlib import closing
from backend.courses import connect
from backend.assessments import create_quiz, ApiError
from database.migrate_assessments import migrate
from demo_fixture import seed_demo as seed_phase2

def seed_demo(db_path):
    seed_phase2(db_path)
    migrate(db_path)
    with closing(connect(db_path,'rw')) as db:
        with db:
            db.execute('INSERT INTO courses(id,title,description,category,level) VALUES (4,?,?,?,?)',
                       ('JS','Test course','web','intermediate'))
            db.execute('INSERT INTO chapters(id,course_id,title) VALUES (7,4,?)',('DOM',))
            db.execute('INSERT INTO lessons(id,chapter_id,title,video_url) VALUES (4,1,?,NULL)',('Data types',))
            db.executemany('INSERT INTO lessons(id,chapter_id,title,video_url) VALUES (?,7,?,NULL)',
                           [(13,'Select element'),(14,'Update element')])
            db.execute('''CREATE TABLE test_completion(student_id INTEGER,lesson_id INTEGER,
                       PRIMARY KEY(student_id,lesson_id))''')
    create_quiz(db_path,{'chapter_id':1,'title':'Test Python','questions':[
        {'text':'Python integer','options':['str','int','bool','float'],'correct_index':1,'points':5},
        {'text':'Variable','options':['assignment','loop','print','if'],'correct_index':0,'points':5},
        {'text':'True type','options':['int','str','float','bool'],'correct_index':3,'points':10},
    ]})

def demo_progress(db_path):
    def reader(student_id):
        with closing(connect(db_path)) as db:
            return [r[0] for r in db.execute('SELECT lesson_id FROM test_completion WHERE student_id=?',(student_id,))]
    def writer(student_id,lesson_id):
        with closing(connect(db_path,'rw')) as db:
            with db:
                if not db.execute('''SELECT 1 FROM lessons l JOIN chapters ch ON ch.id=l.chapter_id
                    JOIN enrollments e ON e.course_id=ch.course_id WHERE l.id=? AND e.student_id=?''',
                    (lesson_id,student_id)).fetchone():
                    raise ApiError(403,'Not enrolled')
                db.execute('INSERT OR IGNORE INTO test_completion VALUES (?,?)',(student_id,lesson_id))
    return reader,writer
