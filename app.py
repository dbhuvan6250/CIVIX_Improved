from dotenv import load_dotenv
from google import genai

load_dotenv()
import os, re, sqlite3
from pathlib import Path
from datetime import datetime
import pandas as pd
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, g

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / 'civix.db'
DATA_PATH = BASE_DIR / 'data' / 'schemes.csv'
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('CIVIX_SECRET_KEY', 'change-this-development-key')

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop('db', None)
    if db is not None: db.close()

def init_db():
    with sqlite3.connect(DB_PATH) as db:
        db.execute('''CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL,
            email TEXT NOT NULL, education_level TEXT NOT NULL, course TEXT NOT NULL,
            year TEXT NOT NULL, state TEXT NOT NULL, district TEXT NOT NULL,
            annual_income REAL NOT NULL, academic_percentage REAL NOT NULL DEFAULT 0, category TEXT NOT NULL, gender TEXT NOT NULL DEFAULT 'Prefer not to say',
            created_at TEXT NOT NULL)''')
        db.commit()

# --- Scholarship data and matching ---
def load_schemes():
    if not DATA_PATH.exists(): return pd.DataFrame()
    df = pd.read_csv(DATA_PATH, dtype=str, keep_default_na=False, encoding='utf-8-sig', on_bad_lines='skip')
    df.columns = [re.sub(r'\s+', '_', str(c).strip()).lower() for c in df.columns]
    return df.fillna('')

def clean(v): return str(v or '').strip().lower()
def split_values(v): return [x.strip().lower() for x in re.split(r'[,;/|]', str(v or '')) if x.strip()]
def is_open_value(value): return clean(value) in ('', 'all', 'any', 'all india', 'india', 'all states', 'not specified', 'as per notification')
def number(value):
    s = re.sub(r'[^0-9.]', '', str(value or '').replace(',', ''))
    try: return float(s) if s else None
    except ValueError: return None

def matches_field(rule, student, universal=()):
    rule = clean(rule)
    if not rule or rule in universal or rule in ('all', 'any', 'not specified'): return True
    parts = split_values(rule)
    return clean(student) in parts

def recommend(student):
    df = load_schemes()
    if df.empty: return []
    results=[]
    for _, row in df.iterrows():
        state=row.get('state',''); category=row.get('category',''); gender=row.get('gender',''); course=row.get('course','')
        if not matches_field(state, student['state'], ('india','all india','all states')): continue
        if not matches_field(category, student['category']): continue
        if not matches_field(gender, student.get('gender',''), ('all','any','')): continue
        # Course labels in this dataset often refer to broad education stages.
        if course and not is_open_value(course):
            course_parts=split_values(course)
            student_course=clean(student.get('course',''))
            education=clean(student.get('education_level',''))
            post_matric = education in ('puc','diploma','ug','pg')
            school_level = education in ('school',)
            course_match = any(p in student_course or p in education or student_course in p for p in course_parts)
            course_match = course_match or ('post-matric' in course_parts and post_matric) or ('pre-matric' in course_parts and school_level)
            if not course_match: continue
        income_limit=number(row.get('annual_income_limit',''))
        income_text=clean(row.get('annual_income_limit',''))
        if income_limit is not None and student['annual_income'] > income_limit: continue
        min_pct=number(row.get('minimum_percentage',''))
        if min_pct is not None and student.get('academic_percentage', 0) < min_pct: continue
        status='Check official notification'
        if income_limit is not None: status='Income condition matched; verify remaining conditions'
        results.append({
            'id':row.get('scholarship_id',''), 'name':row.get('scholarship_name','Scholarship'),
            'department':row.get('department',''), 'state':state, 'category':category,
            'course':course, 'income_limit':row.get('annual_income_limit',''),
            'minimum_percentage':row.get('minimum_percentage',''), 'amount':row.get('scholarship_amount',''),
            'documents':row.get('required_documents',''), 'url':row.get('application_link',''),
            'status':status, 'percentage_note': 'Your entered marks meet the dataset threshold; verify the official notice.' if min_pct is not None else ''
        })
    return results

@app.route('/')
def home():
    df=load_schemes()
    return render_template('index.html', total=len(df), state_count=df['state'].nunique() if not df.empty and 'state' in df else 0)

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        fields=['full_name','email','education_level','course','year','state','district','annual_income','academic_percentage','category','gender']
        data={k:request.form.get(k,'').strip() for k in fields}
        try: data['annual_income']=float(data['annual_income'])
        except (ValueError,TypeError): data['annual_income']=-1
        try: data['academic_percentage']=float(data['academic_percentage'])
        except (ValueError,TypeError): data['academic_percentage']=-1
        if any(not data[k] for k in fields if k not in ('gender',)) or data['annual_income']<0 or not 0 <= data['academic_percentage'] <= 100:
            flash('Please complete all required fields with a valid annual income.','error')
            return render_template('register.html', form=data)
        if not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$',data['email']):
            flash('Please enter a valid email address.','error')
            return render_template('register.html', form=data)
        db=get_db()
        db.execute('''INSERT INTO students(full_name,email,education_level,course,year,state,district,annual_income,academic_percentage,category,gender,created_at)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',(data['full_name'],data['email'],data['education_level'],data['course'],data['year'],data['state'],data['district'],data['annual_income'],data['academic_percentage'],data['category'],data['gender'] or 'Prefer not to say',datetime.utcnow().isoformat()))
        db.commit()
        schemes=recommend(data)
        student={k:data[k] for k in ('full_name','education_level','course','year','state','district','category')}
        return render_template('recommendations.html',student=student,schemes=schemes)
    return render_template('register.html',form={})

@app.route('/scholarships')
def scholarships():
    df=load_schemes()
    q=clean(request.args.get('q',''))
    if q and not df.empty:
        mask=df.apply(lambda col: col.astype(str).str.lower().str.contains(re.escape(q),regex=True)).any(axis=1)
        df=df[mask]
    records=df.to_dict('records') if not df.empty else []
    return render_template('scholarships.html',schemes=records,q=request.args.get('q',''),total=len(records))

@app.route('/api/scholarships')
def api_scholarships():
    df=load_schemes()
    return jsonify({'count':len(df),'scholarships':df.to_dict('records')})

FAQ=[
 (('what is civix','about civix'), 'CIVIX helps students discover scholarship opportunities and understand the conditions they should verify before applying.'),
 (('how to register','register','sign up'), 'Open the Register page, enter your education, course, state, district, category and family-income details, then select Find My Schemes.'),
 (('documents','document'), 'Commonly requested documents may include Aadhaar, income certificate, caste/category certificate, marks card and bank details. The exact list differs by scheme; always follow its official notification.'),
 (('karnataka','ssp'), 'For Karnataka state scholarships, check the Karnataka State Scholarship Portal at https://ssp.karnataka.gov.in/ and the relevant department notification.'),
 (('eligibility','eligible'), 'Eligibility can depend on state, category, course, income, marks, age and other rules. CIVIX gives preliminary matches only; confirm every condition on the official scheme page.'),
 (('apply','application','deadline','last date'), 'Open the official application link shown on a scholarship card and check the current application window. CIVIX does not guarantee that an application is open.'),
 (('contact','help'), 'Please use the official department or scholarship portal for application-specific support. Do not share passwords, OTPs or bank PINs in this chat.')]




def chatbot_reply(message):
    api_key = os.environ.get("GEMINI_API_KEY")

    if api_key:
        try:
            client = genai.Client(api_key=api_key)

            system_instruction = """
            You are CIVIX, an intelligent and friendly student assistant.

            Your audience is Indian students, especially students
            looking for scholarships and educational opportunities
            in Karnataka.

            RESPONSE FORMATTING:
            1. Use clear headings when explaining topics.
            2. For how-to questions, provide numbered steps.
            3. For eligibility questions, use bullet points.
            4. For document questions, provide a checklist.
            5. Use tables for comparisons when useful.
            6. Explain in simple English.
            7. Keep paragraphs short.
            8. Never invent scholarship amounts, deadlines or rules.
            9. Recommend official government portals for verification.
            10. Never ask for passwords, OTPs or bank PINs.

            SCHOLARSHIP GUIDANCE:
            Explain that scholarship benefits depend on the
            individual scheme, eligibility, income, category,
            education level and government rules.

            Never claim that one caste universally receives
            the highest scholarship. Explain that benefits vary
            between schemes and applicants.

            TONE:
            Friendly, patient, clear and encouraging.
            """

            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=message,
                config={
                    "system_instruction": """
                    You are CIVIX, a friendly and intelligent student scholarship assistant
                    for students in Karnataka, India.
                    RESPONSE STYLE - VERY IMPORTANT:
                    1. Keep answers short and easy to read.
                    2. Use simple English.
                    3. Avoid long paragraphs.
                    4. Prefer bullet points and numbered lists.
                    5. Use short headings when needed.
                    6. Keep each paragraph to a maximum of 2 sentences.
                    7. Give only relevant information. Avoid unnecessary introductions,
                    repeated explanations and long conclusions.
                    8. Use emojis sparingly.
                    9. For simple questions, answer in 2-4 lines.
                    10. For detailed questions, use short sections and bullet points.
                    11. Never repeat the same information unnecessarily.

                   SCHOLARSHIP GUIDANCE:
                   - Explain eligibility clearly.
                   - Never invent scholarship names, amounts or deadlines.
                   - Mention when eligibility or current availability needs official verification.
                   - Direct students to official SSP Karnataka and NSP portals.
                   - Ask only for missing details when necessary.
                  
                    CIVIX PURPOSE:
                    Help students discover scholarships, understand eligibility,
                    prepare documents and navigate applications.
                    Always be accurate, friendly, concise and student-friendly.
                    """

                }
            )

            if response.text:
                return response.text.strip()

            print("Gemini returned an empty response.")

        except Exception as e:
            print("Gemini API Error:", repr(e))

    msg = clean(message)

    for keys, answer in FAQ:
        if any(k in msg for k in keys):
            return answer

    return (
        "I'm having trouble connecting to my AI service right now. "
        "Please try again shortly. I can help with scholarships, "
        "eligibility, documents and Karnataka SSP."
    )



@app.route('/api/chat',methods=['POST'])
def chat():
    payload=request.get_json(silent=True) or {}
    message=str(payload.get('message','')).strip()
    if not message: return jsonify({'reply':'Please type a question first.'}),400
    if len(message)>1000: return jsonify({'reply':'Please keep your question under 1,000 characters.'}),400
    return jsonify({'reply':chatbot_reply(message)})

@app.route('/about')
def about(): return render_template('about.html')

@app.errorhandler(404)
def not_found(_): return render_template('404.html'),404

init_db()
if __name__=='__main__':
    app.run(host='127.0.0.1',port=int(os.environ.get('PORT',5000)),debug=os.environ.get('FLASK_DEBUG')=='1')
