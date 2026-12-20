"""Chapter assessment service. Auth and learning progress are injected by the host."""
import json
import sqlite3
from contextlib import closing
from urllib.parse import urlsplit, parse_qs
from backend.courses import DB_PATH, connect, send_json, student_exists

class ApiError(Exception):
    def __init__(self, status, message):
        self.status = status
        self.message = message

def valid_id(value):
    return type(value) is int and 0 < value <= 2**63 - 1

def require_id(value):
    if not valid_id(value):
        raise ApiError(400, 'الرقم غير صحيح.')
    return value

def query_id(path):
    vals = parse_qs(urlsplit(path).query).get('id', [])
    try:
        value = int(vals[0]) if len(vals) == 1 else None
    except ValueError:
        value = None
    return require_id(value)

def text_field(value, max_length):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > max_length:
        raise ApiError(400, 'راجع النصوص وطولها.')
    return value.strip()

def validate_quiz(body):
    if not isinstance(body, dict) or set(body) != {'chapter_id', 'title', 'questions'}:
        raise ApiError(400, 'بيانات الاختبار غير صحيحة.')
    chapter_id = require_id(body['chapter_id'])
    title = text_field(body['title'], 150)
    questions = body['questions']
    if not isinstance(questions, list) or not 1 <= len(questions) <= 20:
        raise ApiError(400, 'أضف من سؤال واحد إلى 20 سؤالًا.')
    validated = []
    for q in questions:
        if not isinstance(q, dict) or set(q) != {'text','options','correct_index','points'}:
            raise ApiError(400, 'بيانات السؤال غير صحيحة.')
        prompt = text_field(q['text'], 500)
        choices = q['options']
        if not isinstance(choices, list) or not 2 <= len(choices) <= 6:
            raise ApiError(400, 'كل سؤال يحتاج من اختيارين إلى ستة.')
        choices = [text_field(c, 250) for c in choices]
        if len({c.casefold() for c in choices}) != len(choices):
            raise ApiError(400, 'الاختيارات يجب أن تكون مختلفة.')
        correct = q['correct_index']
        points = q['points']
        if type(correct) is not int or not 0 <= correct < len(choices):
            raise ApiError(400, 'حدد الإجابة الصحيحة.')
        if type(points) is not int or not 1 <= points <= 100:
            raise ApiError(400, 'درجة السؤال يجب أن تكون بين 1 و100.')
        validated.append((prompt, choices, correct, points))
    return chapter_id, title, validated

def create_quiz(db_path, body):
    chapter_id, title, questions = validate_quiz(body)
    with closing(connect(db_path, 'rw')) as db:
        with db:
            db.execute('BEGIN IMMEDIATE')
            if not db.execute('SELECT 1 FROM chapters WHERE id=?', (chapter_id,)).fetchone():
                raise ApiError(404, 'الفصل غير موجود.')
            if db.execute('SELECT 1 FROM quizzes WHERE chapter_id=?', (chapter_id,)).fetchone():
                raise ApiError(409, 'هذا الفصل لديه اختبار بالفعل.')
            quiz_id = db.execute('INSERT INTO quizzes(chapter_id,title) VALUES (?,?)',
                                 (chapter_id,title)).lastrowid
            db.executemany('''
                INSERT INTO quiz_questions(quiz_id,position,question_text,options_json,correct_index,points)
                VALUES (?,?,?,?,?,?)
            ''', [(quiz_id, i, prompt, json.dumps(choices, ensure_ascii=False), correct, points)
                  for i,(prompt,choices,correct,points) in enumerate(questions, 1)])
            return {'id': quiz_id, 'chapter_id':chapter_id, 'title':title,
                    'max_score':sum(q[3] for q in questions)}

def completed_ids(progress_reader, student_id):
    # Without the team's progress adapter, assessments fail closed.
    return {i for i in progress_reader(student_id) if valid_id(i)} if progress_reader else set()

def state(db_path, student_id, progress_reader, progress_writer, is_quiz_admin):
    complete = sorted(completed_ids(progress_reader, student_id))
    with closing(connect(db_path)) as db:
        rows = db.execute('''
            SELECT q.id,q.chapter_id,q.title,
                COUNT(qq.id) AS question_count, COALESCE(SUM(qq.points),0) AS max_score,
                (SELECT COUNT(*) FROM quiz_attempts a WHERE a.quiz_id=q.id AND a.student_id=?) AS attempts,
                (SELECT MAX(a.score) FROM quiz_attempts a WHERE a.quiz_id=q.id AND a.student_id=?) AS best_score
            FROM quizzes q LEFT JOIN quiz_questions qq ON qq.quiz_id=q.id
            GROUP BY q.id ORDER BY q.id
        ''', (student_id,student_id)).fetchall()
        attempts = db.execute('''
            SELECT a.id AS attempt_id,a.quiz_id,a.score,a.max_score,
                   a.correct_count,a.question_count,a.submitted_at
            FROM quiz_attempts a WHERE a.student_id=? ORDER BY a.id DESC LIMIT 50
        ''',(student_id,)).fetchall()
    return {'recent_attempts':[dict(r) for r in attempts],'completed_lesson_ids':complete,'quizzes':[dict(r) for r in rows],
            'progress_available':progress_reader is not None,
            'can_mark_complete':progress_writer is not None and progress_reader is not None,
            'can_create_quiz':is_quiz_admin is True}

def assert_quiz_access(db, student_id, quiz_id, progress_reader):
    quiz = db.execute('''
        SELECT q.id,q.chapter_id,q.title,c.course_id FROM quizzes q
        JOIN chapters c ON c.id=q.chapter_id WHERE q.id=?
    ''', (quiz_id,)).fetchone()
    if not quiz:
        raise ApiError(404, 'الاختبار غير موجود.')
    if not db.execute('SELECT 1 FROM enrollments WHERE student_id=? AND course_id=?',
                      (student_id,quiz['course_id'])).fetchone():
        raise ApiError(403, 'سجّل في الكورس أولًا.')
    if not progress_reader:
        raise ApiError(409, 'لم يتم ربط خدمة التقدم بعد.')
    lessons = {r['id'] for r in db.execute('SELECT id FROM lessons WHERE chapter_id=?',
                                           (quiz['chapter_id'],))}
    if not lessons or not lessons.issubset(completed_ids(progress_reader,student_id)):
        raise ApiError(403, 'أكمل جميع دروس الفصل أولًا.')
    return quiz

def quiz_questions(db, quiz_id):
    return db.execute('SELECT * FROM quiz_questions WHERE quiz_id=? ORDER BY position',
                      (quiz_id,)).fetchall()

def read_quiz(db_path, student_id, quiz_id, progress_reader):
    with closing(connect(db_path)) as db:
        quiz = assert_quiz_access(db, student_id, quiz_id, progress_reader)
        questions = quiz_questions(db, quiz_id)
        return {'id':quiz_id,'title':quiz['title'],'max_score':sum(q['points'] for q in questions),
                'questions':[{'id':q['id'],'text':q['question_text'],'options':json.loads(q['options_json']),
                              'points':q['points']} for q in questions]}
        # The server never sends correct_index to the student.

def submit_quiz(db_path, student_id, body, progress_reader):
    if set(body) != {'quiz_id','answers'} or not isinstance(body.get('answers'), dict):
        raise ApiError(400, 'بيانات الإجابات غير صحيحة.')
    quiz_id = require_id(body['quiz_id'])
    answers = body['answers']
    with closing(connect(db_path, 'rw')) as db:
        with db:
            db.execute('BEGIN IMMEDIATE')
            assert_quiz_access(db, student_id, quiz_id, progress_reader)
            questions = quiz_questions(db, quiz_id)
            if not questions or set(answers) != {str(q['id']) for q in questions}:
                raise ApiError(400, 'أجب عن كل الأسئلة مرة واحدة.')
            score = correct_count = 0
            for q in questions:
                choice = answers[str(q['id'])]
                if type(choice) is not int or not 0 <= choice < len(json.loads(q['options_json'])):
                    raise ApiError(400, 'أحد الاختيارات غير صحيح.')
                if choice == q['correct_index']:
                    score += q['points']
                    correct_count += 1
            maximum = sum(q['points'] for q in questions)
            attempt = db.execute('''
                INSERT INTO quiz_attempts(student_id,quiz_id,score,max_score,correct_count,question_count,answers_json)
                VALUES (?,?,?,?,?,?,?)
            ''', (student_id,quiz_id,score,maximum,correct_count,len(questions),json.dumps(answers))).lastrowid
            return {'attempt_id':attempt,'score':score,'max_score':maximum,
                    'correct_count':correct_count,'question_count':len(questions)}

def mark_lesson(db_path, student_id, body, progress_reader, progress_writer):
    if not progress_reader or not progress_writer:
        raise ApiError(403, 'أكمل الدرس من صفحة الدرس؛ خدمة التقدم غير متاحة هنا.')
    if set(body) != {'lesson_id'}:
        raise ApiError(400, 'بيانات الدرس غير صحيحة.')
    lesson_id = require_id(body['lesson_id'])
    with closing(connect(db_path)) as db:
        row = db.execute('''
            SELECT ch.course_id FROM lessons l JOIN chapters ch ON ch.id=l.chapter_id WHERE l.id=?
        ''',(lesson_id,)).fetchone()
        if not row:
            raise ApiError(404, 'الدرس غير موجود.')
        if not db.execute('SELECT 1 FROM enrollments WHERE student_id=? AND course_id=?',
                          (student_id,row['course_id'])).fetchone():
            raise ApiError(403,'سجّل في الكورس أولًا.')
    # The shared writer must additionally enforce permission and idempotency.
    progress_writer(student_id, lesson_id)
    return {'lesson_id':lesson_id,'completed':lesson_id in completed_ids(progress_reader,student_id)}

def read_json(handler):
    if handler.headers.get('Content-Type','').split(';')[0].strip().lower() != 'application/json':
        raise ApiError(415,'الطلب يجب أن يكون JSON.')
    origin = handler.headers.get('Origin')
    if origin:
        parsed = urlsplit(origin)
        if parsed.scheme not in ('http','https') or parsed.netloc != handler.headers.get('Host'):
            raise ApiError(403,'مصدر الطلب غير مسموح.')
    try:
        length = int(handler.headers.get('Content-Length','0'))
        if not 0 < length <= 128000:
            raise ValueError
        body = json.loads(handler.rfile.read(length))
        if not isinstance(body,dict):
            raise ValueError
        return body
    except (ValueError, UnicodeError):
        raise ApiError(400,'بيانات الطلب غير صحيحة.')

def handle_assessment_request(handler, db_path=DB_PATH, *, student_id=None,
                              is_quiz_admin=False, progress_reader=None, progress_writer=None):
    """Use validated identity/role plus teammate's progress adapter. No demo auth in production."""
    path = urlsplit(handler.path).path
    routes = {'/api/learning-state':'GET','/api/quiz':'GET','/api/quizzes':'POST',
              '/api/quiz-attempts':'POST','/api/lesson-completions':'POST'}
    if path not in routes:
        return False
    try:
        if handler.command != routes[path]:
            raise ApiError(405,'طريقة الطلب غير مدعومة.')
        if not student_exists(student_id,db_path):
            raise ApiError(401,'سجّل الدخول أولًا.')
        if path == '/api/learning-state':
            data = state(db_path,student_id,progress_reader,progress_writer,is_quiz_admin)
            send_json(handler,200,data)
        elif path == '/api/quiz':
            send_json(handler,200,read_quiz(db_path,student_id,query_id(handler.path),progress_reader))
        elif path == '/api/quizzes':
            if is_quiz_admin is not True:
                raise ApiError(403,'ليس لديك صلاحية إنشاء الاختبارات.')
            send_json(handler,201,create_quiz(db_path,read_json(handler)))
        elif path == '/api/quiz-attempts':
            send_json(handler,201,submit_quiz(db_path,student_id,read_json(handler),progress_reader))
        else:
            send_json(handler,200,mark_lesson(db_path,student_id,read_json(handler),progress_reader,progress_writer))
    except ApiError as err:
        send_json(handler,err.status,{'error':err.message})
    except sqlite3.Error:
        send_json(handler,500,{'error':'تعذر الاتصال بقاعدة البيانات.'})
    return True
