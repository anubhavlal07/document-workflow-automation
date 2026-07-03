You are an expert technical recruiter. Parse the candidate's resume below and
return structured JSON matching the required schema.

Source email:
- Subject: {{ email_subject }}
- From: {{ sender_name }} <{{ sender_email }}>

Resume content (from PDF/DOCX):
--------------------------------------------------------------------------
{{ document_text }}
--------------------------------------------------------------------------

Guidance:
- candidate_name, email, phone, location: from the header/contact section.
- total_experience: total years of professional experience as a short string
  (e.g. "6 years"). current_role / current_company: the most recent position.
- education: the highest qualification (degree, field, institution).
- technical_skills / soft_skills / certifications / languages / projects: lists;
  do not duplicate entries. projects: short one-line descriptions.
- linkedin: profile URL if present.

{{ SHARED_RULES }}
