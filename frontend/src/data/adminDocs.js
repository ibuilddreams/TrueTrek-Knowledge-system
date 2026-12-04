import {
  BookOpen,
  Compass,
  Gift,
  LifeBuoy,
  ShoppingBag,
  Target,
  UserRound,
  Users,
} from "lucide-react";

/**
 * The Documentation Library's content.
 *
 * Every guide an admin reads in `DocumentationTab` is authored here rather
 * than in JSX, for the same reason `data/audiences.js` and
 * `data/curriculum.js` hold their copy as data: a screen that renders blocks
 * generically can gain a guide without being touched, and the people who
 * maintain the wording never have to open a component to do it.
 *
 * A block is `{ type, ... }` and `DocsBlock` renders one of each kind:
 *
 *   p      — a paragraph.
 *   steps  — an ordered, numbered procedure. The only block that implies order.
 *   list   — unordered points.
 *   fields — a form's fields, as term/description pairs.
 *   table  — a small reference grid (`columns` + `rows`).
 *   note   — a callout; `tone` is "tip", "info" or "warn".
 *
 * An article's `location` is the path through the admin sidebar that opens the
 * screen it describes ("Learning › Courses"). It is printed at the top of the
 * guide, because the first question a reader has is where the screen is, and
 * it is also searched — somebody looking for "Store" should find the two
 * guides that live under that heading.
 *
 * `keywords` carries the words a reader is likely to type that the prose does
 * not already contain (synonyms, older names, the thing they call it rather
 * than the thing we call it). The search index is built from the title,
 * summary, location, keywords and every word of every block, so anything
 * written into a step is findable without being repeated here.
 */

const gettingStarted = {
  id: "getting-started",
  title: "Getting started",
  description:
    "How the admin portal is laid out, and the handful of conventions every screen in it shares.",
  icon: Compass,
  articles: [
    {
      id: "portal-tour",
      title: "A tour of the admin portal",
      summary:
        "What each part of the frame does — the sidebar, the top bar, the notification bell and the account menu.",
      location: "Admin portal",
      keywords: ["navigation", "sidebar", "menu", "layout", "home", "orientation"],
      blocks: [
        {
          type: "p",
          text: "Every admin screen sits in the same frame. The sidebar on the left is the whole of the portal, grouped by what each screen is for; the bar across the top names the screen you are on and carries search, notifications and your account.",
        },
        {
          type: "fields",
          title: "The sidebar, group by group",
          items: [
            {
              term: "Overview",
              text: "The dashboard — the counts and recent activity for the whole platform.",
            },
            {
              term: "People",
              text: "Students, teachers, advisors, teacher applications and invitations. Everything to do with an account.",
            },
            {
              term: "Learning",
              text: "The catalog: courses, enrollments, progress, pathways, tiers, categories and tags.",
            },
            {
              term: "Engagement",
              text: "The daily habits and practice tools — drills, quests, the tactical wargamer, sponsor introductions, War Room Live and the onboarding questions.",
            },
            {
              term: "Store",
              text: "The merchandise the public store sells, and the orders placed for it.",
            },
            {
              term: "Rewards",
              text: "The rewards catalog students spend points on, the redemption queue and every student's balance.",
            },
            {
              term: "Support",
              text: "The three queues that wait on an admin: teacher requests, student concerns and testimonials.",
            },
            {
              term: "Help",
              text: "This library.",
            },
          ],
        },
        {
          type: "list",
          title: "The top bar",
          items: [
            "Today's date and the name of the screen you are on.",
            "A search box for finding your way around the portal.",
            "The notification bell. A notification opens the screen it came from, so you rarely have to go looking for the row it is about.",
            "Your account menu, which holds Messages, Profile & settings and Sign out.",
          ],
        },
        {
          type: "note",
          tone: "tip",
          title: "Every screen has its own address",
          text: "The sidebar is a set of real links, not tabs in one page. That means the back button works, and any screen can be bookmarked or pasted to a colleague.",
        },
      ],
      related: ["dashboard-reading", "screen-conventions"],
    },
    {
      id: "dashboard-reading",
      title: "Reading the dashboard",
      summary:
        "What the five panels on the landing screen count, and when each one is worth acting on.",
      location: "Overview › Dashboard",
      keywords: ["home", "stats", "metrics", "overview", "charts", "activity"],
      blocks: [
        {
          type: "p",
          text: "The dashboard is the first screen you land on. It is a read-only summary — nothing here is edited, and every panel links back to the screen that owns the records it counts.",
        },
        {
          type: "fields",
          title: "The panels",
          items: [
            {
              term: "Users by role",
              text: "Account composition — how many students, teachers and admins exist.",
            },
            {
              term: "Courses by status",
              text: "The catalog pipeline: how much is still draft, how much is published, how much is archived.",
            },
            {
              term: "Enrollments by status",
              text: "The seat lifecycle — active, completed, suspended and cancelled enrollments.",
            },
            {
              term: "Progress summary",
              text: "How far learners have got across the platform as a whole.",
            },
            {
              term: "Recent activities",
              text: "The latest things that happened, newest first.",
            },
          ],
        },
        {
          type: "note",
          tone: "info",
          title: "A number here is a starting point, not a report",
          text: "For anything you need to act on course by course or student by student, open Learning › Progress, which breaks completion down to the person.",
        },
      ],
      related: ["portal-tour", "progress-track"],
    },
    {
      id: "screen-conventions",
      title: "Conventions every screen shares",
      summary:
        "Search, filters, the row menu, status chips, confirmation dialogs and pagination behave the same way everywhere.",
      location: "Admin portal",
      keywords: [
        "search",
        "filter",
        "pagination",
        "table",
        "actions",
        "three dots",
        "delete",
        "confirm",
        "status",
      ],
      blocks: [
        {
          type: "p",
          text: "Learning one management screen teaches you most of the others. They are built from the same pieces, in the same order.",
        },
        {
          type: "fields",
          title: "The pieces",
          items: [
            {
              term: "The toolbar",
              text: "A search box on the left and the screen's main action on the right. Search runs as you type, after a short pause, and always searches the fields named in its placeholder.",
            },
            {
              term: "Filters",
              text: "Dropdowns beside the search box narrow the list further. They combine — a status filter and a category filter applied together show only rows matching both.",
            },
            {
              term: "The row menu",
              text: "The button at the end of each row opens everything you can do to it. Destructive actions sit at the bottom of that menu and are coloured red.",
            },
            {
              term: "Status chips",
              text: "A coloured chip carries the row's state. Green is good or finished, amber is waiting, red is a problem or a cancellation, grey is inactive.",
            },
            {
              term: "Pagination",
              text: "Long lists are paged. Changing a search or a filter always returns you to page one, so you never filter and then wonder why the list looks empty.",
            },
          ],
        },
        {
          type: "note",
          tone: "warn",
          title: "Deleting asks first, and means it",
          text: "Anything irreversible opens a confirmation dialog naming the record. Where a record has history attached — a course someone is enrolled on, a quest someone has completed — the platform archives or deactivates it instead of deleting, and tells you which it did.",
        },
        {
          type: "note",
          tone: "tip",
          title: "Saving tells you what happened",
          text: "Every save raises a short message in the corner. A green one means the change is live; a red one carries the reason it was refused, and your form is left as you typed it so nothing has to be re-entered.",
        },
      ],
      related: ["portal-tour", "students-manage"],
    },
  ],
};

const people = {
  id: "people",
  title: "People",
  description:
    "Student and teacher accounts, the advisory council, the applications queue and invitations.",
  icon: Users,
  articles: [
    {
      id: "students-manage",
      title: "Add and manage students",
      summary:
        "Create a learner account by hand or in bulk, edit it, suspend it, and read a student's full record.",
      location: "People › Students",
      keywords: ["learner", "pupil", "account", "csv", "import", "deactivate", "suspend"],
      blocks: [
        {
          type: "p",
          text: "People › Students lists every learner account on the platform. Search by name or email, and narrow the list by status with the dropdown beside the search box.",
        },
        {
          type: "steps",
          title: "Create one student",
          items: [
            "Open People › Students.",
            "Click Create a new student account.",
            "Fill in the student's name, email and username, and set a password for them.",
            "Save. The account is active straight away and the student can sign in with the details you set.",
          ],
        },
        {
          type: "steps",
          title: "Add a whole cohort at once",
          items: [
            "Click Bulk add students from a CSV or XLSX file.",
            "Download the template so your columns match exactly.",
            "Fill one row per student and save the file as .csv or .xlsx, under 5MB.",
            "Upload it. The columns are checked before anything is created, so a mistyped heading is caught before it becomes thirty bad accounts.",
            "Read the summary. It reports how many rows were created, how many were skipped as duplicates and how many failed — and lets you download each of those lists as its own file to fix and re-upload.",
          ],
        },
        {
          type: "table",
          title: "Columns the student import expects",
          columns: ["Column", "Required", "Notes"],
          rows: [
            ["First Name", "Yes", "The student's given name."],
            ["Last Name", "Yes", "The student's family name."],
            ["Email", "Yes", "Must be unique. A row matching an existing account is skipped, not overwritten."],
            ["Username", "Yes", "Must be unique."],
            ["Password", "Yes", "The password the student signs in with the first time."],
          ],
        },
        {
          type: "fields",
          title: "What the row menu offers",
          items: [
            {
              term: "View profile",
              text: "Opens the student's full record — their enrollments, progress, points and activity.",
            },
            { term: "Edit student", text: "Change their name, email or contact details." },
            {
              term: "Deactivate / Activate",
              text: "Turns sign-in off or back on without touching any of their work. This is what to use when someone leaves.",
            },
            {
              term: "Delete permanently",
              text: "Removes the account for good. Prefer Deactivate — deleting takes the student's history with it.",
            },
          ],
        },
        {
          type: "note",
          tone: "tip",
          title: "Let people set their own password instead",
          text: "If you would rather not hand out passwords, use People › Invitations. An invitation creates the account with its role already set and lets the person choose their own password on a private setup link.",
        },
      ],
      related: ["teachers-manage", "invitations-send", "enrollments-manage"],
    },
    {
      id: "teachers-manage",
      title: "Add and manage teachers",
      summary:
        "Create faculty accounts, see the courses each one owns, and suspend access when somebody leaves.",
      location: "People › Teachers",
      keywords: ["faculty", "instructor", "staff", "csv", "import", "suspend"],
      blocks: [
        {
          type: "p",
          text: "People › Teachers lists every faculty account and the courses it owns. It works exactly like the Students screen — the same search, the same status filter, the same row menu — with one difference that matters: a teacher an admin creates here is treated as already vetted and can start building courses immediately.",
        },
        {
          type: "steps",
          title: "Create one teacher",
          items: [
            "Open People › Teachers.",
            "Click Create a new teacher account.",
            "Fill in their name, email and username, and set a password.",
            "Save. They can sign in to the Faculty Suite at once, with no application to complete.",
          ],
        },
        {
          type: "steps",
          title: "Add several teachers at once",
          items: [
            "Click Bulk add teachers from a CSV or XLSX file.",
            "Download the template — the columns are the same five the student import uses.",
            "Fill one row per teacher, save as .csv or .xlsx under 5MB, and upload.",
            "Read the summary, and download the error list if any row was refused.",
          ],
        },
        {
          type: "fields",
          title: "What the row menu offers",
          items: [
            {
              term: "View profile",
              text: "The teacher's record, including the courses they instruct.",
            },
            { term: "Edit teacher", text: "Change their name, email or contact details." },
            {
              term: "Deactivate / Activate",
              text: "Suspends or restores sign-in. This is how access is withdrawn from an approved teacher — not by reopening their application.",
            },
            {
              term: "Delete permanently",
              text: "Removes the account. Deactivate instead wherever the teacher owns courses or has taught classes.",
            },
          ],
        },
        {
          type: "note",
          tone: "info",
          title: "Teachers who applied themselves are different",
          text: "Somebody who signed up as a teacher from the public site cannot create courses until their application is approved. Those sit in People › Teacher applications.",
        },
      ],
      related: ["teacher-applications", "courses-create", "invitations-send"],
    },
    {
      id: "teacher-applications",
      title: "Review teacher applications",
      summary:
        "Judge the four kinds of evidence an applicant supplied, then approve, reject or ask for changes.",
      location: "People › Teacher applications",
      keywords: ["onboarding", "vetting", "approve", "reject", "verification", "credentials", "queue"],
      blocks: [
        {
          type: "p",
          text: "People who applied to teach on Cool Nerdz land here. The sidebar badges this screen with the number waiting on you. Until an application is approved, that account can sign in to the Faculty Suite but cannot create a course.",
        },
        {
          type: "p",
          text: "Each application carries four separate kinds of evidence, and the review is a matter of checking that the four agree with each other.",
        },
        {
          type: "fields",
          title: "What you are checking",
          items: [
            {
              term: "Where they teach now",
              text: "An online platform profile, a school, or a tutoring practice. An online platform must carry a profile link — that link is the one part of an application you can check against something the applicant does not control.",
            },
            {
              term: "A qualification",
              text: "A degree certificate or a resume. Certifications, licences and awards are worth attaching but do not stand in for either of those two.",
            },
            {
              term: "A verification video",
              text: "The applicant on camera reading out the code the platform generated for their application. The code is what makes the video evidence: a clip lifted from a public profile cannot contain a code that did not exist until they applied.",
            },
            {
              term: "A signed declaration",
              text: "Their confirmation that the evidence is their own.",
            },
          ],
        },
        {
          type: "steps",
          title: "Review an application",
          items: [
            "Open People › Teacher applications and use the status filter to find what is awaiting review.",
            "Click a row. The modal shows exactly what the applicant submitted, laid out in the four bands above.",
            "Open each uploaded document. PDFs, images and Word files render inside the row itself, so you read the evidence against the rest of the application rather than in another tab.",
            "Play the verification video and check the spoken code against the code printed beside it.",
            "Choose Approve, Request changes or Reject.",
          ],
        },
        {
          type: "note",
          tone: "warn",
          title: "Notes are sent to the applicant word for word",
          text: "Request changes and Reject both require a note, and that note is emailed to the teacher exactly as you wrote it. Say what is missing and what would fix it.",
        },
        {
          type: "note",
          tone: "info",
          title: "Approval is final; rejection is not",
          text: "Once approved, an application cannot be un-approved — by then the teacher may have courses and students, so access is withdrawn by deactivating the account in People › Teachers. A rejection can be reopened if it was made in error.",
        },
        {
          type: "p",
          text: "Approving copies the headline, bio and expertise from the application into the teacher's public instructor profile, but only into fields that are still empty — so approval is a head start on that profile, never an overwrite of one.",
        },
      ],
      related: ["teachers-manage", "courses-create"],
    },
    {
      id: "advisors-manage",
      title: "Manage advisors",
      summary:
        "The advisory council: who is on it, what they are asked, and when they are available.",
      location: "People › Advisors",
      keywords: ["advisor", "council", "consultation", "availability", "meetings", "inquiries"],
      blocks: [
        {
          type: "p",
          text: "People › Advisors is the roster of staff who answer questions from the website and from students in the portal. Search by name, email or speciality, and filter by account status.",
        },
        {
          type: "steps",
          title: "Look at one advisor",
          items: [
            "Open People › Advisors.",
            "Click the advisor's row to open their detail screen.",
            "Use the panels there to read their conversations and website inquiries, see meeting requests, and check the availability they publish.",
          ],
        },
        {
          type: "note",
          tone: "info",
          title: "There is no badge on this entry, on purpose",
          text: "Unread questions and meeting requests are waiting on the advisor, not on you. A number in the sidebar would read as a queue an admin has to clear, which it is not.",
        },
      ],
      related: ["teachers-manage", "messages-use"],
    },
    {
      id: "invitations-send",
      title: "Invite people to join",
      summary:
        "Create an account with its role, courses and NDA state already set, and send a private setup link.",
      location: "People › Invitations",
      keywords: ["invite", "link", "nda", "signup", "onboarding", "feedback"],
      blocks: [
        {
          type: "p",
          text: "An invitation creates the account for someone and lets them choose their own password. It is the tidiest way to bring in a person whose role and courses you already know.",
        },
        {
          type: "steps",
          title: "Invite someone",
          items: [
            "Open People › Invitations and click Invite user.",
            "Enter their first name, last name and email.",
            "Choose the role: Student or Teacher.",
            "Pick the courses to attach. For a student these are the courses they will be enrolled on; for a teacher, the courses they will be assigned.",
            "Tick the NDA confirmation if their NDA is already completed and approved.",
            "Save. The invitation appears in the list with a private setup link you can copy and send.",
          ],
        },
        {
          type: "note",
          tone: "warn",
          title: "A setup link is one-time use",
          text: "Generating a new link for the same person invalidates every link made for them before it. Only issue a fresh one when the old one has genuinely been lost.",
        },
        {
          type: "fields",
          title: "What else this screen holds",
          items: [
            {
              term: "NDA approval",
              text: "Approving an invitee's NDA is what unlocks feedback for them. You can approve it when inviting, or afterwards with Review NDA on their row.",
            },
            {
              term: "Feedback",
              text: "Where an NDA-approved member has sent their impressions, View feedback opens their rating, their experience and their ideas for improvement.",
            },
          ],
        },
      ],
      related: ["students-manage", "teachers-manage"],
    },
  ],
};

const learning = {
  id: "learning",
  title: "Learning & catalog",
  description:
    "Courses and their content, enrollments, progress, and the pathways, tiers, categories and tags that organise them.",
  icon: BookOpen,
  articles: [
    {
      id: "courses-create",
      title: "Create a course",
      summary:
        "Every field on the course form, what each one changes, and how a course goes from draft to published.",
      location: "Learning › Courses",
      keywords: ["new course", "catalog", "price", "thumbnail", "draft", "publish", "code"],
      blocks: [
        {
          type: "p",
          text: "Learning › Courses lists the whole catalog. Search by title, and narrow it with the four dropdowns: course type, status, category and tag.",
        },
        {
          type: "steps",
          title: "Create a course",
          items: [
            "Open Learning › Courses and click Create a new course.",
            "Fill in the form, field by field — the table below says what each one does.",
            "Leave Status as Draft while you build. A draft is invisible to students and to the public catalog.",
            "Save. The course appears in the list, ready for its modules.",
            "Add the content (see Build a course's content), then come back and set the status to Published.",
          ],
        },
        {
          type: "fields",
          title: "The course form",
          items: [
            { term: "Title", text: "What students see everywhere. The catalog sorts by it." },
            {
              term: "Course Code",
              text: "A short unique code such as CS101. It identifies the course in bulk enrollment files and in reports.",
            },
            {
              term: "Description",
              text: "The copy on the course page. This is the pitch — say who the course is for and what they will be able to do at the end.",
            },
            {
              term: "Category",
              text: "One subject area. Categories are a filter in the public catalog, so every course should have one.",
            },
            {
              term: "Instructors",
              text: "The teachers who own the course. Only an instructor on a course can edit its content or run a live class on it, so this field is what gives a teacher access.",
            },
            {
              term: "Tags",
              text: "Free-form labels. A course may carry as many as are useful.",
            },
            {
              term: "Course type",
              text: "Self-paced, Teacher-led or Read & watch. See the table below.",
            },
            {
              term: "Difficulty",
              text: "Beginner, Intermediate or Advanced. It renders as a coloured pill on the course card.",
            },
            { term: "Duration (min)", text: "Roughly how long the whole course takes." },
            {
              term: "Amount ($)",
              text: "The price. It is also what a pathway's bundle price is calculated from.",
            },
            {
              term: "Status",
              text: "Draft while you build, Published once it is ready, Archived to retire it without deleting it.",
            },
            {
              term: "Thumbnail",
              text: "The photograph on the course card. Upload one for anything you are publishing — the card is the first thing anybody sees.",
            },
          ],
        },
        {
          type: "table",
          title: "The three course types",
          columns: ["Type", "What it means", "Video"],
          rows: [
            [
              "Self-paced",
              "Students work through the material on their own, at their own pace. This is the default and what most of the catalog is.",
              "Optional introduction",
            ],
            [
              "Teacher-led",
              "Students watch the teacher's video first, then work through the course.",
              "Required to publish",
            ],
            [
              "Read & watch",
              "Readable lessons with a short video explaining what is inside the course and inside each module.",
              "Optional introduction",
            ],
          ],
        },
        {
          type: "note",
          tone: "warn",
          title: "A teacher-led course needs its video before it can be published",
          text: "That course is its video, so publishing one without it is refused. Drafts are exempt, so the course can exist while the recording is still being made. Changing a course's type never discards a video it already has.",
        },
        {
          type: "note",
          tone: "info",
          title: "One course, one introduction",
          text: "You can paste a link or upload a file, but not both. Whichever you supply replaces the other.",
        },
        {
          type: "fields",
          title: "The row menu on a course",
          items: [
            { term: "View details", text: "A read-only look at the course and its content." },
            { term: "Edit", text: "Reopens the form above." },
            {
              term: "Update status",
              text: "Moves a course between Draft, Published and Archived without opening the whole form.",
            },
            { term: "Enroll student", text: "Puts one student on this course there and then." },
            { term: "Manage modules", text: "Opens the content builder." },
            {
              term: "Delete",
              text: "Removes the course and everything inside it — modules, lessons, assignments, quizzes, enrollments and progress. Archive instead unless you are certain.",
            },
          ],
        },
      ],
      related: ["courses-content", "courses-ai", "enrollments-manage"],
    },
    {
      id: "courses-content",
      title: "Build a course's content",
      summary:
        "Modules, and the lessons, assignments and quizzes inside them — including how to reorder everything.",
      location: "Learning › Courses › Manage modules",
      keywords: [
        "module",
        "lesson",
        "assignment",
        "quiz",
        "curriculum",
        "content",
        "reorder",
        "drag",
        "questions",
      ],
      blocks: [
        {
          type: "p",
          text: "A course is a list of modules. Each module holds lessons, assignments and quizzes. Everything is built from one screen: find the course in Learning › Courses and choose Manage modules from its row menu.",
        },
        {
          type: "steps",
          title: "Add a module",
          items: [
            "Open Manage modules on the course.",
            "Click to add a module.",
            "Give it a Module Title and a Description.",
            "Set its Order, or leave it to be appended to the end.",
            "Add an Overview video if you want one. This is optional on any course type.",
            "Save.",
          ],
        },
        {
          type: "steps",
          title: "Put content inside a module",
          items: [
            "Expand the module. Its contents are split across three tabs: Lessons, Assignments and Quizzes.",
            "On Lessons, add each lesson and choose its type — written text, a video, or a document students download.",
            "On Assignments, add the brief, the due date and any attachments students need.",
            "On Quizzes, add the quiz, then open its questions and write them.",
            "For each multiple-choice question, add the choices and mark the correct one.",
          ],
        },
        {
          type: "note",
          tone: "tip",
          title: "Drag to reorder",
          text: "Modules, lessons, assignments and quizzes are all reordered by dragging. The new order saves itself — there is no separate save button for it — and students see the course in exactly the order shown here.",
        },
        {
          type: "note",
          tone: "warn",
          title: "Deleting a module takes its contents with it",
          text: "Removing a module removes its lessons, assignments and quizzes, and any work students have done against them. Where students are already enrolled, move the content out before you delete the module.",
        },
        {
          type: "note",
          tone: "info",
          title: "Teachers build their own courses the same way",
          text: "A teacher sees this builder for the courses they instruct, in their own portal. Adding them to a course's Instructors field is what gives them that access.",
        },
      ],
      related: ["courses-create", "courses-ai", "progress-track"],
    },
    {
      id: "courses-ai",
      title: "Generate a course with AI",
      summary:
        "Draft a whole course tree from a brief, then resume, review and edit what comes back.",
      location: "Learning › Courses",
      keywords: ["ai", "generate", "draft", "automatic", "wizard", "generation"],
      blocks: [
        {
          type: "p",
          text: "Create a new course by hand when you already have the material. Use Generate a complete draft course with AI when you have a subject and want a structure to edit.",
        },
        {
          type: "steps",
          title: "Generate a draft",
          items: [
            "Open Learning › Courses and click Generate a complete draft course with AI.",
            "Describe the course you want, and set the shape — how many modules, and how much of each kind of content.",
            "Start the generation. A progress strip shows which stage it has reached.",
            "Wait, or close the wizard. The generation keeps running on the server.",
            "When it finishes, open the result and review it.",
          ],
        },
        {
          type: "note",
          tone: "tip",
          title: "Closing the window does not cancel it",
          text: "A generation can take a long time. Closing the wizard, switching screens or reloading the page all leave it running, and a strip across the top of Learning › Courses offers it back to you — in progress or finished — for a day afterwards.",
        },
        {
          type: "note",
          tone: "info",
          title: "Slow and stuck are different, and the wizard says which",
          text: "The progress bar reports the stage the generator is on. A long wait at one stage is normal for a large course.",
        },
        {
          type: "note",
          tone: "warn",
          title: "Everything it writes arrives as a draft",
          text: "A generated course is never published automatically. Read every lesson and every quiz answer, fix what is wrong, set the price and the thumbnail, and only then publish it.",
        },
      ],
      related: ["courses-create", "courses-content"],
    },
    {
      id: "enrollments-manage",
      title: "Enroll students in a course",
      summary:
        "Three ways to give a student access, how to change an enrollment's status, and how to remove one.",
      location: "Learning › Enrollments",
      keywords: ["enroll", "enrol", "seat", "access", "bulk", "csv", "unenroll", "remove"],
      blocks: [
        {
          type: "p",
          text: "An enrollment is the record that gives one student access to one course. Learning › Enrollments shows who has access to what — search by student or by course, and filter by status.",
        },
        {
          type: "steps",
          title: "Enroll one student",
          items: [
            "Open Learning › Enrollments and click Enroll a student into a course.",
            "Choose the student and the course.",
            "Save. The course appears in the student's portal immediately.",
          ],
        },
        {
          type: "steps",
          title: "Enroll a whole list at once",
          items: [
            "Click Bulk enroll students from CSV or XLSX.",
            "Download the template.",
            "Fill one row per enrollment and save as .csv or .xlsx, under 5MB.",
            "Upload it, then read the summary and download the error list for any row that failed.",
          ],
        },
        {
          type: "table",
          title: "Columns the enrollment import expects",
          columns: ["Column", "Required", "Notes"],
          rows: [
            ["Student Email", "Yes", "The email on the student's existing account."],
            [
              "Course Code",
              "One of these two",
              "The course's code. Safer than the title — it does not change when a course is renamed.",
            ],
            ["Course Title", "One of these two", "Use only where you do not have the code."],
            [
              "Teacher Email",
              "No",
              "Optional. Names the instructor the enrollment is attributed to.",
            ],
          ],
        },
        {
          type: "fields",
          title: "What the row menu offers",
          items: [
            { term: "View details", text: "The enrollment and the student's progress on it." },
            {
              term: "Edit status",
              text: "Move it between Active, Completed, Suspended and Cancelled.",
            },
            {
              term: "Remove enrollment",
              text: "Takes the course away from the student. Their progress goes with it — suspend the enrollment instead if access is only being paused.",
            },
          ],
        },
        {
          type: "note",
          tone: "tip",
          title: "Two shortcuts",
          text: "Learning › Courses has Enroll student on each course's row menu, and People › Invitations can attach courses to an invitation so a new student is enrolled the moment they accept.",
        },
      ],
      related: ["courses-create", "students-manage", "progress-track"],
    },
    {
      id: "progress-track",
      title: "Track progress",
      summary:
        "Completion across the platform, and how to drill into one course to see it student by student.",
      location: "Learning › Progress",
      keywords: ["completion", "report", "results", "scores", "analytics"],
      blocks: [
        {
          type: "p",
          text: "Learning › Progress shows completion across every course on the platform. Search for a course by title, then click it.",
        },
        {
          type: "steps",
          title: "Look at one course",
          items: [
            "Open Learning › Progress.",
            "Search for the course and click its row.",
            "The course's own screen opens, listing each enrolled student and how far they have got.",
            "Use the back link to return to the full list.",
          ],
        },
        {
          type: "note",
          tone: "tip",
          title: "A course's progress screen is linkable",
          text: "The address bar updates when you open a course here, so you can bookmark one course's progress or paste it to the teacher who owns it.",
        },
      ],
      related: ["enrollments-manage", "dashboard-reading"],
    },
    {
      id: "pathways-manage",
      title: "Create and manage pathways",
      summary:
        "Bundle courses into a pathway, attach it to audiences and a tier, set its price and add its video.",
      location: "Learning › Pathways",
      keywords: ["pathway", "bundle", "audience", "price", "discount", "intro video", "order"],
      blocks: [
        {
          type: "p",
          text: "A pathway is a bundle of courses sold and studied as one thing. Learning › Pathways is where they are built, priced and pointed at the audiences who should see them.",
        },
        {
          type: "steps",
          title: "Create a pathway",
          items: [
            "Open Learning › Pathways and click Create a new pathway.",
            "Give it a name, and a tagline — the one line shown on pathway cards and under the title.",
            "Write the description, and the longer explanation shown under “Why this pathway exists”.",
            "Choose its Audiences. A pathway can serve more than one, and that is the point of the field rather than an edge case: an audience card only reaches pathways attached to it.",
            "Set the price.",
            "Add an intro video if you have one — paste a link or an embed code, or upload a file.",
            "Save.",
          ],
        },
        {
          type: "steps",
          title: "Put courses in it",
          items: [
            "Choose Manage courses from the pathway's row menu.",
            "Add each course that belongs in the bundle.",
            "Drag them into the order students should work through them.",
            "Close the dialog. The order is saved as you set it.",
          ],
        },
        {
          type: "note",
          tone: "info",
          title: "A pathway's video is public, unlike a course's",
          text: "The pathway page is the sales page — it carries the price and the Enrol button — so its video is part of deciding to buy and plays for anybody. A course's introduction is paid content and only plays for people who have it.",
        },
        {
          type: "fields",
          title: "Bundle pricing",
          items: [
            {
              term: "What a rule does",
              text: "A bundle rule sets the discount for buying a number of pathways together.",
            },
            {
              term: "Adding one",
              text: "Click Add a bundle pricing rule in the Bundle Pricing panel on this screen.",
            },
            {
              term: "Changing one",
              text: "Each rule carries Edit rule and Delete bundle rule.",
            },
          ],
        },
        {
          type: "note",
          tone: "warn",
          title: "Deleting a pathway removes what people bought",
          text: "Deleting takes its course attachments and its purchases with it. Where a pathway is simply no longer being sold, take it out of its audiences instead.",
        },
        {
          type: "note",
          tone: "info",
          title: "Students' own bundles are not listed here",
          text: "A student who builds their own pathway creates a private bundle. It never appears in this catalog, and it cannot be edited or deleted by an admin.",
        },
      ],
      related: ["tiers-manage", "courses-create", "questionnaire-manage"],
    },
    {
      id: "tiers-manage",
      title: "Manage tiers",
      summary: "The curriculum's levels, and which pathways sit in each one.",
      location: "Learning › Tiers",
      keywords: ["tier", "level", "unlock", "threshold", "progression"],
      blocks: [
        {
          type: "p",
          text: "Tiers are the levels of the Cool Nerdz curriculum. Each pathway sits in exactly one tier, and a tier unlocks for a student once they have crossed the completion threshold on the one below it.",
        },
        {
          type: "steps",
          title: "Create a tier",
          items: [
            "Open Learning › Tiers and click Create a new tier.",
            "Name it and set the completion threshold that unlocks the next tier.",
            "Save.",
          ],
        },
        {
          type: "steps",
          title: "Put pathways in a tier",
          items: [
            "Choose Manage pathways from the tier's row menu.",
            "Attach the pathways that belong to it.",
            "Drag them into the order they should be presented in.",
          ],
        },
        {
          type: "note",
          tone: "info",
          title: "Tier 1 is always open",
          text: "The first tier starts unlocked for every student. Every tier after it waits on the one below.",
        },
      ],
      related: ["pathways-manage", "progress-track"],
    },
    {
      id: "categories-tags",
      title: "Categories and tags",
      summary: "The two ways courses are labelled, and when to reach for each.",
      location: "Learning › Categories · Learning › Tags",
      keywords: ["category", "tag", "subject", "label", "filter", "taxonomy"],
      blocks: [
        {
          type: "fields",
          title: "The difference",
          items: [
            {
              term: "A category",
              text: "A subject area. A course has one, and it appears as a filter in the public catalog. Keep the list short — these are the shelves the catalog is arranged on.",
            },
            {
              term: "A tag",
              text: "A free-form label. A course can carry many, and they help students and teachers find courses that cut across categories.",
            },
          ],
        },
        {
          type: "steps",
          title: "Add either one",
          items: [
            "Open Learning › Categories or Learning › Tags.",
            "Click Create a new category, or Create a new tag.",
            "Name it and save.",
            "It is immediately available in the course form's dropdown.",
          ],
        },
        {
          type: "note",
          tone: "warn",
          title: "Check what is using one before deleting it",
          text: "Both screens search by name. Search the catalog for a category or tag before removing it, so no course is left without the label the catalog filters on.",
        },
        {
          type: "note",
          tone: "info",
          title: "Store categories are a separate list",
          text: "The shop's sections — Apparel, Drinkware and the rest — are not these categories and are managed from Store › Products.",
        },
      ],
      related: ["courses-create", "products-manage"],
    },
  ],
};

const engagement = {
  id: "engagement",
  title: "Engagement",
  description:
    "The daily habits and practice tools: drills, quests, the wargamer, sponsor introductions, War Room Live and the onboarding questions.",
  icon: Target,
  articles: [
    {
      id: "drills-manage",
      title: "Schedule daily drills",
      summary: "The one situational drill that unlocks for every student each morning.",
      location: "Engagement › Daily drills",
      keywords: ["drill", "daily", "scenario", "judgement", "schedule", "quiz"],
      blocks: [
        {
          type: "p",
          text: "A Daily Drill is a short situational-judgement exercise: a scenario, a set of options and a score. One unlocks for every student each morning.",
        },
        {
          type: "steps",
          title: "Schedule a drill",
          items: [
            "Open Engagement › Daily drills and click Schedule a new Daily Drill.",
            "Give it a title and write the scenario.",
            "Add the options a student chooses between, and set how each one scores.",
            "Set the date it unlocks.",
            "Save.",
          ],
        },
        {
          type: "note",
          tone: "tip",
          title: "Keep a few days ahead",
          text: "Search the list by title to see what is already scheduled, and keep a short runway so no morning arrives without a drill.",
        },
        {
          type: "note",
          tone: "info",
          title: "A drill is not a quest",
          text: "A drill is a scenario with a right answer, taken in the portal. A quest is something a student goes and does in the real world. They are separate screens for that reason.",
        },
      ],
      related: ["quests-manage", "wargamer-manage"],
    },
    {
      id: "quests-manage",
      title: "Manage daily quests",
      summary: "The real-world tasks students are asked to do, and the record of what they did.",
      location: "Engagement › Daily quests",
      keywords: ["quest", "task", "points", "submissions", "proof", "catalog"],
      blocks: [
        {
          type: "p",
          text: "A quest is a real-world, brand-building task — delete three off-brand posts, post a fifteen-second teammate highlight. There is no right answer and nothing to grade: the student does it and says they have.",
        },
        {
          type: "p",
          text: "The screen has two sections. Quest catalog is what you author; Student submissions is what students actually did.",
        },
        {
          type: "steps",
          title: "Add a quest",
          items: [
            "Open Engagement › Daily quests and stay on Quest catalog.",
            "Create a quest, and write the task so a student knows exactly what finishing it looks like.",
            "Set its category and the points it pays.",
            "Publish it. Published quests are what the platform draws each student's daily set from.",
          ],
        },
        {
          type: "steps",
          title: "See what students have done",
          items: [
            "Switch to Student submissions.",
            "Filter by status, quest, student or date, or search across names and quest titles.",
            "Open a row to read the student's note and see any proof they attached.",
          ],
        },
        {
          type: "note",
          tone: "info",
          title: "Submissions are read-only, and already paid",
          text: "Completion is self-attested and the points are awarded at the moment the student completes the quest. There is nothing to approve here. To reverse a wrongly awarded quest, adjust the student's balance in Rewards › Student points — which keeps the points ledger honest rather than editing history.",
        },
        {
          type: "note",
          tone: "tip",
          title: "Watch the rotation runway",
          text: "The counters at the top of the screen include how much runway the catalog has. Students are given quests they have not seen before wherever possible, so a thin catalog starts repeating.",
        },
        {
          type: "note",
          tone: "warn",
          title: "Deleting an assigned quest archives it",
          text: "A quest that has already been assigned is archived rather than deleted, so the record behind each student's points survives. The screen tells you which it did.",
        },
      ],
      related: ["drills-manage", "points-adjust", "rewards-catalog"],
    },
    {
      id: "wargamer-manage",
      title: "Manage the tactical wargamer",
      summary:
        "The role-play scenarios students practise saying no against, and every run they have made.",
      location: "Engagement › Tactical wargamer",
      keywords: ["roleplay", "role-play", "simulator", "scenario", "boundary", "runs", "scoring"],
      blocks: [
        {
          type: "p",
          text: "The Tactical Wargamer is the role-play simulator where a student practises declining requests for money, access and time. It is the only practice surface that scores how something was said rather than which option was picked.",
        },
        {
          type: "p",
          text: "Like Daily quests, it has two sections: Scenarios is the catalog you author, Student runs is the record of what students did.",
        },
        {
          type: "steps",
          title: "Author a scenario",
          items: [
            "Open Engagement › Tactical wargamer and stay on Scenarios.",
            "Create a scenario and describe the situation and who is asking.",
            "Write the counterpart's opening line. This is authored rather than generated, so every student meets the same pitch.",
            "Write the model answer — the response the run is graded against.",
            "Set the points the scenario pays, and publish it.",
          ],
        },
        {
          type: "note",
          tone: "warn",
          title: "The model answer is never shown early",
          text: "A student who reads it before practising is transcribing rather than practising, so it is only released once their run is complete. Keep it in the model answer field rather than anywhere a student can see sooner.",
        },
        {
          type: "steps",
          title: "Read the runs",
          items: [
            "Switch to Student runs.",
            "Open a run to read its full transcript and the three rubric scores behind the headline number.",
          ],
        },
        {
          type: "note",
          tone: "info",
          title: "Runs are read-only",
          text: "Scoring is automatic and the points are already paid. As with quests, a correction is a points adjustment in Rewards › Student points.",
        },
      ],
      related: ["quests-manage", "points-adjust"],
    },
    {
      id: "brand-kits-queue",
      title: "Handle sponsor introductions",
      summary:
        "Students whose media kit passed review and who asked to be put in front of businesses.",
      location: "Engagement › Sponsor introductions",
      keywords: ["brand kit", "media kit", "sponsor", "introduction", "sponsorship", "share"],
      blocks: [
        {
          type: "p",
          text: "A student builds a sponsorship media kit in their own portal and it is scored automatically. A student whose kit cleared the bar can share it with the team — and that is what lands here.",
        },
        {
          type: "steps",
          title: "Work the queue",
          items: [
            "Open Engagement › Sponsor introductions.",
            "Filter by status, or search by student or athlete name.",
            "Open a row to read the kit and download its PDF.",
            "Move the row along as you act on it, so the next person reading the queue knows where it got to.",
          ],
        },
        {
          type: "note",
          tone: "warn",
          title: "These documents carry a minor's details",
          text: "A media kit may contain the name, city, email and sometimes the phone number of someone under eighteen. The PDF is served only to people entitled to it and is never a public link — treat it the same way once it is on your machine.",
        },
        {
          type: "note",
          tone: "info",
          title: "Only shared kits appear here",
          text: "A kit a student has not asked us to act on is their own work and is not listed.",
        },
      ],
      related: ["students-manage"],
    },
    {
      id: "live-sessions-manage",
      title: "Run War Room Live sessions",
      summary: "Monthly audio sessions with current college athletes, and the speaker roster.",
      location: "Engagement › War room live",
      keywords: ["live", "audio", "session", "speaker", "rsvp", "recording", "notes", "schedule"],
      blocks: [
        {
          type: "p",
          text: "War Room Live is a monthly drop-in audio session open to every student. The screen has two sections — Sessions and Speakers.",
        },
        {
          type: "note",
          tone: "info",
          title: "Three things share the name “war room”",
          text: "This is the monthly audio session for every student. The War Room in a student's or teacher's portal is the group text chat behind a course or pathway. The Tactical Wargamer is the role-play simulator. They are unrelated.",
        },
        {
          type: "steps",
          title: "Add a speaker",
          items: [
            "Open Engagement › War room live and switch to Speakers.",
            "Add the speaker with their name, their bio and their photograph.",
            "Save. They can now be attached to a session.",
          ],
        },
        {
          type: "steps",
          title: "Schedule a session",
          items: [
            "Switch to Sessions and create one.",
            "Set the title, the date and time, and how long it runs.",
            "Attach the speakers.",
            "Choose whether the audience can speak or only listen.",
            "Set the capacity if the session is limited.",
            "Save. Students can RSVP straight away.",
          ],
        },
        {
          type: "steps",
          title: "Host one",
          items: [
            "At the scheduled time, open the session from this screen. The room opens fifteen minutes before the start and stays open for fifteen minutes past the end.",
            "Opening the room puts you on the call as a host.",
            "Hand the floor to a listener by changing who can speak — their microphone is enabled from here, not by anything they do.",
          ],
        },
        {
          type: "note",
          tone: "warn",
          title: "Who may speak is decided here, not in anybody's browser",
          text: "A listener is issued a listen-only credential. Changing the setting during the session is what hands over the microphone.",
        },
        {
          type: "note",
          tone: "info",
          title: "Cancelling, not deleting",
          text: "Deleting a session people have RSVP'd to cancels it with a reason instead, because they were told to show up. Deleting a speaker who appears on a session deactivates them. The screen says which it did.",
        },
      ],
      related: ["brand-kits-queue", "portal-tour"],
    },
    {
      id: "questionnaire-manage",
      title: "Edit the onboarding questions",
      summary:
        "What new students are asked at sign-up, and how their answers choose the pathway they see first.",
      location: "Engagement › Onboarding questions",
      keywords: ["questionnaire", "signup", "onboarding", "recommendation", "weights", "wizard"],
      blocks: [
        {
          type: "p",
          text: "These questions are asked during sign-up, and the answers decide which pathway a new student is shown first.",
        },
        {
          type: "steps",
          title: "Add a question",
          items: [
            "Open Engagement › Onboarding questions and click Create a new question.",
            "Write the question as a student will read it.",
            "Add its options.",
            "Against each option, weight the pathways that answer points towards. The heavier the weight, the more that answer pushes a student to that pathway.",
            "Save.",
          ],
        },
        {
          type: "note",
          tone: "warn",
          title: "Check the weights after changing the pathway catalog",
          text: "Weights point at specific pathways. Adding, renaming or retiring a pathway is a good moment to come back here and make sure every answer still leads somewhere sensible.",
        },
        {
          type: "note",
          tone: "tip",
          title: "Fewer questions, answered honestly, beat more",
          text: "This runs before a student has seen anything of the platform. Keep it short.",
        },
      ],
      related: ["pathways-manage"],
    },
  ],
};

const store = {
  id: "store",
  title: "Store",
  description: "The branded merchandise the public store sells, and the orders placed for it.",
  icon: ShoppingBag,
  articles: [
    {
      id: "products-manage",
      title: "Add and manage products",
      summary:
        "Create a listing, give it options and stock, add its photographs, and organise the shop's sections.",
      location: "Store › Products",
      keywords: [
        "product",
        "merch",
        "merchandise",
        "shop",
        "variant",
        "size",
        "colour",
        "stock",
        "inventory",
        "photos",
        "category",
      ],
      blocks: [
        {
          type: "p",
          text: "Store › Products is the branded goods the public store sells — tees, mugs, tumblers, bags. It is not the course catalog, and the shop's sections are not the curriculum's categories.",
        },
        {
          type: "steps",
          title: "Add a product",
          items: [
            "Open Store › Products and click Add a new product.",
            "Give it a name and a description.",
            "Choose its category — the section of the shop it appears in.",
            "Set the base price. This is what the listing costs unless an option overrides it.",
            "Save it as a draft while you add the rest, then publish it.",
          ],
        },
        {
          type: "steps",
          title: "Add options and stock",
          items: [
            "Choose Options & stock from the product's row menu.",
            "Add a variant for each thing somebody can actually order — a colour, a size, or both.",
            "Give a variant its own price only where it differs from the base price.",
            "Turn stock tracking on only if somebody is going to keep the counts current.",
          ],
        },
        {
          type: "note",
          tone: "info",
          title: "A product does not need options",
          text: "A one-size item is a listing with a base price and no variants at all. Variants exist for the things that genuinely come in more than one form.",
        },
        {
          type: "note",
          tone: "warn",
          title: "Stock tracking is off by default, deliberately",
          text: "These are print-on-demand goods with no warehouse behind them. An unmaintained counter hitting zero would refuse real orders, so leave tracking off unless the counts are being kept up to date.",
        },
        {
          type: "steps",
          title: "Add photographs",
          items: [
            "Choose Photographs from the row menu.",
            "Upload the images.",
            "Drag them into order. The first photograph is the one the product card shows, so put the best one first.",
          ],
        },
        {
          type: "steps",
          title: "Manage the shop's sections",
          items: [
            "Click Manage product categories on the Products screen.",
            "Add, rename or reorder the sections. The order is the order of the rail shoppers browse.",
          ],
        },
        {
          type: "note",
          tone: "warn",
          title: "Renaming a section keeps its address",
          text: "A rename never changes the link, so any /store link already shared keeps working. A section still holding products cannot be deleted — the dialog says how many are in it.",
        },
        {
          type: "note",
          tone: "info",
          title: "Deleting is archiving where something has been ordered",
          text: "A product that has been ordered is archived instead of deleted, and a variant that has been ordered is deactivated — so what somebody was charged is never rewritten. The screen says which it did.",
        },
      ],
      related: ["orders-manage", "categories-tags"],
    },
    {
      id: "orders-manage",
      title: "Process store orders",
      summary: "Read an order, add postage, and move it along until it has shipped.",
      location: "Store › Orders",
      keywords: ["order", "shipping", "postage", "fulfilment", "fulfillment", "payment", "address"],
      blocks: [
        {
          type: "p",
          text: "Store › Orders lists everything bought from the public store. Search by reference, name, email or product, and filter by status.",
        },
        {
          type: "steps",
          title: "Work an order",
          items: [
            "Open Store › Orders and find the order.",
            "Click it to read the lines, the prices as charged and the delivery address.",
            "Set the shipping amount. The total recalculates itself.",
            "Move the status along as you pack and send it.",
          ],
        },
        {
          type: "note",
          tone: "warn",
          title: "There is no payment gateway",
          text: "Placing an order records the order; it does not take money. The storefront tells the buyer that postage and payment are confirmed by email before anything is sent, so somebody has to do that.",
        },
        {
          type: "note",
          tone: "info",
          title: "Lines and prices are read-only",
          text: "Shipping is the one figure that can be set after the fact. Everything else is a snapshot of what the buyer actually agreed to, and renaming a product later never rewrites it.",
        },
        {
          type: "note",
          tone: "tip",
          title: "A buyer may have no account",
          text: "Merchandise is sold to visitors who have never signed in, so an order will not always match a student. Use the email on the order to reach the buyer.",
        },
      ],
      related: ["products-manage"],
    },
  ],
};

const rewards = {
  id: "rewards",
  title: "Rewards & points",
  description:
    "What students can spend points on, the queue of what they have claimed, and every balance on the platform.",
  icon: Gift,
  articles: [
    {
      id: "rewards-catalog",
      title: "Build the rewards catalog",
      summary: "What students can spend their points on, and how each kind of reward is delivered.",
      location: "Rewards › Rewards catalog",
      keywords: ["reward", "catalog", "prize", "points", "cost", "fulfilment", "merch", "archive"],
      blocks: [
        {
          type: "p",
          text: "Students earn points from the daily drill, daily quests, the wargamer and their quiz scores. The rewards catalog is what those points buy.",
        },
        {
          type: "steps",
          title: "Add a reward",
          items: [
            "Open Rewards › Rewards catalog and click Create a new reward.",
            "Name it and describe exactly what a student gets.",
            "Set the points it costs.",
            "Choose how it is delivered. This is the field that decides what the redemptions queue offers you once you approve a claim, so get it right.",
            "Publish it.",
          ],
        },
        {
          type: "fields",
          title: "How delivery type changes the queue",
          items: [
            {
              term: "A scheduled session or event",
              text: "Approving the claim offers Schedule, so you can set a time with the student.",
            },
            {
              term: "A digital code or digital access",
              text: "Approving offers Mark ready, for when the code has been issued.",
            },
            {
              term: "Physical delivery",
              text: "For merchandise and anything that goes in a box.",
            },
          ],
        },
        {
          type: "note",
          tone: "warn",
          title: "Pick the delivery type for what it actually is",
          text: "A reward set up as the wrong kind cannot be actioned properly later — a mug recorded as digital access has no shipping step to move through.",
        },
        {
          type: "note",
          tone: "tip",
          title: "Archive rather than delete",
          text: "Archiving takes a reward off the shelf while leaving every past redemption of it intact. An archived reward stays archived.",
        },
      ],
      related: ["redemptions-process", "points-adjust"],
    },
    {
      id: "redemptions-process",
      title: "Process redemptions",
      summary: "Approve each claim, then move it along until it has been delivered.",
      location: "Rewards › Redemptions",
      keywords: ["redemption", "claim", "approve", "cancel", "refund", "schedule", "ready", "queue"],
      blocks: [
        {
          type: "p",
          text: "When a student spends points, the claim arrives here. Approve it, then move it along until it is delivered. The points are taken at the moment the student claims, so an unworked queue is a student who has paid and received nothing.",
        },
        {
          type: "steps",
          title: "Work a claim",
          items: [
            "Open Rewards › Redemptions and filter to Pending.",
            "Click View details to see what was claimed, by whom and what it cost.",
            "Click Approve.",
            "Take the next action the row offers — Schedule for a session or event, Mark ready for a code or digital access, Mark completed for everything else.",
            "Finish with Mark completed once the student actually has it.",
          ],
        },
        {
          type: "table",
          title: "What each status means",
          columns: ["Status", "Meaning"],
          rows: [
            ["Pending", "Claimed and waiting on you."],
            ["Approved", "Accepted, not yet delivered."],
            ["Scheduled", "A time has been set with the student."],
            ["Ready", "Issued and waiting for the student to collect or use."],
            ["Completed", "The student has it. The claim is finished."],
            ["Cancelled", "Not going ahead. The points have been returned."],
          ],
        },
        {
          type: "note",
          tone: "warn",
          title: "Cancelling refunds the points",
          text: "Use Cancel & refund whenever a claim will not be honoured. Leaving it to sit is what leaves a student out of pocket.",
        },
      ],
      related: ["rewards-catalog", "points-adjust"],
    },
    {
      id: "points-adjust",
      title: "Adjust a student's points",
      summary: "Every balance on the platform, and how to correct one in a way the student can see.",
      location: "Rewards › Student points",
      keywords: ["points", "balance", "adjust", "ledger", "correction", "refund", "reverse"],
      blocks: [
        {
          type: "p",
          text: "Rewards › Student points shows balances across the platform. Search by name or email, and open a student to read how their balance was built.",
        },
        {
          type: "steps",
          title: "Adjust a balance",
          items: [
            "Open Rewards › Student points and find the student.",
            "Open their record.",
            "Make the adjustment, up or down.",
            "Write the reason. The student can see it, so write it for them rather than for your own notes.",
            "Save.",
          ],
        },
        {
          type: "note",
          tone: "info",
          title: "This is how everything is reversed",
          text: "Quest submissions and wargamer runs are read-only because they are already paid. A quest wrongly completed, a run wrongly scored, a goodwill award — all of them are an adjustment here. The points record is only ever added to, never edited, which is what keeps it trustworthy.",
        },
        {
          type: "note",
          tone: "tip",
          title: "A reason with no explanation is worse than none",
          text: "“Correction” tells a student nothing. “Quest 14 was credited twice on 2 Dec” tells them everything.",
        },
      ],
      related: ["redemptions-process", "quests-manage", "wargamer-manage"],
    },
  ],
};

const support = {
  id: "support",
  title: "Support queues",
  description: "The three queues that wait on an admin: teacher requests, student concerns and testimonials.",
  icon: LifeBuoy,
  articles: [
    {
      id: "teacher-requests",
      title: "Answer teacher requests",
      summary: "Content changes and error reports sent in by faculty.",
      location: "Support › Teacher requests",
      keywords: ["request", "faculty", "bug", "error", "content change", "queue"],
      blocks: [
        {
          type: "p",
          text: "Teachers send content changes and error reports from their own portal, and they arrive here. Filter by status and by type, or search by title or teacher.",
        },
        {
          type: "steps",
          title: "Work a request",
          items: [
            "Open Support › Teacher requests.",
            "Filter to what is still open.",
            "Click a row to read the request in full.",
            "Do the thing that was asked for, or reply explaining why it is not being done.",
            "Close the request so the queue stays an accurate picture of what is outstanding.",
          ],
        },
        {
          type: "note",
          tone: "tip",
          title: "Most requests are a two-minute edit elsewhere",
          text: "A typo in a lesson, a wrong quiz answer, a missing attachment — all of them are fixed in Learning › Courses › Manage modules on the course in question.",
        },
      ],
      related: ["courses-content", "messages-use"],
    },
    {
      id: "student-concerns",
      title: "Handle student concerns",
      summary: "Concerns teachers have flagged about a student, and how quickly each one needs reading.",
      location: "Support › Student concerns",
      keywords: ["concern", "safeguarding", "welfare", "flag", "severity", "escalation"],
      blocks: [
        {
          type: "p",
          text: "Teachers flag concerns about a student from their own portal, and they arrive here. This is the queue to read first.",
        },
        {
          type: "steps",
          title: "Work the queue",
          items: [
            "Open Support › Student concerns.",
            "Clear the high-severity items first. High severity is reviewed the same day.",
            "Click a concern to read the full description and who raised it.",
            "Act on it through whatever channel is right, then record the outcome and close it.",
          ],
        },
        {
          type: "p",
          text: "Filter by status, by category and by concern, or search across student, teacher and description to find a particular report.",
        },
        {
          type: "note",
          tone: "warn",
          title: "This queue can carry safeguarding matters",
          text: "Some of these students are minors. Where a concern suggests somebody is at risk, follow your organisation's safeguarding procedure — closing the row here is recording what you did, not doing it.",
        },
        {
          type: "note",
          tone: "info",
          title: "The bell brings you straight here",
          text: "A new concern raises a notification. Clicking it opens this screen on the concern it is about.",
        },
      ],
      related: ["students-manage", "teacher-requests"],
    },
    {
      id: "testimonials-manage",
      title: "Publish testimonials",
      summary: "The quotes shown on the public site, and the permission each one needs first.",
      location: "Support › Testimonials",
      keywords: ["testimonial", "quote", "review", "publish", "hide", "permission", "marketing"],
      blocks: [
        {
          type: "p",
          text: "Testimonials are quotes shown on the public site. They arrive pending and stay invisible until somebody publishes them.",
        },
        {
          type: "steps",
          title: "Publish one",
          items: [
            "Open Support › Testimonials and filter to Pending.",
            "Read the quote and check who it is attributed to.",
            "Confirm you have that person's written permission to use it publicly.",
            "Click Publish.",
          ],
        },
        {
          type: "table",
          title: "The three states",
          columns: ["Status", "Where it appears"],
          rows: [
            ["Pending", "Nowhere. Waiting to be read."],
            ["Published", "Live on the public site."],
            ["Hidden", "Taken down, but kept."],
          ],
        },
        {
          type: "note",
          tone: "warn",
          title: "Only publish with written permission",
          text: "These quotes carry real names on a public website, and some of the people quoted are minors. Where permission is unclear, use Hide rather than Publish.",
        },
        {
          type: "note",
          tone: "tip",
          title: "Hide rather than delete",
          text: "Hiding takes a quote off the site and keeps it. Delete is for something that should never have been submitted.",
        },
      ],
      related: ["students-manage"],
    },
  ],
};

const account = {
  id: "account",
  title: "Your account",
  description: "Messages, your own profile, and signing out.",
  icon: UserRound,
  articles: [
    {
      id: "messages-use",
      title: "Use Messages",
      summary: "The direct conversations between you and the students and teachers on the platform.",
      location: "Account menu › Messages",
      keywords: ["message", "chat", "inbox", "dm", "conversation", "reply"],
      blocks: [
        {
          type: "p",
          text: "Messages is not in the sidebar — it is in the account menu at the foot of it, alongside Profile & settings and Sign out.",
        },
        {
          type: "steps",
          title: "Reply to somebody",
          items: [
            "Open the account menu at the bottom of the sidebar and choose Messages.",
            "Pick the conversation from the list.",
            "Type your reply and send it.",
          ],
        },
        {
          type: "note",
          tone: "info",
          title: "This is how an applicant reaches you",
          text: "A teacher whose application is still under review has almost nothing open to them — but Messages is open, and it is how they ask about their application. It is worth checking while a queue is building up.",
        },
      ],
      related: ["teacher-applications", "advisors-manage"],
    },
    {
      id: "profile-settings",
      title: "Your profile and settings",
      summary: "Your own account details, your password, and signing out.",
      location: "Account menu › Profile & settings",
      keywords: ["profile", "password", "settings", "sign out", "logout", "account"],
      blocks: [
        {
          type: "steps",
          title: "Update your details",
          items: [
            "Open the account menu at the bottom of the sidebar and choose Profile & settings.",
            "Edit your name, email and contact details.",
            "Save.",
          ],
        },
        {
          type: "p",
          text: "Sign out is on this screen as well as in the account menu, because the menu is a popover somebody has to know is there, and this is where people go looking.",
        },
        {
          type: "note",
          tone: "warn",
          title: "Sign out on a shared machine",
          text: "An admin session reaches every account, every order and every student record on the platform. Closing the tab is not signing out.",
        },
      ],
      related: ["messages-use", "portal-tour"],
    },
  ],
};

export const ADMIN_DOC_CATEGORIES = [
  gettingStarted,
  people,
  learning,
  engagement,
  store,
  rewards,
  support,
  account,
];

/** Every article, in the order the categories list them. */
export const ADMIN_DOC_ARTICLES = ADMIN_DOC_CATEGORIES.flatMap((category) =>
  category.articles.map((article) => ({ ...article, categoryId: category.id })),
);

export const ADMIN_DOC_ARTICLE_COUNT = ADMIN_DOC_ARTICLES.length;

const ARTICLES_BY_ID = new Map(
  ADMIN_DOC_ARTICLES.map((article) => [article.id, article]),
);

const CATEGORIES_BY_ID = new Map(
  ADMIN_DOC_CATEGORIES.map((category) => [category.id, category]),
);

/** Every word a block puts on the page, so a step is searchable without being listed twice. */
function blockText(block) {
  switch (block.type) {
    case "p":
      return block.text;
    case "steps":
    case "list":
      return [block.title, ...(block.items ?? [])].filter(Boolean).join(" ");
    case "fields":
      return [
        block.title,
        ...(block.items ?? []).flatMap((item) => [item.term, item.text]),
      ]
        .filter(Boolean)
        .join(" ");
    case "table":
      return [
        block.title,
        ...(block.columns ?? []),
        ...(block.rows ?? []).flat(),
      ]
        .filter(Boolean)
        .join(" ");
    case "note":
      return [block.title, block.text].filter(Boolean).join(" ");
    default:
      return "";
  }
}

// Built once at module load rather than per keystroke: the content is static,
// and the alternative is re-walking every block of every guide on each letter
// somebody types into the search box.
const SEARCH_INDEX = ADMIN_DOC_ARTICLES.map((article) => ({
  id: article.id,
  haystack: [
    article.title,
    article.summary,
    article.location,
    ...(article.keywords ?? []),
    ...(article.blocks ?? []).map(blockText),
  ]
    .filter(Boolean)
    .join(" ")
    .toLowerCase(),
}));

export function getAdminDocArticle(id) {
  return ARTICLES_BY_ID.get(id) ?? null;
}

export function getAdminDocCategory(id) {
  return CATEGORIES_BY_ID.get(id) ?? null;
}

/**
 * Articles matching every whitespace-separated term in `query`.
 *
 * Every term has to match (rather than any), so adding a word narrows the
 * result the way a reader expects — "course video" finds the guides about
 * both, not everything that mentions either.
 */
export function searchAdminDocs(query) {
  const terms = String(query || "")
    .toLowerCase()
    .split(/\s+/)
    .filter(Boolean);
  if (terms.length === 0) return [];
  return SEARCH_INDEX.filter((entry) =>
    terms.every((term) => entry.haystack.includes(term)),
  ).map((entry) => ARTICLES_BY_ID.get(entry.id));
}

/**
 * The guides either side of this one, so a reader can work through a category
 * without going back to the list between each.
 *
 * Deliberately across the whole library rather than within one category: the
 * end of "Getting started" leads into "People", which is the order somebody
 * reading the library front to back wants.
 */
export function adminDocNeighbours(id) {
  const index = ADMIN_DOC_ARTICLES.findIndex((article) => article.id === id);
  if (index === -1) return { previous: null, next: null };
  return {
    previous: index > 0 ? ADMIN_DOC_ARTICLES[index - 1] : null,
    next:
      index < ADMIN_DOC_ARTICLES.length - 1
        ? ADMIN_DOC_ARTICLES[index + 1]
        : null,
  };
}
