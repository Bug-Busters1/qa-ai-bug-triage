/* Sample data for the prototype.
   Bugs 1-12: titles, descriptions, AI suggestions, confidence, duplicates and review decisions are the
   real output of the running MVP (POST /api/bugs on a scratch database, 3 Dec 2026). Steps, expected/actual
   results, environments and reporters were added so the detail page has realistic content.
   Users and test cases belong to the planned modules (FR-AUTH, FR-TC) and are sample records. */
window.QA_DATA = {
  today: "2026-12-03",
  users: [
    { id: 1, name: "Sara Adel", email: "sara.adel@bugbusters.example", role: "QA Engineer", team: "QA Team", joined: "2026-10-05", active: true },
    { id: 2, name: "Omar Hassan", email: "omar.hassan@bugbusters.example", role: "QA Team Leader", team: "QA Team", joined: "2026-10-05", active: true },
    { id: 3, name: "Mona Fathy", email: "mona.fathy@bugbusters.example", role: "Software Developer", team: "Backend Team", joined: "2026-10-07", active: true },
    { id: 4, name: "Karim Nabil", email: "karim.nabil@bugbusters.example", role: "Software Developer", team: "Frontend Team", joined: "2026-10-07", active: true },
    { id: 5, name: "Youssef Samir", email: "youssef.samir@bugbusters.example", role: "Project Manager", team: "Management", joined: "2026-10-05", active: true },
    { id: 6, name: "Laila Mostafa", email: "laila.mostafa@bugbusters.example", role: "Admin", team: "IT", joined: "2026-10-01", active: true },
    { id: 7, name: "Hana Ibrahim", email: "hana.ibrahim@bugbusters.example", role: "QA Engineer", team: "QA Team", joined: "2026-11-16", active: false }
  ],
  roles: [
    { role: "QA Engineer", does: "Reports bugs, writes and runs test cases, reviews AI suggestions, follows fixes." },
    { role: "QA Team Leader", does: "Reviews and prioritises defects, follows the team's testing activity, assigns work." },
    { role: "Software Developer", does: "Views assigned bugs, reads the reproduction steps, updates status and records the fix." },
    { role: "Project Manager", does: "Follows project progress, reviews defect statistics and quality indicators." },
    { role: "Admin", does: "Manages users, roles and permissions." }
  ],
  bugs: [
    { id: 1, title: "Login fails with valid credentials", description: "Correct password gives an invalid credentials error.", steps: "1. Open the login page\n2. Enter a registered email and its correct password\n3. Click Sign in", expected: "The dashboard opens", actual: "Error message: Invalid credentials", environment: "Chrome 131 / Windows 11", reporter: "Sara Adel", status: "Resolved", created: "2026-11-12",
      ai: { severity: "High", priority: "P2", category: "Functional", summary: "Login fails with valid credentials. Correct password gives an invalid credentials error.", assignee: "Backend Team", confidence: 0.82, source: "local-ml" },
      duplicates: [], review: "accepted", final: { severity: "High", priority: "P2", category: "Functional" }, reviewed: "2026-11-12" },
    { id: 2, title: "Cannot login with valid credentials", description: "User enters the correct password but login fails with invalid credentials.", steps: "1. Open the login page\n2. Enter valid credentials\n3. Click Sign in", expected: "User is signed in", actual: "Invalid credentials error", environment: "Firefox 133 / Ubuntu 24.04", reporter: "Hana Ibrahim", status: "Open", created: "2026-11-12",
      ai: { severity: "High", priority: "P2", category: "Functional", summary: "Cannot login with valid credentials. User enters the correct password but login fails with invalid credentials.", assignee: "Backend Team", confidence: 0.77, source: "local-ml" },
      duplicates: [{ id: 1, title: "Login fails with valid credentials", score: 0.55 }], review: "accepted", final: { severity: "High", priority: "P2", category: "Functional" }, reviewed: "2026-11-13" },
    { id: 3, title: "SQL injection in the search field", description: "Typing a single quote in search shows a raw database error.", steps: "1. Open Review bugs\n2. Type ' in the search box\n3. Press Enter", expected: "Search returns no results", actual: "Raw database error text is shown", environment: "Edge 131 / Windows 11", reporter: "Omar Hassan", status: "Closed", created: "2026-11-15",
      ai: { severity: "Critical", priority: "P1", category: "Security", summary: "SQL injection in the search field. Typing a single quote in search shows a raw database error.", assignee: "Security Team", confidence: 0.68, source: "local-ml" },
      duplicates: [], review: "accepted", final: { severity: "Critical", priority: "P1", category: "Security" }, reviewed: "2026-11-15" },
    { id: 4, title: "Dashboard takes 20 seconds to load", description: "With 10000 bugs the dashboard is very slow.", steps: "1. Seed 10,000 bugs\n2. Open the dashboard", expected: "Dashboard loads in under 3 seconds (NFR-01)", actual: "Dashboard loads in about 20 seconds", environment: "Chrome 131 / Windows 11", reporter: "Sara Adel", status: "Open", created: "2026-11-19",
      ai: { severity: "Medium", priority: "P3", category: "Performance", summary: "Dashboard takes 20 seconds to load. With 10000 bugs the dashboard is very slow.", assignee: "Backend Team", confidence: 0.64, source: "local-ml" },
      duplicates: [], review: "accepted", final: { severity: "Medium", priority: "P3", category: "Performance" }, reviewed: "2026-11-20" },
    { id: 5, title: "Submit button text cut off on mobile", description: "The label overflows on small screens.", steps: "1. Open the app at 360px width\n2. Open Submit bug", expected: "Button label is fully visible", actual: "Label is cut off on the right", environment: "Safari / iPhone 13", reporter: "Hana Ibrahim", status: "Resolved", created: "2026-11-19",
      ai: { severity: "Low", priority: "P4", category: "UI/UX", summary: "Submit button text cut off on mobile. The label overflows on small screens.", assignee: "Frontend Team", confidence: 0.79, source: "local-ml" },
      duplicates: [], review: "accepted", final: { severity: "Low", priority: "P4", category: "UI/UX" }, reviewed: "2026-11-21" },
    { id: 6, title: "App crashes on startup", description: "Null pointer exception right after launch.", steps: "1. Start the backend\n2. Open the app", expected: "App starts normally", actual: "Null pointer exception, blank page", environment: "Chrome 131 / Windows 10", reporter: "Sara Adel", status: "Open", created: "2026-11-24",
      ai: { severity: "Critical", priority: "P1", category: "Functional", summary: "App crashes on startup. Null pointer exception right after launch.", assignee: "Backend Team", confidence: 0.7, source: "local-ml" },
      duplicates: [], review: "edited", final: { severity: "High", priority: "P2", category: "Functional" }, reviewed: "2026-11-24" },
    { id: 7, title: "Arabic text displayed left to right", description: "Arabic labels are garbled on the settings page.", steps: "1. Switch the language to Arabic\n2. Open Settings", expected: "Labels are right-to-left", actual: "Labels are left-to-right and garbled", environment: "Chrome 131 / Windows 11", reporter: "Omar Hassan", status: "Open", created: "2026-11-27",
      ai: { severity: "Medium", priority: "P3", category: "Localization", summary: "Arabic text displayed left to right. Arabic labels are garbled on the settings page.", assignee: "Frontend Team", confidence: 0.61, source: "local-ml" },
      duplicates: [], review: "edited", final: { severity: "Low", priority: "P4", category: "Localization" }, reviewed: "2026-11-28" },
    { id: 8, title: "Docker container fails to start", description: "Missing environment variable DATABASE_URL in the container.", steps: "1. Build the image\n2. Run docker compose up", expected: "Container starts", actual: "Exits with KeyError: DATABASE_URL", environment: "Docker 27 / Ubuntu 24.04", reporter: "Mona Fathy", status: "Open", created: "2026-11-30",
      ai: { severity: "High", priority: "P2", category: "Deployment", summary: "Docker container fails to start. Missing environment variable DATABASE_URL in the container.", assignee: "DevOps Team", confidence: 0.76, source: "local-ml" },
      duplicates: [], review: "edited", final: { severity: "Critical", priority: "P1", category: "Deployment" }, reviewed: "2026-11-30" },
    { id: 9, title: "API returns 500 for empty body", description: "POST without a body returns an internal server error.", steps: "1. Send POST /api/bugs with no body", expected: "422 validation error", actual: "500 Internal Server Error", environment: "Postman 11 / API", reporter: "Sara Adel", status: "Open", created: "2026-11-30",
      ai: { severity: "High", priority: "P2", category: "API", summary: "API returns 500 for empty body. POST without a body returns an internal server error.", assignee: "Backend Team", confidence: 0.7, source: "local-ml" },
      duplicates: [], review: "pending", final: { severity: null, priority: null, category: null }, reviewed: null },
    { id: 10, title: "Layout breaks in Safari on iPhone", description: "Cards overlap each other in Safari.", steps: "1. Open Review bugs in Safari on iPhone", expected: "Cards are stacked", actual: "Cards overlap", environment: "Safari / iPhone 15", reporter: "Hana Ibrahim", status: "Open", created: "2026-12-02",
      ai: { severity: "Medium", priority: "P3", category: "Compatibility", summary: "Layout breaks in Safari on iPhone. Cards overlap each other in Safari.", assignee: "Frontend Team", confidence: 0.76, source: "local-ml" },
      duplicates: [], review: "pending", final: { severity: null, priority: null, category: null }, reviewed: null },
    { id: 11, title: "Export to CSV produces empty file", description: "The exported csv file has no rows.", steps: "1. Open Review bugs\n2. Click Export", expected: "CSV file with one row per bug", actual: "CSV file with headers only", environment: "Chrome 131 / macOS 15", reporter: "Omar Hassan", status: "Open", created: "2026-12-03",
      ai: { severity: "High", priority: "P2", category: "Functional", summary: "Export to CSV produces empty file. The exported csv file has no rows.", assignee: "Backend Team", confidence: 0.79, source: "local-ml" },
      duplicates: [], review: "pending", final: { severity: null, priority: null, category: null }, reviewed: null },
    { id: 12, title: "Session does not expire after logout", description: "Old token still works after logout.", steps: "1. Sign in\n2. Copy the token\n3. Sign out\n4. Call the API with the old token", expected: "401 Unauthorized", actual: "200 OK", environment: "Postman 11 / API", reporter: "Sara Adel", status: "Open", created: "2026-10-19",
      ai: { severity: "High", priority: "P2", category: "Security", summary: "Session does not expire after logout. Old token still works after logout.", assignee: "Security Team", confidence: 0.77, source: "local-ml" },
      duplicates: [], review: "edited", final: { severity: "Medium", priority: "P3", category: "Functional" }, reviewed: "2026-10-20" }
  ],
  testCases: [
    { id: "TC-001", title: "Login with valid credentials", steps: "1. Open the login page\n2. Enter a registered email and password\n3. Click Sign in", expected: "The dashboard opens and shows the user's name", result: "Fail", runBy: "Sara Adel", runOn: "2026-11-12", bugs: [1, 2] },
    { id: "TC-002", title: "Search treats quotes as plain text", steps: "1. Open Review bugs\n2. Search for ' OR 1=1", expected: "No results and no database error", result: "Pass", runBy: "Omar Hassan", runOn: "2026-11-20", bugs: [3] },
    { id: "TC-003", title: "Dashboard loads with 10,000 bugs", steps: "1. Seed 10,000 bugs\n2. Open the dashboard and time the load", expected: "Loaded in 3 seconds or less", result: "Fail", runBy: "Sara Adel", runOn: "2026-11-19", bugs: [4] },
    { id: "TC-004", title: "Submit button fits a 360px screen", steps: "1. Set the viewport to 360px\n2. Open Submit bug", expected: "Button label fully visible", result: "Pass", runBy: "Hana Ibrahim", runOn: "2026-11-25", bugs: [5] },
    { id: "TC-005", title: "Application starts without errors", steps: "1. Start backend and frontend\n2. Open the app", expected: "Dashboard renders, no console errors", result: "Fail", runBy: "Sara Adel", runOn: "2026-11-24", bugs: [6] },
    { id: "TC-006", title: "Arabic interface is right-to-left", steps: "1. Switch the language to Arabic\n2. Visit every page", expected: "All labels render right-to-left", result: "Fail", runBy: "Omar Hassan", runOn: "2026-11-27", bugs: [7] },
    { id: "TC-007", title: "Container starts with documented variables", steps: "1. Set the variables from the README\n2. Run docker compose up", expected: "Backend answers GET /api/health", result: "Blocked", runBy: "Mona Fathy", runOn: "2026-11-30", bugs: [8] },
    { id: "TC-008", title: "Empty request body returns 422", steps: "1. POST /api/bugs with no body", expected: "422 with a validation message", result: "Fail", runBy: "Sara Adel", runOn: "2026-11-30", bugs: [9] },
    { id: "TC-009", title: "Token is rejected after logout", steps: "1. Sign in and copy the token\n2. Sign out\n3. Call GET /api/bugs with the old token", expected: "401 Unauthorized", result: "Fail", runBy: "Sara Adel", runOn: "2026-10-19", bugs: [12] },
    { id: "TC-010", title: "Export bug list to CSV", steps: "1. Open Review bugs\n2. Export the current list", expected: "CSV has one row per visible bug", result: "Not run", runBy: null, runOn: null, bugs: [] }
  ],
  /* Real response of POST /api/triage/preview shown in docs/screenshots/02 (bug #1 already stored). */
  submitExample: {
    form: { title: "Cannot login with valid credentials", description: "Correct password gives an invalid credentials error when the user tries to login", steps: "1. Open login 2. Enter valid user 3. Click login", expected: "User is signed in", actual: "Invalid credentials error", environment: "Chrome 131 / Windows 11", reporter: "Sara Adel" },
    suggestion: { severity: "High", priority: "P2", category: "Functional", summary: "Cannot login with valid credentials. Correct password gives an invalid credentials error when the user tries to login", assignee: "Backend Team", confidence: 0.73, source: "local-ml", duplicates: [{ id: 1, title: "Login fails with valid credentials", score: 0.57 }] }
  }
};
