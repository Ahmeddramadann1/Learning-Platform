"""Chapter assessment service. Auth and learning progress are injected by the host."""
import json
import sqlite3
import os
from urllib.parse import urlsplit
from backend.course_management import RequestError as ApiError, reply, read_json_body, positive_id

def text_field(value, max_length):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > max_length:
        raise ApiError(400, 'راجع النصوص وطولها.')
    return value.strip()

def validate_quiz(body):
    if not isinstance(body, dict) or set(body) != {'chapter_id', 'title', 'questions'}:
        raise ApiError(400, 'بيانات الاختبار غير صحيحة.')
    chapter_id = positive_id(body['chapter_id'])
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

def create_quiz(db, body):
    chapter_id, title, questions = validate_quiz(body)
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

def completed_ids(db, student_id):
    return {r[0] for r in db.execute('SELECT lesson_id FROM progress WHERE student_id=?', (student_id,))}

def state(db, student_id, is_quiz_admin):
    complete = sorted(completed_ids(db, student_id))
    rows = db.execute("""
        SELECT q.id,q.chapter_id,q.title,COUNT(qq.id) AS question_count,
               COALESCE(SUM(qq.points),0) AS max_score,0 AS attempts,NULL AS best_score
        FROM quizzes q LEFT JOIN quiz_questions qq ON qq.quiz_id=q.id
        GROUP BY q.id ORDER BY q.id
    """).fetchall()
    return {"recent_attempts":[], "completed_lesson_ids":complete,
            "quizzes":[dict(r) for r in rows], "progress_available":True,
            "can_mark_complete":True,"can_create_quiz":is_quiz_admin is True}


def handle_assessment_request(handler, connect):
    """Use the team's authenticated session and existing progress table."""
    path = urlsplit(handler.path).path
    routes = {"/api/learning-state":"GET", "/api/quizzes":"POST"}
    if path not in routes:
        return False
    try:
        if handler.command != routes[path]:
            raise ApiError(405, "طريقة الطلب غير مدعومة.")
        student = handler.get_current_student()
        if not student:
            raise ApiError(401, "سجّل الدخول أولًا.")
        body = read_json_body(handler) if handler.command == "POST" else None
        with connect() as db:
            db.execute("PRAGMA foreign_keys = ON")
            db.row_factory = sqlite3.Row
            if handler.command == "POST":
                db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT email FROM students WHERE id=?", (student["id"],)).fetchone()
            if not row:
                raise ApiError(401, "سجّل الدخول أولًا.")
            authors = {value.strip() for value in
                       os.environ.get("LEARNING_QUIZ_AUTHOR_IDS", "").split(",") if value.strip()}
            can_author = str(student["id"]) in authors
            if path == "/api/learning-state":
                data = state(db, student["id"], can_author)
            else:
                if not can_author:
                    raise ApiError(403, "ليس لديك صلاحية إنشاء الاختبارات.")
                data = create_quiz(db, body)
        reply(handler, 201 if handler.command == "POST" else 200, data)
    except ApiError as err:
        reply(handler, err.status, {"error": err.message})
    except sqlite3.Error:
        reply(handler, 500, {"error": "تعذر الاتصال بقاعدة البيانات."})
    return True
