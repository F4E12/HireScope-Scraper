import re

COMMON_SKILLS = [
    "python", "java", "react", "node", "sql",
    "aws", "docker", "kubernetes", "golang"
]

def extract_skills(text):
    text = text.lower()
    found = []

    for skill in COMMON_SKILLS:
        if re.search(rf"\b{skill}\b", text):
            found.append(skill)

    return found