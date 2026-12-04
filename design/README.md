# QA Assistant · AI Bug Triage: UI/UX design deliverables

Bug Busters1 · DEPI · prepared 3 December 2026

This folder holds the design system, the high-fidelity mockups and the interactive prototype for the QA Assistant. It sits outside the application source: nothing in `backend/` or `frontend/` reads from it, and nothing here changes how the app behaves.

## 1. Screens and where they come from

The screens come only from the team documents below. A screen is marked **Implemented** if it exists in the current React app, and **Planned** if the documents describe it but the MVP does not have it yet. Every planned mockup has a purple "Planned screen, not built in the MVP" bar across the top, so nobody mistakes it for current behaviour.

Sources:
- **FRD:** `Functional_Requirements_QA_System.docx` (FR-AUTH, FR-BUG, FR-AI, FR-TC, FR-DASH, FR-REV)
- **NFR:** `Non-Functional Requirements.docx`. NFR-19 names the main pages: login, bug list, bug detail, bug creation and dashboard.
- **Use-case diagram:** `System-Analysis-Design/QA_Assistant_System_Analysis_Design.docx`. The use cases are Submit Bug Report, Review AI Suggestions, Manage Bug Reports, Update Bug Status, Login, View Dashboard & Reports and Manage Users.
- **As built:** the current `frontend/src` code and `screenshots/`

| # | Frame | State | Status | Source |
|---|---|---|---|---|
| 01 | Dashboard and analytics | Populated, all 9 chart cards | Implemented | FR-DASH-01..04, UC View Dashboard & Reports, NFR-19 dashboard |
| 02 | Dashboard, no bugs yet | Empty | Implemented | FR-DASH-01 |
| 03 | Backend unreachable | Error | Implemented (design improves the message) | NFR-30 |
| 04 | Submit bug with live AI suggestion | Filled, duplicate warning | Implemented | FR-BUG-01, FR-AI-01..06, UC Submit Bug Report, NFR-19 bug creation |
| 05 | Submit bug, request failed | Error | Implemented (design improves the message) | NFR-30 |
| 06 | Review bugs after submitting | Success message, list | Implemented | FR-BUG-02/03, FR-REV-01, NFR-19 bug list |
| 07 | Editing the AI suggestion | Edit mode | Implemented | FR-REV-01/02, UC Review AI Suggestions |
| 08 | Search with no results | Empty result | Implemented | FR-BUG-03 |
| 09 | Sign in | Default | Planned | FR-AUTH-01, UC Login, NFR-19 login |
| 10 | Sign in, wrong password | Error | Planned | FR-AUTH-01, NFR-30 |
| 11 | Create account | Default | Planned | FR-AUTH-01 |
| 12 | Bug detail | Populated | Planned | NFR-19 bug detail, UC Manage Bug Reports, FR-TC-03 |
| 13 | My profile | Populated | Planned | FR-AUTH-03 |
| 14 | Test cases | List with filter | Planned | FR-TC-01..03 |
| 15 | Test case, record result and link bugs | Edit form | Planned | FR-TC-01..03 |
| 16 | Manage users and roles | Admin view | Planned | FR-AUTH-02, UC Manage Users |

Not designed, on purpose:
- **No admin settings screen.** No document defines one.
- **No AI-processing notice (NFR-12).** The model runs locally in this build (assumption A3), so no data leaves the server.
- **No role picker on Create account.** FR-AUTH-02 makes roles an access-control matter. The design assumes an Admin assigns roles in Manage users, and this needs team confirmation.

## 2. What is in this folder

```
design/
├── README.md                     this file
├── tokens/
│   ├── design-tokens.json        design tokens, W3C DTCG format (Tokens Studio / Figma variables)
│   └── tokens.css                the same tokens as CSS custom properties
├── prototype/
│   ├── index.html                interactive clickable prototype (all 16 screens)
│   ├── design-system.html        design system sheet: colours, type, spacing, components, states, charts
│   ├── proto.js / proto.css      prototype engine and component styles
│   └── data.js                   sample data (7 users, 12 bugs, 10 test cases; AI values are real model output)
├── flows/
│   └── user-flows.svg            8 user flows (4 implemented, 4 planned), editable vector
├── mockups/
│   ├── desktop/NN-*.png          16 frames at 1440 px wide
│   ├── mobile/NN-*.png           16 frames at 390 px wide
│   ├── QA-Assistant-Mockups.pdf  all 32 frames, one per page, vector text
│   ├── design-system.png / .pdf  the design system sheet as an image and as a PDF
└── tools/
    ├── export-mockups.ps1        regenerates every PNG and PDF with headless Microsoft Edge
    └── make_flows.py             regenerates user-flows.svg
```

The sample data is a realistic fictional team on the reserved domain `bugbusters.example`. Bug classifications, confidence scores and duplicate matches are real output of the project's own model; nothing in the analytics charts is invented beyond these sample bugs.

## 3. Completed vs still needs manual Figma work

**There is no native Figma (`.fig`) file and no shared Figma project.** Everything here is a Figma-compatible export: tokens, SVG, PNG, PDF and HTML. Turning it into a Figma library and prototype is the manual work listed in the right-hand column below.

| Deliverable | Completed here | Still needs manual work in Figma |
|---|---|---|
| Design tokens | **Done.** Colour, typography, spacing, radius, shadow and layout tokens in DTCG JSON and CSS. Includes WCAG contrast ratios. | Import into Figma with Tokens Studio and create the styles and variables (steps below). |
| Design system sheet | **Done.** Every component with its states and variants (buttons, inputs, badges, cards, tables, navigation, feedback, charts). Delivered as HTML, PNG and PDF. | **Rebuild as real Figma components with variants.** An imported image or PDF is flat, not a component library. |
| High-fidelity mockups | **Done.** 16 screens at desktop and mobile size (32 frames) as PNG and vector PDF. | Import as frames. Editable layers come only from the PDF import or the html.to.design plugin, and both need cleanup. |
| Interactive prototype | **Done.** Clickable HTML prototype: navigation, forms with validation, accept or edit an AI suggestion, status change, filters, chart range, role change, test-case recording. | Figma prototype links do not exist yet. Wire them by following `user-flows.svg` (steps below). |
| User flows | **Done.** 8 flows as editable SVG. | Drag into FigJam or Figma. Shapes and text import as editable layers. |

## 4. Importing into Figma

Do the steps in this order. Each one builds on the one before.

**Step 1: tokens to variables and styles**
1. In Figma, open **Plugins → Tokens Studio for Figma** (free).
2. Choose **Tools → Load from file / folder**, pick `tokens/design-tokens.json`, and let it detect the **W3C DTCG** format.
3. Choose **Styles & Variables → Export to Figma**. Select colour and number variables, plus text and effect styles.
4. Use **Inter** in Figma. The app uses the system UI font (Segoe UI on Windows), which has near-identical metrics.

If you don't use Tokens Studio, `tokens.css` and the design system sheet list every value, so the variables can be entered by hand.

**Step 2: user flows**
- Drag `flows/user-flows.svg` onto a FigJam or Figma page. It arrives as editable rectangles, text and arrows.

**Step 3: mockups**
- **Quickest:** drag the 32 PNGs from `mockups/desktop` and `mockups/mobile` onto a page. Each becomes an image-filled frame at the right size. Use these as the visual reference.
- **Editable layers, if your Figma version supports PDF import:** drag `mockups/QA-Assistant-Mockups.pdf` onto the canvas, or use the import option if your version offers one. Text arrives as text and shapes as vectors, but structure and auto layout need cleanup. PDF import availability differs between Figma versions and plans, so it is not guaranteed. If it is missing, open the PDF in Inkscape or Illustrator, export a page as SVG, and drag the SVG into Figma.
- **Alternative:** the **html.to.design** plugin can convert the live prototype into layers. It needs a URL the plugin can reach, so the static `prototype/` folder must be hosted somewhere, for example GitHub Pages. It contains only fictional sample data and no backend. Agree hosting with the team first, then import `index.html?frame=<frame id>` one screen at a time.

**Step 4: components (manual)**

Use `mockups/design-system.png` as the reference. Build these as components with variants:
- **Button:** primary, secondary, small, danger × default, hover, focus, active, disabled
- **Input / select / textarea:** default, focus, error, disabled
- **Badge:** severity, priority, category, status, review, test result. Use the soft style.
- **Stat tile, card, bug card, table row, tab, user chip / menu, alert / flash, chart cards**

Then replace the flat mockup elements with these component instances.

**Step 5: prototype links (manual)**

Wire the frames following `user-flows.svg`:
- Flow 1: 04 → 06
- Flow 2: 06 → 07 → 06
- Flow 5: 09 → 10, and 11 → 09
- Flow 6: 06 → 12
- Flow 7: 14 → 15
- Flow 8: user menu → 16, user menu → 13

Use the interactive HTML prototype as the reference for how each interaction behaves.

## 5. Running the prototype

From this `design` folder:

```powershell
python -m http.server 8765
```

Then open `http://localhost:8765/prototype/index.html`. Opening `prototype/index.html` straight from disk also works in Chrome or Edge.

The dark bar at the top has these controls:
- Jump to any of the 16 screens
- Fill a sample bug
- Toggle the 390 px mobile width
- Reset the sample data
- Open the design system and the user flows

The prototype starts at Sign in (planned). Leaving either field empty shows the error state. Any filled-in email and password signs in. An email from `data.js` signs in as that person, so `laila.mostafa@bugbusters.example` gets the Admin menu; any other email signs in as Sara Adel. Implemented screens are reached through the tabs.

The AI suggestion in the prototype is a **keyword simulation**, and it says so on screen. The real app calls the trained model. Changes in the prototype live only in the page and are lost when it reloads.

## 6. Regenerating the exports

After changing the prototype, regenerate the exports with these two commands:

```powershell
powershell -ExecutionPolicy Bypass -File design\tools\export-mockups.ps1
```

```powershell
python design\tools\make_flows.py design\flows\user-flows.svg
```

The first command regenerates the PNGs and PDFs with headless Microsoft Edge and needs no installs. Frame heights are listed in the script. If a layout gets taller, measure it again from `prototype/index.html?print=1`: `window.QA_FRAME_SIZES` in the browser console gives `[frame, width, height]` for every frame.

The second command regenerates `user-flows.svg`. It needs Python 3 and nothing else.

## 7. Design vs build

The design follows the current app's branding: brand blue `#3b5bdb`, cool neutrals, white cards on `#f3f5f9`, 1000 px content width and the same tabs and stat tiles. It also covers the new Analytics dashboard, with agreement shown as *agreement*, not accuracy. A few details differ on purpose. Each is a small frontend change for the team to accept or reject. **None of them has been applied to the app.**

| Element | Built today | Design | Why |
|---|---|---|---|
| Severity, priority and category badges | Solid fill, white text | Soft tint, dark text | Solid High, Medium and Low badges fail WCAG AA (3.04, 2.13 and 3.45:1) |
| Input border | `#cfd6e4` (1.46:1) | `#868e96` (3.32:1) | WCAG 1.4.11 non-text contrast |
| Error text | `#d6336c`, raw server message (reproduced as BUG-002) | `#c2255c`, plain-language message | Contrast and clarity (NFR-30) |
| Focus | Browser default | 2 px primary outline, 2 px offset | Visible keyboard focus (NFR-19) |
| Bug list when the backend is down | "No bugs found." (reproduced as BUG-004 in `docs/testing/BUG_REPORTS.md`) | Error alert with a next step | Avoids a misleading empty state |
| Disabled Submit button | No explanation | Help line under the button | Users know why it is disabled |
| Bug title in the list | Plain text | Link to the bug detail page (planned) | NFR-19 lists a bug detail page |
| Wide tables on mobile | Not applicable | Rows stack as labelled blocks below 620 px | No column hidden off-screen |

Open assumptions for the team:
1. An Admin assigns roles; users cannot choose one when they register.
2. Test-case results use Pass, Fail and Blocked (FR-TC-02), plus "Not run" for cases never executed.
3. A role change applies at the user's next sign-in.
