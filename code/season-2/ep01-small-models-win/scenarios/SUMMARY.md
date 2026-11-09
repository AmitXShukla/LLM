# Ten business cases: frontier API vs. a fine-tuned small model

EXAMPLE prices (see scenarios/defaults.json). Replace them with current quotes and measured token counts before showing a client.

| Business case | Requests/mo | API/mo | Self-host/mo | API per 1k | Self-host per 1k | Boxes | Break-even | Privacy | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| Health insurer | 300,000 | $1,155 | $734 | $3.85 | $2.45 | 1 | 190,834 | high | self-host saves $421/mo |
| Gulf bank / remittance house | 500,000 | $1,148 | $734 | $2.30 | $1.47 | 1 | 320,533 | high | self-host saves $413/mo |
| E-commerce | 1,500,000 | $4,238 | $734 | $2.82 | $0.49 | 1 | 261,024 | medium | self-host saves $3,503/mo |
| Call centre | 200,000 | $1,600 | $734 | $8.00 | $3.67 | 1 | 92,415 | high | self-host saves $866/mo |
| Agri-input company | 400,000 | $2,008 | $734 | $5.02 | $1.84 | 1 | 146,584 | medium | self-host saves $1,274/mo |
| Government scheme helpline | 1,000,000 | $5,206 | $923 | $5.21 | $0.92 | 2 | 141,243 | high | self-host saves $4,283/mo |
| Ed-tech | 800,000 | $6,120 | $923 | $7.65 | $1.15 | 2 | 96,230 | medium (minors) | self-host saves $5,197/mo |
| UK hospital | 6,000 | $118 | $734 | $19.75 | $122.40 | 1 | 37,292 | very high | API cheaper by $616/mo; self-host only if data must stay in-house |
| Law firm | 3,000 | $128 | $859 | $42.75 | $286.47 | 1 | 20,126 | high | API cheaper by $731/mo; self-host only if data must stay in-house |
| Devotional app | 20,000 | $56 | $734 | $2.77 | $36.72 | 1 | 265,602 | low | API cheaper by $679/mo |

## What each case is

### Health insurer: policy and claims support bot (Hindi + Hinglish)

- **Industry:** Insurance · **Languages:** Hindi, Hinglish · **Built in:** Episode 2
- **Task:** answer from policy text, escalate complaints and emergencies
- **Latency need:** chat (seconds) · **Privacy:** high
- **What the client measures:** escalation accuracy, right-script replies, share of chats solved without an agent
- **Why a small model (or not):** Narrow task, strict rules, health data that the insurer prefers to keep on its own servers.

### Gulf bank / remittance house: WhatsApp and app assistant for South Asian customers (Roman Urdu + Urdu)

- **Industry:** Banking and remittances (UAE, Saudi Arabia, Qatar and the wider Gulf) · **Languages:** Roman Urdu, Urdu · **Built in:** Episode 3
- **Task:** classify intent as JSON, reply in the customer's script, fraud first
- **Latency need:** chat (seconds) · **Privacy:** high
- **What the client measures:** intent accuracy, valid-JSON rate, time to block a stolen card
- **Why a small model (or not):** Millions of South Asian customers write in Roman Urdu, financial data the bank wants to keep in-region, high volume of short messages, fixed set of intents.

### E-commerce: support-ticket triage (Tamil, Telugu, Kannada, native + romanized)

- **Industry:** E-commerce · **Languages:** Tamil, Telugu, Kannada · **Built in:** Episode 4
- **Task:** detect language, intent, priority; draft a first reply
- **Latency need:** seconds to minutes · **Privacy:** medium
- **What the client measures:** routing accuracy, high-priority tickets caught, agent minutes saved
- **Why a small model (or not):** Very high volume, short structured outputs, and the token tax is heaviest in Dravidian scripts.

### Call centre: score every call transcript for quality and compliance (Hinglish)

- **Industry:** BPO / customer service · **Languages:** Hinglish · **Built in:** Episode 1 (worked example)
- **Task:** read a long transcript, return a JSON score card
- **Latency need:** overnight batch is fine · **Privacy:** high
- **What the client measures:** share of calls reviewed (from about 2% sampled by humans to 100%), agreement with human reviewers
- **Why a small model (or not):** Long inputs make API bills large; batch jobs keep one box busy all night; recordings are sensitive.

### Agri-input company: farmer advisory on WhatsApp (Hindi, Marathi)

- **Industry:** Agriculture · **Languages:** Hindi, Marathi · **Built in:** Episode 2 recipe
- **Task:** answer crop, pest and product questions from the company's approved guide; escalate anything unsure
- **Latency need:** chat (seconds) · **Privacy:** medium
- **What the client measures:** answers matching the approved guide, escalations to agronomists
- **Why a small model (or not):** Answers must stay inside an approved guide, and sowing season creates sharp peaks you can plan for.

### Government scheme helpline: eligibility and document questions (multiple Indian languages)

- **Industry:** Public sector · **Languages:** Hindi plus state languages · **Built in:** Episodes 2 and 4 recipes
- **Task:** answer from the scheme's official rules, hand off anything not covered
- **Latency need:** chat (seconds) · **Privacy:** high
- **What the client measures:** correct answers on a test set built from the official rules, hand-off rate
- **Why a small model (or not):** Citizen data often has to stay on government infrastructure, and volume is very high.

### Ed-tech: homework doubt solving for school students (Telugu + English)

- **Industry:** Education · **Languages:** Telugu, English · **Built in:** Episode 4 recipe
- **Task:** explain a textbook question step by step in the student's language
- **Latency need:** chat (seconds) · **Privacy:** medium (minors)
- **What the client measures:** teacher-rated answer quality on a fixed question set, cost per student per month
- **Why a small model (or not):** Long answers make output tokens expensive; exam seasons need predictable cost.

### UK hospital: explain discharge instructions to patients in Urdu, Punjabi and Tamil, as a draft for nurse review

- **Industry:** Healthcare (UK and Europe) · **Languages:** Urdu, Punjabi, Tamil · **Built in:** Capstone recipe
- **Task:** rewrite clinical instructions in plain Tamil; a nurse approves every draft
- **Latency need:** minutes · **Privacy:** very high
- **What the client measures:** nurse edits per draft, patient comprehension check
- **Why a small model (or not):** On cost alone the API wins at this volume. Self-host only if patient records must not leave the hospital (UK and EU data-protection rules make this a common requirement).

### Law firm: summarise Hindi court orders for lawyers

- **Industry:** Legal · **Languages:** Hindi · **Built in:** Counter-example
- **Task:** summarise long judgments; a lawyer checks every summary
- **Latency need:** minutes · **Privacy:** high
- **What the client measures:** lawyer edits per summary, minutes saved per order
- **Why a small model (or not):** Usually it does not: low volume and very long documents favour a strong API. Mention it so clients trust your other numbers.

### Devotional app: Bhagavad Gita verse explainer with citations

- **Industry:** Publishing / spiritual apps · **Languages:** Sanskrit, Hindi, English · **Built in:** Episode 2
- **Task:** cite chapter.verse exactly, refuse verses outside the catalogue
- **Latency need:** chat (seconds) · **Privacy:** low
- **What the client measures:** citation accuracy, refusal on unknown verses
- **Why a small model (or not):** Not on cost at this volume. A small model wins only if exact citations and refusals matter more than the bill, or volume grows.

