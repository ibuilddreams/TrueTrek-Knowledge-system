"use client";

import { useState } from "react";
import { Check, ChevronDown, ListChecks, ShieldAlert } from "lucide-react";
import PortalCard from "@/components/features/portal/shell/PortalCard";
import {
  PortalIcon,
  PortalKicker,
  PortalPageHead,
} from "@/components/features/portal/shell/PortalUI";

/**
 * New-admin onboarding manuals — same accordion UI as the teacher
 * Instructional manuals tab. One entry per sidebar screen so a first-day
 * admin can open any rail item and read what it is for, how to use it, and
 * what “done” looks like.
 */
const ADMIN_MANUALS = [
  {
    id: "a-dashboard",
    section: "Overview",
    title: "Dashboard",
    subtitle: "Platform pulse at a glance",
    objective:
      "See counts and recent activity across the whole Cool Nerdz platform before diving into any queue.",
    method:
      "Open Dashboard from Overview. Scan pending applications, live sessions, and recent enrollments. Use it as a morning checklist — then jump into the matching sidebar screen for anything that needs action.",
    checklist: [
      "Check application and concern badges elsewhere on the rail after a quick dashboard scan",
      "Do not treat the dashboard as the place to edit courses or enroll students — those live under Learning and People",
      "Return here after a busy review session to confirm queues are clearing",
    ],
  },
  {
    id: "a-students",
    section: "People",
    title: "Students",
    subtitle: "Roster of accounts already on the platform",
    objective:
      "Find a student, see their status, and open the record when support or enrollment work needs a name attached.",
    method:
      "Use search to locate by name or email. Open a row for detail. Status and activity here describe who already has an account — people still applying live under Student applications.",
    checklist: [
      "Confirm you have the right email before linking an enrollment or message",
      "Never edit another role’s account from this list",
      "If someone is waiting to join, send them to Student applications instead",
    ],
  },
  {
    id: "a-student-applications",
    section: "People",
    title: "Student applications",
    subtitle: "Queue of applicants waiting on review",
    objective:
      "Approve, request changes, or decline student applications so the right people can enter the portal.",
    method:
      "Open each application with the badge count as your priority list. Read ID / guardian evidence, confirm identity checks passed where required, then approve or send back with a clear note. Work oldest-first unless something is urgent.",
    checklist: [
      "Verify front/back ID and face evidence before approving adults",
      "For minors, confirm a complete guardian entry with identity evidence",
      "Leave a short reviewer note whenever you request changes",
    ],
  },
  {
    id: "a-teachers",
    section: "People",
    title: "Teachers",
    subtitle: "Faculty roster",
    objective:
      "Manage who teaches which courses and keep faculty accounts accurate.",
    method:
      "Search the roster, open a teacher, and confirm course assignments from this screen or Learning › Courses. New applicants still sit under Teacher applications until approved.",
    checklist: [
      "Assign instructors on the course before expecting them in Teacher portal My courses",
      "Deactivate or remove access only when the account should no longer teach",
      "Advisor-capable teachers appear under Advisors when flagged — do not confuse the two lists",
    ],
  },
  {
    id: "a-advisors",
    section: "People",
    title: "Advisors",
    subtitle: "Advisory council roster",
    objective:
      "See who is on the advisory council and keep that staff list current.",
    method:
      "This is who already serves as advisor — not who is applying. Website questions and meeting requests wait on the advisor; this screen is the roster, not their inbox.",
    checklist: [
      "Use Advisor applications for people still waiting for approval",
      "Do not expect a badge here — advisor work queues are theirs, not yours",
      "Confirm the person is listed before routing students to them",
    ],
  },
  {
    id: "a-teacher-applications",
    section: "People",
    title: "Teacher applications",
    subtitle: "Faculty applicants awaiting review",
    objective:
      "Review teacher applications and move qualified applicants onto the Teachers roster.",
    method:
      "Work the badge queue. Open each application, check credentials and declarations, then approve or request more evidence. Approved applicants become teachers who can be assigned to courses.",
    checklist: [
      "Require every piece of evidence the application asks for before approving",
      "Write a clear reason when declining or requesting changes",
      "After approve, assign courses under Learning › Courses if they should teach immediately",
    ],
  },
  {
    id: "a-advisor-applications",
    section: "People",
    title: "Advisor applications",
    subtitle: "Council applicants awaiting review",
    objective:
      "Review people asking to join the advisory council and approve only those ready to advise students.",
    method:
      "Same pattern as teacher applications: open the queue, verify practice / verification materials, approve or send back. Approved advisors appear on Advisors.",
    checklist: [
      "Confirm verification materials are complete before approve",
      "Keep reviewer notes factual and actionable",
      "Do not confuse this queue with Teacher applications",
    ],
  },
  {
    id: "a-invitations",
    section: "People",
    title: "Invitations",
    subtitle: "Invite someone by email",
    objective:
      "Send an invitation so a teacher, advisor, or other invited role can set a password and activate.",
    method:
      "Create an invitation with the correct role and email. If mail is not configured, copy the link from the share dialog and send it yourself. Track pending vs accepted from this list.",
    checklist: [
      "Double-check the email address before sending",
      "Pick the role that matches what they should see after signup",
      "If delivery fails, use the manual share link rather than resending blindly",
    ],
  },
  {
    id: "a-courses",
    section: "Learning",
    title: "Courses",
    subtitle: "Catalog of courses, modules, and lessons",
    objective:
      "Create and maintain courses, attach instructors, and publish content students can enroll in.",
    method:
      "Add or edit a course, then build modules, lessons, quizzes, and assignments inside it. Assign teachers, set publish status, and keep pricing / pathway placement consistent with Pathways and Tiers.",
    checklist: [
      "Publish only when modules and at least one graded check exist",
      "Assign at least one instructor before expecting Teacher portal visibility",
      "Use Categories and Tags so the public catalog stays findable",
    ],
  },
  {
    id: "a-enrollments",
    section: "Learning",
    title: "Enrollments",
    subtitle: "Who is in which course",
    objective:
      "See and manage student–course enrollments: active, completed, or cancelled.",
    method:
      "Search by student or course. Use the row menu for enrollment actions. Prefer pathway checkout for bulk pathway access; use enrollments here for one-off or support fixes.",
    checklist: [
      "Confirm student and course before changing status",
      "Active means they can open the course in the student portal",
      "After a manual enroll, ask the student to refresh My courses",
    ],
  },
  {
    id: "a-progress",
    section: "Learning",
    title: "Progress",
    subtitle: "Lesson and course completion across cohorts",
    objective:
      "Inspect how far students have moved through lessons, quizzes, and courses.",
    method:
      "Filter by course or student. Use this to spot stuck cohorts or verify a claim that someone “finished” a module. For grade detail, open the course context the screen offers.",
    checklist: [
      "Do not change pedagogy here — Progress is a read of what already happened",
      "Cross-check with Enrollments if someone has no progress at all",
      "Quiz retake / lock rules live on the student side; use Progress to verify outcomes",
    ],
  },
  {
    id: "a-pathways",
    section: "Learning",
    title: "Pathways",
    subtitle: "Bundled course sequences students purchase",
    objective:
      "Build and price pathways that group courses into a clear learning journey.",
    method:
      "Create or edit a pathway, attach courses in order, set price and tier, and publish when ready for the public store / onboarding recommendation flow.",
    checklist: [
      "Order courses so prerequisites come first",
      "Keep pathway price aligned with what checkout shows students",
      "After editing membership, spot-check a test student purchase if possible",
    ],
  },
  {
    id: "a-tiers",
    section: "Learning",
    title: "Tiers",
    subtitle: "Pathway / offering tiers",
    objective:
      "Define the tier labels and bands pathways and offers sit in.",
    method:
      "Add or rename tiers carefully — public pages and pathway cards read these labels. Keep naming consistent with marketing copy.",
    checklist: [
      "Avoid renaming a live tier without updating related pathway copy",
      "Do not delete a tier still attached to published pathways",
      "Confirm Level/Tier labels match what students see on pathway detail",
    ],
  },
  {
    id: "a-categories",
    section: "Learning",
    title: "Categories",
    subtitle: "Course catalog folders",
    objective:
      "Organize courses into categories for browsing and filters.",
    method:
      "Create categories that match how coaches and parents look for content. Assign each course a category from the course editor.",
    checklist: [
      "Prefer a short, stable list over many one-off categories",
      "Every published course should have a category",
      "Rename with care — filters and public pages show these names",
    ],
  },
  {
    id: "a-tags",
    section: "Learning",
    title: "Tags",
    subtitle: "Flexible labels on courses",
    objective:
      "Tag courses for search and filtering beyond a single category.",
    method:
      "Create tags for sport, skill, or audience. Apply them on the course. Use tags when category alone is too coarse.",
    checklist: [
      "Reuse existing tags instead of inventing near-duplicates",
      "Keep tag names short and student-facing",
      "Remove unused tags periodically so filters stay clean",
    ],
  },
  {
    id: "a-daily-drills",
    section: "Engagement",
    title: "Daily drills",
    subtitle: "Short daily practice content",
    objective:
      "Configure the daily drill students complete for habit and points.",
    method:
      "Create or schedule drills, confirm they appear for the right audience, and retire outdated ones. Pair with Daily quests when both should reinforce the same theme.",
    checklist: [
      "Preview copy for clarity before publish",
      "Do not leave expired drills active without a replacement",
      "Check Student points if drill completion should award rewards",
    ],
  },
  {
    id: "a-quests",
    section: "Engagement",
    title: "Daily quests",
    subtitle: "Checklist-style daily goals",
    objective:
      "Define the daily quests that drive streaks and engagement.",
    method:
      "Add quests with clear completion rules. Align difficulty with what a busy student can finish in a day.",
    checklist: [
      "Keep quest wording concrete (“complete a lesson”, not “engage deeply”)",
      "Retire seasonal quests when the campaign ends",
      "Verify completion still awards the expected points",
    ],
  },
  {
    id: "a-wargamer",
    section: "Engagement",
    title: "Tactical wargamer",
    subtitle: "Scenario / practice tool",
    objective:
      "Maintain the tactical wargamer scenarios students use for applied practice.",
    method:
      "Add or edit scenarios, confirm they load in the student portal, and retire broken ones. Treat this as content ops, not a live classroom.",
    checklist: [
      "Test a scenario after any major edit",
      "Keep titles aligned with the pathway themes they support",
      "Remove drafts that students should never see",
    ],
  },
  {
    id: "a-brand-kits",
    section: "Engagement",
    title: "Sponsor introductions",
    subtitle: "Students ready for brand introductions",
    objective:
      "Review students whose media kits passed and who asked to meet sponsors.",
    method:
      "Work the badge queue. Open each request, confirm the kit and ask are appropriate, then advance or close with a note. This is an opportunity queue, not a discipline queue.",
    checklist: [
      "Only introduce students whose kit passed review",
      "Document outbound introductions so the team has a paper trail",
      "Do not leave approved kits sitting without a next step",
    ],
  },
  {
    id: "a-live-sessions",
    section: "Engagement",
    title: "War room live",
    subtitle: "Live session schedule and moderation",
    objective:
      "Oversee War Room Live sessions: schedule, hosts, and what is running now.",
    method:
      "Create or edit sessions, assign hosts, and watch the badge for sessions that need attention. Teachers run the room; you keep the calendar and access sane.",
    checklist: [
      "Confirm date/time and host before publishing a session",
      "Cancel or reschedule clearly when a host cannot make it",
      "After a session, check recordings/notes if your process requires it",
    ],
  },
  {
    id: "a-questionnaire",
    section: "Engagement",
    title: "Onboarding questions",
    subtitle: "Pathway questionnaire content",
    objective:
      "Maintain the questions students answer so Cool Nerdz can recommend a pathway.",
    method:
      "Edit questions carefully — answers drive recommendations. Keep options short and mutually clear. Preview the student flow after large edits.",
    checklist: [
      "Do not delete a live question without a replacement path",
      "Align options with current pathways and tiers",
      "Test recommendation impact with a sample answer set when possible",
    ],
  },
  {
    id: "a-products",
    section: "Store",
    title: "Products",
    subtitle: "Merchandise in the public store",
    objective:
      "List and update store products (non-course merchandise).",
    method:
      "Add products with clear titles, prices, and images. Publish only when inventory/fulfillment is ready. Orders for these items appear under Orders.",
    checklist: [
      "Keep product copy separate from course/pathway language",
      "Unpublish before editing price if a sale is mid-flight",
      "Confirm the public Shop page shows the new item after publish",
    ],
  },
  {
    id: "a-store-orders",
    section: "Store",
    title: "Orders",
    subtitle: "Store purchases to fulfill",
    objective:
      "See what people bought from the Store and mark fulfillment as your ops process requires.",
    method:
      "Filter recent orders, open a row for line items and buyer contact, then update status when shipped or resolved.",
    checklist: [
      "Do not mix pathway course purchases with merch orders — different screens",
      "Reply from Support › Messages if the buyer writes in",
      "Keep status honest so the team can audit fulfillment",
    ],
  },
  {
    id: "a-rewards",
    section: "Rewards",
    title: "Rewards catalog",
    subtitle: "What students can spend points on",
    objective:
      "Maintain the catalog of rewards redeemable with student points.",
    method:
      "Add rewards with cost in points and clear descriptions. Disable items that are out of stock or retired.",
    checklist: [
      "Point cost should match what Student points and Redemptions expect",
      "Hide or disable rewards you cannot fulfill",
      "Preview student-facing wording for age-appropriate clarity",
    ],
  },
  {
    id: "a-redemptions",
    section: "Rewards",
    title: "Redemptions",
    subtitle: "Queue of reward claims",
    objective:
      "Process student reward redemptions from claim to fulfillment.",
    method:
      "Open pending redemptions, fulfill or reject with a reason, and keep the queue short. Cross-check Student points if a balance looks wrong.",
    checklist: [
      "Fulfill in the order received unless flagged urgent",
      "Never adjust points here without also recording why under Student points",
      "Close completed redemptions so the badge stays meaningful",
    ],
  },
  {
    id: "a-student-points",
    section: "Rewards",
    title: "Student points",
    subtitle: "Balances and adjustments",
    objective:
      "View and, when needed, manually adjust a student’s point balance.",
    method:
      "Search the student, read the balance and history, then apply a manual adjustment only with a written reason. Prefer fixing the source (drill, quiz) over silent edits.",
    checklist: [
      "Always leave a reason on manual adjustments",
      "Confirm identity (email) before changing a balance",
      "Spot-check Redemptions after a large credit or debit",
    ],
  },
  {
    id: "a-messages",
    section: "Support",
    title: "Messages",
    subtitle: "Direct messages with students and staff",
    objective:
      "Answer DMs from students (and others) who write the admin inbox.",
    method:
      "Open Threads from the badge. Reply in the thread composer; keep answers short and link to the right portal screen when they need to act. Mark handled by responding — do not leave unread threads sitting.",
    checklist: [
      "Respond to badge count daily",
      "Never share another student’s private data in a reply",
      "Escalate concerns that belong in Student concerns instead of chatting them away",
    ],
  },
  {
    id: "a-teacher-requests",
    section: "Support",
    title: "Teacher requests",
    subtitle: "Requests raised by faculty",
    objective:
      "Triage and resolve requests teachers submit for admin help.",
    method:
      "Open each request, decide approve / decline / fulfill, and close with a note teachers can understand. Route course-content work back to Learning when that is the real fix.",
    checklist: [
      "Acknowledge quickly even if fulfillment takes longer",
      "Do not leave requests open after the work is done",
      "Link related enrollments or courses in your note when useful",
    ],
  },
  {
    id: "a-student-concerns",
    section: "Support",
    title: "Student concerns",
    subtitle: "Flagged safety / conduct issues",
    objective:
      "Review and resolve student concerns flagged by teachers or the system.",
    method:
      "Treat the badge as urgent. Open the concern, read the report, take the documented action, and close only when the case is handled. Privacy first — limit who sees the detail.",
    checklist: [
      "Prioritize open concerns over routine catalog work",
      "Record what you did before closing",
      "Escalate externally when policy requires — do not improvise alone",
    ],
  },
  {
    id: "a-testimonials",
    section: "Support",
    title: "Testimonials",
    subtitle: "Public praise awaiting moderation",
    objective:
      "Approve or reject testimonials before they appear on public pages.",
    method:
      "Read each submission, approve clear and appropriate quotes, reject spam or off-brand copy. Keep a high bar — these represent Cool Nerdz publicly.",
    checklist: [
      "Approve only quotes you would show a parent or school partner",
      "Reject without publishing when tone or claims are wrong",
      "Recheck the public site after a batch of approvals",
    ],
  },
  {
    id: "a-documentation",
    section: "Help",
    title: "Documentation",
    subtitle: "Long-form library of admin guides",
    objective:
      "Use the Documentation library for deeper, searchable how-tos beyond these short manuals.",
    method:
      "Search or browse by sidebar location. Open a guide when you need step-by-step detail. These Instructional manuals stay the short “what is this screen” layer; Documentation is the full playbook.",
    checklist: [
      "Start here (Instructional manuals) for orientation, then open Documentation for procedures",
      "Bookmark a ?doc= link when sharing a guide with a colleague",
      "If a guide is missing, note the screen name for the team that maintains adminDocs",
    ],
  },
  {
    id: "a-profile",
    section: "Account",
    title: "Profile & settings",
    subtitle: "Your admin account",
    objective:
      "Update your name, avatar, and password, and sign out cleanly.",
    method:
      "Open Profile from the account menu at the foot of the rail. Password changes go through an emailed reset link. Sign out from the same page when leaving a shared computer.",
    checklist: [
      "Use Email me a reset link for password changes — do not share passwords",
      "Keep your email verified so reset and alerts reach you",
      "Sign out on shared devices after you finish",
    ],
  },
];

export default function InstructionalManualsTab() {
  const [openId, setOpenId] = useState(ADMIN_MANUALS[0]?.id ?? null);

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <PortalPageHead
        title="Instructional manuals"
        subtitle="Admin operational protocols: what each sidebar screen is for, and how to use it."
      />

      <PortalCard className="flex items-start gap-4 p-5">
        <PortalIcon icon={ShieldAlert} size="lg" />
        <div>
          <h3 className="text-sm font-bold text-cn-p-ink">
            Admin operational integrity protocols
          </h3>
          <p className="mt-1 text-sm leading-relaxed text-cn-p-ink-2">
            These manuals orient a new administrator to every item on the left
            rail. Treat student and faculty data as confidential, leave a clear
            note whenever you approve or decline someone, and prefer the
            Documentation library when you need a longer step-by-step guide.
          </p>
        </div>
      </PortalCard>

      <div className="grid grid-cols-[minmax(0,1fr)] gap-3">
        {ADMIN_MANUALS.map((manual, index) => {
          const isOpen = openId === manual.id;
          const panelId = `admin-manual-panel-${manual.id}`;
          return (
            <PortalCard key={manual.id} className="overflow-hidden">
              <h3>
                <button
                  type="button"
                  aria-expanded={isOpen}
                  aria-controls={panelId}
                  onClick={() => setOpenId(isOpen ? null : manual.id)}
                  className="flex w-full items-center gap-3 p-5 text-left"
                >
                  <PortalIcon icon={ListChecks} size="lg" />
                  <span className="min-w-0 flex-1">
                    <span className="block text-[11px] font-semibold uppercase tracking-wide text-cn-p-muted">
                      {manual.section}
                    </span>
                    <span className="block text-base font-bold text-cn-p-ink">
                      {manual.title}
                    </span>
                    <span className="block text-sm text-cn-p-ink-2">
                      {manual.subtitle}
                    </span>
                  </span>
                  <ChevronDown
                    aria-hidden="true"
                    className={`h-[18px] w-[18px] flex-none text-cn-p-ink-2 transition-transform duration-200 ${
                      isOpen ? "rotate-180" : ""
                    }`}
                  />
                </button>
              </h3>

              {isOpen && (
                <div
                  id={panelId}
                  className="grid gap-3 border-t border-cn-p-line p-5 md:grid-cols-3"
                >
                  <div className="rounded-xl bg-cn-p-page p-3.5">
                    <PortalKicker>Instructional objective</PortalKicker>
                    <p className="mt-1.5 text-sm text-cn-p-ink-2">
                      {manual.objective}
                    </p>
                  </div>
                  <div className="rounded-xl bg-cn-p-page p-3.5">
                    <PortalKicker>Suggested method</PortalKicker>
                    <p className="mt-1.5 text-sm text-cn-p-ink-2">
                      {manual.method}
                    </p>
                  </div>
                  <div className="rounded-xl bg-cn-p-page p-3.5">
                    <PortalKicker>Evaluation</PortalKicker>
                    <ul className="mt-1.5 space-y-1.5 text-sm text-cn-p-ink-2">
                      {manual.checklist.map((item) => (
                        <li key={item} className="flex items-start gap-2">
                          <Check
                            aria-hidden="true"
                            className="mt-0.5 h-3.5 w-3.5 flex-none text-cn-p-accent"
                          />
                          <span>{item}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                  <p className="text-xs text-cn-p-muted md:col-span-3">
                    Module {String(index + 1).padStart(2, "0")} · Ref {manual.id}{" "}
                    · Sidebar: {manual.section} › {manual.title}
                  </p>
                </div>
              )}
            </PortalCard>
          );
        })}
      </div>
    </div>
  );
}
