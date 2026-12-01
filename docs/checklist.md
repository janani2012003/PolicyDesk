# Production readiness checklist

Mark each line pass, gap or not verified, with proof.

| Area | Question | Proof to show |
| --- | --- | --- |
| Security | Are access checks on the server and tested? | test output |
| AI safety | Do injection and misuse cases pass? | evaluation report |
| Privacy | Can a user export and erase data? | test output, demo |
| Scale | Load test against the target? | load test output |
| Reliability | What happens when the model is down? | drill |
| Recovery | When was a restore last timed? | backup output |
| Observability | Can one request be traced by id? | log lines |
| AI quality | Did the golden set pass today? | reports/eval.json |
| Cost | Budget, alert and price model? | pricing output |
| Delivery | Pipeline green and rollback rehearsed? | CI link, drill notes |
| Ownership | Runbook, contacts and known risks? | docs |

## Launch hygiene: legal and trust
Not legal advice. A qualified person must check what applies to your product and country.

| Item | PolicyDesk status |
| --- | --- |
| Privacy policy | Template in docs/privacy-policy-template.md: complete it |
| Terms of service | Template in docs/terms-template.md: complete it |
| Refund policy | Needed once you sell |
| Cookie policy | One necessary sign-in cookie: describe it |
| Cookie consent banner | Add consent before any analytics or advertising cookie |
| Consent on forms | State the purpose where data is collected |
| Collect only needed data | Email, role, department, masked questions |
| Review third-party code and services | List the model provider and libraries |
| No dark patterns | Cancel and erase must be as easy as accept |
| No hidden fees | Show the full price before purchase |
| No fake reviews | None; never invent testimonials |
| No unsupported claims | Say answers can be wrong |
| Alt text | Required for every image |
| Colour contrast | Checked by scripts/ui_check.py |
| Keyboard use | Sign-in checked by scripts/browser_check.py; test other pages by hand |
| Business details | Name, address and contact in the footer before launch |
| Children's data | Staff product; get legal advice before any use with children |
| Unsubscribe link | Needed once you send marketing email |
| Licensed images and fonts | Own icon, system font |
| Data deletion | Built: My data page |

## Page quality (signs of an unfinished site)
| Sign | Rule |
| --- | --- |
| Default tab title, default icon, placeholder text, invented testimonials | Never release with these |
| Purple gradients, sparkle icons, glowing shapes, glass or bento cards, dot grids | Use only for a reason you can state |
| Same icon set, font and three-card layout as every template | Choose to fit the user's task |
| Emoji in headings, dashes everywhere, hover effects on everything, three price tiers by habit | Remove what does not help |
