from src.intel import job_function


def test_titles_map_to_business_functions():
    assert job_function("AI Enablement Lead, Finance") == "Finance"
    assert job_function("FP&A Manager - Generative AI") == "Finance"
    assert job_function("HR Business Partner, AI Adoption") == "HR & People"
    assert job_function("AI Governance and Compliance Manager") == "Legal, Risk & Security"
    assert job_function("Marketing Manager, AI Content") == "Marketing & Sales"
    assert job_function("Customer Care AI Strategy Director") == "Customer Service"
    assert job_function("Supply Chain AI Analyst") == "Operations & Supply Chain"
    assert job_function("Clinical AI Product Specialist") == "Clinical & Research"
    assert job_function("AI Training & Learning Designer") == "Training & Enablement"
    assert job_function("AI Transformation Lead") == "Strategy & Transformation"
    assert job_function("AI Something") == "Other"


def test_more_functions_and_missed_engineering():
    from src.intel import is_engineering_role
    assert is_engineering_role("Senior AI Engineer_ MLOPs_ 5 to 10yrs")
    assert is_engineering_role("UI Path + Azure AI Engineers")
    assert is_engineering_role("AI & Computer Vision Senior Software Algorithm Lead")
    assert job_function("(Senior) Manager AI Security (all genders)") == "Legal, Risk & Security"
    assert job_function("Senior UI/UX Designer – AI-Native Products") == "Design & Creative"
    assert job_function("Senior Manager, Data, Analytics, & AI") == "Data & Analytics"
    assert job_function("Assistant Professor - Ethical AI") == "Academia"
    assert job_function("Spring 2027 Co-op, Human-AI Work and Organization Design") == "Early Careers"
    assert job_function("Head of Artificial Intelligence") == "AI Leadership"
    assert job_function("(Senior) Investment Associate (AI Automation)") == "Finance"
    assert job_function("Business Development Manager AI/Neocloud") == "Marketing & Sales"
