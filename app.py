import streamlit as st
import pandas as pd
import sqlite3
import hashlib
import secrets
import re
from datetime import datetime

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

from career_model import (
    predict_career as ml_predict_career,
    analyze_skill_gap,
    get_all_careers,
    get_required_skills,
    get_model_status
)

# ==========================================
# PAGE CONFIG
# ==========================================

st.set_page_config(
    page_title="SkillBridge AI",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

DB = "skillbridge.db"

# ==========================================
# DATABASE
# ==========================================

def get_db():
    return sqlite3.connect(DB)


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        created_at TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS profiles(
        user_id INTEGER PRIMARY KEY,
        education TEXT,
        branch TEXT,
        college TEXT,
        career_goal TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS skills(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        skill TEXT,
        level TEXT,
        created_at TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS activities(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        activity TEXT,
        created_at TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS progress(
        user_id INTEGER PRIMARY KEY,
        completed INTEGER DEFAULT 0
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS resumes(
        user_id INTEGER PRIMARY KEY,
        score INTEGER DEFAULT 0,
        filename TEXT
    )
    """)

    conn.commit()
    conn.close()


init_db()

# ==========================================
# SECURITY
# ==========================================

def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        100000
    ).hex()

    return salt + "$" + hashed


def verify_password(password, stored):
    try:
        salt, old_hash = stored.split("$")
        return (
            hash_password(password, salt).split("$")[1]
            == old_hash
        )
    except Exception:
        return False


# ==========================================
# SESSION
# ==========================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "user_id" not in st.session_state:
    st.session_state.user_id = None

if "user_name" not in st.session_state:
    st.session_state.user_name = ""

if "page" not in st.session_state:
    st.session_state.page = "Dashboard"


# ==========================================
# DATABASE HELPERS
# ==========================================

def add_activity(user_id, activity):
    conn = get_db()

    conn.execute(
        """
        INSERT INTO activities(user_id,activity,created_at)
        VALUES(?,?,?)
        """,
        (
            user_id,
            activity,
            datetime.now().strftime("%d-%m-%Y %H:%M")
        )
    )

    conn.commit()
    conn.close()


def get_user_skills(user_id):
    conn = get_db()

    df = pd.read_sql_query(
        "SELECT skill,level FROM skills WHERE user_id=?",
        conn,
        params=(user_id,)
    )

    conn.close()
    return df


def get_profile(user_id):
    conn = get_db()

    row = conn.execute(
        """
        SELECT education,branch,college,career_goal
        FROM profiles
        WHERE user_id=?
        """,
        (user_id,)
    ).fetchone()

    conn.close()
    return row


# ==========================================
# UI DESIGN
# ==========================================

st.markdown("""
<style>

.stApp {
    background: #0b1120;
    color: #f8fafc;
}

[data-testid="stSidebar"] {
    background: #111c32;
}

[data-testid="stMetric"] {
    background: #17243b;
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #263957;
}

h1,h2,h3 {
    color: #60a5fa;
}

.stButton>button {
    background: linear-gradient(90deg,#2563eb,#7c3aed);
    color: white;
    border: none;
    border-radius: 9px;
    padding: 10px 20px;
    font-weight: bold;
}

.card {
    background: #17243b;
    border: 1px solid #293b59;
    padding: 22px;
    border-radius: 15px;
    margin-bottom: 15px;
}

.small {
    color: #94a3b8;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# AUTHENTICATION
# ==========================================

def signup_page():

    st.title("🎓 Create Your SkillBridge Account")

    st.write("Start your career development journey.")

    with st.form("signup_form"):

        name = st.text_input("Full Name")
        email = st.text_input("Email Address")
        password = st.text_input("Password", type="password")
        confirm = st.text_input(
            "Confirm Password",
            type="password"
        )

        submit = st.form_submit_button("Create Account")

        if submit:

            if not name or not email or not password:
                st.error("Please fill all required fields.")

            elif not re.match(
                r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
                email
            ):
                st.error("Enter a valid email.")

            elif len(password) < 8:
                st.error("Password must contain at least 8 characters.")

            elif password != confirm:
                st.error("Passwords do not match.")

            else:

                try:
                    conn = get_db()
                    cur = conn.cursor()

                    cur.execute("""
                    INSERT INTO users(name,email,password,created_at)
                    VALUES(?,?,?,?)
                    """, (
                        name,
                        email.lower(),
                        hash_password(password),
                        datetime.now().isoformat()
                    ))

                    user_id = cur.lastrowid

                    cur.execute(
                        "INSERT INTO profiles(user_id) VALUES(?)",
                        (user_id,)
                    )

                    cur.execute(
                        """
                        INSERT INTO progress(user_id,completed)
                        VALUES(?,0)
                        """,
                        (user_id,)
                    )

                    conn.commit()
                    conn.close()

                    st.success("Account created successfully!")

                    st.info("Now login with your account.")

                except sqlite3.IntegrityError:
                    st.error("Email already registered.")


def login_page():

    st.title("🎓 SkillBridge AI")
    st.subheader("Welcome Back!")

    with st.form("login_form"):

        email = st.text_input("Email Address")
        password = st.text_input("Password", type="password")

        submit = st.form_submit_button("Login")

        if submit:

            conn = get_db()

            row = conn.execute(
                """
                SELECT id,name,password
                FROM users
                WHERE email=?
                """,
                (email.lower(),)
            ).fetchone()

            conn.close()

            if row and verify_password(password, row[2]):

                st.session_state.logged_in = True
                st.session_state.user_id = row[0]
                st.session_state.user_name = row[1]
                st.session_state.page = "Dashboard"

                add_activity(
                    row[0],
                    "Logged into SkillBridge AI"
                )

                st.rerun()

            else:
                st.error("Invalid email or password.")


def forgot_password_page():

    st.title("🔐 Reset Password")

    st.info("Enter your registered email and choose a new password.")

    with st.form("reset_form"):

        email = st.text_input("Registered Email")

        new_password = st.text_input(
            "New Password",
            type="password"
        )

        confirm = st.text_input(
            "Confirm New Password",
            type="password"
        )

        submit = st.form_submit_button("Reset Password")

        if submit:

            if not email or not new_password:
                st.error("Fill all fields.")

            elif len(new_password) < 8:
                st.error("Password must contain at least 8 characters.")

            elif new_password != confirm:
                st.error("Passwords do not match.")

            else:

                conn = get_db()

                cur = conn.cursor()

                cur.execute(
                    """
                    UPDATE users
                    SET password=?
                    WHERE email=?
                    """,
                    (
                        hash_password(new_password),
                        email.lower()
                    )
                )

                if cur.rowcount > 0:
                    conn.commit()
                    st.success("Password updated. You can login now.")
                else:
                    st.error("Email not found.")

                conn.close()


# ==========================================
# AUTH NAVIGATION
# ==========================================

if not st.session_state.logged_in:

    st.sidebar.title("🎓 SkillBridge AI")

    auth_choice = st.sidebar.radio(
        "Account",
        ["Login", "Signup", "Forgot Password"]
    )

    if auth_choice == "Login":
        login_page()

    elif auth_choice == "Signup":
        signup_page()

    else:
        forgot_password_page()

    st.stop()


# ==========================================
# USER INFORMATION
# ==========================================

uid = st.session_state.user_id
name = st.session_state.user_name

CAREERS = get_all_careers()


# ==========================================
# ML HELPER
# ==========================================

def get_ml_prediction(user_skills):

    if not user_skills:
        return "Not enough skills", 0

    try:
        career, confidence = ml_predict_career(user_skills)
        return career, confidence

    except Exception as error:
        st.error(f"Career prediction error: {error}")
        return "Not enough skills", 0


# ==========================================
# SIDEBAR NAVIGATION
# ==========================================

st.sidebar.title("🚀 SkillBridge AI")

st.sidebar.write(f"Welcome, {name}")

pages = [
    "Dashboard",
    "My Profile",
    "Skill Analyzer",
    "Career Predictor",
    "Resume Analyzer",
    "Learning Roadmap",
    "My Progress"
]

selected = st.sidebar.radio(
    "MAIN MENU",
    pages,
    index=pages.index(st.session_state.page)
    if st.session_state.page in pages else 0
)

st.session_state.page = selected

st.sidebar.divider()

if st.sidebar.button(
    "🚪 Logout",
    use_container_width=True
):

    st.session_state.logged_in = False
    st.session_state.user_id = None
    st.session_state.user_name = ""
    st.session_state.page = "Dashboard"

    st.rerun()


# ==========================================
# DASHBOARD
# ==========================================

if selected == "Dashboard":

    st.title("👨‍🎓 Student Welcome Dashboard")

    st.markdown(f"### Welcome Back, {name}! 👋")

    st.write(
        "Your personal AI-powered career development platform."
    )

    skills_df = get_user_skills(uid)

    user_skills = (
        skills_df["skill"].tolist()
        if not skills_df.empty else []
    )

    total_skills = len(user_skills)

    career, confidence = get_ml_prediction(user_skills)

    conn = get_db()

    resume = conn.execute(
        "SELECT score FROM resumes WHERE user_id=?",
        (uid,)
    ).fetchone()

    progress = conn.execute(
        "SELECT completed FROM progress WHERE user_id=?",
        (uid,)
    ).fetchone()

    activities = pd.read_sql_query(
        """
        SELECT activity,created_at
        FROM activities
        WHERE user_id=?
        ORDER BY id DESC
        LIMIT 5
        """,
        conn,
        params=(uid,)
    )

    conn.close()

    resume_score = resume[0] if resume else 0
    completed = progress[0] if progress else 0

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Skills Learned", total_skills)
    c2.metric("Resume Score", f"{resume_score}/100")
    c3.metric("ML Confidence", f"{confidence}%")
    c4.metric("Learning Progress", f"{completed}%")

    st.divider()

    left, right = st.columns(2)

    with left:

        st.subheader("📊 Your Career Overview")

        overview = pd.DataFrame({
            "Category": [
                "Skills",
                "Resume",
                "ML Confidence",
                "Learning"
            ],
            "Score": [
                min(total_skills * 10, 100),
                resume_score,
                confidence,
                completed
            ]
        })

        st.bar_chart(overview.set_index("Category"))

    with right:

        st.subheader("🎯 ML Career Recommendation")

        if career != "Not enough skills":

            st.markdown(
                f"""
                <div class="card">
                <h2>🚀 {career}</h2>
                <h3>{confidence}% Model Confidence</h3>
                <p class="small">
                Predicted using Decision Tree Machine Learning.
                </p>
                </div>
                """,
                unsafe_allow_html=True
            )

        else:
            st.info("Add skills to receive ML career recommendations.")

        st.subheader("📚 Quick Actions")

        if st.button("➕ Add New Skills"):
            st.session_state.page = "Skill Analyzer"
            st.rerun()

        if st.button("📄 Analyze Resume"):
            st.session_state.page = "Resume Analyzer"
            st.rerun()

    st.divider()

    st.subheader("🕒 Recent Activities")

    if not activities.empty:

        st.dataframe(
            activities,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("Your recent activities will appear here.")


# ==========================================
# STUDENT PROFILE
# ==========================================

elif selected == "My Profile":

    st.title("👤 Student Profile")

    conn = get_db()

    user = conn.execute(
        "SELECT name,email FROM users WHERE id=?",
        (uid,)
    ).fetchone()

    conn.close()

    profile = get_profile(uid)

    with st.form("profile_form"):

        st.subheader("Personal Information")

        full_name = st.text_input(
            "Full Name",
            value=user[0]
        )

        st.text_input(
            "Email",
            value=user[1],
            disabled=True
        )

        education_options = [
            "BE / BTech",
            "BSc",
            "BCA",
            "MCA",
            "MTech",
            "Other"
        ]

        education = st.selectbox(
            "Education",
            education_options,
            index=education_options.index(profile[0])
            if profile and profile[0] in education_options else 0
        )

        branch = st.text_input(
            "Branch",
            value=profile[1] if profile and profile[1] else ""
        )

        college = st.text_input(
            "College Name",
            value=profile[2] if profile and profile[2] else ""
        )

        goal = st.selectbox(
            "Career Goal",
            CAREERS,
            index=CAREERS.index(profile[3])
            if profile and profile[3] in CAREERS else 0
        )

        save = st.form_submit_button("Save Profile")

        if save:

            conn = get_db()

            conn.execute(
                "UPDATE users SET name=? WHERE id=?",
                (full_name, uid)
            )

            conn.execute("""
            UPDATE profiles
            SET education=?,branch=?,college=?,career_goal=?
            WHERE user_id=?
            """, (
                education,
                branch,
                college,
                goal,
                uid
            ))

            conn.commit()
            conn.close()

            st.session_state.user_name = full_name

            add_activity(uid, "Updated student profile")

            st.success("Profile updated successfully!")

            st.rerun()


# ==========================================
# SKILL ANALYZER
# ==========================================

elif selected == "Skill Analyzer":

    st.title("🧠 AI Skill Analyzer")

    st.write("Add your skills and track your development.")

    all_skills = sorted(set(
        skill
        for career in CAREERS
        for skill in get_required_skills(career)
    ))

    with st.form("skill_form"):

        skill = st.selectbox(
            "Select Skill",
            all_skills
        )

        level = st.selectbox(
            "Skill Level",
            ["Beginner", "Intermediate", "Advanced"]
        )

        submit = st.form_submit_button("Add Skill")

        if submit:

            conn = get_db()

            existing = conn.execute(
                """
                SELECT id
                FROM skills
                WHERE user_id=? AND skill=?
                """,
                (uid, skill)
            ).fetchone()

            if existing:

                conn.execute(
                    "UPDATE skills SET level=? WHERE id=?",
                    (level, existing[0])
                )

                st.success("Skill level updated!")

            else:

                conn.execute("""
                INSERT INTO skills(user_id,skill,level,created_at)
                VALUES(?,?,?,?)
                """, (
                    uid,
                    skill,
                    level,
                    datetime.now().isoformat()
                ))

                st.success("Skill added successfully!")

            conn.commit()
            conn.close()

            add_activity(uid, f"Added or updated skill: {skill}")

            st.rerun()

    st.divider()

    st.subheader("📚 My Skills")

    df = get_user_skills(uid)

    if not df.empty:

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        skill_to_delete = st.selectbox(
            "Select skill to remove",
            df["skill"].tolist()
        )

        if st.button("Remove Skill"):

            conn = get_db()

            conn.execute(
                """
                DELETE FROM skills
                WHERE user_id=? AND skill=?
                """,
                (uid, skill_to_delete)
            )

            conn.commit()
            conn.close()

            add_activity(uid, f"Removed skill: {skill_to_delete}")

            st.success("Skill removed!")

            st.rerun()

    else:
        st.info("No skills added yet.")


# ==========================================
# ML CAREER PREDICTOR
# ==========================================

elif selected == "Career Predictor":

    st.title("🚀 AI Career Predictor")

    st.write(
        "Predict your career path using Machine Learning."
    )

    df = get_user_skills(uid)

    user_skills = (
        df["skill"].tolist()
        if not df.empty else []
    )

    st.subheader("🧠 Your Registered Skills")

    if user_skills:

        st.write(", ".join(user_skills))

    else:

        st.warning("Add your skills first using Skill Analyzer.")

    model_status = get_model_status()

    with st.expander("🔬 Machine Learning Model Information"):

        m1, m2, m3 = st.columns(3)

        m1.metric("Algorithm", model_status["model"])
        m2.metric("Training Samples", model_status["training_samples"])
        m3.metric("Career Categories", model_status["career_categories"])

        st.write("Status:", model_status["status"])

    if st.button("🤖 Predict My Career", use_container_width=True):

        if not user_skills:

            st.warning("Please add skills first.")

        else:

            predicted_career, confidence = get_ml_prediction(
                user_skills
            )

            st.session_state.last_prediction = predicted_career
            st.session_state.last_confidence = confidence

            add_activity(uid, "Used ML Career Predictor")

    if "last_prediction" in st.session_state:

        predicted_career = st.session_state.last_prediction
        confidence = st.session_state.last_confidence

        st.divider()

        st.success(
            f"Predicted Career: {predicted_career}"
        )

        st.metric(
            "Model Confidence",
            f"{confidence}%"
        )

        st.progress(confidence / 100)

        st.caption(
            "Confidence is the model's probability estimate, "
            "not a verified measure of prediction accuracy."
        )

        st.divider()

        st.subheader("🎯 Career Skill Gap Analysis")

        gap = analyze_skill_gap(
            predicted_career,
            user_skills
        )

        st.metric(
            "Skill Match",
            f"{gap['match_percentage']}%"
        )

        st.progress(
            gap["match_percentage"] / 100
        )

        col1, col2 = st.columns(2)

        with col1:

            st.subheader("✅ Available Skills")

            if gap["available_skills"]:

                for skill in gap["available_skills"]:
                    st.write("✔️", skill)

            else:
                st.info("No matching skills yet.")

        with col2:

            st.subheader("📌 Missing Skills")

            if gap["missing_skills"]:

                for skill in gap["missing_skills"]:
                    st.write("❌", skill)

            else:
                st.success("You have all listed required skills!")

        st.divider()

        st.subheader("📚 Required Skills")

        for skill in get_required_skills(predicted_career):
            st.write("🎯", skill)

    st.divider()

    st.subheader("💡 Available Career Paths")

    for career in CAREERS:
        st.write("🚀", career)


# ==========================================
# RESUME ANALYZER
# ==========================================

elif selected == "Resume Analyzer":

    st.title("📄 AI Resume Analyzer")

    st.write("Upload your PDF resume to analyze its content.")

    uploaded = st.file_uploader(
        "Upload Resume PDF",
        type=["pdf"]
    )

    if uploaded:

        st.success(f"Uploaded: {uploaded.name}")

        if PdfReader is None:

            st.error("Install pypdf to analyze PDF.")

        else:

            try:

                reader = PdfReader(uploaded)

                text = ""

                for page in reader.pages:
                    text += page.extract_text() or ""

                st.subheader("📋 Resume Analysis")

                st.write(f"Total Characters: {len(text)}")

                keywords = [
                    "python",
                    "machine learning",
                    "artificial intelligence",
                    "sql",
                    "communication",
                    "project",
                    "education",
                    "experience",
                    "data science",
                    "problem solving",
                    "java",
                    "html",
                    "css",
                    "javascript",
                    "deep learning"
                ]

                found = [
                    word for word in keywords
                    if word in text.lower()
                ]

                score = min(
                    100,
                    round(len(found) / len(keywords) * 100)
                )

                st.metric(
                    "Resume Keyword Coverage",
                    f"{score}/100"
                )

                st.progress(score / 100)

                st.subheader("✅ Detected Keywords")

                if found:

                    for word in found:
                        st.write("✔️", word)

                else:
                    st.info("No listed keywords detected.")

                missing = [
                    word for word in keywords
                    if word not in text.lower()
                ]

                st.subheader("📌 Missing Keywords")

                for word in missing:
                    st.write("•", word)

                conn = get_db()

                conn.execute("""
                INSERT INTO resumes(user_id,score,filename)
                VALUES(?,?,?)
                ON CONFLICT(user_id)
                DO UPDATE SET
                score=excluded.score,
                filename=excluded.filename
                """, (
                    uid,
                    score,
                    uploaded.name
                ))

                conn.commit()
                conn.close()

                add_activity(uid, "Analyzed resume")

                st.info(
                    "This score measures keyword coverage only. "
                    "It is not a professional ATS score."
                )

            except Exception as e:

                st.error(f"PDF reading error: {e}")


# ==========================================
# LEARNING ROADMAP
# ==========================================

elif selected == "Learning Roadmap":

    st.title("🗺️ Personalized Learning Roadmap")

    profile = get_profile(uid)

    goal = (
        profile[3]
        if profile and profile[3]
        else "AI / ML Engineer"
    )

    st.subheader(f"🎯 Career Goal: {goal}")

    roadmap = {

        "AI / ML Engineer": [
            "Python Programming",
            "Mathematics and Statistics",
            "NumPy and Pandas",
            "Data Visualization",
            "Machine Learning",
            "Deep Learning",
            "NLP",
            "AI Projects",
            "Model Deployment"
        ],

        "Data Scientist": [
            "Python",
            "Statistics",
            "SQL",
            "Pandas",
            "Data Visualization",
            "Machine Learning",
            "Data Science Projects"
        ],

        "Web Developer": [
            "HTML",
            "CSS",
            "JavaScript",
            "React",
            "Python",
            "SQL",
            "Web Development Projects"
        ],

        "Software Engineer": [
            "Python or Java",
            "Data Structures",
            "Algorithms",
            "SQL",
            "Git and GitHub",
            "Software Projects"
        ],

        "Cybersecurity Analyst": [
            "Computer Networks",
            "Linux",
            "Python",
            "Cybersecurity Fundamentals",
            "Security Tools",
            "Practical Projects"
        ],

        "UI / UX Designer": [
            "Design Fundamentals",
            "Figma",
            "Wireframing",
            "Prototyping",
            "UX Research",
            "Portfolio Projects"
        ]
    }

    selected_roadmap = roadmap.get(
        goal,
        roadmap["AI / ML Engineer"]
    )

    st.write("Mark your completed learning stages.")

    selected_tasks = st.multiselect(
        "Completed Topics",
        selected_roadmap,
        key="roadmap_tasks"
    )

    if st.button("Save Learning Progress"):

        percentage = round(
            len(selected_tasks) / len(selected_roadmap) * 100
        )

        conn = get_db()

        conn.execute(
            """
            UPDATE progress
            SET completed=?
            WHERE user_id=?
            """,
            (percentage, uid)
        )

        conn.commit()
        conn.close()

        add_activity(uid, "Updated learning roadmap")

        st.success(
            f"Learning progress saved: {percentage}%"
        )

        st.rerun()

    for i, topic in enumerate(selected_roadmap, 1):

        st.markdown(
            f"""
            <div class="card">
            <h4>Step {i}: {topic}</h4>
            <p class="small">
            Career development learning stage
            </p>
            </div>
            """,
            unsafe_allow_html=True
        )


# ==========================================
# MY PROGRESS
# ==========================================

elif selected == "My Progress":

    st.title("📈 My Learning Progress")

    conn = get_db()

    progress = conn.execute(
        """
        SELECT completed
        FROM progress
        WHERE user_id=?
        """,
        (uid,)
    ).fetchone()

    activities = pd.read_sql_query(
        """
        SELECT activity,created_at
        FROM activities
        WHERE user_id=?
        ORDER BY id DESC
        """,
        conn,
        params=(uid,)
    )

    conn.close()

    percentage = progress[0] if progress else 0

    st.metric(
        "Overall Learning Progress",
        f"{percentage}%"
    )

    st.progress(percentage / 100)

    st.subheader("📊 Performance")

    skills = get_user_skills(uid)

    st.metric("Skills Learned", len(skills))

    st.metric(
        "Completed Learning Progress",
        f"{percentage}%"
    )

    st.divider()

    st.subheader("🕒 Activity History")

    if not activities.empty:

        st.dataframe(
            activities,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No activities recorded yet.")


# ==========================================
# FOOTER
# ==========================================

st.sidebar.divider()

st.sidebar.caption(
    "SkillBridge AI | Student Career Platform"
)

st.sidebar.caption(
    "Developed with Python, Streamlit & Machine Learning"
)