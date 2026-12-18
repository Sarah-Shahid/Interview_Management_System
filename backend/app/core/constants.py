"""Defaults from PRD.md section 11, awaiting DataQuartz confirmation."""

YOE_BAND_JUNIOR_MAX = 2  # below this -> Junior
YOE_BAND_MID_MAX = 5  # 2..5 inclusive -> Mid, above -> Senior

BAND_TARGET_DIFFICULTY = {
    "Junior": "Easy",
    "Mid": "Medium",
    "Senior": "Hard",
}
DIFFICULTY_LEVEL = {"Easy": 0, "Medium": 1, "Hard": 2}

STAGE_ORDER = ["Warm-up", "Core Technical", "Problem Solving", "Wrap-up"]
STAGE_PERCENT = {
    "Warm-up": 10,
    "Core Technical": 50,
    "Problem Solving": 30,
    "Wrap-up": 10,
}

STRENGTH_THRESHOLD = 4.0
GAP_THRESHOLD = 3.0

SESSION_TIMEOUT_MINUTES = 30
JWT_LIFETIME_MINUTES = 30
COOKIE_NAME = "tech_recruit_session"

ROLES = ("Interviewer", "Admin")
QUESTION_CATEGORIES = ("Warm-up", "Core Technical", "Problem Solving", "Wrap-up")
QUESTION_DIFFICULTIES = ("Easy", "Medium", "Hard")
INTERVIEW_STATUSES = ("Scheduled", "In Progress", "Completed", "Cancelled")
IQ_STATUSES = ("Pending", "Asked", "Skipped")
