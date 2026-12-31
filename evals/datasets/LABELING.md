# Labeling guide

Label from the posting text only. When a case isn't covered, decide, then add a rule here.

## Seniority
- Use the level the posting states ("senior-level" -> `senior`).
- Mentoring duties alone don't make it `lead_plus`.
- With no level in the title or text, go by years: 0-2 `junior`, 2-5 `mid`, 5+ `senior`.
  "Founding" is not a level.
- A posting open to several levels gets the lowest one.
- Requirements added by the job board for the poster count as part of the posting.

## Work mode
- "Office most days" (some remote days implied) -> `hybrid`. `onsite` only if every day is in the office.

## Location restriction
- Only limits on where a remote worker may live or work ("US only").
- The office city and days in the office don't go here.

## Skills
- A skill is a named technology, tool, language or platform, or an established discipline
  you could list on a CV (Distributed Systems, System Design, Debugging). Take them from
  requirements or duties.
- A duty or goal turned into a noun is not a skill ("optimize costs", "monitor production",
  "process data").
- Exclude years of experience, degrees, soft skills, mentoring, and generic phrases
  ("broad knowledge of modern tools", "code quality").
- One skill per item, short name, official spelling (`TypeScript`, `NestJS`).
- `nice_to_have_skills`: only what the posting marks as optional ("a plus", "bonus").
- "Preferably X or Y" -> nice to have.
- Debugging and system design are skills; problem-solving is not.
- Role names ("backend engineering") are not skills.
- Alternatives ("Go, Python or similar", "e.g., Go"): list each named one.
- "Preferred", "advantage" and "strong advantages" also mean optional.
- A skill marked optional is nice to have even if the duties mention it.
- With no requirements section, the role's stack list counts as required. Company-wide
  "areas of expertise" don't.

## Education and years
- `education`: the lowest degree the posting asks for (`bachelors`, `masters`, `phd`).
  "Or equivalent experience" still counts. `null` if no degree is asked for, or if it is
  only "a plus".
- `min_years`: the lowest number of years required ("3-5 years" -> 3, "6+" -> 6). With
  several figures, use the one for overall experience in the role. `null` if none is stated.

## Salary
- `salary` and `salary_notes` are `null` when the posting says nothing about pay.
- A figure in the posting's header counts, even if the description never repeats it.
- A single figure goes in both `min` and `max`.

## Red flags
- Stock phrases such as "moving fast" or "passionate" are not flags on their own.

## Title and company
- If the header and the body give different titles, use the header.
- `company` is `null` when the posting doesn't name it.
