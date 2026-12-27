path = 'G:/Saas Softwares/Lashary_FBMarketSuite/docs/USER_MANUAL_GUIDE.md'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

target = '## 10. Pay-Per-Call Lead Generation'

new_section = '''## 10. Realistic Voice Replies for Home Rentals & Properties

OmniSeller features an intelligent neural speech auto-reply engine specifically calibrated for residential home rentals, apartments, and real estate inquiries:

### Automatic Rental Inquiry Detection
- **Multi-Signal Recognition**: The engine scans incoming Messenger inquiries and listing context for keywords including `rent`, `deposit`, `bedrooms`, `bath`, `lease terms`, `move-in date`, `tour`, `viewing`, and `pet policy`.
- **Vertical-Aware Routing**: Accounts configured with **Room Rental** or **Property** verticals automatically prioritize the realistic voice responder.

### Real Estate Leasing Agent Personas
- **Authentic Neural Voices**: Powered by Microsoft Edge Neural Speech, providing human-grade pronunciation, emotional warmth, and natural cadence without requiring third-party API keys:
  - **Jenny (English US)**: Friendly, warm property manager persona.
  - **Guy (English US)**: Professional, articulate leasing agent.
  - **Aria (English US)**: Polished, corporate real estate specialist.
  - **Christopher (English US)**: Confident broker persona.
  - **Uzma (Urdu PK)**: Native Pakistani property leasing consultant.
  - **Asad (Urdu PK)**: Professional male real estate representative.
- **Dynamic Script Generation**: Sub-intents (Availability, Rent & Security Deposit, Tour Scheduling, Rental Application, Pet Policies, Layout & Specs) generate conversational spoken responses with natural numbers (e.g. "$1,500" spoken as *"fifteen hundred dollars per month"*).
- **Dual Delivery Mode**: Dispatches both the authentic audio file and an accompanying concise companion text note directly into the Facebook Messenger conversation.

### Built-in Audio Waveform Tester
- In **AI Auto Reply** -> **Safety & Settings**, landlords and real estate agencies can audition sample voice notes across all 6 inquiry scenarios with the live animated waveform player before enabling live automated dispatch.

---

## 11. Pay-Per-Call Lead Generation'''

assert target in content, 'target not found in USER_MANUAL_GUIDE.md'
content = content.replace(target, new_section, 1)

content = content.replace('## 11. Anti-Ban Safety Protocols', '## 12. Anti-Ban Safety Protocols', 1)
content = content.replace('## 12. Troubleshooting & FAQ', '## 13. Troubleshooting & FAQ', 1)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated USER_MANUAL_GUIDE.md successfully!')
