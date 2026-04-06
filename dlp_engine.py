CONFIDENTIAL_KEYWORDS = [
    "confidential",
    "salary",
    "account number"
    "payroll",
    "marks",
    "exam",
    "id",
    "password",
    "account",
    "bank",
    "secret",
    "internal",
    "cgpa",
    "offer letter",
    "aadhar",
    "phone"
]

def classify_data(text):
    text_lower = text.lower()
    found_keywords = []

    for keyword in CONFIDENTIAL_KEYWORDS:
        if keyword in text_lower:
            found_keywords.append(keyword)

    if found_keywords:
        return "Confidential", found_keywords
    else:
        return "Public", found_keywords