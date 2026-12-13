# ==========================================
# SKILLBRIDGE AI
# MACHINE LEARNING CAREER PREDICTION
# ==========================================

import pandas as pd
from sklearn.tree import DecisionTreeClassifier
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split


# ==========================================
# TRAINING DATASET
# ==========================================

training_data = [

    ("Python Machine Learning Statistics Deep Learning", "AI / ML Engineer"),
    ("Python Machine Learning SQL Statistics", "Data Scientist"),
    ("Python Deep Learning NLP AI", "AI / ML Engineer"),
    ("Python TensorFlow Machine Learning", "AI / ML Engineer"),

    ("Python SQL Pandas Statistics", "Data Scientist"),
    ("Python Data Analysis SQL Visualization", "Data Scientist"),

    ("HTML CSS JavaScript React", "Web Developer"),
    ("HTML CSS JavaScript Python", "Web Developer"),
    ("HTML CSS React JavaScript", "Web Developer"),

    ("Java Python DSA Algorithms SQL", "Software Engineer"),
    ("Java DSA Programming Git", "Software Engineer"),
    ("Python Java Problem Solving", "Software Engineer"),

    ("Networking Linux Cybersecurity Python", "Cybersecurity Analyst"),
    ("Linux Networking Security Python", "Cybersecurity Analyst"),

    ("Figma UI UX Design Wireframing", "UI / UX Designer"),
    ("Figma Prototyping UX Research", "UI / UX Designer"),

]


# ==========================================
# DATA PREPARATION
# ==========================================

X = [item[0] for item in training_data]

y = [item[1] for item in training_data]


# ==========================================
# MACHINE LEARNING MODEL
# ==========================================

model = Pipeline([
    (
        "vectorizer",
        CountVectorizer()
    ),
    (
        "classifier",
        DecisionTreeClassifier(
            max_depth=8,
            random_state=42
        )
    )
])


# ==========================================
# MODEL TRAINING
# ==========================================

model.fit(X, y)


# ==========================================
# CAREER PREDICTION
# ==========================================

def predict_career(skills):

    if not skills:

        return "Not enough skills", 0

    if isinstance(skills, str):

        skills = [skills]

    user_input = " ".join(skills)

    prediction = model.predict([user_input])[0]

    probabilities = model.predict_proba(
        [user_input]
    )[0]

    confidence = round(
        max(probabilities) * 100,
        2
    )

    return prediction, confidence


# ==========================================
# CAREER RECOMMENDATIONS
# ==========================================

CAREER_SKILLS = {

    "AI / ML Engineer": [
        "Python",
        "Machine Learning",
        "Deep Learning",
        "Statistics",
        "TensorFlow",
        "NLP"
    ],

    "Data Scientist": [
        "Python",
        "SQL",
        "Pandas",
        "Statistics",
        "Data Visualization"
    ],

    "Web Developer": [
        "HTML",
        "CSS",
        "JavaScript",
        "React",
        "Python"
    ],

    "Software Engineer": [
        "Java",
        "Python",
        "DSA",
        "Algorithms",
        "Git"
    ],

    "Cybersecurity Analyst": [
        "Networking",
        "Linux",
        "Cybersecurity",
        "Python"
    ],

    "UI / UX Designer": [
        "Figma",
        "UI Design",
        "UX Research",
        "Wireframing",
        "Prototyping"
    ]

}


# ==========================================
# SKILL GAP ANALYSIS
# ==========================================

def analyze_skill_gap(career, user_skills):

    required = CAREER_SKILLS.get(career, [])

    user_skills = [
        skill.lower()
        for skill in user_skills
    ]

    available = [
        skill for skill in required
        if skill.lower() in user_skills
    ]

    missing = [
        skill for skill in required
        if skill.lower() not in user_skills
    ]

    percentage = round(
        len(available) / len(required) * 100
    ) if required else 0

    return {
        "career": career,
        "available_skills": available,
        "missing_skills": missing,
        "match_percentage": percentage
    }


# ==========================================
# ALL CAREER OPTIONS
# ==========================================

def get_all_careers():

    return list(CAREER_SKILLS.keys())


# ==========================================
# REQUIRED SKILLS
# ==========================================

def get_required_skills(career):

    return CAREER_SKILLS.get(career, [])


# ==========================================
# MODEL STATUS
# ==========================================

def get_model_status():

    return {
        "model": "Decision Tree Classifier",
        "algorithm": "Machine Learning",
        "status": "Trained Successfully",
        "training_samples": len(training_data),
        "career_categories": len(CAREER_SKILLS)
    }