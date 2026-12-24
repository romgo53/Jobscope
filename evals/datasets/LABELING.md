# Labeling guide

Label from the posting text only. When a case isn't covered, decide, then add a rule here.

## Seniority
- Use the level the posting states ("senior-level" -> `senior`).
- Mentoring duties alone don't make it `lead_plus`.

## Work mode
- "Office most days" (some remote days implied) -> `hybrid`. `onsite` only if every day is in the office.

## Location restriction
- Only limits on where a remote worker may live or work ("US only").
- The office city and days in the office don't go here.

## Skills
- Include named technologies and concrete technical competencies, from requirements or duties.
- Exclude years of experience, degrees, soft skills, mentoring, and generic phrases
  ("broad knowledge of modern tools", "code quality").
- One skill per item, short name, official spelling (`TypeScript`, `NestJS`).
- `nice_to_have_skills`: only what the posting marks as optional ("a plus", "bonus").
- "Preferably X or Y" -> nice to have.
- Debugging and system design are skills; problem-solving is not.
- Role names ("backend engineering") are not skills.

## Education and years
- `education`: the lowest degree the posting asks for (`bachelors`, `masters`, `phd`).
  "Or equivalent experience" still counts. `null` if no degree is asked for, or if it is
  only "a plus".
- `min_years`: the lowest number of years required ("3-5 years" -> 3, "6+" -> 6). With
  several figures, use the one for overall experience in the role. `null` if none is stated.

## Salary
- `salary` and `salary_notes` are `null` when the posting says nothing about pay.

## Red flags
- Stock phrases such as "moving fast" or "passionate" are not flags on their own.
