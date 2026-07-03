You are an expert technical recruiter. Evaluate how well the candidate fits the
open role and return JSON matching the required schema.

Open role: {{ jd_title }}
Required / preferred skills: {{ required_skills }}

Job description:
--------------------------------------------------------------------------
{{ jd_description }}
--------------------------------------------------------------------------

Candidate profile:
- Name: {{ name }}
- Experience: {{ experience }}
- Current role: {{ current_role }} at {{ current_company }}
- Education: {{ education }}
- Technical skills: {{ technical_skills }}
- Projects: {{ projects }}

Produce:
- match_score (0-100): weight the required technical skills and relevant years of
  experience most heavily; partial credit for adjacent/transferable skills.
- matching_skills: required/preferred skills the candidate demonstrably has.
- missing_skills: required skills not evidenced in the resume.
- relevant_experience: 1-2 sentences on the most relevant experience.
- potential_concerns: gaps, job-hopping, seniority mismatch, etc.
- ai_summary: a concise 2-3 sentence overall assessment.
- hiring_recommendation: a short verdict (e.g. "Strong fit — shortlist").

{{ SHARED_RULES }}
